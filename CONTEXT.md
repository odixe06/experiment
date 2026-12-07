# CONTEXT — experiment / FL baselines trên VeReMi NextGen v4 (5.343 xe)

Đọc CONTEXT → [LESSONS](LESSONS.md) + [bài học vận hành](docs/operations/lessons.md) → [bàn giao](docs/operations/continue.md).
Bản đồ tài liệu: [docs/README.md](docs/README.md). Trạng thái từng kịch bản: [experiments/README.md](experiments/README.md).

## Bài toán

IDS V2X 16 lớp, 77 feature/bản tin, học cộng tác: **mỗi xe nhận là một client** (5.343 client, dataset v4
`odixe0502/veremi-nextgen-v4-scaled-per-vehicle`). Repo gom **mọi lần chạy baseline** theo kịch bản; phương pháp đề xuất MobiHet
phát triển ở `../mobihet`. Bản hiện hành là [MobiHet (phiên bản DT)](docs/research/mobihet.md).

## Quyết định owner

- 29/10: protocol chung ([protocol](docs/research/protocol.md)): 50 round, mọi client mỗi round, 1 epoch local trên fold train + val,
  batch 64, AdamW cosine 1e-3 → 1e-5; headline r50; model toàn cục chấm toàn test, model riêng chấm test của chính xe. Đủ 10 metric.
- 20/11 (gộp repo, phiên này):
  - Repo đổi tên **`experiment`** (GitHub `odixe06/experiment`, thư mục `~/project/experiment`); nhánh codex `mobihet-v4-relkd`
    đã merge; `fl_veremi_bert` nhập bằng subtree vào [bert/](bert/) (giữ lịch sử).
  - **Mỗi thư mục `experiments/<kịch bản>` = một kịch bản**, cấu trúc đồng nhất: `README.md` (sinh), `results.csv`, `compute.csv`.
    Kịch bản: `dagsnet`, `bert`, `tabm`, `sae`, `mlp`, `cnn-bigru`, `mixed-case1..3`.
  - Mỗi kịch bản: **14 phương pháp + centralized, mỗi cái 3 seed (41/42/43)**. 14 = FedAvg, FedProx, AFPHA, FD-IDS, APFed, LwFedNIDS,
    V2X-HtFL, CANPerFL, TinyProto, pFedES, NILM-FL, FedTGP, PerFed-SKD, FedProto. **SCAFFOLD bỏ hẳn.**
  - Mixed case: chỉ 5 phương pháp dị thể (FedProto, FedTGP, TinyProto, V2X-HtFL, pFedES); 9 phương pháp gộp θ + centralized = **N/A**.
  - Centralized: giữ s42 đã có của DAGSNet và CNN-BiGRU; chạy mới s41/s43 cho hai model này, chạy đủ 3 seed cho BERT, TabM, MLP,
    SAE (SAE centralized = **`sae-ce`**, cùng mạng + CE-only như bản FL).
  - Compute: **chỉ FLOP** (đếm op), bỏ GPU-time vì khác phần cứng; job không vừa GPU local thì đếm trên Kaggle.
- Task < 1 h chạy local (RTX 3050 4 GB, env conda `nckh`); task dài chạy Kaggle (account ở `~/.kaggle/accounts`, quota live).

## Trạng thái — 07/12/2026 15:55 (+07), đã dừng sạch trước khi tắt máy

- **10.003 clients (10k) — HOÀN TẤT 100% (repo `experiment_10k_clients`, HEAD `dd8e8df`):**
  - Điểm cuối: 297/297 baseline + 27/27 MobiHet (DT); checkpoint 333/333 VERIFIED.
  - Payload: **270/270 lượt / 90/90 dòng** (`reports/10k-single-model-communication*.csv`) + 27/27 MobiHet DT.
  - FLOPs g1 (`group_rows=64`): **84/84 đơn model**, **15/15 mixed baseline** (đủ V2X case 1 & 3 a4), **9/9 MobiHet DT** (đủ 9/9 tỷ số, `cnn-bigru-attention = 1.162034`) → đã đưa vào `compute/results/` (giữ symlink ở `reports/`).
  - Lịch sử 50 round: 8 ZIP (12,6 MB, 321/324 exact R50 + 3 BERT `PROXY_SAME_SEED_HISTORY` trong `MANIFEST.json`) + 3 bảng FLOPs g1 + 2 bảng payload đã lên Release **`results-10k-final`** (13/13 asset verified).
  - Hồ sơ run đồng nhất: **324/324** (`results/<kịch bản>/runs/<method>-s<seed>/`) + `ablation/README.md` (N/A).
- **5.343 clients (5k) — gần xong toàn bộ (repo `experiment`):**
  - Điểm cuối, biểu đồ 50 round, payload, NB/NC, checkpoint 423/423 VERIFIED: **XONG**.
  - Hồ sơ run đồng nhất: **405/405** (`results/<kịch bản>/runs/<method>-s<seed>/`, `missing_ref=0`).
  - **FLOPs g1:** đã chốt **8/9 kịch bản** (`dagsnet`, `bert`, `tabm`, `sae`, `mlp`, `mixed-case1..3`). Riêng `cnn-bigru` đã có **17/18 trace `done`** (đủ FedAvg + 4 arm DT/G0/NB/NC + 12/13 baseline); chỉ còn **đúng 1 trace cuối** `cnn-bigru-nilm-g1` đang chạy riêng trên **`anduyvo06/amber-creek/1`** (đẩy 15:52, quota `12.66h`).
  - **Eval CPU 5k client:** **130/297** ô (`mlp` 36/36, `sae` 36/36, `tabm` 33/36, `mixed-case2` 25/27). Hôm nay đẩy thêm **51 shard DAGSNet** (waves 1–3: 33 + 11 + 7, 0 failed). BERT chưa có đường eval CPU.
- **GitHub Releases (36/36 đúng chuẩn tiêu đề + `prerelease`):** đã sửa 2 release `odixe06/mobihet` sang `[ARCHIVE] 5k — ...` (`prerelease=True`), sửa tiêu đề `checkpoints-10k-mobihet-dt-v1`, cập nhật `releases.csv` 10k.
- **Tên phương pháp chính thức: MobiHet**; DT chỉ là tên phiên bản (owner 06/12).
- **Sau khi reboot:** bật lại collector 5k (`drive.py collect` cho `anduyvo06/amber-creek/1`, `client-production-v3.py --collect`, `join-loop.sh`, `dec07-refresh-and-push.sh`). Khi `amber-creek/1` xong → xuất bảng `cnn-bigru` g1 (9/9) → hoàn tất reorg đợt 3 theo [reorg-plan.md](docs/operations/reorg-plan.md).
- Release: mọi Release 5k/mobihet public, gắn nhãn [FINAL]/[ARCHIVE] + chỉ mục `docs/operations/releases.csv`; repo 10k còn private.
- Đã chuyển đợt 1 ([archive](archive/README.md), [ablation](ablation/README.md)) và đợt 2 (`results/mobihet/`, `ablation/{results,communication}.csv`, `archive/scripts/` cả 5k + 10k). Chuyển đợt 3 (thư mục đang có collector ghi) theo [kế hoạch](docs/operations/reorg-plan.md) sau khi đủ trace và xuất bảng g1.
- Owner: pull/push luôn đa luồng tối đa (`release_fetch.py` 16 range, pull `-j 64`, `release-states.py --jobs 8`).
- **Chọn account/kiểm kernel bằng kernel registry** của skill kaggle-push (`kernel_registry.py slots|active|show`); không quét status hàng loạt.
  Account owner tạm dừng push: `~/.kaggle/kernel-push-locks/paused-accounts.txt`.
- [Bàn giao chung 5k + 10k](docs/operations/continue.md).

## Cần biết → mở

| câu hỏi | tài liệu |
|---|---|
| Đang chạy gì, bước tiếp, việc tay? | [continue](docs/operations/continue.md) |
| Phương pháp hiện hành và ablation? | [MobiHet (phiên bản DT)](docs/research/mobihet.md) |
| Eval từng model client trên toàn test (5k)? | [eval_client_view/](eval_client_view/README.md) (sinh bằng `python scripts/build_eval_client_view.py`) |
| Kết quả baseline từng kịch bản? | [experiments/](experiments/README.md) (sinh bằng `python scripts/experiments_status.py`) |
| Cấu hình chung, cách chấm | [protocol](docs/research/protocol.md), [methods](docs/research/methods.md) |
| Code: DAGSNet + 4 backbone + mixed | `core/`, `methods/`, `scripts/run_fl.py`, `scripts/run_mixed_fl.py`, `scripts/run_central*.py` |
| Code: FeatureBERT FL | [bert/](bert/README.md) (chạy với cwd `bert/`) |
| Compute | [compute](docs/research/compute.md), `scripts/compute/` |
| Dataset, model, máy | [knowledge/](knowledge/README.md) |
| Kaggle, lỗi kernel, backup | [kaggle](docs/operations/kaggle.md), [sổ lỗi](docs/operations/notebook-errors.md), [backup](docs/operations/backup.md) |
