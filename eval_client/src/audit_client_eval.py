"""List official R50 personal views or join completed full-test model shards."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core.metrics import summary, ten, TEN

N_MODELS, N_ROWS = 5343, 9347679
IDENTITY = ("ref", "scenario", "method", "view", "seed", "round", "precision", "test_sha256", "state_sha256")


def legacy_bert_ref(source):
    path = ROOT / source
    folder = path.parent.parent
    status_path = folder / "status.json"
    if not status_path.is_file():
        return None
    status = json.loads(status_path.read_text())["runs"].get(path.stem, {})
    if status.get("round") != 50 or status.get("status") != "COMPLETE":
        return None
    receipt = folder / f"{status['session']}.pushed"
    if receipt.is_file():
        exact = re.search(r"Kernel version (\d+) successfully pushed.*kaggle\.com/code/([\w-]+/[\w-]+)",
                          receipt.read_text())
        if exact:
            return f"{exact[2]}/{exact[1]}"
    return None


def bank_paths(backup, exact_ref, archive, manifests):
    pattern = re.search(r"([\w./-]+\.dvc)(?: \(([^;)]+/))?", backup.get("source") or "")
    if not pattern or archive is None:
        return [dict(path=p) for p in backup.get("paths", []) if p.endswith(("state.pt", "state_rank0.pt", "state_rank1.pt"))]
    pointer, prefix = pattern.groups()
    if prefix and not re.fullmatch(r"[\w-]+/seed\d+/", prefix):
        prefix = None
    if pointer not in manifests:
        md5 = re.search(r"md5:\s*([0-9a-f]{32}\.dir)", (ROOT / pointer).read_text())
        if md5 is None:
            raise ValueError(f"No DVC directory identity for {pointer}")
        manifest = archive / md5[1][:2] / md5[1][2:]
        manifests[pointer] = json.loads(manifest.read_text()) if manifest.is_file() else []
    if not prefix and pointer == "bert/artifacts/baseline-pulls.dvc":
        if not exact_ref:
            return []
        prefix = exact_ref.split("/")[1] + "/"
    return [dict(path=r["relpath"], dvc_md5=r["md5"], pointer=pointer) for r in manifests[pointer]
            if r["relpath"].startswith(prefix or "")
            and re.search(r"(?:^|/)(?:checkpoint-r050/)?state(?:_rank[01])?\.pt$", r["relpath"])
            and ("/checkpoint-r" not in r["relpath"] or "/checkpoint-r050/" in r["relpath"])]


def mobihet_dt_rows():
    """MobiHet (phiên bản DT) + ablation rows with the legacy arm labels (DT, g0, nb, nc)."""
    legacy = {"MobiHet": "DT", "G0": "g0", "NB": "nb", "NC": "nc"}
    for path in (ROOT / "results/mobihet/results.csv", ROOT / "ablation/results.csv"):
        for row in csv.DictReader(path.open()):
            yield dict(row, arm=legacy[row["arm"]])


def plan(audit, archive=None, dt_receipts=None):
    coverage = {(r["scenario"], r["method"].lower(), int(r["seed"])): r for r in json.loads(audit.read_text())}
    jobs, manifests = [], {}
    for path in sorted(p for p in (ROOT / "results").glob("*/results.csv") if p.parent.name != "mobihet"):
        scenario = path.parent.name
        for result in csv.DictReader(path.open()):
            if result["view"] not in ("client", "client_proto") or result["round"] != "50":
                continue
            arm, seed = result["method"], int(result["seed"])
            backup = coverage.get((scenario, arm, seed), {})
            ref = backup.get("ref")
            if scenario == "bert" and ref is None:
                ref = legacy_bert_ref(result["source"])
            banks = bank_paths(backup, ref, archive, manifests)
            jobs.append(dict(scenario=scenario, seed=seed, view=result["view"], method=arm, arm=arm,
                             ref=ref, backup=backup.get("status", "UNVERIFIED"), round=50, bank_paths=banks,
                             source=result["source"]))
    dt_file = ROOT / "results/mobihet/results.csv"
    for result in mobihet_dt_rows():
        if result["round"] != "50":
            continue
        scenario, arm, seed = result["scenario"], result["arm"].lower(), int(result["seed"])
        backup = coverage.get((scenario, arm, seed), {})
        if backup.get("ref") != result["ref"]:
            backup = {}
        banks = bank_paths(backup, result["ref"], archive, manifests)
        if dt_receipts is not None:
            receipt_path = dt_receipts / (result["ref"].replace("/", "--") + ".json")
            if receipt_path.is_file():
                receipt = json.loads(receipt_path.read_text())
                if receipt["ref"] == result["ref"] and receipt["round"] == 50 and receipt["audit"]["pass"]:
                    banks = [r for r in receipt["files"]
                             if r["path"].endswith(("/state.pt", "/state_rank0.pt", "/state_rank1.pt"))
                             and ("/checkpoint-r" not in r["path"] or "/checkpoint-r050/" in r["path"])]
        jobs.append(dict(scenario=scenario, seed=seed, view="client", arm=arm, round=50, bank_paths=banks,
                         method="mobihet_gen" if arm == "dt" else "mobihet_dtabl",
                         ref=result["ref"], backup=backup.get("status", "UNVERIFIED"), source=str(dt_file)))
    return jobs


def join(reports, out):
    rows = [json.loads(path.read_text()) for path in reports]
    identity = {key: rows[0][key] for key in IDENTITY}
    matrix = np.empty((N_MODELS, 16, 16), dtype=np.int64)
    seen = np.zeros(N_MODELS, dtype=bool)
    support = None
    for row, path in zip(rows, reports):
        if any(row[key] != expected for key, expected in identity.items()):
            raise ValueError(f"Different evaluation inputs: {path}")
        if row["mode"] != "full_test" or row["test_rows"] != N_ROWS:
            raise ValueError(f"Probe or incorrect test split: {path}")
        a, b = row["model_range"]
        if not 0 <= a < b <= N_MODELS or seen[a:b].any():
            raise ValueError(f"Invalid or duplicate model coverage: {path}")
        with np.load(path.with_suffix(".npz")) as data:
            ids, cm = data["ids"], data["cms"]
        if (not np.array_equal(ids, np.arange(a, b)) or cm.shape != (b-a, 16, 16)
                or not np.issubdtype(cm.dtype, np.integer) or np.any(cm < 0)):
            raise ValueError(f"Invalid model IDs or confusion matrices: {path}")
        label_counts = cm.sum(-1)
        if support is None:
            support = label_counts[0]
        if support.sum() != N_ROWS or not np.all(label_counts == support):
            raise ValueError(f"Invalid label support: {path}")
        matrix[a:b], seen[a:b] = cm, True
    if not seen.all():
        raise ValueError(f"Only {seen.sum()} of {N_MODELS} model IDs scored")
    per_model = [ten(cm) for cm in matrix]
    output = {**identity, "test_rows": N_ROWS, "models": N_MODELS, "model_test_pairs": int(matrix.sum()),
              "pooled_metrics": summary(matrix), "mean_model_metrics":
                  {k: float(np.mean([m[k] for m in per_model])) for k in TEN},
              "sources": [str(p) for p in reports]}
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out.with_suffix(".npz"), ids=np.arange(N_MODELS), cms=matrix)
    out.write_text(json.dumps(output, indent=2) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    action = ap.add_subparsers(dest="action", required=True)
    create = action.add_parser("plan")
    create.add_argument("--backup-audit", type=Path, required=True)
    create.add_argument("--dvc-directory-objects", type=Path)
    create.add_argument("--dt-receipts", type=Path)
    create.add_argument("--out", type=Path, required=True)
    merge = action.add_parser("join")
    merge.add_argument("--reports", type=Path, nargs="+", required=True)
    merge.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.action == "plan":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(plan(args.backup_audit, args.dvc_directory_objects, args.dt_receipts),
                                       indent=2) + "\n")
    else:
        join(args.reports, args.out)


if __name__ == "__main__":
    main()
