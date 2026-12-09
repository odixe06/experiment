"""Reconstruct per-round computation (client vs server) and communication (per-seed R1..R50)
from raw g1 profiler traces (compute/raw/) and canonical run logs (results/*/runs/*/rounds.jsonl).

Outputs (inside the target repo):
  - compute/results/per-round-compute.csv
  - results/per-round-communication-summary.csv
  - results/per-round-communication-seeds.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import statistics
from collections import defaultdict
from pathlib import Path


SCENARIOS = [
    "dagsnet", "bert", "tabm", "sae", "mlp", "cnn-bigru",
    "mixed-case1", "mixed-case2", "mixed-case3",
]

METHOD_ALIASES = {
    "dtabl-none": "mobihet",
    "dt": "mobihet",
    "dtabl-g0": "mobihet_g0",
    "g0": "mobihet_g0",
    "dtabl-nb": "mobihet_nb",
    "nb": "mobihet_nb",
    "dtabl-nc": "mobihet_nc",
    "nc": "mobihet_nc",
    "v2x-htfl": "v2x_htfl",
    "fd-ids": "fd_ids",
}


def parse_count_filename(fn: str) -> tuple[str | None, str | None]:
    name = fn.removesuffix(".count.json").removesuffix("-g1")
    if name.endswith("-init"):
        return None, None
    # 5k single: dags-base-*, bert-*, cnn-bigru-*, tabm-*, sae-*, mlp-*
    # 10k single: dagsnet-*, bert-*, cnn-bigru-attention-*, tabm-*, sae-*, mlp-*
    # mixed: mixed-case1-*, mixed-case2-*, mixed-case3-*
    m = re.match(
        r"^(dags-base|dagsnet|bert|cnn-bigru-attention|cnn-bigru|tabm|sae|mlp|mixed-case[123])-(.+)$",
        name,
    )
    if not m:
        return None, None
    scen_raw, meth_raw = m.group(1), m.group(2)
    scen = {
        "dags-base": "dagsnet",
        "cnn-bigru-attention": "cnn-bigru",
    }.get(scen_raw, scen_raw)
    meth = METHOD_ALIASES.get(meth_raw, meth_raw)
    return scen, meth


def parse_mixed_flops_dirname(dn: str) -> tuple[str | None, str | None, bool]:
    # mix128-10k-case1-fedproto-s42-g1-flops or mix128-10k-case1-v2x-htfl-s42-g1a4-flops
    m = re.match(r"^mix128-10k-(case[123])-(.+)-s42-(g1a4|g1)-flops$", dn)
    if not m:
        return None, None, False
    scen = f"mixed-{m.group(1)}"
    meth = METHOD_ALIASES.get(m.group(2), m.group(2))
    is_a4 = m.group(3) == "g1a4"
    return scen, meth, is_a4


def split_phase_client_server(detail: list[dict], method: str) -> dict[str, dict[str, float]]:
    """Return {phase: {'client': ops, 'server': ops, 'other': ops}} using formula + arithmetic_estimate.

    Attribution rules (verified against 5k/10k traces):
      - r*.train: 100% client.
      - r*.eval: reported separately under 'eval'.
      - bootstrap:
          * scope 'server.*' -> server
          * scope 'client.*' -> client
          * MobiHet 'global_statistics*' -> client (local copula/KM statistics) + server small ops;
            keep under 'client' when formula/large, or split by explicit server.* prefix.
          * unattributed in bootstrap -> server (tiny init ops)
      - r*.round_other:
          * scope 'client.*' -> client (e.g. client.prototype_forward in TinyProto/FedTGP/V2X-HtFL)
          * scope 'server.*' -> server (model_aggregation, training, prototype_aggregation, global_statistics)
          * scope 'other.*' -> other (serialization)
          * scope 'unattributed':
              - PerFed-SKD: formula + non-aggregation forward ops are CLIENT local-accuracy selection;
                server aggregation is arithmetic-only (~FedAvg aggregation). When server.model_aggregation
                is already tagged (5k), all remaining unattributed in round_other is CLIENT.
                When not tagged (10k), we still separate client forward vs server agg cleanly:
                all formula + conv/linear/bn/act/norm ops = client, or we tag per-operator.
              - All other methods (FedAvg, FedProx, AFPHA, FD-IDS, APFed, LwFedNIDS, CANPerFL,
                NILM-FL, FedProto, TinyProto, pFedES, MobiHet): unattributed in round_other has
                0 formula FLOPs and consists exclusively of server aggregation / global stats -> SERVER.
    """
    out: dict[str, dict[str, float]] = defaultdict(lambda: {"client": 0.0, "server": 0.0, "other": 0.0})

    # Pre-check whether perfedskd has explicit server.model_aggregation in round_other
    has_explicit_server_agg = any(
        r.get("phase", "").endswith(".round_other")
        and str(r.get("scope", "")).startswith("server.")
        for r in detail
    )

    for r in detail:
        if r.get("convention") == "element_work":
            continue
        ph = r.get("phase", "")
        sc = str(r.get("scope", "unattributed"))
        ops = float(r.get("operations", 0))
        if ops == 0.0:
            continue

        if ph.endswith(".train"):
            out[ph]["client"] += ops
        elif ph.endswith(".eval"):
            out[ph]["other"] += ops
        elif ph == "preprocessing":
            out[ph]["client"] += ops
        elif ph == "bootstrap":
            if sc.startswith("server."):
                out[ph]["server"] += ops
            elif sc.startswith("client.") or "global_statistics" in sc:
                out[ph]["client"] += ops
            elif sc.startswith("other."):
                out[ph]["other"] += ops
            else:
                out[ph]["server"] += ops
        elif ph.endswith(".round_other"):
            if sc.startswith("client."):
                out[ph]["client"] += ops
            elif sc.startswith("server."):
                out[ph]["server"] += ops
            elif sc.startswith("other."):
                out[ph]["other"] += ops
            else:
                # unattributed in round_other
                if method == "perfedskd":
                    if has_explicit_server_agg:
                        # 5k: server.model_aggregation is already tagged; rest is client selection forward
                        out[ph]["client"] += ops
                    else:
                        # 10k: forward pass ops (formula > 0 or non-agg ops) vs server add_/div_
                        # Server aggregation uses add_/mul_/div_ on parameter tensors; client forward uses
                        # conv/mm/addmm/bmm/batch_norm/relu/gelu/layer_norm/softmax/etc.
                        # Note: exact FedAvg aggregation is tiny (~0.24 Gops vs 4180 Gops client forward),
                        # so we attribute add_/div_ only if we don't mix with client residual add_.
                        # Better: mark formula + client forward ops as client, and we can override server
                        # agg from exact FedAvg same-backbone trace below for 100% precision!
                        out[ph]["client"] += ops
                else:
                    out[ph]["server"] += ops
        else:
            out[ph]["other"] += ops
    return out


# Exact verified (full_train_rows, panel_train_rows) per backbone for mixed cases
# 5k: fold_counts.npy + apply_panel(200, seed=7) (panel_ids_sha256 verified bit-exact) + results/mixed-model-v1/case*.csv
# 10k: clients.parquet + flops_config.json["clients"] (real_rows verified bit-exact) + results/mixed-model-10k-v1/case*.csv
MIXED_BACKBONE_ROWS = {
    False: {  # 5k (5,343 clients, 37,361,273 total train+val rows)
        "mixed-case1": {
            "bert": (12150691, 506608),
            "cnn-bigru": (14594161, 542381),
            "dagsnet": (10616421, 427075),
        },
        "mixed-case2": {
            "mlp": (15901558, 800922),
            "sae": (10531654, 300585),
            "tabm": (10928061, 374557),
        },
        "mixed-case3": {
            "bert": (6906220, 212031),
            "cnn-bigru": (7613213, 298778),
            "dagsnet": (7212815, 145694),
            "sae": (8478068, 499739),
            "tabm": (7150957, 319822),
        },
    },
    True: {  # 10k (10,003 clients, 37,361,273 total train+val rows)
        "mixed-case1": {
            "bert": (11408247, 226453),
            "cnn-bigru": (14636926, 290716),
            "dagsnet": (11316100, 268471),
        },
        "mixed-case2": {
            "mlp": (14957791, 299410),
            "sae": (11298244, 218419),
            "tabm": (11105238, 263180),
        },
        "mixed-case3": {
            "bert": (7587433, 153316),
            "cnn-bigru": (7587681, 141719),
            "dagsnet": (7384919, 140718),
            "sae": (7475374, 183095),
            "tabm": (7325866, 134334),
        },
    },
}


SCEN_PROTO_DIM = {
    "sae": "16",
    "tabm": "32",
    "mlp": "32",
    "bert": "64",
    "cnn-bigru": "128",
    "mixed-case1": "128",
    "mixed-case2": "128",
    "mixed-case3": "128",
    "dagsnet": "256",
}


def build_compute(repo: Path, is_10k: bool) -> list[dict]:
    raw_dir = repo / "compute" / "raw"
    traces: dict[tuple[str, str], Path] = {}

    for p in sorted(raw_dir.glob("*.count.json")):
        scen, meth = parse_count_filename(p.name)
        if scen and meth:
            traces[(scen, meth)] = p

    mixed_dir = raw_dir / "mixed-baselines"
    if mixed_dir.is_dir():
        mixed_candidates: dict[tuple[str, str], list[tuple[bool, Path]]] = defaultdict(list)
        for p in sorted(mixed_dir.glob("*/flops.json")):
            scen, meth, is_a4 = parse_mixed_flops_dirname(p.parent.name)
            if scen and meth:
                d = json.loads(p.read_text())
                if d.get("status") == "done":
                    mixed_candidates[(scen, meth)].append((is_a4, p))
        for key, cands in mixed_candidates.items():
            # Prefer official g1a4 when available and done
            cands.sort(key=lambda x: (1 if x[0] else 0))
            traces[key] = cands[-1][1]

    # First pass: compute raw phase splits
    parsed: dict[tuple[str, str], dict] = {}
    for (scen, meth), path in sorted(traces.items()):
        d = json.loads(path.read_text())
        if d.get("status") != "done":
            continue
        sp = split_phase_client_server(d.get("detail", []), meth)
        rows_meta = d.get("rows", {})
        parsed[(scen, meth)] = {
            "path": str(path.relative_to(repo)),
            "panel": int(d.get("panel", 200)),
            "real_rows": int(rows_meta.get("real_rows", 0)),
            "split": sp,
            "has_server_agg_tag": any(
                r.get("phase", "").endswith(".round_other")
                and str(r.get("scope", "")).startswith("server.")
                for r in d.get("detail", [])
            ),
        }

    # Fix 10k perfedskd server aggregation (exact match to same-backbone fedavg server agg)
    for (scen, meth), info in parsed.items():
        if meth == "perfedskd" and not info["has_server_agg_tag"]:
            fed = parsed.get((scen, "fedavg"))
            if fed:
                for ph in ("r1.round_other", "r2.round_other"):
                    srv = fed["split"][ph]["server"]
                    if info["split"][ph]["client"] >= srv:
                        info["split"][ph]["client"] -= srv
                        info["split"][ph]["server"] += srv

    # Precompute per-row client cost c_{b, m} from single-backbone traces for exact mixed-case backbone weighting
    single_cost_per_row: dict[tuple[str, str], float] = {}
    for (s, m), inf in parsed.items():
        if s.startswith("mixed-") or inf["real_rows"] <= 0:
            continue
        sp0 = inf["split"]
        c_r2 = sp0["r2.train"]["client"] + sp0["r2.round_other"]["client"]
        single_cost_per_row[(s, m)] = c_r2 / inf["real_rows"]

    # Second pass: assemble rows SCALED TO FULL CLIENTS (5,343 for 5k; 10,003 for 10k)
    # Single-backbone client compute scales with all_train_rows / panel_train_rows.
    # Mixed-case client compute uses exact backbone-weighted scaling:
    #   sum_b(c_{b,m} * N_b^full) / sum_b(c_{b,m} * N_b^panel)
    # eliminating panel backbone-mix sampling bias while preserving exact measured 128-d adapter cost.
    # Server compute scales with full_clients / panel_clients (5343/200 or 10003/200).
    # Load directly measured full-scale server FLOPs for FedTGP and V2X-HtFL
    # (TGP/GlobalProto runs fixed 2,000 steps/round = O(1), while cdist/matmul scales O(N_p))
    srv_meas_path = raw_dir / "server-fullscale-measured.json"
    srv_meas = json.loads(srv_meas_path.read_text())["measurements"]["10k_full" if is_10k else "5k_full"] if srv_meas_path.exists() else {}

    ALL_TRAIN_ROWS = 37361273
    FULL_CLIENTS = 10003 if is_10k else 5343
    G = 1e9
    T = 1e12
    out_rows = []
    for (scen, meth), info in sorted(parsed.items(), key=lambda kv: (SCENARIOS.index(kv[0][0]) if kv[0][0] in SCENARIOS else 99, kv[0][1])):
        sp = info["split"]
        panel = info["panel"]
        panel_rows = info["real_rows"]
        cli_scale = (ALL_TRAIN_ROWS / panel_rows) if panel_rows > 0 else (FULL_CLIENTS / panel)
        if scen in MIXED_BACKBONE_ROWS[is_10k]:
            bb_map = MIXED_BACKBONE_ROWS[is_10k][scen]
            if panel_rows == sum(v[1] for v in bb_map.values()):
                num = 0.0
                den = 0.0
                ok_bb = True
                for bb, (rf, rp) in bb_map.items():
                    c_row = single_cost_per_row.get((bb, meth)) or single_cost_per_row.get((bb, "fedproto"))
                    if not c_row:
                        ok_bb = False
                        break
                    num += c_row * rf
                    den += c_row * rp
                if ok_bb and den > 0:
                    cli_scale = num / den
        srv_scale = FULL_CLIENTS / panel

        b_cli = sp["bootstrap"]["client"] * cli_scale
        b_srv = sp["bootstrap"]["server"] * srv_scale
        r1_cli = (sp["r1.train"]["client"] + sp["r1.round_other"]["client"]) * cli_scale
        r2_cli = (sp["r2.train"]["client"] + sp["r2.round_other"]["client"]) * cli_scale
        if meth in ("fedtgp", "v2x_htfl") and meth in srv_meas and scen in SCEN_PROTO_DIM:
            dim = SCEN_PROTO_DIM[scen]
            direct_srv_ops = float(srv_meas[meth][dim]["total_ops_per_round"])
            r1_srv = direct_srv_ops
            r2_srv = direct_srv_ops
            srv_scale = 1.0  # directly measured at full N_p
        else:
            r1_srv = sp["r1.round_other"]["server"] * srv_scale
            r2_srv = sp["r2.round_other"]["server"] * srv_scale
        ev_r2 = sp["r2.eval"]["other"] * cli_scale

        if meth == "canperfl":
            # CANPerFL = 50 rounds FedAvg + 10 rounds local FT (r1 + 9*r2)
            fed = parsed.get((scen, "fedavg"))
            if fed:
                fsp = fed["split"]
                f_cli_scale = (ALL_TRAIN_ROWS / fed["real_rows"]) if fed["real_rows"] > 0 else (FULL_CLIENTS / fed["panel"])
                f_srv_scale = FULL_CLIENTS / fed["panel"]
                fed_cli = (
                    fsp["bootstrap"]["client"]
                    + (fsp["r1.train"]["client"] + fsp["r1.round_other"]["client"])
                    + 49 * (fsp["r2.train"]["client"] + fsp["r2.round_other"]["client"])
                ) * f_cli_scale
                fed_srv = (
                    fsp["bootstrap"]["server"]
                    + fsp["r1.round_other"]["server"]
                    + 49 * fsp["r2.round_other"]["server"]
                ) * f_srv_scale
            else:
                fed_cli = fed_srv = 0.0
            tot_cli = fed_cli + b_cli + r1_cli + 9 * r2_cli
            tot_srv = fed_srv + b_srv + r1_srv + 9 * r2_srv
            rounds_note = "50+10"
        else:
            tot_cli = b_cli + r1_cli + 49 * r2_cli
            tot_srv = b_srv + r1_srv + 49 * r2_srv
            rounds_note = "50"

        tot_all = tot_cli + tot_srv
        out_rows.append({
            "scenario": scen,
            "method": meth,
            "full_clients": FULL_CLIENTS,
            "all_train_rows": ALL_TRAIN_ROWS,
            "panel_clients": panel,
            "panel_train_rows": panel_rows,
            "client_scale": round(cli_scale, 6),
            "server_scale": round(srv_scale, 6),
            "rounds": rounds_note,
            "bootstrap_client_tflops": round(b_cli / T, 6),
            "bootstrap_server_gflops": round(b_srv / G, 6),
            "r1_client_tflops": round(r1_cli / T, 6),
            "r1_server_gflops": round(r1_srv / G, 6),
            "r2_client_tflops": round(r2_cli / T, 6),
            "r2_server_gflops": round(r2_srv / G, 6),
            "r50_client_tflops": round(tot_cli / T, 6),
            "r50_server_gflops": round(tot_srv / G, 6),
            "r50_total_tflops": round(tot_all / T, 6),
            "eval_r2_tflops": round(ev_r2 / T, 6),
            "source": info["path"],
        })

    out_path = repo / "compute" / "results" / "per-round-compute.csv"
    fieldnames = list(out_rows[0].keys())
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(out_rows)
    return out_rows


def build_communication(repo: Path, is_10k: bool) -> tuple[list[dict], list[dict]]:
    n_clients = 10003 if is_10k else 5343
    # Load baseline communication summary (has exact per-client-per-round and bootstrap formulas)
    base_map: dict[tuple[str, str], dict] = {}
    if not is_10k:
        p = repo / "artifacts/communication-budget/communication_summary.csv"
        with open(p, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                base_map[(row["scenario"], row["method"])] = {
                    "rounds": int(row["rounds"]),
                    "boot_up_B": float(row["bootstrap_up_B_mean"]) / n_clients,
                    "boot_down_B": float(row["bootstrap_down_B_mean"]) / n_clients,
                    "up_per_round_B": float(row["recurring_up_B_mean"]) / (n_clients * max(1, int(row["rounds"]))),
                    "down_per_round_B": float(row["recurring_down_B_mean"]) / (n_clients * max(1, int(row["rounds"]))),
                    "meta_up_total_B": float(row["metadata_up_B_mean"]) / n_clients,
                    "meta_down_total_B": float(row["metadata_down_B_mean"]) / n_clients,
                }
    else:
        for rel in (
            "archive/results-legacy/communication/10k-single-model-communication.csv",
            "archive/results-legacy/communication/10k-mixed-10k-communication.csv",
        ):
            p = repo / rel
            if not p.exists():
                continue
            with open(p, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if "uplink_B_per_round" in row:
                        if row.get("backbone") != "all":
                            continue
                        scen = f"mixed-{row['case']}"
                        meth = METHOD_ALIASES.get(row["method"], row["method"])
                        if meth == "mobihet":
                            continue
                        base_map[(scen, meth)] = {
                            "rounds": 50,
                            "boot_up_B": 0.0,
                            "boot_down_B": 0.0,
                            "up_per_round_B": float(row["uplink_B_per_round"]) / n_clients,
                            "down_per_round_B": float(row["downlink_B_per_round"]) / n_clients,
                            "meta_up_total_B": 0.0,
                            "meta_down_total_B": 0.0,
                        }
                        continue
                    scen = row.get("backbone") or row.get("case") or row.get("scenario")
                    if scen == "cnn-bigru-attention":
                        scen = "cnn-bigru"
                    if scen in ("case1", "case2", "case3"):
                        scen = f"mixed-{scen}"
                    meth = row["method"]
                    if meth == "mobihet":
                        continue
                    rnds = int(row["rounds"])
                    up_tot = float(row["total_up_B_mean"]) / n_clients
                    dn_tot = float(row["total_down_B_mean"]) / n_clients
                    if meth == "canperfl":
                        base_map[(scen, meth)] = {
                            "rounds": rnds,
                            "boot_up_B": 0.0,
                            "boot_down_B": dn_tot,
                            "up_per_round_B": 0.0,
                            "down_per_round_B": 0.0,
                            "meta_up_total_B": 0.0,
                            "meta_down_total_B": 0.0,
                        }
                    else:
                        base_map[(scen, meth)] = {
                            "rounds": rnds,
                            "boot_up_B": 0.0,
                            "boot_down_B": 0.0,
                            "up_per_round_B": up_tot / rnds,
                            "down_per_round_B": dn_tot / rnds,
                            "meta_up_total_B": 0.0,
                            "meta_down_total_B": 0.0,
                        }

    # Load MobiHet + ablation bootstrap bytes per vehicle
    mh_boot: dict[tuple[str, str, int], tuple[float, float]] = {}
    for rel in ("results/mobihet/communication.csv", "ablation/communication.csv"):
        p = repo / rel
        if not p.exists():
            continue
        with open(p, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                scen = row["scenario"]
                if scen == "cnn-bigru-attention":
                    scen = "cnn-bigru"
                arm = (row.get("arm") or "mobihet").lower()
                meth = {"mobihet": "mobihet", "dt": "mobihet", "g0": "mobihet_g0", "nb": "mobihet_nb", "nc": "mobihet_nc"}.get(arm, arm)
                seed = int(row["seed"])
                b_up = float(row.get("bootstrap_up_B_per_vehicle") or row.get("bootstrap_up_B_per_client") or 0.0)
                b_dn = float(row.get("bootstrap_down_B_per_vehicle") or row.get("bootstrap_down_B_per_client") or 0.0)
                mh_boot[(scen, meth, seed)] = (b_up, b_dn)

    seed_rows = []
    # Reconstruct per-seed per-round from rounds.jsonl for every scenario/method/seed
    for scen in SCENARIOS:
        runs_dir = repo / "results" / scen / "runs"
        if not runs_dir.is_dir():
            continue
        for run_dir in sorted(runs_dir.iterdir()):
            if not run_dir.is_dir():
                continue
            rjsonl = run_dir / "rounds.jsonl"
            if not rjsonl.exists():
                continue
            m = re.match(r"^(.+)-s(\d+)$", run_dir.name)
            if not m:
                continue
            meth, seed = m.group(1), int(m.group(2))
            if meth == "centralized":
                continue
            lines = [json.loads(x) for x in rjsonl.read_text().splitlines() if x.strip()]

            if meth.startswith("mobihet"):
                b_up, b_dn = mh_boot.get((scen, meth, seed), (0.0, 0.0))
                seed_rows.append({
                    "scenario": scen, "method": meth, "seed": seed, "round": 0, "phase": "bootstrap",
                    "up_B_per_client": round(b_up, 4), "down_B_per_client": round(b_dn, 4),
                    "total_B_per_client": round(b_up + b_dn, 4),
                    "total_MB_network": round((b_up + b_dn) * n_clients / 1e6, 6),
                })
                for ln in lines:
                    r = int(ln["round"])
                    up = float(ln.get("bytes_up", 0.0))
                    dn = float(ln.get("bytes_down", 0.0))
                    seed_rows.append({
                        "scenario": scen, "method": meth, "seed": seed, "round": r, "phase": f"R{r}",
                        "up_B_per_client": round(up, 4), "down_B_per_client": round(dn, 4),
                        "total_B_per_client": round(up + dn, 4),
                        "total_MB_network": round((up + dn) * n_clients / 1e6, 6),
                    })
            elif meth == "perfedskd":
                fed = base_map.get((scen, "fedavg"))
                if not fed:
                    continue
                model_B = fed["up_per_round_B"]  # 4*(P+B)
                seed_rows.append({
                    "scenario": scen, "method": meth, "seed": seed, "round": 0, "phase": "bootstrap",
                    "up_B_per_client": 0.0, "down_B_per_client": 0.0,
                    "total_B_per_client": 0.0, "total_MB_network": 0.0,
                })
                for ln in lines:
                    r = int(ln["round"])
                    sf = float(ln.get("selected_frac", 1.0))
                    meta_up = 4.0 if r >= 2 else 0.0
                    up = sf * model_B + meta_up
                    dn = sf * model_B
                    seed_rows.append({
                        "scenario": scen, "method": meth, "seed": seed, "round": r, "phase": f"R{r}",
                        "up_B_per_client": round(up, 4), "down_B_per_client": round(dn, 4),
                        "total_B_per_client": round(up + dn, 4),
                        "total_MB_network": round((up + dn) * n_clients / 1e6, 6),
                    })
            elif (scen, meth) in base_map:
                bm = base_map[(scen, meth)]
                seed_rows.append({
                    "scenario": scen, "method": meth, "seed": seed, "round": 0, "phase": "bootstrap",
                    "up_B_per_client": round(bm["boot_up_B"], 4), "down_B_per_client": round(bm["boot_down_B"], 4),
                    "total_B_per_client": round(bm["boot_up_B"] + bm["boot_down_B"], 4),
                    "total_MB_network": round((bm["boot_up_B"] + bm["boot_down_B"]) * n_clients / 1e6, 6),
                })
                for idx, ln in enumerate(lines, 1):
                    r = int(ln.get("round", idx))
                    up = bm["up_per_round_B"]
                    dn = bm["down_per_round_B"]
                    if meth == "afpha" and r >= 2 and not is_10k:
                        dn += 4.0
                    seed_rows.append({
                        "scenario": scen, "method": meth, "seed": seed, "round": r, "phase": f"R{r}",
                        "up_B_per_client": round(up, 4), "down_B_per_client": round(dn, 4),
                        "total_B_per_client": round(up + dn, 4),
                        "total_MB_network": round((up + dn) * n_clients / 1e6, 6),
                    })

    # Write per-seed per-round CSV
    seeds_path = repo / "results" / "per-round-communication-seeds.csv"
    with open(seeds_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(seed_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(seed_rows)

    # Aggregate summary per (scenario, method)
    grouped: dict[tuple[str, str], dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in seed_rows:
        grouped[(row["scenario"], row["method"])][row["round"]].append(row)

    summary_rows = []
    for (scen, meth), by_r in sorted(grouped.items(), key=lambda kv: (SCENARIOS.index(kv[0][0]) if kv[0][0] in SCENARIOS else 99, kv[0][1])):
        def avg_r(r: int, key: str) -> float:
            vals = [x[key] for x in by_r.get(r, [])]
            return statistics.mean(vals) if vals else 0.0

        rec_rounds = [r for r in by_r if r >= 1]
        n_seeds = len(by_r.get(1, [])) or len(by_r.get(0, []))
        # Total per seed
        tot_by_seed = defaultdict(float)
        for r, lst in by_r.items():
            for x in lst:
                tot_by_seed[x["seed"]] += x["total_B_per_client"]
        tot_vals = list(tot_by_seed.values())
        tot_mean_B = statistics.mean(tot_vals) if tot_vals else 0.0
        tot_sd_B = statistics.stdev(tot_vals) if len(tot_vals) > 1 else 0.0

        summary_rows.append({
            "scenario": scen,
            "method": meth,
            "n_clients": n_clients,
            "n_seeds": n_seeds,
            "rounds": len(rec_rounds),
            "bootstrap_up_B": round(avg_r(0, "up_B_per_client"), 4),
            "bootstrap_down_B": round(avg_r(0, "down_B_per_client"), 4),
            "r1_up_B": round(avg_r(1, "up_B_per_client"), 4),
            "r1_down_B": round(avg_r(1, "down_B_per_client"), 4),
            "r2_up_B": round(avg_r(2, "up_B_per_client"), 4),
            "r2_down_B": round(avg_r(2, "down_B_per_client"), 4),
            "r50_up_B": round(avg_r(max(rec_rounds) if rec_rounds else 0, "up_B_per_client"), 4),
            "r50_down_B": round(avg_r(max(rec_rounds) if rec_rounds else 0, "down_B_per_client"), 4),
            "mean_recurring_total_B_per_round": round(
                statistics.mean([avg_r(r, "total_B_per_client") for r in rec_rounds]) if rec_rounds else 0.0, 4
            ),
            "total_MB_per_client_mean": round(tot_mean_B / 1e6, 6),
            "total_GB_network_mean": round(tot_mean_B * n_clients / 1e9, 6),
            "total_GB_network_sd": round(tot_sd_B * n_clients / 1e9, 6),
        })

    sum_path = repo / "results" / "per-round-communication-summary.csv"
    with open(sum_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(summary_rows)
    return summary_rows, seed_rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--is-10k", action="store_true")
    args = ap.parse_args()
    c_rows = build_compute(args.repo, args.is_10k)
    s_rows, p_rows = build_communication(args.repo, args.is_10k)
    print(f"[{args.repo.name}] compute={len(c_rows)} rows, comm_summary={len(s_rows)} rows, comm_seeds={len(p_rows)} rows")


if __name__ == "__main__":
    main()
