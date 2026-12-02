"""Local sim queue for the generator screening (30/11/2026, ../mobihet/docs/research/screening-gen.md).

Sim = scripts/sim_fold_val.py (200 vehicles, fold train -> fold val, pick seed 7), --rounds R on a cosine-R schedule
(owner 30/11: R = 50 for TabM/SAE/MLP, 20 for DAGSNet), compiled, seed 42,
method mobihet_gen with MOBIHET_HP + the arm's knobs. One job at a time (4 GB GPU); a finished run (rounds.jsonl has r20)
is skipped, so the queue can be restarted.

    python scripts/run_sim_gen.py [--backbones tabm,sae,mlp] [--arms C0,D,...] [--rounds 50] [--out runs/sim-gen]
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_l4_fl import MOBIHET_HP  # noqa: E402
from methods.mobihet_gen import HP  # noqa: E402

ARMS = HP


def done(out, rounds):
    f = out / "rounds.jsonl"
    return f.exists() and any(json.loads(l).get("round") == rounds for l in f.read_text().splitlines() if l.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backbones", default="tabm,sae,mlp")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--out", type=Path, default=Path("/home/odixe/project/mobihet/runs/sim-gen"))   # runs live in ../mobihet (01/12)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--rounds", type=int, default=50)
    a = ap.parse_args()
    env = dict(os.environ, V4_ROOT=str(ROOT / "knowledge"), V4_CACHE=os.environ.get("V4_CACHE", "/home/odixe/project/mobihet/cache"))
    for bb in a.backbones.split(","):
        for arm in a.arms.split(","):
            out = a.out / f"{bb}-{arm}-s{a.seed}-r{a.rounds}"
            if done(out, a.rounds):
                print(time.strftime("%H:%M:%S"), out.name, "skip", flush=True)
                continue
            out.mkdir(parents=True, exist_ok=True)
            sets = [*MOBIHET_HP, f"seed={a.seed}", *ARMS[arm]]
            argv = [sys.executable, "scripts/sim_fold_val.py", "run", "--n", "200", "--method", "mobihet_gen", "--backbone", bb,
                    "--out", str(out), "--rounds", str(a.rounds), "--compile", "--set", *sets]
            t = time.time()
            with open(out / "run.log", "w") as f:
                rc = subprocess.run(argv, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
            print(time.strftime("%H:%M:%S"), out.name, f"rc {rc} {time.time() - t:.0f}s", flush=True)
    print("SIM_GEN_DONE", flush=True)


if __name__ == "__main__":
    main()
