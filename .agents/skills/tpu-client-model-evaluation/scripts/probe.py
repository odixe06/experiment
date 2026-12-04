"""Compare fixed-shape grouped inference with a model-by-model FP32 reference."""
import argparse
from contextlib import nullcontext
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
import traceback

import numpy as np
import torch

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "scripts")]
from core import grouped
from core.flat import Layout
from core.mixed_backbones import native_config
from core.tabm import log_probs
from eval_client_models import make_predict, runtime


def probe(backend, names, rows, group, loops, state_path=None, test_path=None, amp=False):
    torch.set_num_threads(2)
    device, sync = runtime(backend, 0)
    if backend != "cpu":
        x = torch.ones((256, 256), device=device)
        multiply = torch.compile(torch.mm, backend="tpu", fullgraph=True) if backend == "tpu" else torch.mm
        y = multiply(x, x)
        sync()
        torch.testing.assert_close(y.cpu(), torch.full((256, 256), 256.), atol=0, rtol=0)
    seen = {}
    for pkg in ("torch", "torch_tpu", "torch_xla", "libtpu"):
        try:
            seen[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            pass
    print(json.dumps({"device": str(device), "packages": seen, "tpu_devices":
          torch.accelerator.device_count() if backend == "tpu" else None}), flush=True)
    test = np.load(test_path) if test_path else None
    test_x = test["x"][:rows] if test is not None else None
    predictions = {}
    if test_x is not None and (test_x.shape != (rows, 77) or not np.isfinite(test_x).all()):
        raise ValueError("Expected a finite test sample with the declared number of rows")
    reports = []
    for name in names:
        try:
            cfg = native_config(name)
            lay = Layout(cfg)
            p, b = lay.init(42, 1)
            rng = torch.Generator().manual_seed(1234)
            p = p.expand(group, -1).clone() + torch.rand((group, lay.P), generator=rng) * 0.01
            b = b.expand(group, -1).clone()
            x = torch.from_numpy(test_x).float() if test_x is not None else torch.randn(rows, 77, generator=rng)
            if state_path and name == "dagsnet":
                state = torch.load(state_path, map_location="cpu", weights_only=True, mmap=True)
                if (state["round"], state["method"], state["cfg"]) != (50, "fedproto", cfg):
                    raise ValueError("Expected frozen FedProto DAGSNet R50")
                saved = state["method_state"]
                p, b = saved["bank_p"][:group], saved["bank_b"][:group]
                proto, has = saved["proto"], saved["has"]
                method = "fedproto"
                view = "client_proto"
            else:
                proto, has = torch.empty(0), torch.empty(0, dtype=torch.bool)
                method, view = "standard", "client"
            empty = torch.empty(0)
            def scores(p, b, x):
                logits, hidden, _ = grouped.forward(lay.params(p), lay.bufs(b),
                    x[None].expand(p.shape[0], -1, -1), cfg, hidden=True)
                if method == "fedproto":
                    return -torch.cdist(hidden.float(), proto.to(x.device)).masked_fill(~has.to(x.device), float("inf"))
                return log_probs(logits, ensemble=cfg.get("model") == "tabm")
            reference = torch.cat([scores(pi[None], bi[None], x) for pi, bi in zip(p, b)])
            args = tuple(t.to(device) for t in (p, b, x, proto, has, empty))
            predict = make_predict(grouped, lay, cfg, method, view)
            if backend == "tpu":
                predict = torch.compile(predict, backend="tpu", dynamic=False, fullgraph=True)
            sync()
            start = time.perf_counter()
            autocast = torch.autocast("cuda", dtype=torch.float16) if amp else nullcontext()
            with autocast:
                result = predict(*args)
                sync()
                first = time.perf_counter() - start
                start = time.perf_counter()
                for _ in range(loops):
                    result = predict(*args)
                    sync()
                elapsed = time.perf_counter() - start
            expected = reference.argmax(-1)
            result = result.cpu()
            disagreement = (result != expected).sum().item()
            predictions[name] = result.numpy().astype(np.uint8)
            predictions[name + "_cpu"] = expected.numpy().astype(np.uint8)
            fingerprint = hashlib.sha256()
            for tensor in (p, b, x, proto, has):
                fingerprint.update(tensor.contiguous().numpy().tobytes())
            report = dict(backbone=name, view=view, rows=rows, models=group, mismatches=disagreement,
                          input_sha256=fingerprint.hexdigest(), runtime=str(device), amp=amp,
                          first_seconds=first, steady_pairs_per_second=rows * group * loops / elapsed)
            reports.append(report)
            print(json.dumps(report), flush=True)
        except Exception as exc:
            reports.append(dict(backbone=name, error=type(exc).__name__))
            traceback.print_exc()
    if test is not None:
        predictions["labels"] = test["y"][:rows]
    return reports, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("cpu", "cuda", "tpu", "xla"), required=True)
    parser.add_argument("--backbones", nargs="+", default=["mlp", "sae", "tabm", "dagsnet", "cnn-bigru-attention", "bert"])
    parser.add_argument("--rows", type=int, default=128)
    parser.add_argument("--group", type=int, default=2)
    parser.add_argument("--loops", type=int, default=3)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--test", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--amp", action="store_true", help="compare CUDA FP16 autocast against CPU FP32")
    args = parser.parse_args()
    if args.amp and args.backend != "cuda":
        parser.error("--amp is only for CUDA")
    with torch.no_grad():
        reports, predictions = probe(args.backend, args.backbones, args.rows, args.group, args.loops,
                                     args.state, args.test, args.amp)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(reports, indent=2) + "\n")
        np.savez_compressed(args.out.with_suffix(".npz"), **predictions)
    if any(r.get("error") for r in reports):
        sys.exit(1)
    print("PARITY_PROBE_FINISHED", flush=True)


if __name__ == "__main__":
    main()
