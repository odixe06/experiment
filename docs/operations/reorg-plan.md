# Kế hoạch tổ chức lại repo + GitHub Release (owner 06/12)

Quyết định owner 06/12:
- Cấu trúc **theo loại nội dung**: kết quả chính thức, ablation, compute, eval 5k client, code, archive.
- Cái gì không phải kết quả chính thức sau cùng thì đưa vào `archive/`.
- Release: **giữ tag** (link teammate vẫn chạy), chỉ đổi tiêu đề/nhãn, release notes và thêm file chỉ mục. Không tải lại.
  Release mới chỉ tạo cho phần còn thiếu.
- **Tên phương pháp chính thức: MobiHet.** "DT" chỉ là tên phiên bản (MobiHet v-DT). Arm ablation: G0, NB, NC.
  Các bản MobiHet cũ (L4/LA, A1–A4, lite, gen…) vào archive.
- Phạm vi: `experiment` (5k) và `experiment_10k_clients` (10k), cùng một khung thư mục.
- Thời điểm: kế hoạch + chỉ mục release làm ngay. **Chuyển thư mục sau khi các collector nền ghi xong**
  (compute 5k/10k g1, eval CPU). Các job này đang ghi vào `runs/`, `experiments/*/compute*.csv` và `eval_client_view/`.

06/12: đã tạo `INDEX.md` ở cả hai repo, trỏ tới cấu trúc hiện tại. [Chỉ mục 5k](../../INDEX.md).
Tên hiển thị trong tài liệu sống dùng **MobiHet (phiên bản DT)**. Cập nhật đích trong chỉ mục khi chuyển thư mục.

### Đợt chuyển đầu tiên — 06/12, 19:03 (+07)

| Đã chuyển | Đích | Tương thích |
|---|---|---|
| Archive tài liệu, cả hai repo | `archive/docs/` | Symlink `docs/archive` |
| Archive kết quả, cả hai repo | `archive/results/` | Symlink `experiments/archive` |
| Archive báo cáo 10k | `archive/reports/` | Symlink `reports/archive` |
| FLOP mixed 10k g4096 | `archive/compute-g4096/10k-mixed-10k-compute-g4096.csv` | Symlink tên file cũ cho publisher g1 |
| Tài liệu phương pháp và ablation 5k | `docs/research/mobihet.md`, `ablation/README.md` | Link chuyển hướng từ tài liệu cũ |

### Đợt chuyển thứ hai — 07/12, 01:55 (+07)

| Đã chuyển | Đích | Tương thích |
|---|---|---|
| 5k `experiments/mobihet-dt-{results,communication}.csv` (tách arm `DT`→`MobiHet`, `g0/nb/nc`→`G0/NB/NC`) | `results/mobihet/{results,communication}.csv` + `ablation/{results,communication}.csv` | Giữ file gốc ở `experiments/` cho `audit_client_eval.py` và `checkpoint_inventory.py` tới đợt 3 |
| 5k 6 script one-off không có import (`audit_mixed_l4`, 5× `launch_mixed_*`) | `archive/scripts/` | Không file nào import |
| 10k `reports/10k-mobihet-dt-{results,communication}.csv` | `results/mobihet/{results,communication}.csv` | Symlink tại `reports/10k-mobihet-dt-*.csv` |
| 10k 34 script one-off không có import (`build_mobihet_*`, `check_*`, `diagnose_*`, `inspect_*`, `launch_*`) | `archive/scripts/` | Không file nào import |

Ghi chú đồ thị import: mọi `methods/mobihet_*.py` ở 5k đều được `mobihet_dtabl*`, `total_compute.py` hoặc `tests/` import bắc cầu → giữ nguyên tại `methods/` (không chuyển sang `archive/methods/`).

### Đợt chuyển thứ ba — 10k 07/12 18:20 (`7ca3520`), 5k 08/12 (+07)

| Đã chuyển (5k) | Đích |
|---|---|
| `experiments/<kịch bản>/{results.csv,README.md}`, `experiments/README.md`, `scenarios.json`, `mixed-model-v1/` | `results/…` |
| `experiments/<kịch bản>/compute{,-detail}.csv`, `experiments/mobihet-dt-compute-5k.csv` | `compute/results/<kịch bản>/`, `compute/results/mobihet-compute.csv` |
| `scripts/compute/`, `docs/research/compute.md` | `compute/src/`, `compute/README.md` |
| `eval_client_view/`, 7 script eval client, `docs/research/client-model-full-test.md` | `eval_client/results/`, `eval_client/src/`, `eval_client/README.md` |
| `experiments/mobihet-dt-{results,communication}.csv` (4 arm gộp) | `archive/results/superseded-20261208/` (đã kiểm bằng bản tách `results/mobihet/` + `ablation/` sau khi map nhãn arm) |

Bỏ symlink `experiments/archive`. `audit_client_eval.py` và `checkpoint_inventory.py` đọc bản tách, map `MobiHet/G0/NB/NC` → `DT/g0/nb/nc`.
Kiểm: 179 bảng CSV/JSON trùng SHA-256 trước/sau, sinh lại `results/`, `compute/`, `eval_client/results/` không đổi byte.
Script one-off `*_l4*`, `run_p21_recovery` vẫn được test/builder import → giữ ở `scripts/`. Builder notebook cũ trong `runs/` giữ đường dẫn cũ (đã đóng băng, không push nữa).

Đợt sau (đợt 3) chuyển `results/<kịch bản>/`, `compute/` và `eval_client/` cùng đường dẫn trong generator và report sau khi collector nền xong.

- Compute 5k: kiểm trace theo exact ref và xuất bảng g1 trước khi chuyển `scripts/compute/`, `experiments/` và tài liệu compute.
- Compute 10k: chờ bảng đơn model đủ 84 trace, đủ trace DT và số đếm V2X a4 cho mixed case1/3. Sau đó mới chuyển các bảng trong `reports/`.
- Eval 5k: chờ receipt v3 terminal, chạy lượt ghép cuối và xác minh coverage trước khi chuyển `eval_client_view/` và generator.
- Hồ sơ run và Release cuối theo mục 5–6.

## 1. Khung thư mục đích (giống nhau ở 5k và 10k)

```
README.md            ngắn: dự án, cấu trúc, đọc gì trước (viết lại sau cùng)
INDEX.md             chỉ mục: mỗi câu hỏi → file trả lời (kết quả, compute, eval, release, code)
CONTEXT.md LESSONS.md AGENTS.md
core/ methods/       code FL (giữ nguyên chỗ: builder notebook import theo đường dẫn này)
results/             KẾT QUẢ CHÍNH THỨC SAU CÙNG
  README.md          bảng tổng hợp (sinh bằng script)
  <kịch bản>/        dagsnet bert cnn-bigru tabm sae mlp mixed-case1 mixed-case2 mixed-case3
    results.csv      14 baseline + MobiHet (3 seed, R50)
    README.md
  mobihet/           MobiHet (phiên bản DT): results.csv, communication.csv
ablation/            MobiHet ablation G0/NB/NC: results.csv, doc
compute/
  src/               đo FLOP: op_counter, run_queue, build_kaggle_count, report*, total_compute (← scripts/compute/)
  results/           <kịch bản>/compute.csv + compute-detail.csv, mobihet-compute.csv (chỉ g1 = cấu hình chung)
  README.md          cấu hình đo chung (panel 200, seed 42, 2 round eager, group_rows 64, R50 = bootstrap+R1+49×R2)
eval_client/
  src/               eval_client_models, build_eval_client_view, audit_client_eval, cache_client_eval,
                     build_client_eval_cpu_probe, compare_client_eval_cpu, run_client_eval_gpu
  results/           <kịch bản>/results.csv (← eval_client_view/)
scripts/             build/launch/audit/backup còn dùng (gom thư mục con: train/ audit/ release/ data/)
docs/                research/ operations/ methods/ (tài liệu sống)
knowledge/           dữ kiện bất biến
archive/             MỌI THỨ KHÔNG CHÍNH THỨC: experiments/archive, docs/archive, compute g4096,
                     MobiHet cũ, script one-off (launch_*, repair, probe), mixed-model-v1 trung gian…
runs/ notebooks/     scratch cục bộ (gitignored), không đổi
```

## 2. Bản đồ chuyển — 5k (`experiment`)

| Hiện tại | Đích | Ghi chú |
|---|---|---|
| `experiments/<kịch bản>/results.csv`, `README.md` | `results/<kịch bản>/` | |
| `experiments/<kịch bản>/compute.csv`, `compute-detail.csv` | `compute/results/<kịch bản>/` | chỉ số g1; bản g4096 → `archive/compute-g4096/` |
| `experiments/mobihet-dt-results.csv` | `results/mobihet/results.csv` + `ablation/results.csv` | tách arm DT (= MobiHet) và G0/NB/NC; cột `arm` DT → `MobiHet` |
| `experiments/mobihet-dt-communication.csv` | `results/mobihet/communication.csv` | |
| `experiments/mobihet-dt-compute-5k.csv` | `compute/results/mobihet-compute.csv` | sau khi có g1 |
| `experiments/scenarios.json` | `results/scenarios.json` | script đọc đường dẫn này: sửa cùng commit |
| `experiments/mixed-model-v1/` | `results/mixed-model-v1/` | định nghĩa gán model mixed (dữ kiện, không phải kết quả trung gian) — kiểm lại khi chuyển |
| `experiments/archive/*` | `archive/results/*` | |
| `eval_client_view/<kịch bản>/` | `eval_client/results/<kịch bản>/` | |
| `scripts/compute/*` | `compute/src/` | |
| `scripts/{eval_client_models,build_eval_client_view,audit_client_eval,cache_client_eval,build_client_eval_cpu_probe,compare_client_eval_cpu,run_client_eval_gpu}.py` | `eval_client/src/` | |
| `scripts/{launch_*,run_p21_recovery,*_repair*,build_*_l4*,audit_l4,audit_mixed_l4,run_mixed_l4,build_mixed_l4}.py` | `archive/scripts/` | one-off/MobiHet cũ: xác nhận không builder chính thức nào import |
| `methods/mobihet_{l4,mixed_l4,lite,lossless,next,refine,rstudy,wstudy,study*,sim,teacher,budget,external_diagnostic}.py` | `archive/methods/` | chỉ khi không file chính thức nào import (kiểm đồ thị import trước) |
| `docs/archive/*` | `archive/docs/*` | |
| `docs/research/mobihet-dt.md` | `docs/research/mobihet.md` | tiêu đề "MobiHet (phiên bản DT)" |
| `docs/research/mobihet-ablation.md` | `ablation/README.md` | |
| `docs/research/compute.md` | `compute/README.md` | |
| `docs/research/client-model-full-test.md` | `eval_client/README.md` | |

## 3. Bản đồ chuyển — 10k (`experiment_10k_clients`)

| Hiện tại | Đích |
|---|---|
| `experiments/<kịch bản>/` | `results/<kịch bản>/` |
| `reports/10k-single-model-results.md`, `10k-mixed-10k-results.csv` | `results/` |
| `reports/10k-mobihet-dt-results.csv`, `-communication.csv` | `results/mobihet/` (cột arm DT → MobiHet), G0/NB/NC → `ablation/` |
| `reports/10k-*-compute*.csv` | `compute/results/` (chỉ g1; bản g4096 → `archive/compute-g4096/`) |
| `reports/*-communication*.csv` | `results/communication/` |
| `reports/mixed-10k-confusion/`, `10k-final-artifacts*/` | `results/artifacts/` |
| `reports/archive/`, `experiments/archive/`, `docs/archive/` | `archive/…` |
| `scripts/compute/*` | `compute/src/` |
| `scripts/{build_mobihet_*_val,build_mobihet_v4*,diagnose_*,check_*,launch_*,inspect_*,probe_*,p1_identifiability}.py` | `archive/scripts/` |

## 4. GitHub Release — phân nhóm (tag giữ nguyên)

Nhóm: **FINAL** = checkpoint/bảng của ô chính thức; **FINAL+HISTORY** = có ô chính thức lẫn lịch sử
(không tách được vì đóng gói chung); **DATA**; **ARCHIVE** = trung gian/phục hồi/bản cũ (đánh dấu pre-release).

| Repo | Tag | Nhóm | Tiêu đề mới |
|---|---|---|---|
| 5k | `checkpoints-5k-official-client-banks-20261203` | FINAL | `[FINAL] 5k — checkpoint baseline chính thức (client bank)` |
| 5k | `checkpoints-5k-rerun-20261204` | FINAL | `[FINAL] 5k — checkpoint chạy lại/nối tiếp + gói rounds.jsonl` |
| 5k | `mobihet-dt-5k-20261202` | FINAL | `[FINAL] 5k — MobiHet (phiên bản DT) + ablation G0/NB/NC` |
| 5k | `dvc-backup-20261129` | FINAL+HISTORY | `[FINAL+HISTORY] 5k — backup DVC (287 ô chính thức nằm ở đây)` |
| 5k | `archive-5k-orico-20261204`, `archive-ssd-20261205`, `kaggle-5k-recovery-20261203-001` | ARCHIVE | `[ARCHIVE] …` |
| 10k | `checkpoints-10k-{dagsnet,bert,cnn-bigru-attention,tabm,sae,mlp,mixed}-v1`, `-official-supplement-20261203` | FINAL | `[FINAL] 10k — checkpoint <backbone>` |
| 10k | `checkpoints-10k-mobihet-dt-v1` | FINAL | `[FINAL] 10k — MobiHet (phiên bản DT) + ablation` |
| 10k | `checkpoints-10k-mobihet-v1` | ARCHIVE | MobiHet bản cũ (trước DT) |
| 10k | `results-10k-single-v1` | FINAL | `[FINAL] 10k — bảng kết quả đơn model` |
| 10k | `data-10k-20261205` | DATA | |
| 10k | `archive-10k-orico-20261204`, `kaggle-10k-recovery-20261202-*` | ARCHIVE | |

Chỉ mục từng asset: `docs/operations/releases.csv` (repo, tag, asset, size, nhóm, kịch bản, phương pháp, seed, round).
Sinh bằng `scripts/release_index.py`: tách tên asset `<scale>-<kịch bản>-<phương pháp>-s<seed>-r<round>-…`,
đối chiếu `checkpoint-inventory.csv` (ô chính thức) và `checkpoint-intermediate.csv`. Tên asset `dt` hiển thị là MobiHet.

**Còn thiếu / sẽ tạo** (sau khi compute g1 xong):
- `results-5k-final`: bảng kết quả, compute g1, eval client, ZIP rounds.jsonl (baseline + MobiHet + ablation).
- `results-10k-final`: đã tạo đủ 13/13 asset verified trên repo 10k (08/12).
- Trace đếm compute g1 (`*.count.json`) cả 2 repo.

## 5. Hồ sơ mỗi run — đầy đủ, cùng một mẫu (owner 06/12: chứng minh liêm chính khoa học)

Mỗi ô chính thức (kịch bản × phương pháp × seed) có một bản ghi cùng cấu trúc, ở cả 5k và 10k, kể cả ablation, mixed và
Centralized 5k (owner 08/12: mọi run đủ 5 file như nhau, chỉ khác số checkpoint full state; bỏ `log/`; `rounds.jsonl` commit vào Git):

```
results/<kịch bản>/runs/<phương pháp>-s<seed>/
  RUN.json          ref Kaggle chính xác của từng phiên (chuỗi parent → con), account, thời gian push/chạy,
                    sha256 notebook + source manifest, config/HP, dataset + fingerprint dữ liệu, seed, round bắt đầu/kết thúc
  rounds.jsonl      lịch sử mọi round (CANPerFL: 10 round fine-tune; Centralized: 50 epoch); round cuối khớp metrics-r50.json
  metrics-r50.json  10 metric R50 theo view, đúng số trong results.csv
  audit.json        kết quả audit (round liên tục, resume khớp parent, BN/weights, payload, kiểm F1 lại từ confusion)
  checkpoints.json  mọi checkpoint: R50 + checkpoint giữa phiên (session end), mỗi file: release, asset, size, sha256, trạng thái VERIFIED
```

- Sinh bằng một script duy nhất từ nguồn đã audit: receipts, `checkpoint-inventory.csv`, `checkpoint-intermediate.csv`, pull Kaggle,
  `experiments/*` và DVC. Một ô thiếu trường nào thì script báo **MISSING** và không tự điền.
- Checkpoint giữa phiên: ô nào có phiên nối tiếp thì checkpoint session-end của mỗi phiên phải có trên Release.
  Hiện có 31 bản ở 5k và 24 bản ở 10k; 1 bản 10k bị LOST: `teasel-causeway`, account mất trước khi pull, chuỗi đã chạy lại.
  Bản nào chưa lên Release thì upload. Bản không lấy lại được thì ghi rõ lý do trong `checkpoints.json`.
- Trạng thái 08/12: 5k **423/423** (405 FL + 18 Centralized), 10k **324/324**; round cuối khớp bảng 746/747,
  ngoại lệ 10k BERT V2X-HTFL s42 (`PROXY_SAME_SEED_HISTORY`: kernel chính thức thuộc account cộng tác viên đã mất, manifest
  checkpoint không có `round_history`). Nguồn: `scripts/build_rest_rounds_zip.py`, `scripts/build_centralized_rounds_zip.py`
  (5k), `scripts/fix_rounds_zips_dec08.py` (10k).
- Script kiểm toàn bộ: mỗi ô có đủ 5 mục; `metrics-r50.json` khớp `results.csv`; sha256 trong `checkpoints.json` khớp asset live trên Release.

## 6. Thứ tự thực hiện và kiểm tra

1. Ngay: chỉ mục release + đổi tiêu đề/notes/pre-release.
2. Khi collector xong và số g1 đã vào bảng: `git mv` theo bảng 2–3. Sửa đường dẫn trong script (`grep` các đường dẫn cũ);
   link tài liệu dùng `docs_links.py move`.
3. Đổi nhãn DT → MobiHet trong bảng và tài liệu. Asset release giữ tên cũ; chỉ mục ghi tên mới.
4. Kiểm tra: `pytest tests`, `python scripts/experiments_status.py --check`, `docs_links.py check`, chạy lại report để số không đổi.
5. Sinh hồ sơ run (mục 5) cho mọi ô; upload checkpoint giữa phiên còn thiếu; kiểm đủ 5 mục.
6. Viết lại `README.md` (ngắn) + `INDEX.md`; cập nhật CONTEXT/handoff; commit + push từng repo.
