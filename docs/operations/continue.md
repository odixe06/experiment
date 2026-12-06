# Bàn giao 5k + 10k — 06/12/2026 18:55 (+07), owner dừng phiên

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](lessons.md), [protocol](../research/protocol.md),
[kế hoạch tổ chức lại](reorg-plan.md). Lịch sử: [bàn giao 18:50 đầy đủ](../archive/continue-20261206-1850-before-stop.md) ·
[trước khi tắt máy 14:00](../archive/continue-20261206-before-shutdown.md).

**18:55: đã dừng mọi job nền local** (collector compute 5k/10k, eval CPU, collector rerun). Kernel Kaggle vẫn chạy. Danh sách kernel
và lệnh bật lại ở mục *Bật lại*. Mọi collector đọc state từ ledger/file nên chạy lại là nối tiếp được.

## Trạng thái (06/12 18:50)

- **Kết quả huấn luyện xong cả hai quy mô.**
  - 5k: checkpoint **423/423 VERIFIED**, hết rerun; BERT pFedES s42 `buidinh0303/quillwort-sluice/1` đã thay số.
  - 10k: baseline 252/252 (cộng mixed 297/297). MobiHet (phiên bản DT) **27/27 R50** đã vào `reports/10k-mobihet-dt-results.csv`
    (`report-final.py --remaining`). Checkpoint **333/333 VERIFIED**; trung gian 23/24 (`teasel-causeway` LOST, chuỗi đã chạy lại).
- **Đo lại compute theo cấu hình chung** (owner 06/12): panel 200, seed 42, 2 round eager, `group_rows` 64 (1 client/bước),
  R50 = bootstrap + R1 + 49×R2, eval tính riêng. Áp dụng mọi phương pháp, cả 5k và 10k. Bản cũ g4096 bị đệm 3,8–19× → archive.
  - Mixed 5k: 15 baseline g1 đã vào bảng. Arm DT: case2 đủ; case1 NB+NC từ `huygia1611/heron-count-c1b/1`. Kernel này ERROR chỉ ở
    cell verify (tên thiếu `-g1`); trace hợp lệ, đã kéo về `runs/compute-mixed-g1-dec04/pulls/`. Còn case1 DT+G0, case3 NC:
    `anduyvo06/kestrel-count-c1a/1` RUNNING. Bản build cũ nên sẽ ERROR theo cách tương tự; kiểm trace rồi dùng (bài học 06/12).
  - Đơn model 5k (14 baseline + DT/G0/NB/NC × 6 backbone): 11 kernel, ledger `runs/compute-single-g1-dec06/ledger.json`.
    COMPLETE: bert a/b/c (đã kéo). RUNNING: dagsnet b/c, smallnet a. QUEUED: dagsnet a, bigru a/b/c, smallnet b.
  - Mixed 10k: 15/15 baseline g1 đã kéo. V2X case1 build lại từ source a4 (`hiulhuy/…g1a4-flops/1`): COMPLETE, **chưa publish**.
    V2X case3 a4 (`datninhz/…case3…g1a4-flops/1`): QUEUED từ 15:49.
  - Đơn model 10k: 7 kernel, ledger `runs/single-10k-cost-g1/submissions.json`. Đã có trace: bert g1a/g1b.
    RUNNING: dagsnet g1a/g1b, cnn g1b. QUEUED: cnn g1a `tamnp2807`, small `minhtran0601`. 70/84 trace còn thiếu.
  - DT 10k (9 kịch bản): 3 kernel. `trietbackup/dt10k-g1count-b/1` COMPLETE (đã kéo).
    QUEUED: `nlphk252/dt10k-g1count-a/1`, `hiulhuy/dt10k-g1count-c/1`.
  - Owner 17:31: kernel QUEUED cứ để chờ, không hủy/push lại.
- **Eval CPU 5k client:** 114/297 ô đã ghép (`eval_client_view/`); vòng v3 xong `CLIENT_CPU_V3_DONE 46 46`. Phạm vi owner: chỉ
  mixed-case2, tabm, dagsnet (`ACTIVE_SCENARIOS`); BERT chưa có đường eval CPU. Có ô ghép mới chưa commit (`eval_client_view/*`).
- **Release:** mọi Release của `odixe06/experiment` + `odixe06/mobihet` đã **public**; đã quét credential (orico: 1 hit là dòng cảnh báo
  wandb, không có key). Repo 10k `dangvanhoang1711/experiment_10k_clients` vẫn **private** (đổi = owner quyết + quét lịch sử).
  Đổi tiêu đề theo nhóm `[FINAL]/[FINAL+HISTORY]/[DATA]/[ARCHIVE]`; ARCHIVE = pre-release; tag giữ nguyên.
  Chỉ mục từng asset: `docs/operations/releases.csv` (cả 2 repo), sinh bằng `scripts/release_index.py`; đổi nhãn bằng `scripts/release_relabel.py`.
  Đã xóa 4 release rỗng `kaggle-10k-recovery-20261202-013…016` (owner).
- **Teammate:** trên `checkpoints-5k-rerun-20261204` có `5k-single-mobihet-nb-nc-rounds.zip` (54/54), `5k-dagsnet-baseline-rounds.zip` (39/39),
  `5k-bert-baseline-rounds.zip` (39/39). Mỗi ZIP kiểm R1–50 và F1/accuracy R50 khớp bảng, có `MANIFEST.json`; builder
  `runs/teammate-rounds-dec06/build_zip.py`. NB case1 s42/s43 cũng ở release này. CANPerFL 50 round dùng chung FedAvg.
- **Truyền tải đa luồng** (owner): `scripts/release_fetch.py` tải asset bằng 16 range song song (~13 MB/s, trước ~2,4);
  `restore_release_backup.py` và `scan_tar_release.py` đã dùng nó. Pull Kaggle `-j 64`; upload `release-states.py --jobs 8`.

## Việc tiếp theo — theo thứ tự

1. **Bật lại collector** (mục dưới), chờ kernel compute xong.
2. **Publish compute g1** khi đủ trace:
   - 5k đơn model: `python scripts/compute/report.py <pull dirs>` + `report_detail.py` → `experiments/<kịch bản>/compute*.csv` +
     bảng `docs/research/compute.md`. Arm DT đơn model → `experiments/mobihet-dt-compute-5k.csv` + mục compute `mobihet-ablation.md`.
   - 5k mixed DT arm (heron + kestrel) → `experiments/mobihet-dt-compute-5k.csv`.
   - 10k V2X: `python runs/mixed-10k-compute-g1-dec05/publish.py && python scripts/experiments_status.py` (cwd 10k; case1 đã có
     trace, case3 chờ).
   - 10k đơn model: `reports/10k-single-model-compute-g1.csv` (collector tự viết khi đủ 84) → thay `reports/10k-single-model-compute.csv`,
     bản cũ vào `reports/archive/`.
   - 10k DT: `count-dt-g1-r50.csv` → `reports/10k-mobihet-dt-compute.csv`, so với baseline g1, sửa `docs/research/single-10k-cost.md`
     (bảng FLOP đang là bản cũ, đã ghi chú).
3. **Tổ chức lại repo theo [reorg-plan.md](reorg-plan.md)** (owner 06/12), làm sau bước 2:
   - Khung thư mục theo loại nội dung. Tên phương pháp chính thức **MobiHet** (DT = phiên bản); bản cũ vào `archive/`.
   - **Hồ sơ mỗi run cùng một mẫu** (mục 5 của kế hoạch): ref từng phiên, source/config, `rounds.jsonl`, metric R50, audit,
     checkpoint R50 + checkpoint giữa phiên. Thiếu thì báo MISSING; checkpoint giữa phiên còn thiếu thì upload.
   - Release `results-5k-final` / `results-10k-final`.
   - README ngắn + `INDEX.md`.
4. Eval CPU 5k: mở thêm kịch bản = owner quyết; BERT cần probe giá CPU trước.

## Bật lại (Python `/home/odixe/Tools/miniconda3/envs/nckh/bin/python`, mỗi lệnh `nohup … >> <log> 2>&1 &`)

Trước tiên: mount ORICO (/run/media/odixe/ORICO); `python .agents/skills/kaggle-push/scripts/kernel_registry.py active` (cache;
`--refresh` có thể chết vì timeout một account). Không quét status hàng loạt.

cwd `~/project/experiment`:
- `python runs/compute-single-g1-dec06/drive.py collect` → log `runs/compute-single-g1-dec06/collect.log` (11 kernel đơn model 5k).
- `bash runs/compute-mixed-g1-dec04/collect-only.sh` → `collect-only.log` (kestrel; heron đã kéo).
- Eval CPU (chỉ để kéo kernel đã push; vòng v3 đã xong): `python runs/client-full-eval-dec05-cpu/client-production.py --collect`,
  `client-production-supplement.py --collect`, `tabm-production.py --collect`, `client-production-v3.py --collect`,
  `bash runs/client-full-eval-dec05-cpu/join-loop.sh`. Sau đó `python scripts/build_eval_client_view.py` rồi commit `eval_client_view/`.
- Không cần bật lại `runs/rerun-dec05/collect.py` (hết rerun 5k).

cwd `~/project/experiment_10k_clients`:
- `python scripts/compute/collect_single_10k_count.py --loop 1200 --run runs/single-10k-cost-g1 --report-args "--group-rows 64 --expect 84 --out reports/10k-single-model-compute-g1.csv"` → `runs/single-10k-cost-g1/collect.log`.
- `python runs/mobihet-dt-single-10k-20261202/collect-count-dt-g1.py` → `collect-count-dt-g1.log`.
- `python runs/mixed-10k-compute-g1-dec05/build_push_collect.py` → `run.log` (chỉ còn collect V2X case3; không push mới vì job đã có ref).
- Driver DT `remaining-dec05.py` đã xong (`DT10K_REMAINING_AUDITED`), không bật lại.

Sau mỗi thay đổi: `python runs/rerun-dec05/github-checkpoint-inventory-now.py && python scripts/checkpoint_inventory.py`;
commit + push các repo (không trailer Co-Authored-By).

## Quy tắc đang áp dụng (owner)

- Push kernel chỉ qua guard + kernel registry (skill `kaggle-push`). Chọn account ít queue theo lịch sử registry, tránh
  `sonlebaodac`, `minhgia2026`, `heykewtiie`. Dừng push mới trên `dinhan25`, `annhannh331`, `emtrangtri`, `chuchimnon`
  (`~/.kaggle/kernel-push-locks/paused-accounts.txt`).
- Pull/push luôn đa luồng tối đa. Kiểm GitHub trước khi pull checkpoint; xóa bản local trùng digest với Release.
- Collect = output + checkpoint đã pull + receipt Release. Dùng số bản thay thế sau khi audit; dòng cũ và ref vào archive.
- Trước khi public Release: quét credential (bài học 30/11), xem ngữ cảnh hit đã che giá trị.
- Full-test từng model client chỉ ở 5k, CPU; GPU chỉ khi owner cho phép.
- Commit + push sau thay đổi đáng kể, không trailer Co-Authored-By. Skill chỉ ở `.agents/skills` của repo.

## Việc tay

Không có. Quyết định chờ owner: public repo 10k (cần quét lịch sử trước).
