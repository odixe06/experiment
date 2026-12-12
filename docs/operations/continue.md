# Bàn giao 5k + 10k — 12/12/2026 (+07): checkpoint MobiHet-Public → Zenodo đang dở; trước đó 09/12 đồng nhất 5k/10k, raw compute g1, per-round cost

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](lessons.md), [protocol](../research/protocol.md),
[kế hoạch tổ chức lại](reorg-plan.md). Lịch sử: [bàn giao 07/12 15:55](../../archive/docs/continue-20261207-1555-before-final.md) ·
[06/12 18:50](../../archive/docs/continue-20261206-1850-before-stop.md).

**Owner 08/12: kernel compute cuối đã xong → không push thêm kernel nào; chỉ pull kernel CPU đã chạy và chốt số.**

## ĐANG DỞ 12/12 — checkpoint `MobiHet-Public` → Zenodo (tạm dừng để tắt máy)

Repo anonymous https://anonymous.4open.science/r/MobiHet-Public-F8D3/ (nguồn `huuquyen2606/MobiHet-Public`) **đã xong**:
commit `aed1943` (Anonymous `<anonymous@example.invalid>`, không trailer) bỏ comment nội bộ; anonymous.4open.science
khớp 320/320 file HEAD, 0 leak (tên Kaggle, email, odixe/huuquyen, `/home/`, tiếng Việt). README giữ nguyên.
Không link GitHub Release/Zenodo trong repo hay bài báo (owner 12/12).

**Zenodo (owner 12/12):** chỉ đẩy checkpoint lên Zenodo, **giữ draft, creator "Anonymous"**, không nhắc trong bài.
- Token `~/.config/zenodo/token` (scope `deposit:write`, id 557677 "mobihet-checkpoint-mirror"). Không in token.
- Script `~/project/MobiHet-release-stage/zenodo-mirror.py` (`plan` / `run --workers N` / `status`), state ở `zenodo/`
  (`plan.json` 22 record, `records.json`, `receipts/<asset>.json`). Asset có receipt = đã kiểm size+md5 trên Zenodo → bỏ qua khi chạy lại.
- Record part 1 = deposit 25119508. Cấu hình nhanh nhất (Ethernet 1 Gbps, trần ~274 Mbit/s): `MIRROR_DOWNLOADS=6 MIRROR_UPLOADS=20 --workers 28`.

**Luồng tự động đang chạy (owner 12/12 22:00: dựng nốt run đã tải state, push hết lên Zenodo, xóa staging):**
1. 11 job dựng (`paused-for-zenodo-switch-dec12.json`, chạy lại bằng job cùng tên) + guard `inprogress-guard.py`
   (job `mobihet-inprogress-guard`, log `inprogress-guard.log`): mỗi job chỉ được làm run đang dở; nhắc run mới → bị hủy (`CANCELLED_NEW_RUN`).
2. `finish-dec12.sh` (job `mobihet-finish-dec12`, log `finish-dec12.log`): chờ `GUARD_DONE` → coverage → xóa `nvme-split-stage/*` + staging ORICO
   → `zenodo-mirror.py plan` (nối asset mới) → `run`. Đích `ZENODO_MIRROR_VERIFIED <n>`.
- Lệnh mirror tay: `cd ~/project/MobiHet-release-stage && env MIRROR_DOWNLOADS=6 MIRROR_UPLOADS=20 /home/odixe/Tools/miniconda3/envs/nckh/bin/python zenodo-mirror.py run --workers 28`; xem `... zenodo-mirror.py status`.
- Máy tắt giữa chừng: chạy lại `finish-dec12.sh` (bỏ dòng chờ pid 20790) hoặc thẳng lệnh `run`; receipt giữ chỗ đã xong.
- Run chưa từng tải state (≈200, xem `check-release-coverage.py`) **không** dựng trong đợt này.

**Dọn 12/12:** đã xóa local `mobihet` (Git + Release `runs-20261204`, `archive-ssd-20261205`, draft `local-only-20261212` 50.393 file;
khôi phục theo `docs/operations/release-restore.md` repo mobihet), `MobiHet-Public-stage.*`, `MobiHet-code.zip`.
`mobihet-features` + `MobiHet-configs.Z1ADrZ` đã xóa rồi **phải khôi phục** (pipeline đọc `data/v4-scaled*` và `runtime/`) —
xóa lại sau khi mirror xong (data có ở DVC OneDrive `NCKH/veremi_build/mobihet-features/dvc-storage`, configs = MobiHet-Public `89dd648`).
Chưa đụng ORICO `experiment-data/` (63 GB, staging cũ của experiment/10k) — chờ owner.
Swap: owner tự gỡ `/swapfile-mobihet-24g` (sudo) để về 8 GB.

Ghi chú: release body GitHub ghi "828 official runs" (đúng 774), index JSON cũ — owner chọn kệ.

## Đã chốt 09/12

- **Raw profiler g1 trong Git (`compute/raw/`):**
  - 5k (`8f19db2`): 141 `*.count.json` (6 single × 19 + 3 mixed × 9) + `experiment_manifest.json`.
  - 10k (`b74a198`): 106 `*.count.json` + 17 `mixed-baselines/*/flops.json` + `experiment_manifest.json`.
- **Đồng nhất cấu trúc 2 repo (`e013cf3` ở 10k):** xóa `CLAUDE.md` ở 10k; dời `10k/results/artifacts/` → `artifacts/10k-results/`, `results/{communication,mixed-model-v1,10k-*}` → `archive/results-legacy/`; thêm `results/scenarios.json`, `compute/README.md`, commit `ablation/{results.csv,communication.csv}` và `compute/results/10k-mobihet-ablation-compute.csv`. Bỏ qua `eval_client/` ở 10k.
- **Tái dựng per-round Compute & Communication full-client (`compute/src/build_per_round_costs.py`, 5k `9ef01a0`, 10k `d84ac7b`):**
  - Sửa lỗi `Server GFLOPs = 0` / `Unattributed` (10k single-backbone + `AFPHA` thiếu tag `server.*`; `PerFed-SKD` client selection forward tách về Client).
  - Mixed case dùng hệ số scale trọng số backbone ($\sum_b c_{b,m} N_b^{\text{full}} / \sum_b c_{b,m} N_b^{\text{panel}}$, khớp `panel_ids_sha256` & `real_rows` bit-exact) — khử hoàn toàn bias −24% ở `5k mixed-case3` (dư <1%).
  - **Đo trực tiếp full-scale server FLOPs cho `FedTGP` và `V2X-HtFL`** trên RTX 3050 (`compute/src/measure_server_fullscale.py` → `compute/raw/server-fullscale-measured.json`, `N_p = 69.993` cho 5k và `106.975` cho 10k, đủ `d ∈ {16, 32, 64, 128, 256}`, kiểm chéo `panel_check` khớp 99,5–99,8%), loại bỏ lỗi phóng đại 5,5–16× khi nhân tuyến tính phần $O(1)$ của `TGP`/`GlobalProto`.
  - Xuất `compute/results/per-round-compute.csv`, `results/per-round-communication-summary.csv`, `results/per-round-communication-seeds.csv` ở cả 2 repo.
- **Cập nhật Google Drive (`1AHt-h76DmJIgqMSqgzP2pvSXqT2FZ0jR`):**
  - Patch đè đúng file ID: `5k - 03. Compute` (`16pDOg2dNVHa_We_OC-w9ueIuuIaWnH9UetSjgkyb8Xs`, full 5.343 client) và `10k - 03. Compute` (`1mLkywJ6byDIFnzjT1HMcx8c5KTgWMOxO6T9rOGV3xqk`, full 10.003 client).
  - Thêm 4 file 9-sheet định dạng đồng nhất: `5k - 04. Per-round Compute` (`1idya0ftiyFsOX19gDV1RMNhITST2mK2rIfQs8ssNkE0`), `5k - 05. Per-round Communication` (`1cUwhzwC0IRv6S5plkPPcHfdMYTchd9bh4Y0TOGs2k_k`), `10k - 04. Per-round Compute` (`1d1CMcLcPVos17IsV8n7zEwCAU4xnNLemZ1KwgW_sIPA`), `10k - 05. Per-round Communication` (`1HvMONp_kgFiq0M8pdpj3tlQ42TOleT2gwmiMDigr0wI`).

## Đã chốt 08/12

- **10k — HOÀN TẤT 100%** ([bàn giao 10k](../../../experiment_10k_clients/docs/operations/continue.md)): 297/297 baseline + 27/27 MobiHet DT,
  checkpoint 333/333, FLOP g1 84/84 + 15/15 + 9/9, payload 90/90, hồ sơ run 324/324, Release `results-10k-final`.
  Reorg đợt 3 (`7ca3520`, 07/12). 08/12 sửa link tài liệu BERT archive sang repo 5k.
- **5k FLOP g1 — 9/9 kịch bản.** Trace cuối `cnn-bigru-nilm-g1` từ `levanloc1806/willow-ferry/1` (COMPLETE, pull 00:33, 4/4 file).
  Ledger `runs/compute-single-g1-dec06/ledger.json` 18/18 trace `done`. CNN-BiGRU FedAvg 1.873,8 Tops; NILM-FL 2,000×.
  MobiHet/ablation g1 đủ 6 backbone ([ablation](../../ablation/README.md)): DT 0,973–1,131× FedAvg, NB 2,01–2,30×.
  Bảng g4096 CNN-BiGRU lưu ở `archive/compute-g4096/cnn-bigru/`.
- **5k reorg đợt 3** ([kế hoạch](reorg-plan.md#đợt-chuyển-thứ-ba--10k-0712-1820-7ca3520-5k-0812-07)): `results/`, `compute/{src,results}`,
  `eval_client/{src,results}`, `ablation/`, `archive/`. 179 bảng trùng SHA-256 trước/sau; sinh lại không đổi byte.
- **Hồ sơ run đồng nhất (owner 08/12)** — mọi run đúng 5 file `RUN.json`, `metrics-r50.json`, `audit.json`, `checkpoints.json`,
  `rounds.jsonl` (chỉ khác số checkpoint full state); `log/` bỏ; `rounds.jsonl` commit vào Git. 5k **423/423** (405 FL + 18 Centralized mới),
  10k **324/324**. Round cuối khớp bảng 747/747.
  - Vì sao trước đây lệch: builder chỉ có ZIP round của DAGSNet/BERT/MobiHet (5k 132/405); `rounds.jsonl` + `log/` bị gitignore; Centralized bị bỏ qua.
  - 5k: 273 lịch sử thiếu lấy từ pull local + DVC `artifacts/5k-final-checkpoints/*` (khôi phục pack 0258–0260 của `dvc-backup-20261129`,
    MD5 khớp) → `scripts/build_rest_rounds_zip.py`; Centralized 50 epoch → `scripts/build_centralized_rounds_zip.py` (DAGSNet s42 = DVC `fl2-central-w1`).
  - 10k: ZIP cũ gắn nhầm nguồn (mixed-case2 FedProto s43 lấy file case1; TinyProto s41 lấy bản `-a3`; BERT pFedES s42/s43, V2X-HTFL s42) →
    `scripts/fix_rounds_zips_dec08.py` (repo 10k): file chính thức local + `round_history` trong manifest checkpoint Release.
- Checkpoint 423/423 VERIFIED (không đổi).

## Eval CPU 5k client — TẠM DỪNG (owner 08/12)

- Coverage ghép cuối: **130/297** ô (`mlp` 36/36, `sae` 36/36, `tabm` 33/36, `mixed-case2` 25/27). 5 ô thiếu của TabM/mixed-case2 là
  arm **NC** (ngoài phạm vi owner 06/12) → 4 kịch bản này đủ trong phạm vi.
- DAGSNet 0/36 ô (đã có shard cho ~10k model, mỗi ô cần 5.343). BERT, CNN-BiGRU, mixed-case1/3 chưa chạy. Owner 08/12: dừng ở đây.
- Collector `client-production-v3.py --collect` đã dừng lúc 08/12 ~01:15 sau khi kéo 696 receipt. **38 kernel CPU DAGSNet** (receipt mở trong
  `runs/client-full-eval-dec05-cpu/client-production-v3-receipts/`) vẫn chạy trên Kaggle tới hết phiên, chưa kéo; không ảnh hưởng ô nào đã ghép.
  Nếu owner mở lại: chạy lại collector rồi `join-complete.py` + `eval_client/src/build_eval_client_view.py`.

## Release `5k-eval-result` (08/12)

[`[FINAL] 5k — bảng kết quả, compute g1 & eval từng client`](https://github.com/odixe06/experiment/releases/tag/5k-eval-result), 9 asset,
SHA-256 khớp `MANIFEST.json`: `5k-results-tables.zip`, `5k-run-dossiers.zip` (423 run, thay 08/12 cùng `MANIFEST.json`), `5k-compute-g1.zip`, `5k-eval-client.zip`
(130 ô, gồm CM từng client `.npz`), CSV MobiHet/ablation/compute, `5k-eval-client-coverage.md`. Đã vào `docs/operations/releases.csv`.

## Rà soát Google Drive — XONG 08/12 01:45 (+07)

Thư mục Drive `1AHt-h76DmJIgqMSqgzP2pvSXqT2FZ0jR` (25 Google Sheets; đọc/ghi qua `rclone` remote `gdrive:` + Drive API).
- Đối chiếu repo: Performance 5k 114 + 10k 108 dòng, Ablation 378 + 270 ô, Compute 5k 114 + 10k 108 dòng, Communication 5k/10k 108 + 108 dòng → **0 lệch** sau sửa.
- Đã sửa trên Drive (cập nhật đè đúng file ID; bản cũ còn trong lịch sử phiên bản Drive):
  Communication MobiHet "Tổng quy đổi MB/xe", "Tổng GB", "SD GB" (5k 9 dòng; 10k điền ô trống TabM/SAE/MLP, sửa mixed-case2);
  10k FeatureBERT PerFed-SKD theo ref s43 chính thức (repo 10k `9c68746`, Release `results-10k-final` đã thay 2 CSV).
- Định dạng 6 file tổng hợp: chỉ in đậm dòng MobiHet; ablation in đậm giá trị tốt hơn (metric cao hơn, compute/byte thấp hơn);
  hàng bảng cao 18 (tiêu đề hai dòng 32); bỏ cột Heterogeneity ở mixed; bỏ hàng/cột nguồn. Centralized để riêng, không xếp hạng.
- **Per-round 18 file — sinh lại 08/12:** 57 khối (5k 26, 10k 31: ô rerun/thay ref) ghi lại từ `rounds.jsonl` dossier; mọi tiêu đề khối
  chuẩn hóa `<kịch bản> | <phương pháp> | seed | R1–R50 (CANPerFL + FT1–FT10, Centralized E1–E50) | view | số client`, bỏ nguồn.
  Xuất lại từ Drive: 747/747 khối khớp dossier từng round và 10 metric; R50 khớp bảng (bảng mixed 5k làm tròn 5 chữ số).
- Repo: Centralized compute khôi phục, tách khỏi xếp hạng (`3071077`).
- **08/12 sheet `Eval 5k client`** trong `5k - 01. Performance`: một sheet, 4 bảng riêng (MLP, SAE, TabM, Mixed case 2; 44 dòng),
  xếp hạng theo macro-F1 gồm cả MobiHet và Ablation G0/NB/NC; mean ± SD qua seed đã đo, cột số seed (TabM không có NC; Mixed case 2 NC 1 seed).
  Nguồn `eval_client/results/<kịch bản>/results.csv`.
- **08/12 sửa link Drive:** upload lại Per-round/Performance đổi gid mọi tab → 552 link (Performance 5k/10k "Xem 3 seed", Index)
  ánh xạ lại theo tên tab; xuất lại kiểm 552/552 gid hợp lệ; số Performance 5k 114/114, 10k 108/108 khớp repo.

## Quyết định chờ owner

- Repo 10k vẫn private (public cần quét lịch sử).

## Quy tắc đang áp dụng (owner)

- Không push kernel mới (08/12). Push nếu mở lại: chỉ qua guard + kernel registry (skill `kaggle-push`).
- Pull/push đa luồng tối đa. Collect = output + checkpoint + receipt Release.
- Full-test từng model client chỉ ở 5k, CPU. Commit + push sau thay đổi đáng kể, không trailer Co-Authored-By.

## Việc tay

Không có.
