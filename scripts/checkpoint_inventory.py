"""Official checkpoint list for 5k and 10k with GitHub Release backup status (06/12/2026).

    python runs/rerun-dec05/github-checkpoint-inventory-now.py   # refresh live asset metadata first
    python scripts/checkpoint_inventory.py                      # writes both CSVs, prints the summary

Official cells: the 03/12 coverage audits (runs/kaggle-checkpoint-recovery-dec03/remote-audit/*-official-coverage-live-dec03.json),
with 5k cells replaced by the 05/12 checkpoint reruns (runs/rerun-dec04/receipts/<cell>-r050.json), 5k DT refs from
results/mobihet/results.csv + ablation/results.csv, plus the 10k MobiHet DT cells (release-receipts/ and release-receipts-dec05/).
backup = VERIFIED when every part named by the cell's receipt is live on the Release with the recorded size and SHA-256
(receipts without per-part digests: the 03/12 audit evidence asset is still live). Output:
docs/operations/checkpoint-inventory.csv here and in ../experiment_10k_clients.
"""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
TEN = ROOT.parent / "experiment_10k_clients"
AUDIT = ROOT / "runs/kaggle-checkpoint-recovery-dec03/remote-audit"
DT10 = TEN / "runs/mobihet-dt-single-10k-20261202"
SCEN = ("cnn-bigru-attention", "cnn-bigru", "mixed-case1", "mixed-case2", "mixed-case3", "dagsnet", "bert", "tabm", "mlp", "sae")
FIELDS = ["project", "scenario", "method", "seed", "round", "ref", "release", "files", "bytes", "backup", "evidence"]


def load(p):
    return json.loads(Path(p).read_text())


snap = load(ROOT / "runs/rerun-dec05/github-live-checkpoint-assets-dec05.json")
snap = snap if isinstance(snap, list) else snap["releases"]
ASSETS = {}   # (scope, name) -> (tag, size, digest)
BYTES = {}    # (scope, size, digest) -> tag: assets renamed after 03/12 keep their bytes
TAGS = {}     # (scope, tag) -> asset names
for rel in snap:
    for a in rel["assets"]:
        if a.get("state") == "uploaded":
            ASSETS[(rel["size"], a["name"])] = (rel["tag"], a["size"], a.get("digest"))
            BYTES[(rel["size"], a["size"], a.get("digest"))] = rel["tag"]
            TAGS.setdefault((rel["size"], rel["tag"]), []).append(a["name"])


RENAMED = {}  # (tag, old asset name) -> new name (runs/release-rename-dec04/<tag>-rename-map.csv, 04/12 renames)
for m in (ROOT / "runs/release-rename-dec04").glob("*-rename-map.csv"):
    with m.open() as f:
        RENAMED.update({(m.name.removesuffix("-rename-map.csv"), r["old"]): r["new"] for r in csv.DictReader(f)})


DVC_PACKS = load(ROOT / "runs/github-release-migration-20261129/backup-manifest.json")
STATE = re.compile(r"state(_rank\d)?\.pt$")


def check_receipt(scope, rc):
    """(backup, release tags, n files, bytes) for a receipt with files[].parts[]; models.tar history not counted."""
    files = [f for f in rc.get("files", []) if f["path"] != "models.tar"]
    if not files:
        return None
    ok, tags = True, set()
    for f in files:
        for p in f["parts"]:
            name = p.get("asset") or p.get("name")
            size = p.get("bytes", p.get("size"))
            digest = p.get("digest") or "sha256:" + p["sha256"]
            tag = BYTES.get((scope, size, digest))
            ok &= tag is not None
            if tag:
                tags.add(tag)
    return ("VERIFIED" if ok else "MISSING_OR_MISMATCH", ";".join(sorted(tags)), len(files),
            sum(f.get("bytes", f.get("size", 0)) for f in files))


def check_mobihet(rc):
    ok = all(("5k", p["size"], p["digest"]) in BYTES for p in rc["parts"])
    states = [f for f in rc["files"] if re.search(r"state(_rank\d)?\.pt$", f["path"])]
    return ("VERIFIED" if ok else "MISSING_OR_MISMATCH", "mobihet-dt-5k-20261202", len(states), sum(f["size"] for f in states))


def check_evidence(scope, evidence):
    """03/12 audit evidence: a manifest asset (possibly renamed since with a 5k-/10k- prefix) or, for DVC, the release
    tag whose backup-manifest.json lists the cell's objects."""
    tag, _, name = (evidence or "").partition("/")
    names = TAGS.get((scope, tag), [])
    if tag == "dvc-backup-20261129" and name and name not in names:   # files packed under <name>/ in the 29/11 backup manifest
        jobs = [j for j in DVC_PACKS["jobs"] if any(f"/{name}/" in e.get("path", "") and STATE.search(e["path"])
                                                         for e in j["entries"])]
        live = bool(jobs) and all(("5k", a["size"], a["digest"]) in BYTES for j in jobs for a in j["assets"])
        return ("VERIFIED" if live else "MISSING_OR_MISMATCH", tag, "", "")
    wanted = {name, RENAMED.get((tag, name), name)}
    live = (any(n in wanted or n.startswith(name) or any(n.endswith("-" + w) for w in wanted) for n in names) if name
            else "backup-manifest.json" in names)
    return ("VERIFIED" if live else "MISSING_OR_MISMATCH", tag, "", "")


def cell_key(name):
    m = re.match(r"(?:5k|10k)-(" + "|".join(SCEN) + r")-(.+)-s(\d+)-r(\d+)$", name)
    sc, rest, seed, rnd = m.groups()
    method = {"dt": "DT", "dt-g0": "g0", "dt-nb": "nb"}.get(rest, rest.replace("-", "_"))
    return sc, method, int(seed), int(rnd)


def five():
    rows = {}
    for x in load(AUDIT / "5k-official-coverage-live-dec03.json"):
        rows[(x["scenario"], x["method"], x["seed"])] = dict(ref=x["ref"] or x.get("source") or "", round=x["round"],
                                                             evidence=x["evidence"])
    legacy = {"MobiHet": "DT", "G0": "g0", "NB": "nb", "NC": "nc"}
    for path in (ROOT / "results/mobihet/results.csv", ROOT / "ablation/results.csv"):
        for r in (dict(x, arm=legacy[x["arm"]]) for x in csv.DictReader(path.open())):
            rows[(r["scenario"], r["arm"], int(r["seed"]))] = dict(ref=r["ref"], round=int(r["round"]), evidence=None)
    rerun = {}
    for p in (ROOT / "runs/rerun-dec04/receipts").glob("5k-*-r050.json"):
        rc = load(p)
        sc, method, seed, _ = cell_key(rc["name"])
        rerun[rc["ref"]] = rc
        if (sc, method, seed) in rows and method not in ("DT", "g0", "nb", "nc"):
            rows[(sc, method, seed)].update(ref=rc["ref"], round=50)
    banks = {}
    for p in (ROOT / "runs/client-full-eval-dec03/receipts").glob("*.json"):
        rc = load(p)
        if rc.get("audit", {}).get("round") == 50:
            banks.setdefault(rc["ref"], {"files": []})["files"] += rc["files"]
    mob = {rc["ref"]: rc for rc in map(load, (ROOT.parent / "mobihet/runs/gen-full/release-receipts").glob("*.json")) if "ref" in rc}
    # 05/12 reruns not yet at R50: the old run never backed up client banks (only global models/r0xx.pt in DVC), so
    # the cell has no full checkpoint until the rerun is collected (runs/rerun-dec05/ledger.jsonl + events.jsonl).
    W = ROOT / "runs/rerun-dec05"
    done = {json.loads(x)["cell"] for x in (W / "events.jsonl").read_text().splitlines()
            if x.strip() and json.loads(x)["kind"] == "R50_COLLECTED"}
    backup_failed = {json.loads(x)["ref"] for x in (W / "events.jsonl").read_text().splitlines()
                     if x.strip() and json.loads(x).get("why") == "release backup" and json.loads(x).get("round") == 50}
    pending = {}
    for x in (W / "ledger.jsonl").read_text().splitlines():
        j = json.loads(x)
        if j["cell"] not in done and j.get("kind") == "baseline":
            key = cell_key(j["cell"] + "-r050")[:3]
            if pending.get(key) not in backup_failed:   # latest session of the chain, unless an earlier one reached R50
                pending[key] = j["ref"]
    out = []
    for (sc, method, seed), r in sorted(rows.items()):
        ref = r["ref"]
        if (sc, method, seed) in pending and pending[(sc, method, seed)] in backup_failed:
            res, ev = ("BACKUP_PENDING", "", "", ""), f"rerun {pending[(sc, method, seed)]} at R50, numbers promoted; Release backup unfinished"
        elif (sc, method, seed) in pending:
            res, ev = ("RERUN_IN_PROGRESS", "", "", ""), f"old run: global models only; rerun {pending[(sc, method, seed)]}"
        elif not ref and not r["evidence"]:
            res, ev = ("NO_CHECKPOINT_YET", "", "", ""), "rerun in progress"
        elif ref in rerun:
            res, ev = check_receipt("5k", rerun[ref]), f"runs/rerun-dec04/receipts/{rerun[ref]['name']}.json"
        elif ref in banks:
            res, ev = check_receipt("5k", banks[ref]), "runs/client-full-eval-dec03/receipts"
        elif ref in mob:
            res, ev = check_mobihet(mob[ref]), "mobihet/runs/gen-full/release-receipts"
        else:
            res, ev = check_evidence("5k", r["evidence"]), r["evidence"] or ""
        out.append(dict(zip(FIELDS, ["5k", sc, method, seed, r["round"], ref, res[1], res[2], res[3], res[0], ev])))
    return out


def ten():
    out = []
    with (TEN / "results/10k-bert-official-checkpoint-overrides.csv").open() as f:
        override = {(r["method"], int(r["seed"])): r for r in csv.DictReader(f)}
    for x in load(AUDIT / "10k-official-coverage-live-dec03.json"):
        if x["method"] == "mobihet-dt":
            continue
        o = override.get((x["method"], x["seed"])) if x["model"] == "bert" else None
        if o:   # BERT official R50 refs that replaced the 03/12 rows (results/10k-bert-official-checkpoint-overrides.csv)
            x = dict(x, ref=o["ref"], evidence=f"{o['release']}/{o['manifest']}")
        res = check_evidence("10k", x["evidence"]) if x["evidence"] else ("NO_EVIDENCE", "", "", "")
        out.append(dict(zip(FIELDS, ["10k", x["model"], x["method"], x["seed"], x["round"], x["ref"], res[1], res[2], res[3],
                                     res[0], x["evidence"] or x["status"]])))
    seen = {}
    for folder in ("release-receipts", "release-receipts-dec05"):
        for p in sorted((DT10 / folder).glob("10k-*-dt-s*-r050*.json")):
            if "history" in p.name or "smoke" in p.name:
                continue
            rc = load(p)
            sc, method, seed, rnd = cell_key(re.sub(r"-manifest$", "", p.stem))
            res = check_receipt("10k", rc)
            seen[(sc, seed)] = dict(zip(FIELDS, ["10k", sc, "DT", seed, rnd, rc["ref"], res[1], res[2], res[3], res[0],
                                                 f"{folder}/{p.name}"]))
    jobs = load(DT10 / "remaining-dec03-submissions.json")
    for j in jobs:
        sc = j["backbone"]
        if (sc, j["seed"]) not in seen:
            seen[(sc, j["seed"])] = dict(zip(FIELDS, ["10k", sc, "DT", j["seed"], "", "", "", "", "", "TRAINING_OR_COLLECTING",
                                                      "runs/mobihet-dt-single-10k-20261202/remaining-dec05.py"]))
    return out + [seen[k] for k in sorted(seen)]


IFIELDS = ["project", "name", "ref", "round", "kind", "release", "files", "bytes", "backup", "evidence"]


def intermediate(official_refs):
    """Session-end / parent checkpoints used (or kept) to continue a chain, plus per-round model histories."""
    out = []
    for p in sorted((ROOT / "runs/rerun-dec04/receipts").glob("5k-*.json")):
        if p.name.endswith("-r050.json") or "v4npy" in p.name:
            continue
        rc = load(p)
        res = check_receipt("5k", dict(rc, files=rc["files"])) if "history" not in p.name else check_receipt(
            "5k", dict(rc, files=[dict(f, path="history-" + f["path"]) for f in rc["files"]]))
        m = re.search(r"-r(\d+)", p.stem)
        out.append(dict(zip(IFIELDS, ["5k", p.stem, rc["ref"], int(m.group(1)), "history" if "history" in p.name else "session end",
                                       res[1], res[2], res[3], res[0], f"runs/rerun-dec04/receipts/{p.name}"])))
    for p in sorted((ROOT.parent / "mobihet/runs/gen-full/release-receipts").glob("*.json")):
        rc = load(p)
        if "ref" not in rc or rc["ref"] in official_refs:
            continue
        res = check_mobihet(rc)
        out.append(dict(zip(IFIELDS, ["5k", p.stem, rc["ref"], rc.get("round", ""), "DT parent/trial", res[1], res[2], res[3],
                                       res[0], f"mobihet/runs/gen-full/release-receipts/{p.name}"])))
    for p in sorted((DT10 / "release-receipts-dec05").glob("10k-*.json")):
        if re.search(r"-r050\.json$", p.name) or "smoke" in p.name:
            continue
        rc = load(p)
        if "files" not in rc:
            continue
        files = [dict(f, path="history-" + f["path"]) for f in rc["files"]] if "history" in p.name else rc["files"]
        res = check_receipt("10k", dict(rc, files=files))
        m = re.search(r"-r(\d+)", p.stem)
        out.append(dict(zip(IFIELDS, ["10k", p.stem, rc["ref"], int(m.group(1)), "history" if "history" in p.name else "session end",
                                       res[1], res[2], res[3], res[0], f"runs/mobihet-dt-single-10k-20261202/release-receipts-dec05/{p.name}"])))
    for scope in ("5k", "10k"):   # parents archived 04/12 from ORICO (asset names carry "-parent-")
        groups = {}
        for (s, name), live in ASSETS.items():
            if s == scope and "-parent-" in name and "archive" in live[0]:
                groups.setdefault(re.sub(r"-state(_rank\d)?\.pt.*$", "", name), []).append((name, live))
        for g, items in sorted(groups.items()):
            m = re.search(r"-r(\d+)-", g)
            out.append(dict(zip(IFIELDS, [scope, g, "", int(m.group(1)) if m else "", "parent (ORICO archive)", items[0][1][0],
                                           len({re.sub(r"\.(zst|part\d+).*$", "", n) for n, _ in items}),
                                           sum(x[1][1] for x in items), "VERIFIED", "live asset, archive 04/12"])))
    out.append(dict(zip(IFIELDS, ["10k", "10k-mixed-case1-dt-s42-r043", "khunglongtrex/teasel-causeway/1", 43, "session end",
                                   "", "", "", "LOST", "account dropped before pull; chain replaced by yarrow-causey -> causey-moorland1"])))
    return out


def write(path, rows, fields=FIELDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    from collections import Counter
    official = set()
    for name, rows, base in (("5k", five(), ROOT), ("10k", ten(), TEN)):
        write(base / "docs/operations/checkpoint-inventory.csv", rows)
        official |= {r["ref"] for r in rows}
        print(name, len(rows), dict(Counter(r["backup"] for r in rows)))
        for r in rows:
            if r["backup"] != "VERIFIED":
                print("  ", r["backup"], r["scenario"], r["method"], r["seed"], r["ref"], r["evidence"])
    inter = intermediate(official)
    for scope, base in (("5k", ROOT), ("10k", TEN)):
        rows = [r for r in inter if r["project"] == scope]
        write(base / "docs/operations/checkpoint-intermediate.csv", rows, IFIELDS)
        print(scope, "intermediate", len(rows), dict(Counter(r["backup"] for r in rows)))
        for r in rows:
            if r["backup"] != "VERIFIED":
                print("  ", r["backup"], r["name"], r["ref"], r["evidence"])
