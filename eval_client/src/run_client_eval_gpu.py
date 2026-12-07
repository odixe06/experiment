"""Resume a complete client-model evaluation by assigning disjoint ID ranges to GPUs."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
MODELS = 5343
ROWS = 9347679


def completed(prefix, args, start, stop):
    report = prefix.with_suffix(".json")
    counts = prefix.with_suffix(".npz")
    if not report.is_file() or not counts.is_file():
        return False
    row = json.loads(report.read_text())
    if (row["ref"], row["scenario"], row["method"], row["view"], row["seed"], row["round"], row["state_sha256"],
        row["model_range"], row["test_rows"], row["precision"], row["mode"]) != (
        args.ref, args.scenario, args.method, args.view, args.seed, 50, args.sha256,
        [start, stop], ROWS, "fp32", "full_test"
    ):
        raise ValueError(f"Existing shard identity does not match: {report}")
    receipt = json.loads((args.data_cache / "receipt.json").read_text())
    support = np.array(receipt["support"])
    if row["test_sha256"] != receipt["test_sha256"]:
        raise ValueError(f"Existing shard is from a different test cache: {report}")
    with np.load(counts) as data:
        ids, cms = data["ids"], data["cms"]
        if (not np.array_equal(ids, np.arange(start, stop)) or cms.shape != (stop-start, 16, 16)
                or not np.issubdtype(cms.dtype, np.integer) or np.any(cms < 0)
                or not np.all(cms.sum(-1) == support)):
            raise ValueError(f"Existing shard confusion matrix failed checks: {counts}")
    return True


def run_shard(args, device, prefix, start, stop, group_size, batch, resident_fp32):
    command = [sys.executable, str(HERE/"eval_client_models.py"), "--scenario", args.scenario,
               "--method", args.method, "--view", args.view, "--seed", str(args.seed), "--ref", args.ref,
               "--states", *map(str,args.states), "--sha256", *args.sha256, "--backend", args.backend,
               "--data-cache", str(args.data_cache), "--checkpoint-receipt", str(args.out/"verified-states.json"),
               "--resident-test", "--group-size", str(group_size), "--batch", str(batch),
               "--model-range", str(start), str(stop), "--out", str(prefix)]
    if resident_fp32:
        command.append("--resident-fp32")
    if args.compile:
        command.append("--compile")
    if args.config:
        command.extend(("--config", str(args.config)))
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(device), OMP_NUM_THREADS="2")
    if args.backend == "xla":       # one process per TPU chip (Cloud TPU multi-process recipe), chip = device index
        env.pop("CUDA_VISIBLE_DEVICES")
        env.update(PJRT_DEVICE="TPU", TPU_VISIBLE_CHIPS=str(device), TPU_CHIPS_PER_PROCESS_BOUNDS="1,1,1",
                   TPU_PROCESS_BOUNDS="1,1,1", TPU_PROCESS_PORT=str(8476 + device), CLOUD_TPU_TASK_ID="0")
    log = prefix.with_suffix(".log")
    with log.open("ab") as stream:
        offset = stream.tell()
        result = subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        with log.open("rb") as stream:
            stream.seek(offset)
            failure = stream.read()
        if (b"CUDA out of memory" in failure or b"torch.OutOfMemoryError" in failure
                or b"RESOURCE_EXHAUSTED" in failure):
            print("GPU_TILE_OOM", device, start, group_size, batch, flush=True)
            return False
        result.check_returncode()
    if not completed(prefix,args,start,stop):
        raise RuntimeError(f"Missing result for model IDs {start}–{stop}")
    row = json.loads(prefix.with_suffix(".json").read_text())
    print("GPU_SHARD_VERIFIED", device, start, stop, row["seconds"], flush=True)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("scenario", "method", "view", "ref"):
        ap.add_argument("--"+name, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--states", type=Path, nargs="+", required=True)
    ap.add_argument("--sha256", nargs="+", required=True)
    ap.add_argument("--config", type=Path)
    ap.add_argument("--data-cache", type=Path, required=True)
    ap.add_argument("--devices", nargs="+", type=int, required=True, help="CUDA GPU or TPU chip indices")
    ap.add_argument("--backend", choices=("cuda", "xla"), default="cuda")
    ap.add_argument("--compile", action="store_true", help="CUDA: torch.compile the FP32 predict tile")
    ap.add_argument("--group-size", type=int, default=8)
    ap.add_argument("--batch", type=int, default=4096)
    ap.add_argument("--resident-fp32", action="store_true")
    ap.add_argument("--shard-size", type=int, default=256)
    ap.add_argument("--max-seconds", type=int, default=0)
    ap.add_argument("--only-shards", type=int, nargs="+", help="continuation: score only shards starting at these IDs; "
                    "the rest were committed by an earlier exact session and are joined by the collector")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if min(args.group_size,args.batch,args.shard_size) < 1 or len(set(args.devices)) != len(args.devices):
        ap.error("Positive sizes and distinct GPU indices required")
    if args.compile and args.backend != "cuda":
        ap.error("--compile is only for CUDA")
    args.out.mkdir(parents=True,exist_ok=True)
    started = time.monotonic()
    pending, shards = [], []
    for start in range(0,MODELS,args.shard_size):
        stop = min(start+args.shard_size,MODELS)
        prefix = args.out/f"clients-{start:04d}-{stop:04d}"
        shards.append(prefix)
        if not completed(prefix,args,start,stop) and (args.only_shards is None or start in args.only_shards):
            pending.append((prefix,start,stop))

    def worker(device, work):
        previous, group_size, batch = 0, args.group_size, args.batch
        resident_fp32 = args.resident_fp32
        for prefix,start,stop in work:
            if args.max_seconds and time.monotonic()-started+max(120,1.25*previous) >= args.max_seconds:
                print("GPU_BUDGET_PAUSE",device,start,flush=True)
                break
            begin=time.monotonic()
            while not run_shard(args, device, prefix, start, stop, group_size, batch, resident_fp32):
                if resident_fp32:
                    resident_fp32 = False
                elif group_size > 1:
                    group_size = max(1, group_size // 2)
                elif batch > 1:
                    batch = max(1, batch // 2)
                else:
                    raise RuntimeError(f"GPU {device} cannot score a tile of one model and one row")
            previous=time.monotonic()-begin

    with concurrent.futures.ThreadPoolExecutor(len(args.devices)) as pool:
        futures=[pool.submit(worker,device,pending[i::len(args.devices)]) for i,device in enumerate(args.devices)]
        for future in futures:
            future.result()

    reports=[prefix.with_suffix(".json") for prefix in shards if prefix.with_suffix(".json").is_file()]
    if args.only_shards is not None or len(reports) != len(shards):
        print("GPU_EVAL_PARTIAL",len(reports),len(shards),flush=True)
        return
    subprocess.run([sys.executable,str(HERE/"audit_client_eval.py"),"join",
                    "--reports",*map(str,reports),"--out",str(args.out/"joined.json")],check=True)
    print("GPU_FULL_CLIENT_EVAL_VERIFIED",flush=True)


if __name__=="__main__":
    main()
