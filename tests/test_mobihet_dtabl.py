"""MobiHet DT ablations (methods/mobihet_dtabl.py, methods/mobihet_dtabl_mixed.py), CPU, 20-vehicle panel, 2 rounds.

  none      == methods.mobihet_gen DT (MobiHet DT) bit-exact: state, confusion, bytes
  km2       km2_bootstrap(raw=False) == methods/mobihet_lite._kmeans (the copied source): mixture, Cholesky, bytes record
  g0        no generator tables, bootstrap = class counts up only; every real row, no floor: steps = sum ceil(n/64); 0 generated
            rows; Q built from real rows and sent with MobiHet's packet bytes; loss/gradient = CE + KL(Q[y] || p) on real rows
  nb        every vehicle 64 real + 64 synthetic rows per step: real_frac 1, more generated rows than DT, floor kept
  nc        fp32 copula CDF (not on the uint16 grid), fp32 mixture and Cholesky close to the codec's, more bootstrap bytes in
            every part; Q packets 1024 B both ways, Q row-normalised fp32, codec knobs restored after the round
  resume    r1 -> r2 resumed == continuous for g0 and nc
  mixed     case2: none == mobihet_gen_mixed DT; every arm 2 healthy rounds per backbone

    python tests/test_mobihet_dtabl.py [--quick]
"""
import copy
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("V4_ROOT", "/home/odixe/project/mobihet/knowledge")
os.environ.setdefault("MOBIHET_RECOVERY_DIR", tempfile.mkdtemp(prefix="dtabl-recovery-"))
import numpy as np
import torch
import torch.nn.functional as F

from core import fl, grouped
from core.dagsnet import width
from core.mlp import config as mlp_config
from core.model_assignment import load_assignment
from core.sae import fl_config as sae_config
from core.tabm import config as tabm_config
from methods import mobihet_dtabl as A
from methods import mobihet_dtabl_mixed as AM
from methods import mobihet_gen_mixed as GM
from methods.mobihet_gen import HP as GEN, Method as Gen
from methods.mobihet_lite import Method as Lite
from scripts.run_mixed_l4 import l4_hp
from tests.test_mixed_l4 import CACHE, PANEL, exact
from tests.test_mobihet_gen import run

CFG = {"dagsnet": lambda: width(1), "tabm": tabm_config, "sae": sae_config, "mlp": mlp_config}


def env_for(backbone, extra):
    torch.manual_seed(0)
    return fl.Env(CFG[backbone](), l4_hp(42, ["km2_frac=1.0", "eval_rows=4096", *extra]), clients=PANEL, cache=CACHE)


def test_none(backbone):
    ea, eb = env_for(backbone, A.HP["none"]), env_for(backbone, GEN["DT"])
    a, b = A.Method(ea), Gen(eb)
    ia, ib = run(a, ea, (1, 2)), run(b, eb, (1, 2))
    exact(b.state(), a.state(), f"{backbone}/state")
    exact(b.evaluate()["private"], a.evaluate()["private"], f"{backbone}/cms")
    assert [x["bytes_up"] for x in ia] == [x["bytes_up"] for x in ib] and a.bootstrap_bytes == b.bootstrap_bytes
    print(f"none {backbone} PASS (== MobiHet DT, 2 rounds bit-exact)")


def test_km2():
    env = env_for("mlp", A.HP["none"])
    m = A.Method(env)
    ref = {k: getattr(m, k).clone() for k in ("km_p", "km_mu", "km_L")}
    rec = copy.deepcopy(m.codec_bytes)
    A.km2_bootstrap(m, int(env.hp["cop_kmeans"]), int(env.hp.get("cop_kmeans_iters", 4)), raw=False)
    for k, v in ref.items():
        exact(v, getattr(m, k), k)
    rec2 = dict(m.codec_bytes)
    assert rec2.pop("raw") is False and rec2 == rec, (rec2, rec)
    assert "_kmeans" in Lite.__dict__
    print("km2 PASS (copied source raw=False == mobihet_lite._kmeans)")


def test_g0(backbone):
    env = env_for(backbone, A.HP["g0"])
    m = A.Method(env)
    assert isinstance(m, A.Method) and m.bootstrap_bytes == {"up": 64, "down": 0}
    assert not any(hasattr(m, k) for k in ("cop_cdf", "km_p", "km_L", "mu", "_score")), "g0 built a generator / row ranking"
    ref = A.Method(env_for(backbone, A.HP["none"]))
    exact(ref.cnt, m.cnt, "cnt")
    infos = run(m, env, (1, 2))
    n = env.train.off[1:] - env.train.off[:-1]
    want = int(torch.ceil(n.float() / 64).sum())                         # every real row once, batch 64, no floor
    for i in infos:
        assert i["applied_steps"] == want and i["skipped_steps"] == 0, (i["applied_steps"], want)
        assert i["real_frac"] == 1.0 and i["gen_rows"] == 0 and 0 < i["bytes_up"] < 1024 and np.isfinite(i["train_loss"])
    assert m.Q is not None and torch.isfinite(m.Q).all() and "row_score" not in m.state()
    # loss and gradient of one step: CE(z) + KL(Q[y] || softmax z), means over each vehicle's real rows
    G, b, dev = 3, 64, env.dev
    tabm = env.cfg.get("model") == "tabm"
    z = torch.randn(G, b, 16, dtype=torch.float64, device=dev, requires_grad=True)
    y = torch.randint(16, (G, b), device=dev)
    mask = torch.rand(G, b, device=dev) < .7
    keep, reg = grouped.TRAIN, grouped.sae_regularizer
    grouped.TRAIN = lambda P, B, x, cfg, mask, train: (z[:, :, None] if tabm else z, {})
    grouped.sae_regularizer = lambda *a, **k: 0.0
    m.Q = torch.softmax(torch.randn(16, 16, dtype=torch.float64, device=dev), -1)
    m._shift = torch.zeros(G, 16, dtype=torch.float64, device=dev)
    m._csum = torch.zeros(G, 16, 16, dtype=torch.float64, device=dev)
    try:
        for k in ("_seen", "_trained"):
            m.__dict__.pop(k, None)
        loss, _ = m._loss_tier(SimpleNamespace(P={}, B={}, x=None, y=y, mask=mask, Gfix=G))
    finally:
        grouped.TRAIN, grouped.sae_regularizer = keep, reg
    t = m.Q[y]
    logp = F.log_softmax(z, -1)
    per = F.cross_entropy(z.reshape(-1, 16), y.reshape(-1), reduction="none").view(G, b) + (t * (t.log() - logp)).sum(-1)
    torch.testing.assert_close(loss, (per * mask).sum(1) / mask.sum(1))
    loss.sum().backward()
    grad = (2 * torch.softmax(z, -1) - F.one_hot(y, 16) - t) * (mask / mask.sum(1, keepdim=True))[..., None]
    torch.testing.assert_close(z.grad, grad.detach())
    torch.testing.assert_close(m._csum.sum(-1), (F.one_hot(y, 16) * mask[..., None]).sum(1).double())
    print(f"g0 {backbone} PASS (steps {want}/round, bootstrap 64 B up, Q {infos[-1]['bytes_up']:.0f} B, loss/grad = CE + KL)")


def test_nb(backbone):
    ea, eb = env_for(backbone, A.HP["nb"]), env_for(backbone, GEN["DT"])
    a, b = A.Method(ea), Gen(eb)
    ia, ib = run(a, ea, (1, 2)), run(b, eb, (1, 2))
    for x, y in zip(ia, ib):
        assert x["real_frac"] == 1.0 and y["real_frac"] < 1.0 and x["gen_rows"] > y["gen_rows"], (x, y)
        assert x["applied_steps"] >= y["applied_steps"] and np.isfinite(x["train_loss"])
    assert a.bootstrap_bytes == b.bootstrap_bytes and int(a._rows_k.min()) == 64
    print(f"nb {backbone} PASS (real_frac 1, gen rows {ia[-1]['gen_rows']} vs DT {ib[-1]['gen_rows']})")


def test_nc(backbone):
    ea, eb = env_for(backbone, A.HP["nc"]), env_for(backbone, GEN["DT"])
    a, b = A.Method(ea), Gen(eb)
    grid = torch.round(a.cop_cdf.double() * 65535) / 65535
    assert not torch.equal(grid.float(), a.cop_cdf), "nc CDF is on the uint16 grid"
    assert float((a.cop_cdf - b.cop_cdf).abs().max()) <= 1 / 65535
    assert a.codec_bytes["raw"] is True
    for k in ("hist", "cls", "lloyd", "final"):
        assert a.codec_bytes["up"][k] > b.codec_bytes["up"][k], k
    for k in ("cdf", "centres", "mixture"):
        assert a.codec_bytes["down"][k] > b.codec_bytes["down"][k], k
    def moments(m):                                                      # per-class mixture mean / covariance (normal scores)
        p, mu, L = m.km_p.double(), m.km_mu.double(), m.km_L.double()
        mean = (p[..., None] * mu).sum(1)
        second = (p[..., None, None] * (L @ L.transpose(-1, -2) + mu[..., :, None] * mu[..., None, :])).sum(1)
        return mean, second - mean[..., :, None] * mean[..., None, :]
    (ma, ca), (mb, cb) = moments(a), moments(b)
    rel = float((ca - cb).norm() / cb.norm())                            # clusters may differ (fp32 centres move Lloyd)
    assert rel < 0.05 and float((ma - mb).abs().max()) < 0.05, (rel, float((ma - mb).abs().max()))
    assert not torch.equal(a.km_L, a.km_L.half().float()) and bool((torch.diagonal(a.km_L, dim1=-2, dim2=-1) > 0).all())
    ia = run(a, ea, (1, 2))
    assert all(i["bytes_up"] == 1024 and i["bytes_down"] == 1024 for i in ia)
    assert a.Q.dtype == torch.float32 and not torch.equal(a.Q, a.Q.half().float())
    torch.testing.assert_close(a.Q.sum(1), torch.ones(16, device=a.Q.device), rtol=0, atol=1e-5)
    assert a.q_bits == 8 and a.q_codec == "mean_fp16" and a.w_boot == "compact"
    print(f"nc {backbone} PASS (bootstrap {a.bootstrap_bytes['up'] + a.bootstrap_bytes['down']:.0f} B vs "
          f"{b.bootstrap_bytes['up'] + b.bootstrap_bytes['down']:.0f} B, |dCov|/|Cov| {rel:.1e}, Q 1024+1024 B)")


def test_resume(backbone, arm):
    env = env_for(backbone, A.HP[arm])
    m = A.Method(env)
    run(m, env, (1,), seed=3)
    state = copy.deepcopy(m.state())
    rng, gen = torch.get_rng_state(), env.gen.get_state()
    run(m, env, (2,), seed=4)
    env2 = env_for(backbone, A.HP[arm])
    again = A.Method(env2)
    again.load_state(state)
    torch.set_rng_state(rng); env2.gen.set_state(gen)
    run(again, env2, (2,), seed=4)
    exact(m.state(), again.state(), "state")
    exact(m.evaluate()["private"], again.evaluate()["private"], "cms")
    print(f"resume {backbone} {arm} PASS")


def test_mixed():
    mapping = load_assignment(ROOT / "experiments/mixed-model-v1", "case2")
    models = ["tabm", "sae", "mlp"]

    def build(cls, extra):
        torch.manual_seed(0)
        env = fl.Env(mlp_config(), l4_hp(42, ["km2_frac=1.0", "eval_rows=4096", *extra]), clients=PANEL, cache=CACHE)
        return env, cls(env, mapping, models)

    ea, a = build(AM.Method, A.HP["none"])
    eb, b = build(GM.Method, GEN["DT"])
    run(a, ea, (1,)); run(b, eb, (1,))
    exact(b.state(), a.state(), "mixed state")
    exact(b.evaluate()["client"], a.evaluate()["client"], "mixed cms")
    for arm in ("g0", "nb", "nc"):
        env, m = build(AM.Method, A.HP[arm])
        assert all(g.dtabl == arm for g in m.groups)
        info = run(m, env, (1, 2))[-1]
        for model in models:
            assert info[f"health/{model}/finite"] and info[f"health/{model}/skipped_steps"] == 0, (arm, model)
            assert info[f"health/{model}/applied_steps"] > 0
        assert np.isfinite(info["train_loss"]) and (info["bytes_up"] == 1024) == (arm == "nc"), (arm, info["bytes_up"])
        if arm == "g0":
            assert m.payload_bytes()["bootstrap"] == {"up": 64, "down": 0} and all(g.Q is not None for g in m.groups)
        print(f"mixed case2 {arm} PASS (2 rounds, health per backbone, bytes_up {info['bytes_up']})")
    print("mixed case2 none PASS (== MobiHet DT mixed, 1 round bit-exact)")


if __name__ == "__main__":
    torch.set_num_threads(8)
    quick = "--quick" in sys.argv
    test_km2()
    for bb in (["mlp"] if quick else ["mlp", "tabm", "sae", "dagsnet"]):
        test_none(bb)
    for bb in (["mlp"] if quick else ["mlp", "tabm", "sae"]):
        test_g0(bb)
        test_nb(bb)
        test_nc(bb)
    for arm in ("g0", "nc"):
        test_resume("mlp", arm)
    test_mixed()
    print("ALL PASS", flush=True)
