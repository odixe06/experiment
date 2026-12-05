"""Score each saved personal model on the same VeReMi 5k test split."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

import numpy as np
import torch


ROOT = Path(__file__).resolve().parents[1]
TEST_ROWS = 9_347_679
CLASSES = 16


def runtime(name, index):
    if name == "tpu":
        import torch_tpu  # Registers torch.device("tpu").
        device = torch.device("tpu", index)
        torch.set_float32_matmul_precision("highest")
        return device, torch.accelerator.synchronize
    if name == "xla":
        import torch_xla
        from torch_xla import runtime as xr
        if xr.device_type() != "TPU":
            raise RuntimeError(f"Expected TPU, found PJRT {xr.device_type()}")
        # XLA's default f32 matmul/conv precision on TPU is a single BF16 pass (pilot 04/12: argmax mismatches); force FP32.
        torch.set_float32_matmul_precision("highest")
        try:
            from torch_xla.backends import set_mat_mul_precision
            set_mat_mul_precision("highest")
        except ImportError:
            torch_xla._XLAC._xla_set_mat_mul_precision("highest")
        return torch_xla.device(index), lambda: torch_xla.sync(wait=True)
    device = torch.device(name, index) if name == "cuda" else torch.device("cpu")
    return device, (lambda: torch.cuda.synchronize(device)) if name == "cuda" else lambda: None


def make_predict(grouped, layout, cfg, method, view, *, bert=False):
    from torch.nn import functional as F
    if not bert:
        from core.tabm import log_probs
    if method == "v2x_htfl":
        from methods import v2x_htfl as v2x
        normalize = F.normalize if bert else v2x.cosine_normalize

    def predict(flat, buffers, x, proto, present, etf):
        params = layout.params(flat)
        x = x.unsqueeze(0).expand(flat.shape[0], -1, -1)
        logits, hidden, _ = grouped.forward(params, layout.bufs(buffers), x, cfg, train=False, hidden=True)
        if method == "v2x_htfl":
            z = normalize(v2x.project(params, hidden).float(), dim=-1)
            if view == "client":
                logits = z @ etf
            else:
                logits = (z @ normalize(proto, dim=-1).T).masked_fill(~present, -2.0)
        elif view == "client_proto":
            hidden, proto = hidden.float(), proto.float()
            # Match torch.cdist's default Euclidean path. Static shapes aid TPU compilation.
            if hidden.shape[1] > 25:
                left = torch.cat((-2 * hidden, hidden.square().sum(-1, keepdim=True),
                                  torch.ones_like(hidden[..., :1])), -1)
                right = torch.cat((proto, torch.ones_like(proto[..., :1]),
                                   proto.square().sum(-1, keepdim=True)), -1)
                dist = (left @ right.mT).clamp_min(0).sqrt()
            else:
                dist = (hidden.unsqueeze(-2) - proto.unsqueeze(-3)).square().sum(-1).sqrt()
            mask = present.unsqueeze(-2)
            logits = -dist.masked_fill(~mask, float("inf"))
        elif not bert:
            logits = log_probs(logits, ensemble=cfg.get("model") == "tabm")
        return logits.argmax(-1)
    return predict


@torch.no_grad()
def score(grouped, layout, cfg, method, view, *, ids, flat, buffers, test, proto, present, etf,
          group_size, batch, device, sync, backend, compile_tpu=False, bert=False, resident_test=None,
          amp=False, model_indices=None, compile_cuda=False):
    """Return one integer confusion matrix per model. Only model and row tiles enter HBM."""
    predict = make_predict(grouped, layout, cfg, method, view, bert=bert)
    if compile_tpu:
        predict = torch.compile(predict, backend="tpu", dynamic=False)
    elif compile_cuda:                      # fuses the window concat/elementwise work (DAGSNet ~1.8x, 04/12/2026)
        predict = torch.compile(predict, dynamic=False)
    cms = np.zeros((len(ids), CLASSES, CLASSES), dtype=np.int64)
    x_buf = torch.zeros((batch, test.X.shape[1]), dtype=torch.float32)
    y_buf = torch.zeros(batch, dtype=torch.long)
    valid = torch.arange(batch, device=device)
    labels = np.bincount(np.asarray(test.Y), minlength=CLASSES)
    for start in range(0, len(ids), group_size):
        end = min(start + group_size, len(ids))
        models = torch.arange(start, start + group_size).clamp_max(end - 1)
        if model_indices is not None:
            models = model_indices[models]
        p, b = flat[models], buffers[models]
        if not torch.isfinite(p).all() or not torch.isfinite(b).all():
            raise ValueError("Non-finite model parameters or buffers")
        p, b = p.to(device), b.to(device)
        per_client_proto = method == "tinyproto" and view == "client_proto"
        z = (proto[models] if per_client_proto else proto).to(device)
        has = (present[models] if per_client_proto else present).to(device)
        V = etf.to(device)
        cm = torch.zeros(group_size, CLASSES * CLASSES, dtype=torch.int32, device=device)
        for row in range(0, len(test.Y), batch):
            real = min(batch, len(test.Y) - row)
            if resident_test is None:
                x_buf[:real].copy_(torch.as_tensor(test.X[row:row + real]))
                y_buf[:real].copy_(torch.as_tensor(test.Y[row:row + real]))
                x, y = x_buf.to(device), y_buf.to(device)
            else:
                x, y = (array[row:row + batch] for array in resident_test)
            autocast = torch.autocast("cuda", dtype=torch.float16) if amp else nullcontext()
            with autocast:
                pred = predict(p, b, x.float(), z, has, V)
            code = y.long()[None] * CLASSES + pred
            counts = (valid < real).to(torch.int32).expand_as(code)
            cm = cm.scatter_add(1, code, counts)
            if backend == "xla":
                sync()
        result = cm.cpu().numpy()[:end - start].reshape(-1, CLASSES, CLASSES)
        if not np.all(result.sum(axis=-1) == labels):
            raise RuntimeError("Wrong per-model class support")
        cms[start:end] = result
    sync()
    return cms


def banks(paths, config, data_root, scenario, method, round_no, seed, train_sizes=None):
    from core.flat import Layout
    from methods import v2x_htfl as v2x
    mixed = scenario.startswith("mixed-")
    bert = scenario == "bert"
    shards = [torch.load(p, map_location="cpu", weights_only=True, mmap=True) for p in paths]
    if not shards or any(s["round"] != round_no for s in shards):
        raise ValueError("Checkpoint round mismatch")
    mobihet = method.startswith("mobihet_")
    if mixed:
        from core.mixed_backbones import MixedAdapter
        from core.data import N_CLIENTS
        training_method = "mobihet_l4" if mobihet else method
        if config["method"] != training_method or config["case"] != scenario.removeprefix("mixed-"):
            raise ValueError("Unexpected mixed method/case")
        if config["world"] != len(shards) or config["clients"] != list(range(N_CLIENTS)):
            raise ValueError("Mixed checkpoint world or client list mismatch")
        config_digest = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
        if any(s["config_sha256"] != config_digest for s in shards):
            raise ValueError("Mixed checkpoint disagrees with config.json")
        hp = config["hp"]
        if hp["seed"] != seed:
            raise ValueError("Unexpected checkpoint seed")
        for shard in shards:
            state = shard["method"]
            rank_ids = np.sort([cid for g in state["groups"].values() for cid in g["ids"]])
            for name, group in state["groups"].items():
                cfg = config["groups"][name]["cfg"]
                ids = np.array(group["ids"], dtype=np.int64)
                if not len(ids):
                    continue
                make = v2x.projected_model(MixedAdapter) if method == "v2x_htfl" else None
                lay = Layout(cfg, make=make)
                if mobihet:
                    saved = group["state"]
                    yield ids, lay, cfg, saved["priv_p"], saved["priv_b"], saved, None
                else:
                    yield ids, lay, cfg, group["p"], group["b"], state, np.searchsorted(rank_ids, ids)
    else:
        from core.data import N_CLIENTS
        from core.fl import Env
        base = shards[0]
        cfg, hp = base["cfg"], base["hp"]
        if (base["method"], hp["seed"], len(base["gen"])) != (method, seed, len(shards)):
            raise ValueError("Unexpected method, seed or checkpoint world")
        backbone = {"dagsnet": None, "cnn-bigru": "cnn-bigru-attention"}.get(scenario, scenario)
        if not bert and cfg.get("model") != backbone:
            raise ValueError("Unexpected checkpoint backbone")
        sizes = train_sizes
        if sizes is None:
            with tempfile.TemporaryDirectory() as cache:
                sizes = Env._sizes(data_root, cache)
        if len(sizes) != N_CLIENTS or np.any(sizes <= 0) or sizes.sum() != 37_361_273:
            raise ValueError("Training row counts do not match official split")
        order = np.argsort(-sizes, kind="stable")
        names = ("priv_p", "priv_b") if method == "nilm" or mobihet else ("bank_p", "bank_b")
        for rank, shard in enumerate(shards):
            rank_cfg, make = cfg, None
            if hp.get("rank_widths"):
                from core.dagsnet import width
                rank_cfg = width(hp["rank_widths"][rank])
            if method == "v2x_htfl":
                if bert:
                    make = v2x.V2XNet
                else:
                    native = Layout(rank_cfg).make
                    make = {"tabm": v2x.TabMV2X, "sae": v2x.SAEV2X, None: v2x.V2XNet}.get(rank_cfg.get("model"))
                    make = make or v2x.projected_model(native)
            state = shard["method_state"]
            ids = np.sort(order[rank::len(shards)])
            yield ids, Layout(rank_cfg, make=make), rank_cfg, state[names[0]], state[names[1]], state, None


def auxiliary(method, view, cfg, state, indices, seed):
    from methods import v2x_htfl as v2x
    proto, present, etf = torch.empty(0), torch.empty(0, dtype=torch.bool), torch.empty(0)
    if view == "client_proto":
        if method == "tinyproto":
            if indices is None:
                proto, present = state["local"], state["has"]
            else:
                proto, present = state["local_proto"][indices], state["local_has"][indices]
        elif method in ("fedproto", "fedtgp", "v2x_htfl"):
            proto = state["proto"]
            present = torch.ones(CLASSES, dtype=torch.bool) if method == "fedtgp" else state["has"]
        else:
            raise ValueError(f"No prototype view for {method}")
    if method == "v2x_htfl":
        etf = v2x.etf(cfg["head_hidden"], seed + 11, "cpu")
    return proto, present, etf


def file_hash(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def verify_state_hashes(paths, expected, receipt):
    if receipt is None:
        if expected != [file_hash(path) for path in paths]:
            raise ValueError("Checkpoint SHA-256 mismatch")
        return
    receipt.parent.mkdir(parents=True, exist_ok=True)
    with receipt.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = json.loads(receipt.read_text()) if receipt.exists() else {}
        for path, sha256 in zip(paths, expected):
            path = path.resolve(strict=True)
            stat = path.stat()
            identity = [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
            checked = {"identity": identity, "sha256": sha256}
            if previous.get(str(path)) == checked:
                continue
            if file_hash(path) != sha256:
                raise ValueError(f"Checkpoint SHA-256 mismatch: {path}")
            fresh = path.stat()
            if (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != (
                fresh.st_dev, fresh.st_ino, fresh.st_size, fresh.st_mtime_ns, fresh.st_ctime_ns
            ):
                raise ValueError(f"Checkpoint changed while hashing: {path}")
            previous[str(path)] = checked
        temp = receipt.with_suffix(".tmp")
        temp.write_text(json.dumps(previous, indent=2) + "\n")
        os.replace(temp, receipt)


def stage_test(test, batch, device, *, fp32=False):
    from torch.nn import functional as F
    pad = (-len(test.Y)) % batch
    features, labels = torch.from_numpy(test.X), torch.from_numpy(test.Y)
    if fp32:
        features = features.float()
    return (F.pad(features, (0, 0, 0, pad)).to(device), F.pad(labels, (0, pad)).to(device))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scenario", required=True,
                    choices=("dagsnet", "bert", "tabm", "sae", "mlp", "cnn-bigru", "mixed-case1", "mixed-case2", "mixed-case3"))
    ap.add_argument("--method", required=True, choices=("apfed", "fedproto", "fedtgp", "nilm", "perfedskd",
                                                        "pfedes", "tinyproto", "v2x_htfl", "mobihet_gen", "mobihet_dtabl"))
    ap.add_argument("--view", required=True, choices=("client", "client_proto"))
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--ref", required=True, help="immutable owner/slug/version from the audited result")
    ap.add_argument("--round", type=int, default=50)
    ap.add_argument("--states", nargs="+", type=Path, required=True, help="checkpoint files in training-rank order")
    ap.add_argument("--sha256", nargs="+", required=True, help="verified hash of each input shard in rank order")
    ap.add_argument("--checkpoint-receipt", type=Path, help="reuse verified hashes of unchanged local files")
    ap.add_argument("--config", type=Path, help="original config.json for mixed")
    ap.add_argument("--root")
    ap.add_argument("--data-cache", type=Path)
    ap.add_argument("--dataset", default="odixe0502/veremi-nextgen-v4-scaled-per-vehicle")
    ap.add_argument("--backend", choices=("cpu", "cuda", "tpu", "xla"), default="cpu")
    ap.add_argument("--device-index", type=int, default=0)
    ap.add_argument("--compile-tpu", action="store_true")
    ap.add_argument("--compile", action="store_true", help="CUDA FP32 torch.compile of the predict tile (parity-checked)")
    ap.add_argument("--amp", action="store_true", help="CUDA FP16 autocast")
    ap.add_argument("--resident-test", action="store_true", help="keep the fp16 test split on this device")
    ap.add_argument("--resident-fp32", action="store_true", help="promote resident input once before evaluation")
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--group-size", type=int, default=2)
    ap.add_argument("--cpu-workers", type=int, default=1, help="concurrent CPU scoring workers on disjoint model groups")
    ap.add_argument("--model-range", nargs=2, type=int, default=(0, 5343), metavar=("FIRST_ID", "STOP_ID"))
    ap.add_argument("--probe-rows", type=int, default=0, help="reproducible sample for parity test only")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.compile_tpu and args.backend != "tpu":
        ap.error("--compile-tpu needs --backend tpu")
    if args.compile and args.backend != "cuda":
        ap.error("--compile is only for CUDA")
    if args.amp and args.backend != "cuda":
        ap.error("--amp is only for CUDA")
    if args.resident_fp32 and not args.resident_test:
        ap.error("--resident-fp32 requires --resident-test")
    if args.group_size < 1 or args.batch < 1 or args.probe_rows < 0:
        ap.error("batch/group-size must be positive, probe rows nonnegative")
    if args.cpu_workers < 1 or (args.cpu_workers > 1 and args.backend != "cpu"):
        ap.error("CPU workers must be positive and require the CPU backend")
    a, b = args.model_range
    if not 0 <= a < b <= 5343:
        ap.error("invalid global client ID range")
    if len(args.ref.split("/")) != 3 or not args.ref.rsplit("/", 1)[1].isdigit():
        ap.error("--ref must include numeric notebook version")
    if len(args.sha256) != len(args.states):
        ap.error("provide one SHA-256 per state shard")
    started = time.perf_counter()
    verify_state_hashes(args.states, args.sha256, args.checkpoint_receipt)
    checkpoint_seconds = time.perf_counter() - started
    if args.scenario == "bert":
        sys.path.insert(0, str(ROOT / "bert"))
    else:
        sys.path.insert(0, str(ROOT))
    from core import data, grouped, metrics

    device, sync = runtime(args.backend, args.device_index)
    if args.backend == "cuda":
        torch.cuda.init()
        torch.cuda.reset_peak_memory_stats(device)
    data_started = time.perf_counter()
    root = args.root or (None if args.data_cache else data.find_root())
    config = json.loads(args.config.read_text()) if args.config else None
    if args.scenario.startswith("mixed-") and config is None:
        ap.error("mixed needs original --config")
    cache_receipt, train_sizes = None, None
    if args.data_cache:
        from cache_client_eval import read_cache
        test, train_sizes, cache_receipt = read_cache(args.data_cache, args.dataset)
    else:
        test = data.load(root, "test")
    if len(test.Y) != TEST_ROWS or not np.array_equal(test.ids, np.arange(data.N_CLIENTS)):
        raise ValueError("Test split is not the official 5k split")
    if args.probe_rows:
        sample = np.sort(np.random.default_rng(314159).choice(TEST_ROWS, args.probe_rows, replace=False))
        test = data.Split(test.X[sample], test.Y[sample], None, None)
    from cache_client_eval import test_digest
    test_hash = (cache_receipt["test_sha256"] if cache_receipt and not args.probe_rows
                 else test_digest(test.X, test.Y))
    data_seconds = time.perf_counter() - data_started
    resident = None
    staging_started = time.perf_counter()
    if args.resident_test:
        resident = stage_test(test, args.batch, device, fp32=args.resident_fp32)
        sync()
    staging_seconds = time.perf_counter() - staging_started
    t0 = time.perf_counter()
    ids_seen, matrices = [], []
    for ids, layout, cfg, flat, buffers, state, indices in banks(
        args.states, config, root, args.scenario, args.method, args.round, args.seed, train_sizes
    ):
        if flat.shape != (len(ids), layout.P) or buffers.shape != (len(ids), layout.B):
            raise ValueError("Checkpoint bank shape does not match layout/client IDs")
        use = np.flatnonzero((ids >= a) & (ids < b))
        if not len(use):
            continue
        proto, present, etf = auxiliary(args.method, args.view, cfg, state, indices, args.seed)
        ids_taken = ids[use]
        def score_models(indices):
            return score(grouped, layout, cfg, args.method, args.view, ids=ids[indices], flat=flat, buffers=buffers,
                         test=test, proto=proto, present=present, etf=etf, group_size=args.group_size,
                         batch=args.batch, device=device, sync=sync, backend=args.backend,
                         compile_tpu=args.compile_tpu, bert=args.scenario == "bert", resident_test=resident,
                         amp=args.amp, model_indices=torch.from_numpy(indices), compile_cuda=args.compile)

        groups = (len(use) + args.group_size - 1) // args.group_size
        workers = min(args.cpu_workers, groups)
        if workers == 1:
            matrices.append(score_models(use))
        else:
            # Assign whole model groups to avoid multiplying padded tail models.
            boundaries = np.arange(1, workers) * groups // workers * args.group_size
            with ThreadPoolExecutor(max_workers=workers) as pool:
                matrices.extend(pool.map(score_models, np.split(use, boundaries)))
        ids_seen.extend(ids_taken.tolist())
    if sorted(ids_seen) != list(range(a, b)):
        raise ValueError("Missing or duplicate requested client model IDs")
    cms = np.concatenate(matrices)[np.argsort(ids_seen)]
    per_model = [metrics.ten(cm) for cm in cms]
    report = dict(ref=args.ref, scenario=args.scenario, method=args.method, view=args.view, seed=args.seed,
                  round=args.round, backend=args.backend, precision="amp_fp16" if args.amp else "fp32",
                  mode="probe" if args.probe_rows else "full_test",
                  test_sha256=test_hash, state_sha256=args.sha256, model_range=[a, b],
                  test_rows=len(test.Y), model_test_pairs=int(cms.sum()), seconds=time.perf_counter() - t0,
                  setup_seconds={"checkpoint_verify": checkpoint_seconds, "test_cache": data_seconds,
                                 "device_staging": staging_seconds},
                  tile={"models": args.group_size, "rows": args.batch, "resident_test": args.resident_test,
                        "resident_fp32": args.resident_fp32, "compiled": args.compile or args.compile_tpu},
                  pooled_metrics=metrics.ten(cms.sum(0)),
                  macro_model_mean={k: float(np.mean([m[k] for m in per_model])) for k in metrics.TEN})
    if args.backend == "cuda":
        report["peak_device_bytes"] = torch.cuda.max_memory_allocated(device)
    elif args.backend == "cpu":
        import resource

        report["cpu_threads"] = torch.get_num_threads()
        report["cpu_workers"] = args.cpu_workers
        report["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.with_suffix(".npz.tmp").open("wb") as handle:
        np.savez_compressed(handle, ids=np.arange(a, b), cms=cms)
    os.replace(args.out.with_suffix(".npz.tmp"), args.out.with_suffix(".npz"))
    args.out.with_suffix(".json.tmp").write_text(json.dumps(report, indent=2) + "\n")
    os.replace(args.out.with_suffix(".json.tmp"), args.out.with_suffix(".json"))
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
