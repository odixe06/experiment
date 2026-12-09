"""Directly measure full-scale server training FLOPs for FedTGP and V2X-HtFL
using the exact OpCounter and exact server update loops from methods/fedtgp.py and methods/v2x_htfl.py.

Why this is required:
  Both FedTGP._server and V2X-HtFL._server use bs = ceil(N_p / 20) for 100 server epochs
  (always 2,000 forward/backward steps of TGP/GlobalProto per round, O(1) w.r.t. K),
  while cdist / Pn @ gp.T scales O(N_p). Linearly scaling panel-200 server FLOPs by K/200
  would overestimate the O(1) TGP/GlobalProto network cost by 27-50x.

Outputs:
  compute/raw/server-fullscale-measured.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "compute" / "src"))

import torch
import torch.nn.functional as F
from op_counter import OpCounter
from methods.fedtgp import TGP
from methods.v2x_htfl import GlobalProto, cosine_normalize

torch.backends.mha.set_fastpath_enabled(False)

DIMS = [16, 32, 64, 128, 256]
SCALES = {
    "5k_full": 69993,    # exact (train+val > 0).sum() across 5,343 clients
    "10k_full": 106975,  # exact (train+val > 0).sum() across 10,003 clients
    "panel_check": 2670, # sanity check against panel-200 trace
}
C = 16
SERVER_EPOCHS = 100


def measure_fedtgp_server(n_protos: int, d: int, dev: torch.device) -> dict:
    torch.manual_seed(47)
    P = torch.randn(n_protos, d, device=dev)
    y = torch.arange(n_protos, device=dev) % C
    tgp = TGP(C, d).to(dev)
    opt = torch.optim.SGD(tgp.parameters(), lr=0.01)
    gen_s = torch.Generator(device=dev).manual_seed(51)

    counter = OpCounter()
    counter.phase = "r2.round_other"
    with counter:
        with counter.scope("server.training"):
            Q = torch.stack([P[y == c].mean(0) for c in range(C)])
            dist_q = torch.cdist(Q, Q)
            delta = float(min(dist_q.max().item(), 100.0))
            bs = math.ceil(n_protos / 20)
            tgp.train()
            for _ in range(SERVER_EPOCHS):
                perm = torch.randperm(n_protos, device=dev, generator=gen_s)
                for s in range(0, n_protos, bs):
                    i = perm[s:s + bs]
                    gen = tgp()
                    dist = torch.cdist(P[i], gen)
                    dist = dist + delta * F.one_hot(y[i], C)
                    l = F.cross_entropy(-dist, y[i])
                    opt.zero_grad()
                    with counter.autograd():
                        l.backward()
                    opt.step()
            with torch.no_grad():
                _ = tgp().detach()

    formula = sum(r["operations"] for r in counter.detailed_table() if r["convention"] == "formula")
    arith = sum(r["operations"] for r in counter.detailed_table() if r["convention"] == "arithmetic_estimate")
    return {"formula_ops": formula, "arithmetic_ops": arith, "total_ops_per_round": formula + arith, "gflops_per_round": (formula + arith) / 1e9}


def measure_v2x_htfl_server(n_protos: int, d: int, dev: torch.device) -> dict:
    torch.manual_seed(47)
    P = torch.randn(n_protos, d, device=dev)
    y = torch.arange(n_protos, device=dev) % C
    gp = GlobalProto(d).to(dev)
    opt = torch.optim.Adam(gp.parameters(), lr=0.01)
    gen_s = torch.Generator(device=dev).manual_seed(51)
    s_scale, tau = 64.0, 0.5

    counter = OpCounter()
    counter.phase = "r2.round_other"
    with counter:
        with counter.scope("server.training"):
            Q = torch.zeros(C, d, device=dev)
            nu = torch.zeros(C, device=dev)
            for c in range(C):
                mask = y == c
                Q[c] = P[mask].mean(0)
                nu[c] = ((P[mask] - Q[c]) ** 2).sum(1).mean()
            eta = cosine_normalize(Q, dim=1) @ cosine_normalize(Q, dim=1).T
            ratio = eta / (nu[:, None] + nu[None]).sqrt().clamp_min(1e-12)
            ratio.fill_diagonal_(-float("inf"))
            delta = float(min(ratio.max().item(), tau))
            bs = math.ceil(n_protos / 20)
            Pn = cosine_normalize(P, dim=1)
            gp.train()
            for _ in range(SERVER_EPOCHS):
                perm = torch.randperm(n_protos, device=dev, generator=gen_s)
                for s0 in range(0, n_protos, bs):
                    i = perm[s0:s0 + bs]
                    eta_i = Pn[i] @ cosine_normalize(gp(), dim=1).T
                    l = F.cross_entropy(s_scale * (eta_i - delta * F.one_hot(y[i], C)), y[i])
                    opt.zero_grad()
                    with counter.autograd():
                        l.backward()
                    opt.step()
            _ = gp().detach()

    formula = sum(r["operations"] for r in counter.detailed_table() if r["convention"] == "formula")
    arith = sum(r["operations"] for r in counter.detailed_table() if r["convention"] == "arithmetic_estimate")
    return {"formula_ops": formula, "arithmetic_ops": arith, "total_ops_per_round": formula + arith, "gflops_per_round": (formula + arith) / 1e9}


def main() -> None:
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Measuring full-scale FedTGP & V2X-HtFL server FLOPs on {dev}...")
    results = {"device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu", "measurements": {}}
    for scale_name, n_protos in SCALES.items():
        results["measurements"][scale_name] = {"n_protos": n_protos, "fedtgp": {}, "v2x_htfl": {}}
        for d in DIMS:
            r_tgp = measure_fedtgp_server(n_protos, d, dev)
            r_v2x = measure_v2x_htfl_server(n_protos, d, dev)
            results["measurements"][scale_name]["fedtgp"][str(d)] = r_tgp
            results["measurements"][scale_name]["v2x_htfl"][str(d)] = r_v2x
            print(f"  {scale_name:11s} (N_p={n_protos:6d}) d={d:3d} | FedTGP={r_tgp['gflops_per_round']:8.3f} G/r | V2X-HtFL={r_v2x['gflops_per_round']:8.3f} G/r")

    for target in (
        Path("/home/odixe/project/experiment/compute/raw/server-fullscale-measured.json"),
        Path("/home/odixe/project/experiment_10k_clients/compute/raw/server-fullscale-measured.json"),
    ):
        target.write_text(json.dumps(results, indent=2))
        print("Saved:", target)


if __name__ == "__main__":
    main()
