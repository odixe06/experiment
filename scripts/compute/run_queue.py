"""FLOP-count queue for the scenarios not measured in ../mobihet/runs/total-compute-20261119 (owner 20/11/2026): TabM, SAE, MLP,
CNN-BiGRU-Attention x 14 methods, and the three mixed-model cases x 5 heterogeneous methods. Count mode only (owner 20/11: GPU
time is hardware-specific, FLOPs are not). Panel 200, 2 rounds (round 2 = steady state), group_rows 4096 (mixed BERT capped at 256), seed 42. Sequential, resumable (a JSON with status=done is skipped). A CUDA OOM is recorded as
status=oom: run that job on a Kaggle T4 instead (same counter, same rows).

    V4_ROOT=... V4_CACHE=... python scripts/compute/run_queue.py [--only PREFIX[,PREFIX...]] [--out runs/compute-20261120]
    --ablation: the MobiHet ablation arms a1/a2/a4 instead (same panel, rounds, packing; owner 24/11/2026)
MobiHet = L4 without logit adjustment (MOBIHET_HP, la_mode=off; owner 24/11/2026). The L4 jobs (mobihet_l4) are archived in
../mobihet/archive/l4-la-20261124/; their traces stay in runs/.
    (Kaggle: scripts/compute/build_kaggle_count.py runs a job list on 2 T4, one worker per GPU)
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable
ARGS = sys.argv[1:]
OUT = Path(ARGS[ARGS.index("--out") + 1]) if "--out" in ARGS else ROOT / "runs/compute-20261120"
ONLY = tuple(ARGS[ARGS.index("--only") + 1].split(",")) if "--only" in ARGS else ("",)   # comma-separated name prefixes
BASE = ["fedavg", "fedprox", "afpha", "fd_ids", "lwfednids", "pfedes", "fedproto", "fedtgp", "tinyproto", "nilm",
        "perfedskd", "apfed", "v2x_htfl", "canperfl"]
BACKBONES = {"tabm": "tabm", "sae": "sae", "mlp": "mlp", "cnn-bigru": "cnn-bigru-attention"}
HETERO = ["fedproto", "fedtgp", "tinyproto", "v2x_htfl", "pfedes"]
BERT_L4_SOURCE = ROOT / "runs/recovery-20261120/references/featurebert-l4/provenance/source"
MOBIHET_BUDGET = ROOT.parent / "mobihet/methods/mobihet_budget.py"       # frozen BERT budget + la_mode (24/11)


def bert_source(name, ablation=False):
    """Frozen FeatureBERT L4 source with ../mobihet's mobihet_budget.py (la_mode) and, for ablations, mobihet_ablation.py."""
    import shutil
    dest = OUT / name
    if (BERT_L4_SOURCE / "scripts/run_t3.py").is_file() and not (dest / "scripts/run_t3.py").is_file():
        shutil.copytree(BERT_L4_SOURCE, dest, dirs_exist_ok=True)
        shutil.copyfile(MOBIHET_BUDGET, dest / "methods/mobihet_budget.py")
        if ablation:
            shutil.copyfile(ROOT / "methods/mobihet_ablation.py", dest / "methods/mobihet_ablation.py")
    return dest


def jobs():
    """(name, repo, script args, --set values). Every job counts at group_rows 4096 (owner 20/11: one packing for all)."""
    G = ["group_rows=4096", "seed=42"]
    for scen, bb in BACKBONES.items():
        for m in BASE:
            yield f"{scen}-{m}", ROOT, ["scripts/run_fl.py", "--backbone", bb, "--method", m, "--rounds", "50", "--stop-after", "2"], G
    for m in BASE:                                                    # re-count at 4096 (19/11: BERT at 2048, NILM fallback 2048)
        yield f"bert-{m}", ROOT / "bert", ["scripts/run_fl.py", "--method", m, "--rounds", "50", "--stop-after", "2"], G
        yield f"dags-base-{m}", ROOT, ["scripts/run_fl.py", "--method", m, "--rounds", "50", "--stop-after", "2"], G
    for case in ("case1", "case2", "case3"):
        for m in HETERO:
            yield f"mixed-{case}-{m}", ROOT, ["scripts/run_mixed_fl.py", "--case", case, "--method", m, "--seed", "42",
                                              "--smoke-clients", "200", "--stop-after", "2", "--group-rows", "4096"], []
    # MobiHet uses the frozen settings from its notebook builder.
    # same panel, 2 rounds, seed 42; hp MOBIHET_HP from scripts/build_l4_fl.py (group_rows 4096 is part of it)
    sys.path.insert(0, str(ROOT))
    from scripts.build_l4_fl import MOBIHET_HP
    mh = [*MOBIHET_HP, "seed=42"]
    src = bert_source("bert-mobihet-source")
    if (src / "scripts/run_t3.py").is_file():
        yield "bert-mobihet", src, ["scripts/run_t3.py", "--method", "mobihet_budget", "--rounds", "50",
                                    "--until", "2", "--compile"], [*mh, "eval_rows=8192"]
    for scen, bb in {"dags-base": "dagsnet", **BACKBONES}.items():
        yield f"{scen}-mobihet", ROOT, ["scripts/run_fl.py", "--backbone", bb, "--method", "mobihet_l4", "--rounds", "50", "--stop-after", "2",
                                        "--compile"], mh
    for case in ("case1", "case2", "case3"):
        yield f"mixed-{case}-mobihet", ROOT, ["scripts/run_mixed_l4.py", "--case", case, "--seed", "42", "--smoke-clients",
                                                 "200", "--stop-after", "2", "--compile",
                                                 *(["--cache", os.environ["V4_CACHE"]] if os.environ.get("V4_CACHE") else [])], []


def ablation_jobs():
    """MobiHet ablations (trial 24/11/2026, docs/archive/mobihet-pre-dt/mobihet-ablation.md): the MobiHet jobs above with each arm's hp."""
    sys.path.insert(0, str(ROOT))
    from methods.mobihet_ablation import HP
    from scripts.build_l4_fl import MOBIHET_HP
    bert_src = bert_source("bert-mhabl-source", ablation=True)
    for arm in ("a1", "a2", "a4"):
        sets = [*MOBIHET_HP, "seed=42", *HP[arm]]
        if (bert_src / "scripts/run_t3.py").is_file():
            yield f"bert-mhabl-{arm}", bert_src, ["scripts/run_t3.py", "--method", "mobihet_ablation", "--rounds", "50",
                                                "--until", "2", "--compile"], [*sets, "eval_rows=8192"]
        for scen, bb in {"dags-base": "dagsnet", **BACKBONES}.items():
            yield f"{scen}-mhabl-{arm}", ROOT, ["scripts/run_fl.py", "--backbone", bb, "--method", "mobihet_ablation", "--rounds",
                                              "50", "--stop-after", "2", "--compile"], sets
        for case in ("case1", "case2", "case3"):
            yield f"mixed-{case}-mhabl-{arm}", ROOT, ["scripts/run_mixed_ablation.py", "--ablation", arm, "--case", case, "--seed", "42",
                                                    "--smoke-clients", "200", "--stop-after", "2", "--compile",
                                                    *(["--cache", os.environ["V4_CACHE"]] if os.environ.get("V4_CACHE") else [])], []


def cmd(base, out, sets):
    return [*base, "--out", str(out), *(["--set", *sets] if sets else [])]


def run(name, repo, base, sets):
    res, log, out = OUT / f"{name}.count.json", OUT / f"{name}.count.log", OUT / name
    if res.exists() and json.loads(res.read_text()).get("status") in ("done", "oom"):
        return "skip"
    if name.endswith("-canperfl"):                                    # FedAvg r1-50 measured as <scen>-fedavg; here the
        init = OUT / f"{name}-init"                                   # 10 fine-tune epochs start from a relabelled r1 state
        proxy = init / "fedavg-r50-proxy.pt"
        if not proxy.exists():
            fed = [("fedavg" if a == "canperfl" else "1" if i and base[i - 1] == "--stop-after" else a) for i, a in enumerate(base)]
            r = subprocess.run([PY, str(ROOT / "scripts/compute/total_compute.py"), "count", str(OUT / f"{name}-init.count.json"),
                                "--repo", str(repo), "--panel", "200", "--", *cmd(fed, init, sets)], cwd=ROOT,
                               stdout=open(OUT / f"{name}-init.log", "w"), stderr=subprocess.STDOUT)
            if r.returncode:
                return f"init rc {r.returncode}"
            import torch
            s = torch.load(init / "state.pt", map_location="cpu", weights_only=False)
            s["round"] = 50
            torch.save(s, proxy)
        sets = [*sets, f'init="{proxy}"']
        base = [("10" if i and base[i-1] == "--rounds" else a) for i, a in enumerate(base)]
    argv = cmd(base, out, sets)
    t = time.time()
    with open(log, "w") as f:
        p = subprocess.run(["timeout", "5400", PY, str(ROOT / "scripts/run_local_guarded.py"), PY,
                            str(ROOT / "scripts/compute/total_compute.py"), "count", str(res), "--repo", str(repo),
                            "--panel", "200", "--", *argv], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    if p.returncode and "OutOfMemoryError" in log.read_text():
        d = json.loads(res.read_text()) if res.exists() else {}
        d["status"] = "oom"
        res.write_text(json.dumps(d, indent=1))
    for f in out.glob("state*.pt"):
        f.unlink()
    return f"rc {p.returncode} {time.time() - t:.0f}s"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, repo, base, sets in (ablation_jobs() if "--ablation" in ARGS else jobs()):
        if name.startswith(ONLY):
            print(time.strftime("%H:%M:%S"), name, run(name, repo, base, sets), flush=True)
    print("QUEUE_DONE", flush=True)


if __name__ == "__main__":
    main()
