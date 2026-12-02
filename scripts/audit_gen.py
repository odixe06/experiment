"""Audit one pulled generator-screening session (scripts/build_l4_fl.py --gen, ../mobihet docs/research/screening-gen.md).

    python scripts/audit_gen.py <pull dir> --notebook <built .ipynb> --ref <owner/slug/version>

Checks as scripts/audit_ablation.py for a single-backbone MobiHet session: executed source == the notebook's embedded source
== its manifest; method mobihet_gen, seed and hp == PROTOCOL + MOBIHET_HP + seed + the arm's hp (methods/mobihet_gen.HP);
compiled on 2 GPUs; rounds 1..last contiguous on the cosine-50 schedule; finite loss; skipped steps < 1 %; every client applied;
every round's confusion matrices cover the 9,347,679 test rows of 5,343 vehicles and their ten metrics equal the logged ones;
MobiHet byte contract (bootstrap > 0, 0 < Q packet < 1024 B). Writes gen-audit.json in the pull dir (endpoint, ten metrics,
per-class F1, bytes, gen_rows per round). Records nothing in experiments/: the owner decides on a replacement.
Mixed cases (scripts/build_mixed_l4.py --gen, owner 02/12/2026): manifest method mobihet_gen_mixed, config method mobihet_l4
(run_mixed_l4.py), health per backbone group, client view, scenario mixed-<case>, gen_rows summed over groups.
MobiHet DT ablations (manifest dtabl, owner 02/12/2026; methods/mobihet_dtabl.py): hp == MOBIHET_HP + seed + mobihet_dtabl.HP[arm],
method mobihet_dtabl (mixed: mobihet_dtabl_mixed), byte contract per arm (g0: bootstrap 64 B up / 0 down; nc: 1024 B Q both ways).
"""
import argparse
import ast
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.fl import cosine_lr  # noqa: E402
from core.metrics import TEN, summary  # noqa: E402
from methods.mobihet_ablation import RAW_Q_BYTES  # noqa: E402
from methods.mobihet_dtabl import HP as DTABL  # noqa: E402
from methods.mobihet_gen import HP  # noqa: E402
from scripts.build_l4_fl import MOBIHET_HP  # noqa: E402

TEST_ROWS, CLIENTS = 9347679, 5343
SCENARIO = {"DAGSNet": "dagsnet", "TabM": "tabm", "SAE": "sae", "MLP": "mlp", "CNN-BiGRU-Attention": "cnn-bigru",
            "FeatureBERT": "bert"}


def read(path):
    return json.loads(Path(path).read_text())


def value(v):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pull", type=Path)
    ap.add_argument("--notebook", required=True, type=Path)
    ap.add_argument("--ref", required=True)
    a = ap.parse_args()
    p = a.pull
    man, source, hashes = (read(p / n) for n in ("experiment_manifest.json", "source_snapshot.json", "source_manifest.json"))
    dt = bool(man.get("dtabl"))
    arm, seed = (man["dtabl"] if dt else man["gen"]), man["seed"]
    table, mname = (DTABL, "mobihet_dtabl") if dt else (HP, "mobihet_gen")
    mixed = man["experiment"].startswith("mixed-")
    assert arm in table and man["rounds"] == 50 and man["method"] == (mname + "_mixed" if mixed else mname)
    chk = {"source_eq_manifest": hashes == {k: hashlib.sha256(v.encode()).hexdigest() for k, v in source.items()}}
    cell = next("".join(c["source"]) for c in read(a.notebook)["cells"] if "".join(c["source"]).startswith("source = "))
    chk["source_eq_notebook"] = source == ast.literal_eval(cell.splitlines()[0].removeprefix("source = "))
    chk["gen_module"] = "methods/mobihet_gen.py" in source and (not dt or "methods/mobihet_dtabl.py" in source)
    run = p / man["run"]
    cfg = read(run / "config.json")
    want = {k: value(v) for k, v in (s.split("=", 1) for s in MOBIHET_HP + [f"seed={seed}"] + table[arm])}
    chk["hp"] = all(cfg["hp"].get(k) == v for k, v in want.items()) and cfg["hp"]["batch"] == 64
    chk["no_extra_gen_hp"] = ({k for k in cfg["hp"] if k.startswith("gen_")} ==
                              {s.split("=")[0] for s in table[arm] if s.startswith("gen_")})
    chk["method"] = cfg["method"] == ("mobihet_l4" if mixed else mname)
    chk["compiled_2gpu"] = cfg.get("backend") == "compiled" and cfg.get("world", 2) == 2
    rows = [json.loads(x) for x in (run / "rounds.jsonl").read_text().splitlines() if x.strip()]
    last = rows[-1]["round"]
    chk["rounds_contiguous"] = [r["round"] for r in rows] == list(range(1, last + 1))
    chk["lr_cosine50"] = all(abs(r["lr"] - cosine_lr(r["round"], 50, 1e-3, 1e-5)) < 1e-14 for r in rows)
    chk["finite_loss"] = all(math.isfinite(r["train_loss"]) for r in rows)
    if mixed:
        models = sorted(cfg["groups"])
        chk["health"] = all(r[f"health/{m}/finite"] and r[f"health/{m}/applied_steps"] > 0 and
                            r[f"health/{m}/skipped_frac"] < .01 for r in rows for m in models)
    else:
        chk["health"] = all(r["skipped_frac"] < .01 and r.get("clients_without_applied", 0) == 0 for r in rows)
    view = "client" if mixed else "private"
    for r in rows:                                                       # mixed: per-group gen_rows when they differ
        if "gen_rows" not in r and any(k.endswith("/gen_rows") for k in r):
            r["gen_rows"] = sum(v for k, v in r.items() if k.startswith("group/") and k.endswith("/gen_rows"))
    chk["gen_rows_logged"] = all("gen_rows" in r for r in rows)
    ids_ref, cm_ok, ten_ok = None, True, True
    for r in rows:
        with np.load(run / f"cms_r{r['round']:03d}.npz", allow_pickle=False) as z:
            cm, ids = z[view], z["ids"]
        ids_ref = ids if ids_ref is None else ids_ref
        cm_ok &= (cm.shape == (CLIENTS, 16, 16) and int(cm.sum()) == TEST_ROWS and np.array_equal(ids, ids_ref)
                  and len(set(ids.tolist())) == CLIENTS)
        s = summary(cm)
        ten_ok &= all(abs(s[k] - r[f"{view}/{k}"]) < 1e-9 for k in TEN)
    chk["cm_rows_every_round"], chk["ten_from_cm_every_round"] = bool(cm_ok), bool(ten_ok)
    boot = cfg["payload_bytes"]["bootstrap"]
    up, down = sum(r["bytes_up"] for r in rows), sum(r["bytes_down"] for r in rows)
    if dt and arm == "g0":
        chk["bytes_contract"] = boot == {"up": 64, "down": 0} and all(0 < r["bytes_up"] < RAW_Q_BYTES for r in rows)
    elif dt and arm == "nc":
        chk["bytes_contract"] = boot["up"] > 0 and all(r["bytes_up"] == RAW_Q_BYTES and r["bytes_down"] == RAW_Q_BYTES
                                                      for r in rows)
    else:
        chk["bytes_contract"] = boot["up"] > 0 and all(0 < r["bytes_up"] < RAW_Q_BYTES for r in rows)
    chk["pass"] = all(chk.values())
    with np.load(run / f"cms_r{last:03d}.npz", allow_pickle=False) as z:
        end = summary(z[view])
    tb = [r[f"{view}/f1_macro"] for r in rows if r["round"] > last - 5]
    receipt = {"ref": a.ref, "scenario": f"mixed-{man['case']}" if mixed else SCENARIO[man["backbone"]], "arm": arm, "seed": seed, "last_round": last,
               "study": "dtabl" if dt else "gen", "checks": chk, "endpoint": {k: float(end[k]) for k in TEN + ["client_f1_macro_mean", "client_f1_macro_p10"]},
               "f1_macro_tb_last5": float(np.mean(tb)), "f1_per_class": [float(v) for v in end["f1_per_class"]],
               "bytes_per_vehicle": {"bootstrap_up": boot["up"], "bootstrap_down": boot["down"], "up": up, "down": down,
                                     "total": boot["up"] + boot["down"] + up + down},
               "gen_rows": [r.get("gen_rows") for r in rows],
               "t_train_hours": sum(r["t_train"] for r in rows) / 3600,
               "source_manifest_sha256": hashlib.sha256((p / "source_manifest.json").read_bytes()).hexdigest()}
    (p / "gen-audit.json").write_text(json.dumps(receipt, indent=1))
    print(a.ref, receipt["scenario"], arm, seed, "r%d" % last, "PASS" if chk["pass"] else "FAIL",
          {k: v for k, v in chk.items() if not v}, "macro %.6f" % end["f1_macro"])
    return 0 if chk["pass"] and last == 50 else 1


if __name__ == "__main__":
    sys.exit(main())
