"""methods/mobihet_gen.py (screening 30/11/2026), 20-vehicle panel, 2 rounds, eager.

  default   gen_mode=step, gen_label=balanced == mobihet_l4 (MobiHet) bit-exact: states and confusion
  draw      _draw(labels, gen) == _km_synth on the same generator state (the rows width/pool/H draw are MobiHet's rows)
  demand    rows drawn = trained synthetic rows only; fewer drawn rows than step; finite 2 rounds
  pool      pool rows of class c at i % 16 == c; pool identical for any rank seed; resume rebuilds the same pool;
            step rows are pool rows of their label; refresh redraws on schedule
  hard/absent  labels: round 1 balanced (hard), absent only on classes a vehicle lacks or uniform; finite 2 rounds
  row       tri == full rows on the same eps (summation order only); lr: A A^T + diag(d^2) keeps diag(S) exactly and
            tends to S with the rank; diag: d^2 = diag(S); every gen_row arm finite 2 rounds, demand rows
  reuse     DR2: round 2 draws nothing and trains round 1's rows (no cache miss), round 3 redraws all; threshold arm
            refreshes only the vehicles under tau x their draw-round loss (or at the cap); finite

    python tests/test_mobihet_gen.py
"""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("V4_ROOT", "/home/odixe/project/mobihet/knowledge")
os.environ.setdefault("MOBIHET_RECOVERY_DIR", tempfile.mkdtemp(prefix="gen-recovery-"))
import torch

from core import fl, local
from core.mlp import config as mlp_config
from core.tabm import config as tabm_config
from methods.mobihet_gen import Method as Gen
from methods.mobihet_l4 import Method as L4
from scripts.run_mixed_l4 import l4_hp
from tests.test_mixed_l4 import CACHE, PANEL, Eager, exact

CFG = {"mlp": mlp_config, "tabm": tabm_config}


def env_for(backbone, extra=()):
    torch.manual_seed(0)
    return fl.Env(CFG[backbone](), l4_hp(42, ["km2_frac=1.0", "eval_rows=4096", *extra]), clients=PANEL, cache=CACHE)


def run(M, env, rounds, seed=1):
    out = []
    with Eager():
        torch.manual_seed(seed)
        for r in rounds:
            local.begin_round()
            info = M.round(r, fl.cosine_lr(r, 50, 1e-3, 1e-5))
            info.update(local.finish_round(env))
            out.append(info)
    return out


def finite(M, infos):
    assert all(torch.isfinite(t).all() for t in (M.priv_p, M.priv_b)), "non-finite private bank"
    assert len(infos) == 2 and all(0 < i["real_frac"] <= 1 for i in infos), infos


def test_default(backbone="mlp"):
    ea, eb = env_for(backbone), env_for(backbone)
    a, b = Gen(ea), L4(eb)
    ia, ib = run(a, ea, (1, 2)), run(b, eb, (1, 2))
    exact(a.state(), b.state())
    assert ia[-1].get("real_frac") == ib[-1].get("real_frac")
    assert a.gen_rows > 0


def test_draw():
    env = env_for("mlp")
    M = Gen(env)
    lab = M.labels[None].expand(3, M.aux)
    g1 = torch.Generator(device=env.dev).manual_seed(5)
    g2 = torch.Generator(device=env.dev).manual_seed(5)
    ctx = SimpleNamespace(Gfix=3, x=env.train.X[:1], clients=torch.zeros(3, dtype=torch.long, device=env.dev))
    M.gen_g = g1
    ref, lr_ = L4._synth(M, ctx)
    got = M._draw(lab, g2).to(ref.dtype)
    assert torch.equal(ref, got) and torch.equal(lr_, lab)


def test_width():
    es, ew = env_for("mlp"), env_for("mlp", ["gen_mode=demand"])
    s, w = Gen(es), Gen(ew)
    run(s, es, (1, 2))
    iw = run(w, ew, (1, 2))
    finite(w, iw)
    assert 0 < w.gen_rows < s.gen_rows, (w.gen_rows, s.gen_rows)
    print("demand rows", w.gen_rows, "step rows", s.gen_rows, flush=True)


def test_pool():
    env = env_for("tabm", ["gen_mode=pool", "gen_pool=8", "gen_refresh=1"])
    M = Gen(env)
    M._build_pool(0)
    p0 = M._pool.clone()
    assert p0.shape == (128, 77)
    env.rank = 1                                                        # the pool ignores the rank
    M._build_pool(0)
    assert torch.equal(p0, M._pool)
    M._build_pool(1)
    assert not torch.equal(p0, M._pool)
    M._build_pool(0)
    M._ws = 16
    ctx = SimpleNamespace(Gfix=2, x=env.train.X[:1], clients=torch.zeros(2, dtype=torch.long, device=env.dev))
    x, lab = M._synth(ctx)
    assert x.shape == (2, 16, 77) and torch.equal(lab[0], torch.arange(16, device=lab.device))
    for g in range(2):
        for i in range(16):
            hit = (M._pool[lab[g, i]::16] == x[g, i]).all(1)
            assert hit.any(), (g, i)
    env.rank = 0
    e2 = env_for("tabm", ["gen_mode=pool", "gen_pool=8", "gen_refresh=1"])
    M2 = Gen(e2)
    infos = run(M2, e2, (1, 2))
    finite(M2, infos)
    assert M2._pool_epoch == 1                                          # refresh 1: redrawn at round 2
    assert M2.gen_rows == 2 * 128


def test_labels():
    env = env_for("mlp", ["gen_label=hard"])
    M = Gen(env)
    ctx = SimpleNamespace(Gfix=4, x=env.train.X[:1], clients=torch.arange(4, device=env.dev))
    assert torch.equal(M._labels(ctx, 4, 64), M.labels[None].expand(4, 64))   # no Q yet: balanced
    M.Q = torch.eye(16, device=env.dev) * 0.5 + 0.5 / 16
    M.Q[13, 13] = 0.0
    lab = M._labels(ctx, 4, 64)
    assert lab.shape == (4, 64) and (lab == 13).float().mean() > 0.075  # w13 = .093, others .061
    env2 = env_for("mlp", ["gen_label=absent"])
    A = Gen(env2)
    K = A.cnt.shape[0]
    ctx = SimpleNamespace(Gfix=K, x=env2.train.X[:1], clients=torch.arange(K, device=env2.dev))
    lab = A._labels(ctx, K, 4096)
    for k in range(K):
        lack = (A.cnt[k] == 0)
        frac = lack[lab[k]].float().mean()
        if lack.any():
            exp = 0.5 + 0.5 * lack.float().mean()
            assert abs(frac - exp) < 0.05, (k, frac, exp)
        else:
            assert frac == 0
    for arm in ("gen_label=hard", "gen_label=absent"):
        e = env_for("mlp", [arm])
        M = Gen(e)
        finite(M, run(M, e, (1, 2)))


def test_row():
    from methods.mobihet_gen import HP
    env = env_for("mlp")
    M = Gen(env)
    run(M, env, (1,))                                                   # bootstrap -> km_L
    lab = M.labels[None].expand(4, M.aux)
    T = Gen.__new__(Gen)
    T.__dict__.update(M.__dict__)
    T.gen_row, T._row_src = "tri", None
    g1 = torch.Generator(device=env.dev).manual_seed(3)
    g2 = torch.Generator(device=env.dev).manual_seed(3)
    full, tri = M._draw(lab, g1), T._draw(lab, g2)
    err = (full - tri).abs().max().item()
    assert err < 1e-3 and not torch.equal(T._tri_L, torch.zeros_like(T._tri_L)), err
    print("tri vs full max |dx|", err, flush=True)
    S = M.km_L.double() @ M.km_L.double().transpose(-1, -2)
    dS = torch.diagonal(S, dim1=-2, dim2=-1)
    gaps = []
    for r in (8, 32, 76):
        T.gen_row, T.gen_rank, T._row_src = "lr", r, None
        T._row_factors()
        A, d = T._lr_A.double(), T._lr_d.double()
        R = A @ A.transpose(-1, -2) + torch.diag_embed(d * d)
        assert torch.allclose(torch.diagonal(R, dim1=-2, dim2=-1), dS, rtol=1e-4, atol=1e-5)
        gaps.append(((R - S).norm(dim=(-2, -1)) / S.norm(dim=(-2, -1))).mean().item())
    assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 1e-3, gaps
    print("lr relative |R - S| r8/r32/r76", gaps, flush=True)
    T.gen_row, T._row_src = "diag", None
    T._row_factors()
    assert torch.allclose(T._lr_d.double() ** 2, dS, rtol=1e-4, atol=1e-5)
    for arm in ("DT", "LR32", "LR8", "DG"):
        e = env_for("mlp", HP[arm])
        A = Gen(e)
        finite(A, run(A, e, (1, 2)))
        assert A.gen_mode == "demand" and A._row_src is A.km_L


def test_reuse():
    e = env_for("mlp", ["gen_mode=demand", "gen_reuse=2"])
    M = Gen(e)
    i1 = run(M, e, (1,))[0]
    snap = [c[2].clone() for c in M._cache]
    i2, i3 = run(M, e, (2, 3), seed=2)
    assert i1["gen_rows"] > 0 and i2["gen_rows"] == 0 and i3["gen_rows"] == i1["gen_rows"], (i1, i2, i3)
    assert i2["gen_miss"] == 0 and i3["gen_miss"] == 0 and i2["gen_fresh_frac"] == 0 and i3["gen_fresh_frac"] == 1
    assert i2["syn_loss_ratio"] is not None and i2["syn_loss"] > 0
    assert not any(torch.equal(a, c[2]) for a, c in zip(snap, M._cache))      # round 3 redrew every kept row
    finite(M, [i2, i3])
    print("reuse rows r1/r2/r3", i1["gen_rows"], i2["gen_rows"], i3["gen_rows"], "ratio r2", i2["syn_loss_ratio"], flush=True)
    e = env_for("mlp", ["gen_mode=demand", "gen_reuse=4", "gen_reuse_tau=0.9"])
    A = Gen(e)
    infos = run(A, e, (1, 2, 3))
    finite(A, infos[1:])
    assert infos[1]["gen_rows"] == 0 and all(i["gen_miss"] == 0 for i in infos)        # round 2 keeps every row
    loss = A._ls / A._lc.clamp_min(1)
    seen = A._lc > 0
    want = seen & ((loss < 0.9 * A._l0) | (A._age >= 4)) | ~seen
    assert torch.equal(A._fresh, want)
    print("threshold fresh frac r3", infos[2]["gen_fresh_frac"], "rows", [i["gen_rows"] for i in infos], flush=True)


if __name__ == "__main__":
    for t in (test_draw, test_default, test_width, test_pool, test_labels, test_row, test_reuse):
        t()
        print("PASS", t.__name__, flush=True)
