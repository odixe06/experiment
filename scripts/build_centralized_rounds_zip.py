"""08/12: 50-epoch histories of the 18 centralized 5k runs -> runs/teammate-rounds-dec06/5k-centralized-rounds.zip.

One row per epoch, keyed like FL histories: {"round": e, "epoch": e, "global/<metric>": ...}. Epoch 50 must equal the
results/<scenario>/results.csv row to half a unit of its last decimal (DAGSNet s42 is stored with 4 decimals).

Sources (local pulls; DAGSNet s42 = the w1 run, DVC runs/pulls/fl2-central-w1.dvc restored from Release dvc-backup-20261129
with scripts/restore_release_backup.py --pointer runs/pulls/fl2-central-w1.dvc --materialize --output runs/teammate-rounds-dec06/central-restore):

    python scripts/build_centralized_rounds_zip.py && python scripts/build_run_dossiers.py
"""
import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "runs/teammate-rounds-dec06"
PULLS = ROOT / "runs/central-20261120/pulls"
M = ("accuracy", "precision_macro", "precision_micro", "precision_weighted", "recall_macro", "recall_micro",
     "recall_weighted", "f1_macro", "f1_micro", "f1_weighted")
DIRS = {"bert": ("exp-central-bert-s{s}-p7", "central-bert"), "cnn-bigru": ("exp-central-cnnbigru-s{s}", "central-cnn-bigru-attention"),
        "mlp": ("exp-central-mlp-s{s}", "central-mlp"), "sae": ("exp-central-saece-s{s}", "central-sae-ce"),
        "tabm": ("exp-central-tabm-s{s}", "central-tabm")}


def epochs_from_dirs(base):
    out = []
    for e in range(1, 51):
        out.append(json.loads((base / f"epoch_{e:03d}/metrics.json").read_text()))
    return out, str(base.relative_to(ROOT))


def epochs_from_zip(zp, inner):
    with zipfile.ZipFile(zp) as z:
        return [json.loads(z.read(f"{inner}/epoch_{e:03d}/metrics.json")) for e in range(1, 51)], f"{zp.relative_to(ROOT)}::{inner}"


def epochs_from_jsonl(p):
    rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return rows, str(p.relative_to(ROOT))


def source(scen, seed):
    if scen == "dagsnet":
        p = (HERE / "central-restore/fl2-central-w1/fl2-central-w1/epochs.jsonl" if seed == 42 else
             PULLS / f"exp-central-dagsnet-s{seed}/fl2-central-w1-s{seed}/epochs.jsonl")
        return epochs_from_jsonl(p)
    if scen == "cnn-bigru" and seed == 42:
        return epochs_from_zip(ROOT / "artifacts/centralized/cnn-bigru-attention-seed42-v1.zip", "central-cnn-bigru-attention")
    d, inner = DIRS[scen]
    return epochs_from_dirs(PULLS / d.format(s=seed) / inner)


def central_ref(scen, seed, src):
    """Exact Kaggle ref from the table's source text; DAGSNet s42 (w1) has only its DVC pull."""
    m = re.search(r"\b([\w.-]+/[\w.-]+/\d+)\b", src)
    return m.group(1) if m else ("DVC:runs/pulls/fl2-central-w1.dvc" if (scen, seed) == ("dagsnet", 42) else "MISSING")


def main():
    manifest = []
    with zipfile.ZipFile(HERE / "5k-centralized-rounds.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for scen in ("dagsnet", "bert", "cnn-bigru", "tabm", "sae", "mlp"):
            table = {int(r["seed"]): r for r in csv.DictReader(open(ROOT / f"results/{scen}/results.csv"))
                     if r["method"] == "centralized"}
            for seed in (41, 42, 43):
                rows, src = source(scen, seed)
                assert [int(r["epoch"]) for r in rows] == list(range(1, 51)), (scen, seed)
                t = table[seed]
                for m in M:
                    tol = 0.501 * 10 ** -len(t[m].split(".")[-1].rstrip("0") or "0")  # 0.958000 = 4 decimals padded
                    assert abs(rows[-1][m] - float(t[m])) <= tol, (scen, seed, m, rows[-1][m], t[m])
                data = "".join(json.dumps({"round": int(r["epoch"]), "epoch": int(r["epoch"]),
                                           **{f"global/{m}": r[m] for m in M}}) + "\n" for r in rows).encode()
                cell = f"{scen}-centralized-s{seed}"
                arc = f"{cell}/rounds.jsonl"
                z.writestr(arc, data)
                manifest.append(dict(cell=cell, ref=central_ref(scen, seed, t["source"]), round=50, view="global", source=src,
                                     sha256=hashlib.sha256(data).hexdigest(), file=arc, match="EXACT-EPOCH50"))
        z.writestr("MANIFEST.json", json.dumps(manifest, indent=1))
    print(len(manifest), "centralized histories")


if __name__ == "__main__":
    main()
