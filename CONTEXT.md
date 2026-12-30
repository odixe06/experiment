# CONTEXT — experiment / FL baselines trên VeReMi NextGen v4 (5.343 xe)

Đọc CONTEXT → [LESSONS](LESSONS.md) + [bài học vận hành](docs/operations/lessons.md) → [bàn giao](docs/operations/continue.md).
Bản đồ tài liệu: [docs/README.md](docs/README.md). Trạng thái từng kịch bản: [results/README.md](results/README.md).

## Bài toán

IDS V2X 16 lớp, 77 feature/bản tin, học cộng tác: **mỗi xe nhận là một client** (5.343 client, dataset v4
`trietbackup/veremi-nextgen-v4-scaled-per-vehicle`). Repo gom **mọi lần chạy baseline** theo kịch bản; phương pháp đề xuất MobiHet
phát triển ở `../mobihet`. Bản hiện hành là [MobiHet (phiên bản DT)](docs/research/mobihet.md).

## Quyết định owner

- 12/12: Loại checkpoint ablation G0 khỏi artifact hội nghị trên `MobiHet-Public`. Phạm vi checkpoint suy luận chính thức còn 774 run. Giữ ledger gốc để truy vết kết quả nội bộ.

- 29/10: protocol chung ([protocol](docs/research/protocol.md)): 50 round, mọi client mỗi round, 1 epoch local trên fold train + val,
  batch 64, AdamW cosine 1e-3 → 1e-5; headline r50; model toàn cục chấm toàn test, model riêng chấm test của chính xe. Đủ 10 metric.
- 20/11 (gộp repo, phiên này):
  - Repo đổi tên **`experiment`** (GitHub `odixe06/experiment`, thư mục `~/project/experiment`); nhánh codex `mobihet-v4-relkd`
    đã merge; `fl_veremi_bert` nhập bằng subtree vào [bert/](bert/) (giữ lịch sử).
  - **Mỗi thư mục `experiments/<kịch bản>` = một kịch bản** (08/12 đổi thành `results/<kịch bản>/` + `compute/results/<kịch bản>/`).
    Kịch bản: `dagsnet`, `bert`, `tabm`, `sae`, `mlp`, `cnn-bigru`, `mixed-case1..3`.
  - Mỗi kịch bản: **14 phương pháp + centralized, mỗi cái 3 seed (41/42/43)**. 14 = FedAvg, FedProx, AFPHA, FD-IDS, APFed, LwFedNIDS,
    V2X-HtFL, CANPerFL, TinyProto, pFedES, NILM-FL, FedTGP, PerFed-SKD, FedProto. **SCAFFOLD bỏ hẳn.**
  - Mixed case: chỉ 5 phương pháp dị thể (FedProto, FedTGP, TinyProto, V2X-HtFL, pFedES); 9 phương pháp gộp θ + centralized = **N/A**.
  - Centralized: giữ s42 đã có của DAGSNet và CNN-BiGRU; chạy mới s41/s43 cho hai model này, chạy đủ 3 seed cho BERT, TabM, MLP,
    SAE (SAE centralized = **`sae-ce`**, cùng mạng + CE-only như bản FL).
  - Compute: **chỉ FLOP** (đếm op), bỏ GPU-time vì khác phần cứng; job không vừa GPU local thì đếm trên Kaggle.
- Task < 1 h chạy local (RTX 3050 4 GB, env conda `nckh`); task dài chạy Kaggle (account ở `~/.kaggle/accounts`, quota live).

## Trạng thái — 09/12/2026 (+07)

- **09/12 đồng nhất 5k/10k + compute/comm per-round full-client:**
  - Push toàn bộ file profiler gốc g1 vào `compute/raw/` + `experiment_manifest.json` (5k: 141 `*.count.json`; 10k: 106 `*.count.json` + 17 mixed `flops.json`). Đồng nhất cấu trúc 2 repo (xóa `CLAUDE.md` ở 10k, dời file cũ trong `10k/results/` sang `artifacts/10k-results/` và `archive/results-legacy/`, thêm `10k/results/scenarios.json` và `10k/compute/README.md`).
  - Dựng bảng per-round full-client: `compute/results/per-round-compute.csv` (scale client theo dòng/trọng số backbone cho mixed, đo trực tiếp full-scale server `FedTGP`/`V2X-HtFL` tại `N_p = 69.993` / `106.975` bằng `compute/src/measure_server_fullscale.py`, sửa triệt để lỗi `Server GFLOPs = 0` và `Unattributed`), `results/per-round-communication-{summary,seeds}.csv`.
  - Google Drive (`1AHt-h76DmJIgqMSqgzP2pvSXqT2FZ0jR`): cập nhật đè `5k/10k - 03. Compute` sang full-client; thêm 4 file 9-sheet đồng nhất `5k/10k - 04. Per-round Compute` & `05. Per-round Communication`.
- **10k — HOÀN TẤT 100%** (repo `experiment_10k_clients`): 297/297 baseline + 27/27 MobiHet DT, checkpoint 333/333, FLOP g1 84/84 + 15/15 + 9/9,
  payload 90/90, hồ sơ run 324/324, Release `results-10k-final`. Reorg đợt 3 xong.
- **5k:** điểm cuối, biểu đồ 50 round, payload, NB/NC, checkpoint 423/423 VERIFIED, hồ sơ run 423/423 (405 FL + 18 Centralized; 5 file như nhau, `rounds.jsonl` trong Git) — XONG.
  **FLOP g1 9/9 kịch bản** (trace cuối `levanloc1806/willow-ferry/1`, 08/12); MobiHet/ablation g1 đủ 6 backbone + 3 mixed.
  **Reorg đợt 3 xong** (08/12): `results/`, `compute/{src,results}`, `eval_client/{src,results}`, `ablation/`, `archive/`.
- **Owner 08/12: không push kernel mới.** Eval CPU 5k client **130/297** ô (đủ phạm vi `mlp`, `sae`, `tabm`, `mixed-case2`; ô thiếu = NC ngoài phạm vi).
  DAGSNet 0/36 ô; owner 08/12 **tạm dừng eval** ở phạm vi này.
- **Tên phương pháp chính thức: MobiHet**; DT chỉ là tên phiên bản (owner 06/12).
- Release: mọi Release 5k/mobihet public, nhãn [FINAL]/[ARCHIVE] + chỉ mục `docs/operations/releases.csv`; repo 10k còn private.
  Release **`5k-eval-result`** (08/12): bảng kết quả, hồ sơ run, compute g1, eval từng client.
- Owner: pull/push luôn đa luồng tối đa. Chọn account/kiểm kernel bằng kernel registry (`kernel_registry.py slots|active|show`).
- [Bàn giao chung 5k + 10k](docs/operations/continue.md).

## Cần biết → mở

| câu hỏi | tài liệu |
|---|---|
| Đang chạy gì, bước tiếp, việc tay? | [continue](docs/operations/continue.md) |
| Phương pháp hiện hành và ablation? | [MobiHet (phiên bản DT)](docs/research/mobihet.md) |
| Eval từng model client trên toàn test (5k)? | [eval_client/results/](eval_client/results/README.md) (sinh bằng `python eval_client/src/build_eval_client_view.py`) |
| Kết quả baseline từng kịch bản? | [results/](results/README.md) (sinh bằng `python scripts/experiments_status.py`) |
| Cấu hình chung, cách chấm | [protocol](docs/research/protocol.md), [methods](docs/research/methods.md) |
| Code: DAGSNet + 4 backbone + mixed | `core/`, `methods/`, `scripts/run_fl.py`, `scripts/run_mixed_fl.py`, `scripts/run_central*.py` |
| Code: FeatureBERT FL | [bert/](bert/README.md) (chạy với cwd `bert/`) |
| Compute | [compute](compute/README.md), `compute/src/`, `compute/results/` |
| Dataset, model, máy | [knowledge/](knowledge/README.md) |
| Kaggle, lỗi kernel, backup | [kaggle](docs/operations/kaggle.md), [sổ lỗi](docs/operations/notebook-errors.md), [backup](docs/operations/backup.md) |
