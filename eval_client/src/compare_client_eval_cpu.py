"""Compare one full-test CPU shard with a reference shard covering its model IDs."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core.metrics import TEN, ten


def load_shard(path):
    report = json.loads(path.read_text())
    with np.load(path.with_suffix(".npz"), allow_pickle=False) as arrays:
        ids, cms = arrays["ids"], arrays["cms"]
    if (not len(ids) or not np.array_equal(ids, np.arange(*report["model_range"]))
            or cms.shape != (len(ids), 16, 16) or cms.dtype.kind not in "iu"
            or np.any(cms < 0) or not np.all(cms.sum(axis=(1, 2)) == report["test_rows"])):
        raise ValueError(f"Invalid IDs or confusion matrices: {path}")
    return report, ids, cms.astype(np.int64, copy=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cpu", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    cpu, ids, cm = load_shard(args.cpu)
    ref, ref_ids, ref_cm = load_shard(args.reference)
    fields = ("ref", "scenario", "method", "view", "seed", "round", "mode",
              "test_rows", "test_sha256", "state_sha256")
    changed = [field for field in fields if cpu[field] != ref[field]]
    if changed or cpu["backend"] != "cpu" or cpu["mode"] != "full_test":
        raise ValueError(f"Not a comparable full-test CPU shard. Identity differences: {changed}")
    if ids[0] < ref_ids[0] or ids[-1] > ref_ids[-1]:
        raise ValueError("Reference does not cover CPU model IDs")
    ref_cm = ref_cm[ids - ref_ids[0]]
    if not np.array_equal(cm.sum(axis=-1), ref_cm.sum(axis=-1)):
        raise ValueError("Class support differs")
    diff = np.abs(cm - ref_cm).sum(axis=(1, 2))
    cpu_metrics, ref_metrics = ten(cm.sum(axis=0)), ten(ref_cm.sum(axis=0))
    print(json.dumps(dict(
        ref=cpu["ref"], model_range=cpu["model_range"],
        cpu_s_per_model=cpu["seconds"] / len(ids),
        reference_s_per_model=ref["seconds"] / len(ref_ids),
        exact_cm=bool(not diff.any()),
        cm_l1_by_model=diff.tolist(),
        prediction_flips_lower_bound=int(diff.sum() // 2),
        pooled_metric_delta={key: cpu_metrics[key] - ref_metrics[key] for key in TEN},
    ), indent=2))


if __name__ == "__main__":
    main()
