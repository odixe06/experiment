"""Find fast GPU model/row tiles on an official R50 checkpoint and real test rows."""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import torch

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT/"scripts"))
from eval_client_models import auxiliary, file_hash, make_predict, runtime, score, stage_test


def candidate(text):
    g, b = (int(x) for x in text.lower().split("x", 1))
    if g < 1 or b < 1:
        raise argparse.ArgumentTypeError("positive GxB required")
    return g, b


def run(args):
    if args.scenario == "bert":
        sys.path.insert(0, str(ROOT/"bert"))
    else:
        sys.path.insert(0, str(ROOT))
    from cache_client_eval import read_cache
    from core import data, grouped
    from core.flat import Layout

    if file_hash(args.state) != args.sha256:
        raise ValueError("Checkpoint hash mismatch")
    shard = torch.load(args.state, map_location="cpu", weights_only=True, mmap=True)
    if (shard["round"], shard["method"], shard["hp"]["seed"]) != (50, args.method, args.seed):
        raise ValueError("Expected matching official R50 rank-0 state")
    cfg = shard["cfg"]
    if args.method == "v2x_htfl":
        from methods import v2x_htfl as v2x
        if args.scenario == "bert":
            layout = Layout(cfg, make=v2x.V2XNet)
        else:
            native = Layout(cfg).make
            make = {None: v2x.V2XNet, "tabm": v2x.TabMV2X, "sae": v2x.SAEV2X}.get(cfg.get("model"))
            layout = Layout(cfg, make=make or v2x.projected_model(native))
    else:
        layout = Layout(cfg)
    state = shard["method_state"]
    pkey, bkey = ("priv_p", "priv_b") if args.method in ("nilm", "mobihet_gen", "mobihet_dtabl") else ("bank_p", "bank_b")
    bank, buffers = state[pkey], state[bkey]
    rng = np.random.default_rng(1009)
    model_ids = np.sort(rng.choice(len(bank), args.models, replace=False))
    p, b = bank[model_ids], buffers[model_ids]
    proto, present, etf = auxiliary(args.method, args.view, cfg, state, None, args.seed)
    if args.method == "tinyproto" and args.view == "client_proto":
        proto, present = proto[model_ids], present[model_ids]
    fp32 = args.resident_fp32
    official, _, receipt = read_cache(args.data_cache, args.dataset)
    rows = np.sort(rng.choice(len(official.Y), args.rows, replace=False))
    test = data.Split(official.X[rows], official.Y[rows], None, None)
    device, sync = runtime("cuda", args.device)
    torch.set_num_threads(2)
    reserve = args.reserve_mib << 20
    storage_per_row = 77 * (4 if fp32 else 2) + 1
    delta = (len(official.Y) - args.rows) * storage_per_row
    budget, total = torch.cuda.mem_get_info(device)
    if budget < delta + reserve:
        raise RuntimeError("Insufficient headroom for the full resident test")
    held = torch.empty(delta, device=device, dtype=torch.uint8)
    predict = make_predict(grouped, layout, cfg, args.method, args.view, bert=args.scenario=="bert")

    def predictions(g, batch):
        n = min(257, len(test.Y), batch)
        indices = torch.arange(g) % len(model_ids)
        tile = torch.zeros((batch, 77), dtype=torch.float32, device=device)
        tile[:n] = torch.from_numpy(test.X[:n]).to(device)
        local_proto = proto[indices] if args.method=="tinyproto" and args.view=="client_proto" else proto
        local_present = present[indices] if args.method=="tinyproto" and args.view=="client_proto" else present
        output = predict(p[indices].to(device), b[indices].to(device), tile, local_proto.to(device),
                         local_present.to(device), etf.to(device))
        return output[0, :n].cpu().numpy()

    def matrices(g, batch):
        resident = stage_test(test, batch, device, fp32=fp32)
        sync()
        start = time.perf_counter()
        cm = score(grouped, layout, cfg, args.method, args.view, ids=model_ids, flat=p, buffers=b,
                   test=test, proto=proto, present=present, etf=etf, group_size=g, batch=batch,
                   device=device, sync=sync, backend="cuda", resident_test=resident, bert=args.scenario=="bert")
        return cm, time.perf_counter()-start

    reference, _ = matrices(*args.reference_tile)
    ref_pred = predictions(*args.reference_tile)
    results = []
    for group, batch in args.tiles:
        if group > len(model_ids):
            raise ValueError(f"Pilot needs at least {group} trained model rows")
        torch.cuda.empty_cache()
        free, _ = torch.cuda.mem_get_info(device)
        base = torch.cuda.memory_allocated(device)
        torch.cuda.reset_peak_memory_stats(device)
        row = dict(group=group,batch=batch)
        try:
            warm, _ = matrices(group,batch)
            got, elapsed = matrices(group,batch)
            pred = predictions(group,batch)
            extra = torch.cuda.max_memory_allocated(device)-base
            headroom = free-extra
            overlap = min(len(pred), len(ref_pred))
            changed_predictions = int(np.count_nonzero(pred[:overlap] != ref_pred[:overlap]))
            changed_cells = int(np.count_nonzero(reference != got))
            exact = np.array_equal(reference, warm) and changed_cells == 0 and changed_predictions == 0
            row.update(exact=bool(exact), usable=headroom>=reserve and bool(exact),
                       differing_sample_predictions=changed_predictions, differing_cm_cells=changed_cells,
                       pairs_per_second=len(model_ids)*len(test.Y)/elapsed,
                       peak_allocated_bytes=torch.cuda.max_memory_allocated(device), remaining_bytes=headroom)
        except torch.OutOfMemoryError:
            row.update(usable=False,error="OOM")
        results.append(row)
        print(json.dumps(row),flush=True)
    del held
    good = [r for r in results if r["usable"]]
    top = max((r["pairs_per_second"] for r in good), default=0)
    winner = max((r for r in good if r["pairs_per_second"] >= 0.97*top),
                 key=lambda r:(r["group"],r["pairs_per_second"]), default=None)
    return dict(device=torch.cuda.get_device_name(device),device_bytes=total,cache_sha256=receipt["test_sha256"],
                state_sha256=args.sha256,method=args.method,view=args.view,resident_fp32=fp32,
                tested_models=len(model_ids),test_rows=len(test.Y),reference_tile=args.reference_tile,
                winner=winner,results=results)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--state",type=Path,required=True)
    ap.add_argument("--sha256",required=True)
    ap.add_argument("--scenario",required=True)
    ap.add_argument("--method",required=True)
    ap.add_argument("--view",choices=("client","client_proto"),required=True)
    ap.add_argument("--seed",type=int,required=True)
    ap.add_argument("--data-cache",type=Path,required=True)
    ap.add_argument("--dataset",default="odixe0502/veremi-nextgen-v4-scaled-per-vehicle")
    ap.add_argument("--tiles",type=candidate,nargs="+",
                    default=[(8,4096),(16,4096),(32,4096),(64,4096),(128,4096),(256,4096),
                             (32,8192),(64,8192),(128,8192),(32,16384),(64,16384)])
    ap.add_argument("--models",type=int,default=256)
    ap.add_argument("--rows",type=int,default=32771)
    ap.add_argument("--reference-tile",type=candidate,default=(8,4096))
    ap.add_argument("--device",type=int,default=0)
    ap.add_argument("--reserve-mib",type=int,default=512)
    ap.add_argument("--resident-fp32",action="store_true")
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    with torch.no_grad():
        report=run(args)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+"\n")
    if report["winner"] is None:
        sys.exit("No measured tile passed the headroom and equivalence gates")
    print("GPU_TILE_SWEEP_VERIFIED",flush=True)
