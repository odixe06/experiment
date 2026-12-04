"""Build a private Kaggle TPU notebook that proves the accelerator and the per-chip process layout (no data, ~5 min).

    python .agents/skills/tpu-client-model-evaluation/scripts/build_tpu_device_probe.py --owner OWNER --slug SLUG --out DIR

Writes /kaggle/working/tpu-device.json: host evidence (/dev/accel*, vfio, env), PJRT device type/count/attributes in the
parent-free child, FP32 matmul error at XLA default vs `highest` precision, and one pinned process per chip
(TPU_VISIBLE_CHIPS=i, bounds 1,1,1) each reporting its own device. Push it through the repository's guarded launcher.
"""
import argparse
import json
from pathlib import Path

CHILD = r'''
import json, os, sys, time
import torch, torch_xla
from torch_xla import runtime as xr
out = {"chip_env": os.environ.get("TPU_VISIBLE_CHIPS"), "device_type": xr.device_type()}
dev = torch_xla.device()
out["device"] = str(dev)
out["runtime_device_count"] = xr.global_runtime_device_count()
try:
    out["attributes"] = {k: str(v) for k, v in xr.global_device_attributes()[0].items()}
except Exception as exc:
    out["attributes_error"] = repr(exc)
g = torch.Generator().manual_seed(0)
a, b = torch.randn(1024, 1024, generator=g), torch.randn(1024, 1024, generator=g)
ref = (a.double() @ b.double())
def err():
    y = (a.to(dev) @ b.to(dev)); torch_xla.sync(wait=True)
    return float((y.cpu().double() - ref).abs().max())
out["max_abs_err_default"] = err()
torch.set_float32_matmul_precision("highest")
try:
    from torch_xla.backends import set_mat_mul_precision
    set_mat_mul_precision("highest")
except ImportError:
    torch_xla._XLAC._xla_set_mat_mul_precision("highest")
out["max_abs_err_highest"] = err()
x = torch.randn(8192, 8192, device=dev); torch_xla.sync(wait=True)
t = time.perf_counter()
for _ in range(10):
    x = x @ x * 1e-4
torch_xla.sync(wait=True)
out["fp32_highest_tflops"] = 10 * 2 * 8192**3 / (time.perf_counter() - t) / 1e12
print("CHILD_JSON", json.dumps(out), flush=True)
'''

CELL = r'''
import glob, json, os, subprocess, sys, platform
child = CHILD_SOURCE
open('tpu_child.py', 'w').write(child)
host = {"python": platform.python_version(), "accel": sorted(glob.glob('/dev/accel*')),
        "vfio": sorted(glob.glob('/dev/vfio/*')),
        "env": {k: v for k, v in os.environ.items() if k.startswith(('TPU', 'PJRT', 'XLA', 'KAGGLE_KERNEL_RUN_TYPE'))}}
try:
    host["lspci_google"] = subprocess.run("lspci -nn | grep -i -E 'google|1ae0'", shell=True, capture_output=True,
                                          text=True, timeout=30).stdout.splitlines()
except Exception as exc:
    host["lspci_error"] = repr(exc)
def run(env, timeout=600):
    r = subprocess.run([sys.executable, 'tpu_child.py'], env=env, capture_output=True, text=True, timeout=timeout)
    rows = [json.loads(l[11:]) for l in r.stdout.splitlines() if l.startswith('CHILD_JSON ')]
    return rows[0] if rows else {"rc": r.returncode, "tail": (r.stdout + r.stderr)[-1500:]}
base = dict(os.environ, PJRT_DEVICE='TPU')
result = {"host": host, "whole_host": run(base)}
procs = []
for chip in range(len(host["accel"]) or 8):
    env = dict(base, TPU_VISIBLE_CHIPS=str(chip), TPU_CHIPS_PER_PROCESS_BOUNDS='1,1,1', TPU_PROCESS_BOUNDS='1,1,1',
               TPU_PROCESS_PORT=str(8476 + chip), CLOUD_TPU_TASK_ID='0')
    procs.append(subprocess.Popen([sys.executable, 'tpu_child.py'], env=env, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True))
per_chip = []
for p in procs:
    text = p.communicate(timeout=900)[0]
    rows = [json.loads(l[11:]) for l in text.splitlines() if l.startswith('CHILD_JSON ')]
    per_chip.append(rows[0] if rows else {"rc": p.returncode, "tail": text[-1500:]})
result["per_chip"] = per_chip
result["verdict"] = {
    "tpu": result["whole_host"].get("device_type") == "TPU",
    "chips_pinned_ok": sum(r.get("device_type") == "TPU" for r in per_chip),
    "highest_fixes_precision": (result["whole_host"].get("max_abs_err_highest", 1e9)
                                < result["whole_host"].get("max_abs_err_default", 0) / 10)}
open('/kaggle/working/tpu-device.json', 'w').write(json.dumps(result, indent=1))
print('TPU_DEVICE_PROBE', json.dumps(result["verdict"]), flush=True)
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    code = CELL.replace("CHILD_SOURCE", repr(CHILD), 1)
    compile(code, "cell", "exec")
    notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "cells": [{"cell_type": "code", "id": "tpu-device", "metadata": {}, "execution_count": None, "outputs": [],
                   "source": code.splitlines(keepends=True)}]}
    meta = {"id": f"{a.owner}/{a.slug}", "title": a.slug, "code_file": "probe.ipynb", "language": "python",
            "kernel_type": "notebook", "is_private": True, "enable_gpu": False, "enable_tpu": True,
            "enable_internet": True, "dataset_sources": [], "competition_sources": [], "kernel_sources": []}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "probe.ipynb").write_text(json.dumps(notebook))
    (a.out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(a.out)


if __name__ == "__main__":
    main()
