"""methods/mobihet_dtabl.py (MobiHet DT ablations, owner 02/12/2026) in the frozen FeatureBERT harness, embedded as
scripts/build_bert_l4_ablation.py --dtabl does (mobihet_dtabl.py + mobihet_gen.py). Copied from tests/test_mobihet_gen_bert.py:

  none      == mobihet_gen DT, 2 rounds bit-exact (state, Q, confusion)
  km2       km2_bootstrap(raw=False) == the snapshot's mobihet_lite._kmeans
  g0/nb/nc  2 rounds finite; g0: bootstrap 64 B up, no generator; nc: 1024 B Q both ways, more bootstrap bytes; nb: real_frac 1

Original header of the copied test: methods/mobihet_gen.py in the frozen FeatureBERT harness (the source the BERT L4 chain ran: fl_veremi_bert 49b2d88 + overlay)
with ../mobihet's methods/mobihet_budget.py (frozen + la_mode), as scripts/build_bert_l4_ablation.py --gen embeds them
(owner 01/12/2026: DT on FeatureBERT, ../mobihet docs/research/screening-gen.md). hp = MOBIHET_HP (la_mode=off).

  control   gen defaults (C0) == mobihet_budget (state, Q, confusion), 2 rounds bit-exact
  draw      gen_row=tri rows == full rows on the same generator state (summation order only)
  D / DT    2 rounds finite; demand draws fewer rows than C0; DT draws as many rows as D

    python tests/test_mobihet_gen_bert.py [snapshot dir]
Panel and packing as tests/test_mobihet_ablation_bert.py (20 vehicles, km2_frac=1, group_rows=256, eval_rows=2048).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "runs/recovery-20261120/references/bert-l4-artifacts/flb-fbl-l4-top-s41-r50/provenance"


def materialise(snap, dest):
    manifest = json.loads((snap / "source_manifest.json").read_text())
    for name, digest in manifest["files"].items():
        src = snap / "source" / name
        assert hashlib.sha256(src.read_bytes()).hexdigest() == digest, name
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest / name)
    shutil.copyfile(ROOT / "methods/mobihet_gen.py", dest / "methods/mobihet_gen.py")
    shutil.copyfile(ROOT / "methods/mobihet_dtabl.py", dest / "methods/mobihet_dtabl.py")
    shutil.copyfile(ROOT.parent / "mobihet/methods/mobihet_budget.py", dest / "methods/mobihet_budget.py")
    shutil.copyfile(Path(__file__), dest / "dtabl_child.py")


def child():
    import numpy as np
    import torch
    import core
    from core import local_t3
    core.local = local_t3
    sys.modules["core.local"] = local_t3
    from core import fl, grouped, local
    from core.bert import cfg_full
    from methods import mobihet_dtabl as A
    from methods import mobihet_gen as G
    from methods.mobihet_budget import Method as Budget
    import importlib.util                                                # the snapshot's own scripts/ shadows this repo's
    spec = importlib.util.spec_from_file_location("build_l4_fl", Path(os.environ["ABLATION_REPO"]) / "scripts/build_l4_fl.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    MOBIHET_HP = builder.MOBIHET_HP

    assert A.L4 is Budget and G.L4 is Budget, "FeatureBERT harness must resolve to mobihet_budget"
    panel = np.sort(np.random.default_rng(7).choice(5343, 20, replace=False)).tolist()
    cache = os.environ.get("V4_CACHE", "/home/odixe/project/mobihet/cache")
    protocol = {"rounds": 50, "batch": 64, "lr_max": 1e-3, "lr_min": 1e-5, "weight_decay": 1e-4, "clip": 1.0, "seed": 42,
                "group_rows": 8192, "amp": True}

    def val(v):
        try:
            return json.loads(v)
        except json.JSONDecodeError:
            return v

    def env_for(arm=None, extra=()):
        torch.manual_seed(0)
        hp = dict(protocol)
        hp.update({k: val(v) for k, v in (s.split("=", 1) for s in
                   [*MOBIHET_HP, "seed=42", "km2_frac=1.0", "group_rows=256", "eval_rows=2048", *(A.HP[arm] if arm else []),
                    *extra])})
        return fl.Env(cfg_full(), hp, clients=panel, cache=cache)

    def run(M, rounds, seed=1):
        train = grouped.TRAIN
        grouped.TRAIN = lambda *a, **k: grouped.forward(*a, **k)
        try:
            torch.manual_seed(seed)
            return [M.round(r, fl.cosine_lr(r, 50, 1e-3, 1e-5)) for r in rounds]
        finally:
            grouped.TRAIN = train

    def exact(a, b, path=""):
        if torch.is_tensor(a):
            if path.endswith("/row_score"):
                a, b = a[:-1], b[:-1]                                    # sink slot of masked writes
            assert a.dtype == b.dtype and a.shape == b.shape and (
                torch.equal(a, b) or torch.equal(a.nan_to_num(), b.nan_to_num())), path
        elif isinstance(a, dict):
            assert a.keys() == b.keys(), path
            for k in a: exact(a[k], b[k], f"{path}/{k}")
        elif isinstance(a, np.ndarray):
            assert np.array_equal(a, b), path
        else:
            assert a == b, (path, a, b)

    def env_gen(arm):
        torch.manual_seed(0)
        hp = dict(protocol)
        hp.update({k: val(v) for k, v in (s.split("=", 1) for s in
                   [*MOBIHET_HP, "seed=42", "km2_frac=1.0", "group_rows=256", "eval_rows=2048", *G.HP[arm]])})
        return fl.Env(cfg_full(), hp, clients=panel, cache=cache)

    a, b = A.Method(env_for("none")), G.Method(env_gen("DT"))
    ia, ib = run(a, (1, 2)), run(b, (1, 2))
    exact(b.state(), a.state(), "state"); exact(b.evaluate()["private"], a.evaluate()["private"], "cms")
    assert [x["bytes_up"] for x in ia] == [x["bytes_up"] for x in ib] and a.bootstrap_bytes == b.bootstrap_bytes
    print("bert dtabl none PASS (== MobiHet DT, 2 rounds bit-exact)", flush=True)

    e = env_for("none")
    m = A.Method(e)
    ref = {k: getattr(m, k).clone() for k in ("km_p", "km_mu", "km_L")}
    rec = dict(m.codec_bytes)
    A.km2_bootstrap(m, int(e.hp["cop_kmeans"]), int(e.hp.get("cop_kmeans_iters", 4)), raw=False)
    for k, v in ref.items():
        exact(v, getattr(m, k), k)
    rec2 = dict(m.codec_bytes)
    assert rec2.pop("raw") is False and rec2 == rec
    print("bert km2 PASS (copy == snapshot mobihet_lite._kmeans)", flush=True)

    for arm in ("g0", "nb", "nc"):
        m = A.Method(env_for(arm))
        infos = run(m, (1, 2))
        assert all(np.isfinite(i["train_loss"]) for i in infos) and all(torch.isfinite(t).all() for t in (m.priv_p, m.priv_b))
        if arm == "g0":
            assert m.bootstrap_bytes == {"up": 64, "down": 0} and not hasattr(m, "km_L") and m.Q is not None
            assert all(i["real_frac"] == 1.0 and 0 < i["bytes_up"] < 1024 for i in infos)
        elif arm == "nc":
            assert all(i["bytes_up"] == 1024 and i["bytes_down"] == 1024 for i in infos) and m.codec_bytes["raw"] is True
            assert m.bootstrap_bytes["down"] > b.bootstrap_bytes["down"] and m.bootstrap_bytes["up"] > b.bootstrap_bytes["up"]
        else:
            assert all(i["real_frac"] == 1.0 for i in infos) and m.gen_rows > b.gen_rows
        print(f"bert dtabl {arm} PASS (bootstrap {m.bootstrap_bytes}, bytes_up {infos[-1]['bytes_up']})", flush=True)
    print("ALL PASS", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        sys.path.insert(0, os.getcwd())
        child()
        sys.exit(0)
    snap = Path(sys.argv[1]) if len(sys.argv) > 1 else SNAP
    with tempfile.TemporaryDirectory(prefix="bert-dtabl-") as tmp:
        materialise(snap, Path(tmp))
        env = {**os.environ, "PYTHONPATH": tmp, "V4_ROOT": os.environ.get("V4_ROOT", "/home/odixe/project/mobihet/knowledge"),
               "MOBIHET_RECOVERY_DIR": str(Path(tmp) / "recovery"), "ABLATION_REPO": str(ROOT)}
        sys.exit(subprocess.run([sys.executable, "dtabl_child.py", "--child"], cwd=tmp, env=env).returncode)
