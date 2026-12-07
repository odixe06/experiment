"""Index every GitHub Release asset of a repo -> docs/operations/releases.csv (owner 06/12 reorg).

    python scripts/release_index.py [--repo odixe06/experiment] [--out docs/operations/releases.csv]

Category per asset: FINAL = belongs to an official cell (checkpoint-inventory.csv: scenario, method, seed, final round, same
release); SUPERSEDED = final round of that cell but the official copy is in another release (replaced run);
INTERMEDIATE = earlier round (session end, checkpoint-intermediate.csv); COPY = official run, copy kept in another release;
NOT-OFFICIAL = <owner>--<slug>--v<n> bundle of a run that is no official cell; DATA = dataset/cache;
otherwise the release's category (RELEASES below). Asset names `<scale>-<scenario>-<method>-s<seed>-r<round>-...`
are parsed; `dt` is reported as method MobiHet (DT is a version name, not the method name).
"""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASES = {   # tag pattern -> (category, short description)
    r"^checkpoints-5k-official-client-banks": ("FINAL", "5k baseline official checkpoints (client banks)"),
    r"^checkpoints-5k-rerun": ("FINAL", "5k rerun/continuation checkpoints + rounds.jsonl bundles"),
    r"^mobihet-dt-5k": ("FINAL", "5k MobiHet (DT version) + ablation G0/NB/NC"),
    r"^dvc-backup": ("FINAL+HISTORY", "DVC backup packs: official cells and history"),
    r"^checkpoints-10k-mobihet-dt": ("FINAL", "10k MobiHet (DT version) + ablation"),
    r"^checkpoints-10k-mobihet-v1": ("ARCHIVE", "10k MobiHet before DT (superseded)"),
    r"^checkpoints-10k-": ("FINAL", "10k official checkpoints"),
    r"^results-": ("FINAL", "result tables"),
    r"^5k-eval-result": ("FINAL", "5k result tables, compute g1, client eval, run dossiers"),
    r"^data-": ("DATA", "datasets/caches"),
    r"^(archive-|kaggle-)": ("ARCHIVE", "archive / recovery"),
}
SCEN = r"(dagsnet|bert|cnn-bigru(?:-attention)?|tabm|sae|mlp|mixed-case[123])"
NAME = re.compile(rf"^(5k|10k)-{SCEN}-([a-z0-9_-]+?)-s(4[123])(?:-[a-z]+-[a-z]+)?-r(\d{{3}})\b")
REF = re.compile(r"^([A-Za-z0-9_.]+?)--([a-z0-9-]+?)--v?(\d+)\b")   # <owner>--<slug>--v<version>
METHOD = {"dt": "MobiHet", "fd-ids": "fd_ids", "v2x-htfl": "v2x_htfl"}


def release_category(tag):
    for pat, v in RELEASES.items():
        if re.search(pat, tag):
            return v
    return ("UNKNOWN", "")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default="odixe06/experiment")
    ap.add_argument("--root", type=Path, default=ROOT, help="repo checkout holding docs/operations/checkpoint-*.csv")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if ("10k" in a.repo) != ("10k" in a.root.resolve().name):   # 08/12: a 10k index built on the 5k inventory mislabels FINAL
        ap.error(f"--root {a.root} does not match --repo {a.repo}: pass the checkout of that repo")
    out = a.out or a.root / "docs/operations/releases.csv"
    ops = a.root / "docs/operations"
    inv = [r for r in csv.DictReader(open(ops / "checkpoint-inventory.csv")) if r["round"].isdigit()]
    final = {(r["scenario"], r["method"].lower(), r["seed"], int(r["round"]), r["release"]) for r in inv}
    by_ref = {ref.strip(): r for r in inv for ref in r["ref"].split(";")}
    inter = set()
    if (ops / "checkpoint-intermediate.csv").exists():
        inter = {r["ref"].strip() for r in csv.DictReader(open(ops / "checkpoint-intermediate.csv"))}
    rels = json.loads(subprocess.run(["gh", "api", "--paginate", "--slurp", f"repos/{a.repo}/releases?per_page=100"],
                                     capture_output=True, text=True, check=True).stdout)
    rows, summary = [], {}
    for rel in (r for page in rels for r in page):
        cat, desc = release_category(rel["tag_name"])
        for asset in rel["assets"]:
            name = asset["name"]
            m = NAME.match(name)
            scen = method = seed = rnd = ""
            c = cat
            ref = REF.match(name)
            if re.search(r"-v4npy-|^data-|-data-", name):
                c = "DATA"
            elif ref and not m:
                r = by_ref.get(f"{ref.group(1)}/{ref.group(2)}/{ref.group(3)}")
                if r:
                    scen, seed, rnd = r["scenario"], r["seed"], int(r["round"])
                    method = {"dt": "MobiHet"}.get(r["method"].lower(), f"MobiHet-{r['method'].upper()}" if r["method"].lower() in ("g0", "nb", "nc") else r["method"])
                    c = "FINAL" if r["release"] == rel["tag_name"] else "COPY"
                elif f"{ref.group(1)}/{ref.group(2)}/{ref.group(3)}" in inter:
                    c = "INTERMEDIATE"    # earlier session of an official multi-session run
                elif cat.startswith("FINAL"):
                    c = "NOT-OFFICIAL"
            elif m:
                scen, method, seed, rnd = m.group(2), m.group(3), m.group(4), int(m.group(5))
                scen = scen.removesuffix("-attention")
                method = re.sub(r"-(nb|nc|g0)$", r"_\1", method)   # dt-nb -> dt_nb (ablation arm)
                arm = method.split("_")[-1] if method.startswith("dt_") else ""
                base = METHOD.get(method.split("_")[0], method)
                key_method = (arm or ("dt" if base == "MobiHet" else base)).lower()
                if (scen, key_method, seed, rnd, rel["tag_name"]) in final:
                    c = "FINAL"
                elif any((scen, key_method, seed, rnd) == k[:4] and k[4].startswith("dvc-") for k in final):
                    c = "FINAL"           # official cell whose inventory copy is a DVC pack; this asset is the readable copy
                elif any((scen, key_method, seed, rnd) == k[:4] for k in final):
                    c = "SUPERSEDED"      # final round, but the official copy of this cell lives in another release
                elif cat.startswith("FINAL"):
                    c = "INTERMEDIATE"    # session-end / earlier round (checkpoint-intermediate.csv)
                method = f"MobiHet-{arm.upper()}" if arm else base
            rows.append(dict(repo=a.repo, tag=rel["tag_name"], prerelease=rel["prerelease"], asset=name, size=asset["size"],
                             category=c, scenario=scen, method=method, seed=seed, round=rnd, release_note=desc))
            s = summary.setdefault((rel["tag_name"], c), [0, 0])
            s[0] += 1
            s[1] += asset["size"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["tag"], r["asset"])))
    for (tag, c), (n, b) in sorted(summary.items()):
        print(f"{tag:55s} {c:14s} {n:5d} {b / 1e9:8.1f} GB")


if __name__ == "__main__":
    main()
