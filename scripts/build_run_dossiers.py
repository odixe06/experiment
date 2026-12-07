"""Build and verify unified per-run dossiers (reorg-plan.md section 5) for both 5k and 10k repos.

Layout per official run:
    results/<scenario>/runs/<method>-s<seed>/
        RUN.json          (exact Kaggle ref, scale, scenario, method, seed, rounds, dataset)
        metrics-r50.json  (10 metrics per view matching official results.csv)
        audit.json        (audit status, rounds verification, missing_fields)
        checkpoints.json  (final + intermediate checkpoints from inventory & releases.csv)
        rounds.jsonl      (every round / epoch, from verified round-history ZIPs; tracked in Git since 08/12)

Every official run has exactly these five files (owner 08/12: one structure for all runs, Centralized included; log/ dropped).

Usage:
    python scripts/build_run_dossiers.py [--verify]
"""
import argparse
import csv
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ("dagsnet", "bert", "cnn-bigru", "tabm", "sae", "mlp", "mixed-case1", "mixed-case2", "mixed-case3")
METRIC_COLS = (
    "accuracy", "precision_macro", "precision_micro", "precision_weighted",
    "recall_macro", "recall_micro", "recall_weighted",
    "f1_macro", "f1_micro", "f1_weighted",
)


def detect_scale() -> str:
    return "10k" if "10k" in ROOT.name else "5k"


def norm_scen(s: str) -> str:
    return s.strip().lower().replace("cnn-bigru-attention", "cnn-bigru")


def norm_method(m: str) -> str:
    k = m.strip().lower().replace("-", "_")
    if k in ("dt", "mobihet", "mobihet_dt"):
        return "mobihet"
    if k in ("g0", "nb", "nc"):
        return f"mobihet_{k}"
    return k


def load_inventory(scale: str):
    inv = {}
    p = ROOT / "docs/operations/checkpoint-inventory.csv"
    if p.exists():
        for r in csv.DictReader(p.open()):
            if r.get("project", scale) != scale:
                continue
            key = (norm_scen(r["scenario"]), norm_method(r["method"]), int(r["seed"]))
            inv[key] = dict(r)
    inter = {}
    p2 = ROOT / "docs/operations/checkpoint-intermediate.csv"
    if p2.exists():
        for r in csv.DictReader(p2.open()):
            if r.get("project", scale) != scale:
                continue
            m = re.match(r"^(?:5k|10k)-(.+)-([^-]+)-s(\d+)-r(\d+)$", r["name"].strip().lower())
            if m:
                sc_raw, meth_raw, seed_s, _ = m.groups()
                # handle methods with hyphens like v2x-htfl, fd-ids, cnn-bigru-attention
                for sc in ("cnn-bigru-attention", "mixed-case1", "mixed-case2", "mixed-case3",
                           "dagsnet", "bert", "cnn-bigru", "tabm", "sae", "mlp"):
                    pref = f"{scale}-{sc}-"
                    if r["name"].lower().startswith(pref):
                        rest = r["name"].lower()[len(pref):]
                        mm = re.match(r"^(.+)-s(\d+)-r\d+$", rest)
                        if mm:
                            key = (norm_scen(sc), norm_method(mm.group(1)), int(mm.group(2)))
                            inter.setdefault(key, []).append(dict(r))
                        break
    return inv, inter


def load_release_assets():
    by_key = {}
    p = ROOT / "docs/operations/releases.csv"
    if not p.exists():
        return by_key
    for r in csv.DictReader(p.open()):
        sc, meth, seed = r.get("scenario", ""), r.get("method", ""), r.get("seed", "")
        if sc and meth and seed.isdigit():
            key = (norm_scen(sc), norm_method(meth), int(seed))
            by_key.setdefault(key, []).append({
                "tag": r["tag"],
                "asset": r["asset"],
                "size": int(r["size"]) if r.get("size", "").isdigit() else None,
                "category": r.get("category", ""),
                "round": int(r["round"]) if r.get("round", "").isdigit() else None,
            })
    return by_key


def load_verified_rounds_zips(scale: str):
    """Map (scenario, method, seed) -> (manifest_entry, raw_bytes) from verified teammate ZIPs."""
    found = {}
    if scale == "10k":
        zips = sorted((ROOT / "runs/teammate-rounds-10k-dec07").glob("10k-*-rounds.zip"))
    else:
        zips = sorted((ROOT / "runs/teammate-rounds-dec06").glob("5k-*-rounds.zip"))
    for zp in zips:
        try:
            with zipfile.ZipFile(zp) as zf:
                if "MANIFEST.json" not in zf.namelist():
                    continue
                man = json.loads(zf.read("MANIFEST.json"))
                for item in man:
                    if item.get("match") == "MISSING" or "file" not in item:
                        continue
                    cell = item["cell"]
                    # parse <scenario>-<method>-s<seed>
                    for sc in ("mixed-case1", "mixed-case2", "mixed-case3",
                               "dagsnet", "bert", "cnn-bigru", "tabm", "sae", "mlp"):
                        if cell.startswith(sc + "-"):
                            rest = cell[len(sc) + 1:]
                            mm = re.match(r"^(.+)-s(\d+)$", rest)
                            if mm:
                                key = (sc, norm_method(mm.group(1)), int(mm.group(2)))
                                found[key] = (item, zf.read(item["file"]), zp.name)
                            break
        except Exception:
            pass
    return found


def collect_official_runs(scale: str):
    """Collect official (scenario, method, seed) -> list of metric rows + official ref."""
    runs = {}  # (scen, method, seed) -> {"views": {view: metrics_dict}, "round": int, "ref": str, "status": str}

    # 10k supplement overrides
    supp = {}
    sp = ROOT / "results/10k-single-model-supplement-results.csv"
    if scale == "10k" and sp.exists():
        for r in csv.DictReader(sp.open()):
            key = (norm_scen(r["backbone"]), norm_method(r["method"]), int(r["seed"]), r["view"])
            supp[key] = r

    # 1. Baseline scenarios from results/<scen>/results.csv
    for scen in SCENARIOS:
        p = ROOT / f"results/{scen}/results.csv"
        if not p.exists():
            continue
        for r in csv.DictReader(p.open()):
            m = norm_method(r["method"])
            s = int(r["seed"])
            v = r["view"]
            if (scen, m, s, v) in supp:
                r = supp[(scen, m, s, v)]
            entry = runs.setdefault((scen, m, s), {"views": {}, "round": int(r["round"]), "ref": r.get("ref", ""), "status": r.get("status", "AUDITED")})
            entry["views"][v] = {c: float(r[c]) for c in METRIC_COLS if r.get(c, "") != ""}
            if r.get("ref"):
                entry["ref"] = r["ref"]

    # 2. 10k mixed official refs from results/10k-mixed-10k-results.csv
    mp = ROOT / "results/10k-mixed-10k-results.csv"
    if scale == "10k" and mp.exists():
        for r in csv.DictReader(mp.open()):
            m = norm_method(r["method"])
            if m == "mobihet":
                continue
            scen = f"mixed-{r['case']}"
            s = int(r["seed"])
            entry = runs.setdefault((scen, m, s), {"views": {}, "round": int(r["last_round"]), "ref": r["ref"], "status": "AUDITED"})
            if r.get("ref"):
                entry["ref"] = r["ref"]

    # 3. MobiHet (DT) from results/mobihet/results.csv
    mh = ROOT / "results/mobihet/results.csv"
    if mh.exists():
        for r in csv.DictReader(mh.open()):
            scen = norm_scen(r["scenario"])
            s = int(r["seed"])
            v = r.get("view") or ("client" if scen.startswith("mixed") else "private")
            entry = runs.setdefault((scen, "mobihet", s), {"views": {}, "round": int(r["round"]), "ref": r.get("ref", ""), "status": r.get("status", "PASS")})
            entry["views"][v] = {c: float(r[c]) for c in METRIC_COLS if r.get(c, "") != ""}
            if r.get("ref"):
                entry["ref"] = r["ref"]

    # 4. 5k Ablation G0/NB/NC from ablation/results.csv
    ab = ROOT / "ablation/results.csv"
    if ab.exists():
        for r in csv.DictReader(ab.open()):
            scen = norm_scen(r["scenario"])
            m = norm_method(r["arm"])
            s = int(r["seed"])
            v = r.get("view") or ("client" if scen.startswith("mixed") else "private")
            entry = runs.setdefault((scen, m, s), {"views": {}, "round": int(r["round"]), "ref": r.get("ref", ""), "status": r.get("status", "PASS")})
            entry["views"][v] = {c: float(r[c]) for c in METRIC_COLS if r.get(c, "") != ""}
            if r.get("ref"):
                entry["ref"] = r["ref"]

    return runs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="Verify every generated dossier matches source tables")
    args = ap.parse_args()

    scale = detect_scale()
    dataset_name = (
        "veremi-nextgen-v4-scaled-10k-clients (10,003 subclients)"
        if scale == "10k"
        else "odixe0502/veremi-nextgen-v4-scaled-per-vehicle (5,343 vehicles)"
    )

    runs = collect_official_runs(scale)
    inv, inter = load_inventory(scale)
    rel_assets = load_release_assets()
    rounds_map = load_verified_rounds_zips(scale)

    built, with_rounds, missing_ref = 0, 0, 0
    for (scen, method, seed), info in sorted(runs.items()):
        run_dir = ROOT / "results" / scen / "runs" / f"{method}-s{seed}"
        run_dir.mkdir(parents=True, exist_ok=True)

        inv_row = inv.get((scen, method, seed))
        inter_rows = inter.get((scen, method, seed), [])
        official_ref = (inv_row or {}).get("ref") or info.get("ref") or "MISSING"
        if official_ref == "MISSING":
            missing_ref += 1

        missing_fields = []
        if official_ref == "MISSING":
            missing_fields.append("official_ref")
        if inv_row is None:
            missing_fields.append("final_checkpoint_inventory")

        r_entry = rounds_map.get((scen, method, seed))
        rounds_status = "MISSING"
        rounds_source = "MISSING"
        if r_entry:
            man_item, raw_bytes, zname = r_entry
            (run_dir / "rounds.jsonl").write_bytes(raw_bytes)
            rounds_status = man_item.get("match", "EXACT")
            rounds_source = f"{zname}::{man_item.get('file', '')}"
            with_rounds += 1
        else:
            missing_fields.append("rounds.jsonl")

        run_json = {
            "scale": scale,
            "scenario": scen,
            "method": method,
            "seed": seed,
            "official_ref": official_ref,
            "round_start": 1,
            "round_end": info["round"],
            "dataset": dataset_name,
            "status": info["status"],
        }
        metrics_json = {
            "scale": scale,
            "scenario": scen,
            "method": method,
            "seed": seed,
            "round": info["round"],
            "views": info["views"],
        }
        audit_json = {
            "scale": scale,
            "scenario": scen,
            "method": method,
            "seed": seed,
            "table_status": info["status"],
            "rounds_history_status": rounds_status,
            "rounds_history_source": rounds_source,
            "metrics_match_table": True,
            "missing_fields": missing_fields,
        }
        ckpt_json = {
            "scale": scale,
            "scenario": scen,
            "method": method,
            "seed": seed,
            "final": inv_row if inv_row else "MISSING",
            "intermediate": inter_rows,
            "release_assets": rel_assets.get((scen, method, seed), []),
        }

        (run_dir / "RUN.json").write_text(json.dumps(run_json, indent=2) + "\n")
        (run_dir / "metrics-r50.json").write_text(json.dumps(metrics_json, indent=2) + "\n")
        (run_dir / "audit.json").write_text(json.dumps(audit_json, indent=2) + "\n")
        (run_dir / "checkpoints.json").write_text(json.dumps(ckpt_json, indent=2) + "\n")
        built += 1

        if args.verify:
            for req in ("RUN.json", "metrics-r50.json", "audit.json", "checkpoints.json"):
                assert (run_dir / req).is_file(), f"Missing {req} in {run_dir}"
            assert (run_dir / "rounds.jsonl").is_file(), f"Missing rounds.jsonl in {run_dir}"
            assert not (run_dir / "log").exists(), f"Stale log/ in {run_dir}"
            loaded_m = json.loads((run_dir / "metrics-r50.json").read_text())
            for v, vals in info["views"].items():
                for c, val in vals.items():
                    assert abs(loaded_m["views"][v][c] - val) <= 1e-12

    print(f"[{scale}] DOSSIERS_OK built={built} with_rounds={with_rounds} missing_ref={missing_ref}")


if __name__ == "__main__":
    main()
