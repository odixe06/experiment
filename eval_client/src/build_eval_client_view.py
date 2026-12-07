"""Collect the official 5k per-client full-test evaluations into eval_client/results/<scenario>/ (owner 05/12/2026).

    python eval_client/src/build_eval_client_view.py            # rebuild; rerun after every new joined result
    python eval_client/src/build_eval_client_view.py --check    # list official cells still without a joined result

Official cell = a row of runs/client-full-eval-dec03/official-plan-live-dec03.json (scenario, arm, seed, view, exact ref).
A joined result counts only when its (scenario, method, seed, view, ref) equals that row and it covers all 5,343 models.
Duplicates of one cell: the Kaggle-shard join at the top of runs/client-full-eval-*/ wins, then a Kaggle output join,
then a local GPU join. The chosen json + npz (per-model CMs) are hard-linked as <arm>-s<seed>-<view>.{json,npz};
per scenario results.csv + README.md hold pooled 10 metrics and the per-client macro-F1 distribution.
"""
import argparse
import csv
import glob
import json
import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "runs/client-full-eval-dec03/official-plan-live-dec03.json"
OUT = ROOT / "eval_client/results"
TEN = ["accuracy", "precision_macro", "precision_micro", "precision_weighted", "recall_macro", "recall_micro",
       "recall_weighted", "f1_macro", "f1_micro", "f1_weighted"]
CLIENT = ["client_f1_macro_mean", "client_f1_macro_median", "client_f1_macro_p10", "client_f1_macro_min",
          "client_accuracy_mean"]
SCENARIOS = ["dagsnet", "bert", "cnn-bigru", "mlp", "sae", "tabm", "mixed-case1", "mixed-case2", "mixed-case3"]
ARM_ORDER = ["fedproto", "fedtgp", "tinyproto", "pfedes", "v2x_htfl", "apfed", "nilm", "perfedskd", "dt", "g0", "nb", "nc"]
ARM_NAME = {"dt": "MobiHet DT", "g0": "DT abl. G0", "nb": "DT abl. NB", "nc": "DT abl. NC"}
MODELS = 5343


def rank(path):
    p = str(path)
    if "local-" in p:
        return 2
    return 0 if Path(p).parent.name.startswith("client-full-eval-") else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    plan = [r for r in json.loads(PLAN.read_text()) if isinstance(r, dict) and r.get("ref")]
    cells = {(r["scenario"], r["method"], r["seed"], r["view"], r["ref"]): r for r in plan}
    found = {}
    for f in glob.glob(str(ROOT / "runs/**/*joined*.json"), recursive=True):
        if "/pulls/" in f or not os.path.exists(f[:-5] + ".npz"):
            continue
        try:
            d = json.loads(Path(f).read_text())
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("models") != MODELS:
            continue
        key = (d.get("scenario"), d.get("method"), d.get("seed"), d.get("view"), d.get("ref"))
        if key in cells:
            found.setdefault(key, []).append(Path(f))
    chosen = {k: sorted(v, key=lambda p: (rank(p), len(str(p))))[0] for k, v in found.items()}
    missing = [r for k, r in cells.items() if k not in chosen]
    if a.check:
        for r in sorted(missing, key=lambda r: (r["scenario"], r["arm"], r["seed"])):
            print(r["scenario"], r["arm"], r["seed"], r["view"], r["ref"])
        print(f"{len(chosen)}/{len(cells)} official cells joined")
        return

    if OUT.exists():
        for sub in OUT.iterdir():
            if sub.is_dir():
                shutil.rmtree(sub)
    OUT.mkdir(exist_ok=True)
    index = []
    for sc in SCENARIOS:
        d = OUT / sc
        d.mkdir()
        rows = []
        for key, r in cells.items():
            if r["scenario"] != sc:
                continue
            src = chosen.get(key)
            row = dict(arm=r["arm"], method=r["method"], seed=r["seed"], view=r["view"], ref=r["ref"])
            if src:
                name = f"{r['arm']}-s{r['seed']}-{r['view']}"
                for ext in (".json", ".npz"):
                    os.link(src.with_suffix(ext), d / (name + ext))
                j = json.loads(src.read_text())
                pm = j["pooled_metrics"]
                row.update({k: pm[k] for k in TEN}, **{k: pm.get(k) for k in CLIENT},
                           mean_model_f1_macro=j["mean_model_metrics"].get("f1_macro"),
                           test_rows=j["test_rows"], precision=j.get("precision"), file=name + ".json",
                           source=str(src.relative_to(ROOT)))
            rows.append(row)
        rows.sort(key=lambda r: (ARM_ORDER.index(r["arm"]) if r["arm"] in ARM_ORDER else 99, r["seed"]))
        cols = ["arm", "method", "seed", "view", "ref", *TEN, *CLIENT, "mean_model_f1_macro", "test_rows", "precision",
                "file", "source"]
        with (d / "results.csv").open("w", newline="") as s:
            w = csv.DictWriter(s, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        done = sum(1 for r in rows if "f1_macro" in r)
        index.append((sc, done, len(rows)))
        arms = sorted({r["arm"] for r in rows}, key=lambda x: ARM_ORDER.index(x) if x in ARM_ORDER else 99)
        lines = [f"# Eval client view — {sc} (5k)", "",
                 f"**{done}/{len(rows)}** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. "
                 "Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. "
                 "Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).", "",
                 "| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |",
                 "|---|---|---|---|---|---|"]
        for arm in arms:
            by = {r["seed"]: r for r in rows if r["arm"] == arm}
            view = next(iter(by.values()))["view"]
            f1 = [f"{by[s]['f1_macro']:.5f}" if s in by and "f1_macro" in by[s] else ("chờ" if s in by else "—")
                  for s in (41, 42, 43)]
            p10 = ["{:.3f}".format(by[s]["client_f1_macro_p10"]) if s in by and by[s].get("client_f1_macro_p10")
                   is not None else "—" for s in (41, 42, 43)]
            lines.append(f"| {ARM_NAME.get(arm, arm)} | {view} | {' | '.join(f1)} | {' / '.join(p10)} |")
        (d / "README.md").write_text("\n".join(lines) + "\n")
    total = sum(x[1] for x in index), sum(x[2] for x in index)
    lines = ["# Eval client view 5k — kết quả chính thức", "",
             "Mỗi model client R50 chấm trên toàn bộ test 9.347.679 dòng của 5.343 xe; chỉ các ô có model theo client.",
             f"Đã ghép **{total[0]}/{total[1]}** ô. Phạm vi và cách chấm: "
             "[runbook eval client](../README.md). "
             "Sinh lại sau mỗi kết quả ghép mới: `python eval_client/src/build_eval_client_view.py` (`--check` liệt kê ô thiếu). "
             "File `.npz` (CM từng model) là hardlink tới bản trong `runs/`, không đưa vào Git.",
             "Phạm vi owner 06/12: mọi phương pháp có model riêng từng client (view `client` và `client_proto`), cả ba seed, "
             "bỏ NC. Thứ tự: mixed-case2 và tabm trước, rồi seed 42 các kịch bản còn lại, rồi xong gọn từng kịch bản "
             "(ít việc nhất trước).", "",
             "| Kịch bản | Đã ghép |", "|---|---|"]
    lines += [f"| [{sc}]({sc}/README.md) | {done}/{n} |" for sc, done, n in index]
    (OUT / "README.md").write_text("\n".join(lines) + "\n")
    print("\n".join(f"{sc} {done}/{n}" for sc, done, n in index))
    print(f"total {total[0]}/{total[1]}")


if __name__ == "__main__":
    main()
