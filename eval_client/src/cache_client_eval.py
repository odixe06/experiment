"""Prepare or verify a read-only test split and training rank-map cache."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import os
import shutil
import sys
import tempfile
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import data
from core.fl import Env

TEST_ROWS, TRAIN_ROWS = 9_347_679, 37_361_273
ARRAYS = ("X", "Y", "off", "ids", "train_sizes")


def digest(array):
    return hashlib.sha256(memoryview(np.ascontiguousarray(array)).cast("B")).hexdigest()


def test_digest(x, y):
    h = hashlib.sha256()
    for array in (x, y):
        h.update(memoryview(np.ascontiguousarray(array)).cast("B"))
    return h.hexdigest()


def read_cache(path, dataset, *, verify=False):
    receipt = json.loads((path / "receipt.json").read_text())
    if (receipt["dataset"] != dataset or receipt["version"] != 1
            or receipt["features"] != data.ORDER):
        raise ValueError("Cache dataset or feature order mismatch")
    arrays = {}
    for key in ARRAYS:
        filename = path / f"{key}.npy"
        row = receipt["arrays"][key]
        if filename.stat().st_size != row["file_bytes"]:
            raise ValueError(f"Cache size mismatch: {filename}")
        array = np.load(filename, mmap_mode="c", allow_pickle=False)
        if list(array.shape) != row["shape"] or str(array.dtype) != row["dtype"]:
            raise ValueError(f"Cache array shape/dtype mismatch: {filename}")
        if verify and digest(array) != row["sha256"]:
            raise ValueError(f"Cache array SHA-256 mismatch: {filename}")
        arrays[key] = array
    if not np.array_equal(np.arange(data.N_CLIENTS), arrays["ids"]) or arrays["off"][-1] != TEST_ROWS:
        raise ValueError("Cache client IDs or test offsets do not match official split")
    if arrays["train_sizes"].sum() != TRAIN_ROWS or np.any(arrays["train_sizes"] <= 0):
        raise ValueError("Cache training client counts do not match official split")
    if verify and test_digest(arrays["X"], arrays["Y"]) != receipt["test_sha256"]:
        raise ValueError("Cache test fingerprint mismatch")
    return data.Split(*(arrays[key] for key in ARRAYS[:4])), arrays["train_sizes"], receipt


def build(path, root, dataset):
    path.parent.mkdir(parents=True, exist_ok=True)
    with (path.parent / (path.name + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.exists():
            _, _, receipt = read_cache(path, dataset, verify=True)
            return receipt
        with tempfile.TemporaryDirectory(prefix=f".{path.name}-", dir=path.parent) as parent:
            stage = Path(parent) / "ready"
            stage.mkdir()
            with tempfile.TemporaryDirectory() as counts:
                sizes = Env._sizes(root, counts)
            test = data.load(root, "test")
            if len(test.Y) != TEST_ROWS or test.X.dtype != np.float16:
                raise ValueError("Incorrect official test size or dtype")
            arrays = {k: getattr(test, k) for k in ARRAYS[:4]} | {"train_sizes": sizes}
            receipt = dict(version=1, dataset=dataset, features=data.ORDER,
                           test_sha256=test_digest(test.X, test.Y), arrays={},
                           support=np.bincount(test.Y, minlength=data.N_CLS).tolist())
            for key, array in arrays.items():
                f = stage / f"{key}.npy"
                np.save(f, array, allow_pickle=False)
                receipt["arrays"][key] = dict(file_bytes=f.stat().st_size, shape=list(array.shape),
                                              dtype=str(array.dtype), sha256=digest(array))
                f.chmod(0o444)
            (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
            (stage / "receipt.json").chmod(0o444)
            read_cache(stage, dataset, verify=True)
            stage.rename(path)
    return receipt


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dataset", required=True, help="locked dataset ref with version if available")
    ap.add_argument("--root")
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    start = time.perf_counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.verify_only:
        _, _, receipt = read_cache(args.out, args.dataset, verify=True)
    else:
        if not args.out.exists() and shutil.disk_usage(args.out.parent).free < 2 << 30:
            raise ValueError("Less than 2 GiB available for the 5k test cache")
        os.environ.pop("V4_NPY", None)
        receipt = build(args.out, args.root or data.find_root(), args.dataset)
    print(json.dumps(dict(test_sha256=receipt["test_sha256"], support=receipt["support"],
                          seconds=time.perf_counter() - start, dataset=receipt["dataset"])))
    print("CLIENT_EVAL_CACHE_VERIFIED")


if __name__ == "__main__":
    main()
