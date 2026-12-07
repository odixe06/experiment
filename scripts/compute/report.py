"""FLOP tables for every scenario -> experiments/<scenario>/compute.csv + the generated block of docs/research/compute.md.

    python scripts/compute/report.py [COUNT_DIR ...]
    (default: ../mobihet/runs/total-compute-20261119 for DAGSNet/FeatureBERT, runs/compute-20261120 for the rest)

Ops = mm FLOPs + one op per element of every other aten op (scripts/compute/op_counter.py), forward + backward, eager count run,
panel 200 vehicles, round 2 = steady state. Total FL = bootstrap + 50 x (train + round_other); eval reported apart.
CANPerFL = FedAvg 50-round total + its bootstrap + 10 x (train + round_other) of the fine-tuning epochs.
FeatureBERT legacy counts at group_rows 2048 are rescaled to the 4096 engine's executed rows from the time run.
G1 uses formula FLOPs plus arithmetic estimates, bootstrap + R1 + 49 × R2, with evaluation separate.
"""
import csv
import json
import re
import sys
from pathlib import Path

from report_detail import trace as audited_trace

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "runs/compute-legacy/20261119"
LOCAL = ROOT / "runs/compute-20261120"
DIRS = [Path(p).resolve() for p in sys.argv[1:]] or [LEGACY, LOCAL, *sorted(LOCAL.glob("kaggle/*/compute"))]
SPEC = json.loads((ROOT / "experiments/scenarios.json").read_text())
T = 1e12


def scen_method(name):
    # MobiHet (24/11/2026) = L4 without LA: traces <prefix>-mobihet. The L4 traces (dags-mh-l4, bert-mh-l4, *-mobihet_l4) are
    # archived (../mobihet/archive/l4-la-20261124/) and skipped here.
    if name.endswith("-mobihet_l4") or name.startswith("bert-mh") or name.startswith("dags-mh") or name == "dags-fedavg" or name.endswith("-init"):
        return None, None
    name = name.removesuffix("-g1")   # 06/12: mixed recount, 1 client per group (no padding), runs/compute-mixed-g1-dec04
    m = re.match(r"(dags-base|bert|tabm|sae|mlp|cnn-bigru|mixed-case[123])-(.+)$", name)
    if not m:
        return None, None
    return {"dags-base": "dagsnet"}.get(m.group(1), m.group(1)), m.group(2)


def phases(c):
    out = {}
    for r in c["ops"]:
        if r["phase"].startswith("r1."):
            continue
        ph = r["phase"].split(".")[-1] if r["phase"].startswith("r2.") or r["phase"] == "bootstrap" else None
        k = out.setdefault(ph, 0.0)
        out[ph] = k + r["mm_flops"] + r["other_ops"]
    return out


rows = {}
g1_panels = {}
for d in DIRS:
    for p in sorted(d.glob("*.count.json")):
        name = p.name.removesuffix(".count.json")
        scen, m = scen_method(name)
        if scen is None or m not in SPEC["methods"]:
            continue
        g1 = name.endswith("-g1")
        c = json.loads(p.read_text())
        r = dict(method=m, status=c.get("status"), source=str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p), g1=g1)
        if c.get("status") == "done":
            ph = phases(c)
            r2 = c["rows"].get("r2.train", {})
            t = json.loads((d / f"{name}.time.json").read_text()) if (d / f"{name}.time.json").exists() else {}
            tr2 = (t.get("rows") or {}).get("r2.train", {})
            scale = tr2["executed"] / r2["executed"] if tr2.get("executed") and r2.get("executed") else 1.0
            r.update(bootstrap=ph.get("bootstrap", 0.0), train=ph.get("train", 0.0) * scale, other=ph.get("round_other", 0.0),
                     eval=ph.get("eval", 0.0), real_rows=c["rows"]["real_rows"], executed_rows=round((r2.get("executed") or 0) * scale),
                     useful_rows=int(r2.get("useful") or 0), train_scale=scale)
            if g1:
                _, counts = audited_trace(p)
                g1_panels.setdefault(scen, set()).add(c["rows"]["panel_ids_sha256"])
                cost = {}
                for (phase, _, convention), n in counts.items():
                    if convention != "element_work":
                        cost[phase] = cost.get(phase, 0) + n
                r.update(bootstrap=cost.get("bootstrap", 0), train=cost.get("r2.train", 0),
                         other=cost.get("r2.round_other", 0), eval=cost.get("r2.eval", 0),
                         r1=cost.get("r1.train", 0) + cost.get("r1.round_other", 0),
                         executed_rows=r2["executed"], train_scale=1)
        previous = rows.setdefault(scen, {}).get(m)
        if not previous or (r["status"] == "done" and (g1 or not previous["g1"])) or previous["status"] != "done":
            rows[scen][m] = r


def projected_cost(row, rounds):
    steady = row["train"] + row["other"]
    if row["g1"]:
        return row["bootstrap"] + row["r1"] + (rounds - 1) * steady
    return row["bootstrap"] + rounds * steady


summary = {}
for scen, rs in rows.items():
    if any(r["g1"] for r in rs.values()):
        expected = set(SPEC["hetero"] if scen.startswith("mixed-") else SPEC["methods"]) - {"centralized"}
        done = {m for m, r in rs.items() if r["g1"] and r["status"] == "done"}
        if expected - done:
            print(f"PENDING {scen}: {len(expected & done)}/{len(expected)} g1 traces")
            continue
        if len(g1_panels[scen]) != 1:
            raise ValueError(f"{scen}: g1 panels differ")
    fed = rs.get("fedavg") if rs.get("fedavg", {}).get("status") == "done" else None
    fed_total = projected_cost(fed, 50) if fed else None
    for m, r in rs.items():
        if r["status"] != "done":
            continue
        if m == "canperfl":
            r["rounds"] = 10
            r["total"] = fed_total + projected_cost(r, 10) if fed_total else None
        else:
            r["rounds"] = 50
            r["total"] = projected_cost(r, 50)
        r["x_fedavg"] = r["total"] / fed_total if fed_total and r["total"] else None
    cols = ["method", "status", "bootstrap_tops", "train_tops_per_round", "other_tops_per_round", "eval_tops_per_round", "rounds",
            "total_tops", "x_fedavg", "real_rows", "executed_rows_r2", "useful_rows_r2", "source"]
    out = ROOT / "experiments" / scen / "compute.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for m in SPEC["methods"]:
            r = rs.get(m)
            if r is None:
                continue
            g = lambda k, s=T: "" if r.get(k) is None else f"{r[k] / s:.6g}"
            w.writerow([m, r["status"], g("bootstrap"), g("train"), g("other"), g("eval"), r.get("rounds", ""), g("total"),
                        "" if r.get("x_fedavg") is None else f"{r['x_fedavg']:.4f}", r.get("real_rows", ""),
                        r.get("executed_rows", ""), r.get("useful_rows", ""), r["source"]])
    summary[scen] = rs

# generated block of docs/research/compute.md: x FedAvg (single-model) / total Top (mixed).
# Scenarios without traces in this run are read back from their compute.csv, so a run over some count dirs only (e.g. the mixed g1 recount) keeps the other scenarios.
for s in SPEC["scenarios"]:
    path = ROOT / "experiments" / s / "compute.csv"
    if s not in summary and path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            summary[s] = {r["method"]: dict(status=r["status"], total=float(r["total_tops"]) * T if r["total_tops"] else None)
                          for r in csv.DictReader(f)}
        fed = summary[s].get("fedavg", {}).get("total")
        for r in summary[s].values():   # x_fedavg in the CSV is rounded to 4 decimals; 6 significant digits of the totals keep 3
            r["x_fedavg"] = r["total"] / fed if fed and r["total"] else None
doc = ROOT / "docs/research/compute.md"
scens = [s for s in SPEC["scenarios"] if s in summary]
L = ["<!-- compute:begin (scripts/compute/report.py) -->", "",
     "Tổng FL 50 round, đơn vị: **× FedAvg cùng kịch bản** (đơn model); mixed: **Tops = 1e12 op** (không có FedAvg). Panel 200 xe.", "",
     "| Phương pháp | " + " | ".join(scens) + " |", "|---|" + "---:|" * len(scens)]
for m in SPEC["methods"][1:]:
    cells = []
    for s in scens:
        r = summary[s].get(m)
        if r is None:
            cells.append("N/A" if s.startswith("mixed") and m not in SPEC["hetero"] else "")
        elif r["status"] != "done":
            cells.append(r["status"])
        elif s.startswith("mixed"):
            cells.append(f"{r['total'] / T:.1f}")
        else:
            cells.append(f"{r['x_fedavg']:.3f}" if r.get("x_fedavg") else "")
    L.append(f"| {SPEC['names'][m]} | " + " | ".join(cells) + " |")
fedrow = [f"{summary[s]['fedavg']['total'] / T:.1f}"
          if summary[s].get("fedavg", {}).get("status") == "done" else "" for s in scens]
L += ["| *FedAvg tổng (Tops)* | " + " | ".join(fedrow) + " |", "", "<!-- compute:end -->"]
text = doc.read_text(encoding="utf-8")
a, b = text.index("<!-- compute:begin"), text.index("<!-- compute:end -->") + len("<!-- compute:end -->")
doc.write_text(text[:a] + "\n".join(L) + text[b:], encoding="utf-8")
print("\n".join(L))
