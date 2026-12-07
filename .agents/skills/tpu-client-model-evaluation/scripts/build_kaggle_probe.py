"""Build a private Kaggle TPU probe with the exact same small input used on GPU."""
import argparse
import base64
import io
import json
from pathlib import Path
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--official-state", type=Path, help="audited DAGSNet FedProto R50 rank-0 checkpoint")
    args = parser.parse_args()
    root = Path.cwd()
    probe = Path(__file__).with_name("probe.py")
    source = [*sorted((root / "core").glob("*.py")), root / "eval_client/src/eval_client_models.py",
              root / "knowledge/input_order.json", probe]
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in source:
            archive.write(path, "probe.py" if path == probe else str(path.relative_to(root)))
        archive.write(args.sample, "sample.npz")
        if args.official_state:
            import torch
            state = torch.load(args.official_state, weights_only=True, map_location="cpu", mmap=True)
            if (state["method"], state["round"]) != ("fedproto", 50):
                raise ValueError("Expected audited FedProto R50 checkpoint")
            bank = state["method_state"]
            fit = {name: bank[name] for name in ("proto", "has")}
            fit.update({name: bank[name][:2].clone() for name in ("bank_p", "bank_b")})
            mini = io.BytesIO()
            torch.save(dict(cfg=state["cfg"], method="fedproto", round=50, method_state=fit), mini)
            archive.writestr("official-state.pt", mini.getvalue())
    encoded = base64.b64encode(payload.getvalue()).decode()
    code = """import base64, importlib.util, io, json, os, subprocess, sys, zipfile
from pathlib import Path
from shutil import which
workspace = Path('/kaggle/working/tpu-probe')
workspace.mkdir(exist_ok=True)
os.chdir(workspace)
with zipfile.ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))) as z:
    z.extractall()
has_native = importlib.util.find_spec('torch_tpu') is not None
has_xla = importlib.util.find_spec('torch_xla') is not None
backend, python = ('tpu' if has_native else 'xla'), sys.executable
if not (has_native or has_xla):
    subprocess.run([sys.executable, '-m', 'venv', '--system-site-packages', 'env'], check=True)
    python = str(workspace / 'env/bin/python')
    subprocess.run([python, '-m', 'pip', 'install', 'torch_tpu', '--extra-index-url',
                    'https://download.pytorch.org/whl/cpu'], check=True, timeout=480)
    backend = 'tpu'
if backend == 'xla':
    os.environ['PJRT_DEVICE'] = 'TPU'
grid = [
 ('base', 128, 2, ['mlp', 'sae', 'tabm', 'dagsnet', 'cnn-bigru-attention', 'bert']),
 ('light-mid', 1024, 4, ['mlp', 'sae', 'tabm']),
 ('light-wide', 4096, 8, ['mlp', 'sae']),
 ('heavy-mid', 256, 4, ['dagsnet', 'cnn-bigru-attention', 'bert']),
 ('dags-wide', 1024, 4, ['dagsnet']),
]
if Path('official-state.pt').exists():
    grid = [('official-dagsnet', 128, 2, ['dagsnet'])]
first_tag = grid[0][0]
failures = []
for tag, rows, group, names in grid:
    command = [python, 'probe.py', '--backend', backend, '--rows', str(rows), '--group', str(group),
               '--test', 'sample.npz', '--out', '/kaggle/working/' + tag + '.json',
               '--backbones', *names]
    if tag == 'official-dagsnet':
        command += ['--state', 'official-state.pt']
    try:
        status = subprocess.run(command, timeout=240).returncode
    except subprocess.TimeoutExpired:
        status = 124
    if status:
        failures.append((tag, status))
    if tag == first_tag and not Path('/kaggle/working', first_tag + '.json').is_file():
        break
Path('/kaggle/working/pilot-status.json').write_text(json.dumps(dict(backend=backend, failed_grid=failures)))
if not Path('/kaggle/working', first_tag + '.json').is_file():
    raise RuntimeError('TPU binary/runtime smoke failed')
print('TPU_GRID_COMPLETE', failures, flush=True)
""".replace("PAYLOAD", repr(encoded), 1)
    notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "cells": [{"cell_type": "code", "id": "tpu-probe", "metadata": {},
                   "execution_count": None, "outputs": [], "source": code.splitlines(keepends=True)}]}
    meta = {"id": f"{args.owner}/{args.slug}", "title": args.slug, "code_file": "pilot.ipynb",
            "language": "python", "kernel_type": "notebook", "is_private": True,
            "enable_gpu": False, "enable_tpu": True, "enable_internet": True,
            "dataset_sources": [], "competition_sources": [], "kernel_sources": []}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pilot.ipynb").write_text(json.dumps(notebook))
    (args.out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
