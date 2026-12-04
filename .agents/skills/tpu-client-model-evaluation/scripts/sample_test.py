"""Make a deterministic small test fixture with every class represented."""
import argparse
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path.cwd()))
from core import data


def features(table, rows):
    if not np.all(table.column("fold").to_numpy(zero_copy_only=False)[rows] == "test"):
        raise ValueError("Fixture includes rows outside the official test split")
    return np.stack([table.column(name).to_numpy()[rows] for name in data.ORDER], axis=1).astype(np.float16)


def sample(root, output):
    rng = np.random.default_rng(1041)
    files = data.files(root, "test")
    n = min(32, len(files))
    x, y = [], []
    for index in sorted(rng.choice(len(files), n, replace=False)):
        table = pq.ParquetFile(files[index]).read(columns=data.ORDER + ["label", "fold"])
        positions = np.sort(rng.choice(len(table), min(256, len(table)), replace=False))
        x.append(features(table, positions))
        y.append(table.column("label").to_numpy()[positions].astype(np.int8))
    x, y = np.concatenate(x), np.concatenate(y)
    for label in np.flatnonzero(np.bincount(y, minlength=16) < 8):
        for path in files:
            parquet = pq.ParquetFile(path)
            labels = parquet.read(columns=["label"]).column("label").to_numpy()
            positions = np.flatnonzero(labels == label)[:32]
            if len(positions) < 8:
                continue
            table = parquet.read(columns=data.ORDER + ["fold"])
            x = np.concatenate([x, features(table, positions)])
            y = np.concatenate([y, np.full(len(positions), label, dtype=np.int8)])
            break
    anchor = np.concatenate([rng.choice(np.flatnonzero(y == label), 8, replace=False) for label in range(16)])
    rng.shuffle(anchor)
    rest = rng.choice(np.setdiff1d(np.arange(len(x)), anchor), 4096 - len(anchor), replace=False)
    indices = np.concatenate([anchor, rest])
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, x=x[indices], y=y[indices])
    print(len(indices), np.bincount(y[indices], minlength=16).tolist())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    sample(args.root or data.find_root(), args.out)
