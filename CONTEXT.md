# CONTEXT — experiment / FL baselines trên VeReMi NextGen v4 (5.343 xe)

Đọc CONTEXT → [LESSONS](LESSONS.md) + [bài học vận hành](docs/operations/lessons.md) → [bàn giao](docs/operations/continue.md).
Bản đồ tài liệu: [docs/README.md](docs/README.md). Trạng thái từng kịch bản: [experiments/README.md](experiments/README.md).

## Bài toán

IDS V2X 16 lớp, 77 feature/bản tin, học cộng tác: **mỗi xe nhận là một client** (5.343 client, dataset v4
`odixe0502/veremi-nextgen-v4-scaled-per-vehicle`). Repo gom **mọi lần chạy baseline** theo kịch bản; phương pháp đề xuất MobiHet
phát triển ở `../mobihet`. Bản hiện hành là [MobiHet DT](docs/research/mobihet-dt.md).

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

## Trạng thái — 06/12/2026 18:55 (+07), owner dừng phiên, job nền local đã dừng (lệnh bật lại ở bàn giao)

- Kết quả huấn luyện xong: 5k baseline 315/315, checkpoint 423/423; 10k baseline 252/252 (+ mixed 297/297), MobiHet (DT) 27/27 R50,
  checkpoint 333/333 VERIFIED ([danh sách](docs/operations/checkpoint-inventory.csv)).
- **Tên phương pháp chính thức: MobiHet**; DT chỉ là tên phiên bản (owner 06/12).
- Đang đo lại compute theo cấu hình chung (g1: `group_rows` 64, panel 200, seed 42, R50 = bootstrap + R1 + 49×R2) cho mọi phương pháp,
  5k + 10k; nhiều kernel còn QUEUED/RUNNING (owner: chờ, không push lại). Số g4096 cũ bị đệm → archive.
- Eval full-test từng model client (5k, CPU): 114/297 ô; phạm vi owner: mixed-case2, tabm, dagsnet; BERT chưa có đường eval CPU.
- Release: mọi Release 5k/mobihet public, gắn nhãn [FINAL]/[ARCHIVE] + chỉ mục `docs/operations/releases.csv`; repo 10k còn private.
- Kế hoạch tổ chức lại repo + hồ sơ run cùng mẫu (owner 06/12): [reorg-plan](docs/operations/reorg-plan.md) — làm sau khi compute xong.
- Owner: pull/push luôn đa luồng tối đa (`release_fetch.py` 16 range, pull `-j 64`, `release-states.py --jobs 8`).
- **Chọn account/kiểm kernel bằng kernel registry** của skill kaggle-push (`kernel_registry.py slots|active|show`); không quét status hàng loạt.
  Account owner tạm dừng push: `~/.kaggle/kernel-push-locks/paused-accounts.txt`.
- [Bàn giao chung 5k + 10k](docs/operations/continue.md).

## Cần biết → mở

| câu hỏi | tài liệu |
|---|---|
| Đang chạy gì, bước tiếp, việc tay? | [continue](docs/operations/continue.md) |
| Phương pháp hiện hành và ablation? | [MobiHet DT](docs/research/mobihet-dt.md) |
| Eval từng model client trên toàn test (5k)? | [eval_client_view/](eval_client_view/README.md) (sinh bằng `python scripts/build_eval_client_view.py`) |
| Kết quả baseline từng kịch bản? | [experiments/](experiments/README.md) (sinh bằng `python scripts/experiments_status.py`) |
| Cấu hình chung, cách chấm | [protocol](docs/research/protocol.md), [methods](docs/research/methods.md) |
| Code: DAGSNet + 4 backbone + mixed | `core/`, `methods/`, `scripts/run_fl.py`, `scripts/run_mixed_fl.py`, `scripts/run_central*.py` |
| Code: FeatureBERT FL | [bert/](bert/README.md) (chạy với cwd `bert/`) |
| Compute | [compute](docs/research/compute.md), `scripts/compute/` |
| Dataset, model, máy | [knowledge/](knowledge/README.md) |
| Kaggle, lỗi kernel, backup | [kaggle](docs/operations/kaggle.md), [sổ lỗi](docs/operations/notebook-errors.md), [backup](docs/operations/backup.md) |
