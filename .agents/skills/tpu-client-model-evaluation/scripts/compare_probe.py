"""Compare GPU and TPU outputs only when their fixture hashes match."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path.cwd()))
from core.metrics import TEN, ten


def confusion(pred, labels):
    code = labels.astype(np.int64)[None, :] * 16 + pred
    return np.bincount(code.reshape(-1), minlength=256).reshape(16, 16)


def compare(reference, other):
    with np.load(reference.with_suffix(".npz")) as left, np.load(other.with_suffix(".npz")) as right:
        if not np.array_equal(left["labels"], right["labels"]):
            raise ValueError("Label arrays differ")
        baseline = {r["backbone"]: r for r in json.loads(reference.read_text()) if "error" not in r}
        for row in json.loads(other.read_text()):
            name = row["backbone"]
            if "error" in row:
                print(json.dumps(row))
                continue
            old = baseline[name]
            if old["input_sha256"] != row["input_sha256"]:
                raise ValueError(f"{name}: weights/input fingerprint mismatch")
            y = left["labels"]
            ref_pred, candidate = left[name], right[name]
            ref_cm, candidate_cm = confusion(ref_pred, y), confusion(candidate, y)
            rm, cm = ten(ref_cm), ten(candidate_cm)
            print(json.dumps(dict(backbone=name, view=row["view"], rows=row["rows"], models=row["models"],
                                  mismatch=int(np.count_nonzero(candidate != ref_pred)), pairs=candidate.size,
                                  confusion_l1=int(np.abs(candidate_cm - ref_cm).sum()),
                                  deltas={k: cm[k] - rm[k] for k in TEN},
                                  delta_class_f1=(np.array(cm["f1_per_class"]) - rm["f1_per_class"]).tolist(),
                                  speed_ratio=row["steady_pairs_per_second"] / old["steady_pairs_per_second"])))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path)
    cli.add_argument("other", type=Path)
    args = cli.parse_args()
    compare(args.reference, args.other)


if __name__ == "__main__":
    main()
