"""methods/mobihet_gen_mixed.py (owner 02/12/2026: MobiHet DT on the mixed cases), CPU, 20-vehicle panel of case2.

  C0   gen knobs off == methods.mobihet_mixed_l4 (MobiHet mixed): state and client confusion bit-exact after 1 round
  DT   every group is a GroupGen in demand/tri mode; 2 healthy rounds per backbone; it draws fewer rows than C0; the shared
       generator and Q are identical in every group (one network)

    python tests/test_mobihet_gen_mixed.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import torch

from core import fl
from core.model_assignment import load_assignment
from core.mlp import config as mlp_config
from methods import mobihet_gen_mixed as GM
from methods import mobihet_mixed_l4 as MX
from methods.mobihet_gen import HP
from scripts.run_mixed_l4 import l4_hp
from tests.test_mixed_l4 import CACHE, PANEL, exact
from tests.test_mobihet_gen import env_for, run

MODELS = ["tabm", "sae", "mlp"]


def build(cls, arm=None):
    mapping = load_assignment(ROOT / "experiments/mixed-model-v1", "case2")
    torch.manual_seed(0)
    env = fl.Env(mlp_config(), l4_hp(42, ["km2_frac=1.0", "eval_rows=4096", *(HP[arm] if arm else [])]), clients=PANEL,
                 cache=CACHE)
    return env, cls(env, mapping, MODELS)


def test_c0():
    ea, a = build(GM.Method, "C0")
    eb, b = build(MX.Method)
    assert all(isinstance(g, GM.GroupGen) for g in a.groups) and MX.GroupL4 is not GM.GroupGen
    run(a, ea, (1,)); run(b, eb, (1,))
    exact(b.state(), a.state(), "mixed state")
    exact(b.evaluate()["client"], a.evaluate()["client"], "mixed cms")


def test_dt():
    e0, c0 = build(GM.Method, "C0")
    run(c0, e0, (1, 2))
    env, m = build(GM.Method, "DT")
    assert all(g.gen_mode == "demand" and g.gen_row == "tri" for g in m.groups)
    info = run(m, env, (1, 2))[-1]
    for model in MODELS:
        assert info[f"health/{model}/finite"] and info[f"health/{model}/skipped_steps"] == 0, model
        assert info[f"health/{model}/applied_steps"] > 0
    assert np.isfinite(info["train_loss"]) and 0 < info["bytes_up"] < 1024
    g0 = m.groups[0]
    for g in m.groups[1:]:
        for k in MX.SHARED:
            if hasattr(g0, k):
                assert torch.equal(getattr(g0, k), getattr(g, k)), k
        assert torch.equal(g0.Q, g.Q)
    rows, rows0 = sum(g.gen_rows for g in m.groups), sum(g.gen_rows for g in c0.groups)
    assert 0 < rows < rows0, (rows, rows0)
    assert m.evaluate()["client"].sum() == len(env_for("mlp").test.Y)
    print("mixed case2 DT rows", rows, "C0 rows", rows0, "bytes_up", info["bytes_up"], flush=True)


if __name__ == "__main__":
    torch.set_num_threads(8)
    for t in (test_c0, test_dt):
        t()
        print("PASS", t.__name__, flush=True)
