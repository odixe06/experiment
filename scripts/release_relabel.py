"""Relabel GitHub Releases by category (owner 06/12 reorg): title prefix [FINAL]/[FINAL+HISTORY]/[DATA]/[ARCHIVE],
pre-release flag on ARCHIVE, and a contents header (asset counts per category from docs/operations/releases.csv) above the
existing notes. Tags and assets stay unchanged, so every existing link keeps working. Idempotent: an older header is replaced.

    python scripts/release_relabel.py --repo odixe06/experiment --index docs/operations/releases.csv [--apply]
"""
import argparse
import csv
import json
import subprocess
from collections import Counter, defaultdict

TITLES = {
    "checkpoints-5k-official-client-banks-20261203": ("FINAL", "5k — checkpoint baseline chính thức (client bank, R50)"),
    "checkpoints-5k-rerun-20261204": ("FINAL", "5k — checkpoint chạy lại/nối tiếp + gói rounds.jsonl cho teammate"),
    "mobihet-dt-5k-20261202": ("FINAL", "5k — MobiHet (phiên bản DT) + ablation G0/NB/NC"),
    "dvc-backup-20261129": ("FINAL+HISTORY", "5k — backup DVC (nhiều ô chính thức + lịch sử)"),
    "archive-5k-orico-20261204": ("ARCHIVE", "5k — lưu trữ ổ ORICO (thử nghiệm, bản cũ)"),
    "archive-ssd-20261205": ("ARCHIVE", "5k — lưu trữ SSD (trace compute cũ)"),
    "kaggle-5k-recovery-20261203-001": ("ARCHIVE", "5k — phục hồi output Kaggle"),
    "checkpoints-10k-dagsnet-v1": ("FINAL", "10k — checkpoint DAGSNet"),
    "checkpoints-10k-bert-v1": ("FINAL", "10k — checkpoint FeatureBERT"),
    "checkpoints-10k-cnn-bigru-attention-v1": ("FINAL", "10k — checkpoint CNN-BiGRU-Attention"),
    "checkpoints-10k-tabm-v1": ("FINAL", "10k — checkpoint TabM"),
    "checkpoints-10k-sae-v1": ("FINAL", "10k — checkpoint SAE"),
    "checkpoints-10k-mlp-v1": ("FINAL", "10k — checkpoint MLP"),
    "checkpoints-10k-mixed-v1": ("FINAL", "10k — checkpoint mixed case 1–3"),
    "checkpoints-10k-official-supplement-20261203": ("FINAL", "10k — checkpoint chính thức bổ sung"),
    "checkpoints-10k-mobihet-dt-v1": ("FINAL", "10k — MobiHet (phiên bản DT)"),
    "checkpoints-10k-mobihet-ablation-g0-v1": ("FINAL", "10k — ablation MobiHet G0 (bỏ sinh data)"),
    "checkpoints-10k-mobihet-ablation-nb-v1": ("FINAL", "10k — ablation MobiHet NB (bỏ ngân sách dòng)"),
    "checkpoints-10k-mobihet-ablation-nc-v1": ("FINAL", "10k — ablation MobiHet NC (bỏ nén)"),
    "results-10k-final": ("FINAL", "10k — bảng kết quả, payload & lịch sử 50 round"),
    "checkpoints-10k-mobihet-v1": ("ARCHIVE", "10k — MobiHet bản cũ (trước DT)"),
    "results-10k-single-v1": ("FINAL", "10k — bảng kết quả đơn model"),
    "data-10k-20261205": ("DATA", "10k — dữ liệu/cache"),
    "archive-10k-orico-20261204": ("ARCHIVE", "10k — lưu trữ ổ ORICO"),
}
MARK = "<!-- release-index -->"


def title_for(tag):
    if tag in TITLES:
        return TITLES[tag]
    if tag.startswith("kaggle-10k-recovery-"):
        return ("ARCHIVE", f"10k — phục hồi output Kaggle ({tag.rsplit('-', 1)[-1]})")
    raise KeyError(tag)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--index-url", required=True, help="link to the index file shown in the notes")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    counts = defaultdict(Counter)
    for r in csv.DictReader(open(a.index)):
        counts[r["tag"]][r["category"]] += 1
    rels = json.loads(subprocess.run(["gh", "api", "--paginate", "--slurp", f"repos/{a.repo}/releases?per_page=100"],
                                     capture_output=True, text=True, check=True).stdout)
    for rel in (r for page in rels for r in page):
        cat, title = title_for(rel["tag_name"])
        body = rel["body"] or ""
        if MARK in body:
            body = body.split(MARK, 2)[-1].lstrip()
        c = ", ".join(f"{k} {v}" for k, v in sorted(counts[rel["tag_name"]].items()))
        head = (f"{MARK}\n**Nhóm: {cat}.** {title}. Asset theo loại: {c}.\n"
                f"Chỉ mục từng asset (kịch bản, phương pháp, seed, round, loại): {a.index_url}\n"
                f"Tên phương pháp chính thức là MobiHet; `dt` trong tên asset = phiên bản DT của MobiHet.\n{MARK}\n\n")
        new_title = f"[{cat}] {title}"
        pre = cat == "ARCHIVE"
        print(f"{rel['tag_name']:50s} -> {new_title}  prerelease={pre}")
        if a.apply:
            payload = json.dumps({"name": new_title, "body": head + body, "prerelease": pre})
            subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{a.repo}/releases/{rel['id']}", "--input", "-"],
                           input=payload, text=True, capture_output=True, check=True)


if __name__ == "__main__":
    main()
