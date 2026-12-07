"""08/12: round histories for every 5k dossier still lacking rounds.jsonl -> runs/teammate-rounds-dec06/5k-rest-rounds.zip.

A history is accepted when it holds the dossier's last round (50; CANPerFL fine-tune 10) and, in one non-model view, every metric
that both it and metrics-r50.json carry equals the table (at least accuracy + f1_macro; tolerance = half a unit of the table's
last decimal). Candidates with the official ref's slug in their path come first; duplicate copies must be byte-identical.

Sources: local pulls (runs/, ../mobihet/runs, bert/, ORICO experiment-data) and rounds.jsonl objects of the DVC pointers
artifacts/5k-final-checkpoints/*.dvc restored from Release dvc-backup-20261129 into runs/teammate-rounds-dec06/dvc-restore/
(packs 0258-0260; scripts/restore_release_backup.py or tar -x of those packs, MD5-verified).

    python scripts/build_rest_rounds_zip.py && python scripts/build_run_dossiers.py
"""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "runs/teammate-rounds-dec06"
CACHE = ROOT / ".dvc/cache/files/md5"
RESTORE = HERE / "dvc-restore/dvc-storage/files/md5"
SEARCH = [ROOT / "runs", ROOT.parent / "mobihet/runs", ROOT / "bert", Path("/run/media/odixe/ORICO/experiment-data")]
M = ("accuracy", "precision_macro", "precision_micro", "precision_weighted", "recall_macro", "recall_micro",
     "recall_weighted", "f1_macro", "f1_micro", "f1_weighted")


def histories():
    files = {}
    for base in SEARCH:
        if base.exists():
            for p in base.rglob("rounds.jsonl"):
                files[p] = str(p)
    for ptr in sorted((ROOT / "artifacts/5k-final-checkpoints").glob("*.dvc")):
        md5 = next(line.split()[-1] for line in ptr.read_text().splitlines() if "md5:" in line)
        for e in json.loads((CACHE / md5[:2] / md5[2:]).read_text()):
            if e["relpath"].endswith("rounds.jsonl"):
                p = RESTORE / e["md5"][:2] / e["md5"][2:]
                if p.exists():
                    assert hashlib.md5(p.read_bytes()).hexdigest() == e["md5"], p
                    files[p] = f"dvc:{ptr.stem}/{e['relpath']}"
    # 06/12 restore (dvc-want.json: object -> pull path), e.g. DAGSNet/BERT CANPerFL fine-tune histories
    for obj, rel in json.loads((HERE / "dvc-want.json").read_text())["want"].items():
        p = HERE / "dvc-restore" / obj
        if p.exists():
            files.setdefault(p, f"dvc:{rel}")
    out = {}
    for p, label in files.items():
        try:
            rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        except (ValueError, UnicodeDecodeError):
            continue
        if rows and "round" in rows[0]:
            out[p] = (label, rows)
    return out


def view_match(rows, met, rnd):
    if [r["round"] for r in rows] != list(range(1, rnd + 1)):
        return None
    last = rows[-1]
    tol = lambda x: 0.501 * 10 ** -len(repr(x).split(".")[-1])
    for v in sorted({k.rsplit("/", 1)[0] for k in last if k.endswith("/f1_macro")}):
        if v.startswith("model/"):
            continue
        ks = [m for m in M if m in met and f"{v}/{m}" in last]
        if {"accuracy", "f1_macro"} <= set(ks) and all(abs(last[f"{v}/{m}"] - met[m]) <= tol(met[m]) for m in ks):
            return v
    return None


def main():
    hist = histories()
    manifest, missing = [], []
    with zipfile.ZipFile(HERE / "5k-rest-rounds.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for d in sorted((ROOT / "results").glob("*/runs/*")):
            if (d / "rounds.jsonl").exists():
                continue
            run = json.loads((d / "RUN.json").read_text())
            mr = json.loads((d / "metrics-r50.json").read_text())
            ref, rnd = run["official_ref"], int(mr["round"])
            slug = ref.split("/")[1] if ref.count("/") == 2 else None
            hits = []
            for p, (label, rows) in hist.items():
                for view, met in mr["views"].items():
                    v = view_match(rows, met, rnd)
                    if v:
                        hits.append((bool(slug) and (f"/{slug}/" in label or f"--{slug}" in label), label, p, v))
                        break
            if not hits:
                missing.append(str(d.relative_to(ROOT)))
                continue
            exact = [h for h in hits if h[0]]
            chosen = exact or hits
            shas = {hashlib.sha256(h[2].read_bytes()).hexdigest() for h in chosen}
            assert len(shas) == 1, (d, [h[1] for h in chosen])
            _, label, p, v = chosen[0]
            cell = f"{run['scenario']}-{run['method']}-s{run['seed']}"
            arc = f"{cell}/{ref.replace('/', '--').replace(':', '_')}/rounds.jsonl"
            z.write(p, arc)
            manifest.append(dict(cell=cell, ref=ref, round=rnd, view=v, source=label, sha256=shas.pop(), file=arc,
                                 match="EXACT-REF" if exact else "EXACT-METRICS"))
        z.writestr("MANIFEST.json", json.dumps(manifest, indent=1))
    print(len(manifest), "histories;", sum(m["match"] == "EXACT-REF" for m in manifest), "by ref; missing", len(missing), missing)


if __name__ == "__main__":
    main()
