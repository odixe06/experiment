"""R50 projection for the mixed-case g1 recount (group_rows 64 = one client per grouped step, owner 04/12/2026).

    python scripts/compute/report_mixed_g1.py DIR [DIR ...] [--csv OUT]

Same convention as report_detail.py: preprocessing + bootstrap + r1 + 49 x r2, formula FLOPs + arithmetic estimates,
evaluation and element work excluded. Ratio = x FedProto of the same case.
"""
import argparse
import csv
import hashlib
import re
from pathlib import Path

import report_detail as rd

NAME = re.compile(r"(mixed-case[123])-(.+)-g1\.count\.json$")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dirs", type=Path, nargs="+")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    rows, panels = [], {}
    for directory in args.dirs:
        for path in sorted(directory.rglob("*-g1.count.json")):
            case, name = NAME.fullmatch(path.name).groups()
            raw = rd.json.loads(path.read_text())
            if raw.get("status") != "done" or raw["panel"] != 200 or raw["rows"]["group_rows_requested"] != 64:
                print("SKIP", path, raw.get("status"))
                continue
            raw["rows"]["group_rows_requested"] = 4096      # report_detail.trace enforces the g4096 packing; g1 is intended here
            path_text = rd.json.dumps(raw)
            value, counts = rd.trace(type("P", (), {"read_text": lambda self: path_text, "__str__": lambda self: str(path)})())
            panels.setdefault(case, set()).add(raw["rows"]["panel_ids_sha256"])
            est = rd.projection(counts, 50)
            total = sum(est[k, c] for k in rd.SIDES if k != "evaluation" for c in rd.CONVENTIONS[:2])
            arm = name.removeprefix("dtabl-").upper() if name.startswith("dtabl-") else name
            rows.append(dict(scenario=case, method=arm, seed=42, panel=200, tflops_50_projected=total / rd.TOP,
                             r1_train_rows=raw["rows"]["r1.train"]["executed"], useful_rows=raw["rows"]["r1.train"]["useful"],
                             source=str(path), trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    for case, p in panels.items():
        assert len(p) == 1, f"{case}: panels differ"
    base = {r["scenario"]: r["tflops_50_projected"] for r in rows if r["method"] == "fedproto"}
    for r in rows:
        r["ratio_fedproto"] = r["tflops_50_projected"] / base[r["scenario"]] if r["scenario"] in base else ""
        print(f'{r["scenario"]:12} {r["method"]:10} {r["tflops_50_projected"]:12.3f} TFLOP  x{r["ratio_fedproto"] or float("nan"):.4f}  '
              f'rows exec/useful {r["r1_train_rows"]}/{r["useful_rows"]}')
    if args.csv:
        with args.csv.open("w", newline="") as stream:
            w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
