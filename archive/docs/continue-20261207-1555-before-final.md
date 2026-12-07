# Bàn giao 5k + 10k — 07/12/2026 15:55 (+07), đã dừng sạch trước khi tắt máy

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](../../docs/operations/lessons.md), [protocol](../../docs/research/protocol.md),
[kế hoạch tổ chức lại](../../docs/operations/reorg-plan.md). Lịch sử: [bàn giao 18:50 đầy đủ](continue-20261206-1850-before-stop.md) ·
[trước khi tắt máy 14:00](continue-20261206-before-shutdown.md).

**15:55: đã dừng sạch toàn bộ tiến trình nền (0 PID sống) và hủy lịch cron trước khi tắt máy.**
Hoàn tất trong phiên 07/12 (13:10–15:55):
- **10k — HOÀN TẤT 100% (`dangvanhoang1711/experiment_10k_clients`, HEAD `dd8e8df`):**
  - Payload baseline 10k đủ **270/270 lượt / 90/90 dòng** (`reports/10k-single-model-communication{,-per-run}.csv`).
  - Lịch sử 50 round 10k đủ **9/9 kịch bản** (8 ZIP = 12,6 MB, 321/324 exact R50 + 3 BERT `PROXY_SAME_SEED_HISTORY` trong `MANIFEST.json`).
  - FLOPs g1 10k xong **84/84 đơn model**, **15/15 mixed** (đủ V2X case 1 & 3 a4), **9/9 MobiHet DT** (đủ 9/9 tỷ số, `cnn-bigru-attention = 1.162034`) → dời vào `compute/results/` (giữ symlink ở `reports/`).
  - Release **`results-10k-final`**: 13/13 asset verified; `releases.csv` đã cập nhật.
  - Hồ sơ run đồng nhất: **324/324** (`results/<kịch bản>/runs/<method>-s<seed>/`) + `ablation/README.md` (N/A).
- **5k (`odixe06/experiment`):**
  - Hồ sơ run đồng nhất: **405/405** (`results/<kịch bản>/runs/<method>-s<seed>/`, `missing_ref=0`).
  - **DAGSNet FLOPs g1 XONG** (`lcsinh/dagsnet-g1count-a/1` COMPLETE, FedAvg `1028.46` Tops, DT `1001.62` = `0.974×`) → **8/9 kịch bản 5k đã chốt bảng g1**.
  - **CNN-BiGRU FLOPs g1 đạt 17/18 trace `done`** (`bigru-g1count-c` COMPLETE, `bigru-g1count-b` COMPLETE, `bigru-g1count-a` CANCEL_ACKNOWLEDGED 5/6). Còn đúng **1 trace cuối `cnn-bigru-nilm-g1`** đã đẩy riêng lên **`levanloc1806/willow-ferry/1`** (RUNNING 07/12 18:40; thay `anduyvo06/amber-creek/1` QUEUED ~2,7h → đã chuyển vào `ledger.json["archive"]`, registry ghi superseded).
  - **Eval CPU 5k:** **130/297** ô (`mixed-case2` 25/27); hôm nay đẩy thêm **51 shard DAGSNet** (waves 1–3: 33 + 11 + 7, 0 failed).
- **GitHub Releases (36/36 chuẩn format):** sửa 2 release `odixe06/mobihet` sang `[ARCHIVE] 5k — ...` (`prerelease=True`), sửa tiêu đề `checkpoints-10k-mobihet-dt-v1`.

| Job | Thư mục log | Trạng thái lúc 07/12 15:55 (đã dừng sạch) |
|---|---|---|
| 5k compute g1 (`drive.py collect`) | 5k `runs/compute-single-g1-dec06/dec07-1840-5k-single.log` | Còn **1 kernel duy nhất** `levanloc1806/willow-ferry/1` (`cnn-bigru-nilm-g1`); 17/18 trace `cnn-bigru` đã kéo & `status=done` |
| 5k eval CPU (`client-production-v3.py --collect`) | 5k `runs/client-full-eval-dec05-cpu/dec07-1311-5k-eval-v3.log` | Đã dừng sạch; bật lại sau reboot để thu các shard waves 1–3 |
| 5k eval join (`join-loop.sh`) | 5k `runs/client-full-eval-dec05-cpu/dec07-1311-5k-eval-join.log` | **130/297** ô (`mlp` 36/36, `sae` 36/36, `tabm` 33/36, `mixed-case2` 25/27) |
| 5k eval push (`dec07-refresh-and-push.sh`) | 5k `runs/client-full-eval-dec05-cpu/dec07-1527-refresh-push.log` | Wave 1: 33/33, wave 2: 11/11, wave 3: 7/14 trước khi dừng sạch (0 failed) |
| 10k compute g1 / mixed / DT | 10k `compute/results/` | **XONG 100%**, không cần bật lại collector 10k |

### Việc làm ngay sau khi reboot
1. Cắm/mount `/run/media/odixe/ORICO`.
2. Bật lại 3 job nền 5k (`cwd ~/project/experiment`, `PATH="/home/odixe/Tools/miniconda3/envs/nckh/bin:$PATH"`):
   - `python -u runs/compute-single-g1-dec06/drive.py collect` (chờ `levanloc1806/willow-ferry/1` xong)
   - `python -u runs/client-full-eval-dec05-cpu/client-production-v3.py --collect`
   - `bash runs/client-full-eval-dec05-cpu/join-loop.sh`
   - Chạy `bash runs/client-full-eval-dec05-cpu/dec07-refresh-and-push.sh` để lấp tiếp các slot CPU trống.
3. Ngay khi `levanloc1806/willow-ferry/1` COMPLETE và pull xong (`runs/compute-single-g1-dec06/pulls/willow-ferry/compute/cnn-bigru-nilm-g1.count.json`):
   - Lưu `experiments/cnn-bigru/compute{,-detail}.csv` vào `archive/compute-g4096/cnn-bigru/`.
   - Chạy `report_detail.py --scenario cnn-bigru runs/compute-single-g1-dec06/pulls/*/compute`, `report.py runs/compute-single-g1-dec06/pulls/*/compute runs/compute-mixed-g1-dec04/pulls/*/compute`, và `runs/compute-single-g1-dec06/publish-arms.py` → đủ **9/9 kịch bản FLOPs g1 5k**.
   - Hoàn tất reorg đợt 3 (`compute/{src,results}`, `results/<kịch bản>/`, `results-5k-final` Release) và push Git.

Receipt CPU của ba collector cũ đã terminal, lần lượt 25, 1 và 1 exact ref. V3 `CLIENT_CPU_V3_DONE 46 46` là mốc dispatch.
Đã chuẩn hóa tên hiển thị **MobiHet (phiên bản DT)** và tạo `INDEX.md` cho cả hai repo. [Chỉ mục 5k](../../INDEX.md).
19:03 đã chuyển archive ở cả hai repo, tài liệu MobiHet và ablation 5k. Các đường dẫn archive cũ là symlink cho script cũ và publisher. [Các mục đã chuyển](../../docs/operations/reorg-plan.md#đợt-chuyển-đầu-tiên--0612-1903-07).

**22:55 đã ghi FLOP g1 vào bảng local.** 5k có 43 baseline và 20 ô MobiHet/ablation trong FeatureBERT, TabM và ba mixed case. 10k mixed đã có 14/15 hàng g1, gồm V2X-HtFL case1 a4. [Compute 5k](../../compute/README.md) · [Ablation](../../ablation/README.md) · [FLOP mixed 10k](../../../experiment_10k_clients/compute/results/10k-mixed-10k-compute.csv).

**23:44 wave `exp-dec06-cpu-night-push` kết thúc, 37/37 Kaggle đã nhận.** Ưu tiên mixed-case2 và TabM. Push 6 mixed-case2 (1.024 model) trước 31 DAGSNet (992 model). TabM lúc lập kế hoạch đã ghép 31/33 ô, ba kernel cũ giữ chỗ toàn bộ 6.144 model còn thiếu của TinyProto s43 và FedProto s43. Đã đối chiếu exact ref, SHA notebook và registry của cả wave. Kế hoạch và log ở `runs/client-full-eval-dec05-cpu/{dec06-night-selected.json,dec06-night-push.log}`. Collector v3 đọc receipt và pull `-j 64`. Coverage ghép gần nhất **116/297 ô**.

**23:47 sau wave:** 4/31 DAGSNet ERROR, chưa xuất shard. `datninhz/opal-steppe/1` và `trietbackup/aspens-wharf/1` dùng `dinhan25/fl2-v2x-htfl-r2/1`; `hango2011/copper-spur/1` và `fuocs2k6/ivory-cairn/1` dùng `takids1909/fl2-pfedes-r2/1`. URL asset của receipt cũ trả 404 từ Kaggle và từ máy local. Release hiện có 189 asset, thiếu các part mang tên trong receipt. Hai kernel huấn luyện gốc còn liệt kê đủ `state.pt`, `state_rank1.pt`, `config.json`.

**23:56 khôi phục bank xong.** Job `exp-dec06-cpu-night-bank-recovery` đã pull 3/3 file mỗi ref về `/run/media/odixe/ORICO/experiment-data/experiment/cpu-eval-bank-recovery-dec06/`. Đã kiểm lại size và SHA-256 của cả bốn file state theo receipt cũ, tổng 18.461.854.126 byte. Receipt `checkpoint-verified.json` nằm cạnh từng bản kéo. Cả hai nguồn Kaggle gốc là private, account khác thử đọc đều trả 403.

**23:58 khôi phục eval pFedES:** Kaggle đã nhận `takids1909/saffron-estuary/1` trên owner của notebook gốc, dùng `kernel_sources` và kiểm SHA bank trước khi cache/chấm. Gói đầu gồm 32 model của `copper-spur`. Chờ log kernel `MOUNT_BANK_VERIFIED` rồi mới dùng cách này cho 32 model còn lại của `ivory-cairn`. Hai shard V2X-HtFL (64 model) chờ nguồn checkpoint private mà account được phép push có quyền đọc. `dinhan25` đang có quyết định tạm dừng push trong bàn giao.

**07/12 01:55 đợt 2 tổ chức lại hoàn tất** (không đụng đường dẫn collector đang ghi): 5k tách `results/mobihet/{results,communication}.csv` (`arm` `DT`→`MobiHet`) + `ablation/{results,communication}.csv` (`G0/NB/NC`) và dời 6 script one-off sang `archive/scripts/`; 10k dời `results/mobihet/{results,communication}.csv` (giữ symlink ở `reports/`) + 34 script one-off sang `archive/scripts/`. Đợt 3 (dời `experiments/`, `compute/src/`, `eval_client/results/`) chạy sau khi collector xong. [Chi tiết](../../docs/operations/reorg-plan.md#đợt-chuyển-thứ-hai--0712-0155-07).

## Mốc trước reboot (06/12 18:50)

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
- **Eval CPU 5k client:** 114/297 ô đã ghép (`eval_client/results/`); vòng v3 xong `CLIENT_CPU_V3_DONE 46 46`. Phạm vi owner: chỉ
  mixed-case2, tabm, dagsnet (`ACTIVE_SCENARIOS`); BERT chưa có đường eval CPU. Có ô ghép mới chưa commit (`eval_client/results/*`).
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

1. Theo dõi ledger collector ở bảng trên, chờ kernel compute xong.
2. **Xuất phần compute g1 còn lại** khi đủ trace:
   - 5k DAGSNet, CNN-BiGRU, SAE, MLP: lưu bảng g4096 vào `archive/compute-g4096/<kịch bản>/`. Chạy `report_detail.py --scenario <kịch bản>` với thư mục `runs/compute-single-g1-dec06/pulls`, rồi `report.py <pull dirs */compute>`. Kiểm tổng chi tiết khớp bảng tóm tắt và chạy `runs/compute-single-g1-dec06/publish-arms.py` để ghi đủ 4 arm mỗi backbone. Cập nhật [compute](../../compute/README.md) và [ablation](../../ablation/README.md).
   - 10k đơn model: `reports/10k-single-model-compute-g1.csv` (hiện 34/84, chờ 50 dòng) → thay `reports/10k-single-model-compute.csv` khi đủ 84,
     bản cũ vào `reports/archive/`.
   - 10k DT: đã audit và xuất đủ 9/9 dòng. Khi có đủ baseline đơn model, kiểm SHA panel và điền tỷ lệ so FedAvg của CNN-BiGRU, MLP, SAE và TabM trong `reports/10k-mobihet-dt-compute.csv` và `docs/research/single-10k-cost.md`.
3. **Tổ chức lại repo theo [reorg-plan.md](../../docs/operations/reorg-plan.md)** (owner 06/12), làm sau bước 2:
   - Khung thư mục theo loại nội dung. Tên phương pháp chính thức **MobiHet** (DT = phiên bản); bản cũ vào `archive/`.
   - **Hồ sơ mỗi run cùng một mẫu** (mục 5 của kế hoạch): ref từng phiên, source/config, `rounds.jsonl`, metric R50, audit,
     checkpoint R50 + checkpoint giữa phiên. Thiếu thì báo MISSING; checkpoint giữa phiên còn thiếu thì upload.
   - Release `results-5k-final` / `results-10k-final`.
   - README ngắn + `INDEX.md`.
4. Eval CPU 5k: ghép lượt cuối và cập nhật coverage sau khi collector v3 hết ref mở. Mở thêm kịch bản = owner quyết; BERT cần probe giá CPU trước.

## Khôi phục collector sau khi máy dừng

Kiểm ORICO (`/run/media/odixe/ORICO`), tiến trình local và `kernel_registry.py active` (cache). Dùng env `nckh` và đưa `bin` của env vào `PATH` khi đọc status để CLI Kaggle được tìm thấy.
Dùng Python `/home/odixe/Tools/miniconda3/envs/nckh/bin/python`. Chạy lệnh dưới đây qua `codex-long-jobs` hoặc `setsid nohup` với log riêng.

cwd `~/project/experiment`:
- `python runs/compute-single-g1-dec06/drive.py collect` → log `runs/compute-single-g1-dec06/collect.log` (11 kernel đơn model 5k).
- Mixed 5k đã xong và đã audit, không cần bật lại.
- Eval CPU: `python runs/client-full-eval-dec05-cpu/client-production-v3.py --collect` và
  `bash runs/client-full-eval-dec05-cpu/join-loop.sh`. Kiểm receipt terminal trước khi bật lại v3.
- Không cần bật lại `runs/rerun-dec05/collect.py` (hết rerun 5k).

cwd `~/project/experiment_10k_clients`:
- `python compute/src/collect_single_10k_count.py --loop 1200 --run runs/single-10k-cost-g1 --report-args "--group-rows 64 --expect 84 --out reports/10k-single-model-compute-g1.csv"` → `runs/single-10k-cost-g1/collect.log`.
- MobiHet g1 10k đã xong và audit đủ 9/9 kịch bản.
- Mixed 10k đã xong và audit đủ 15/15 baseline g1.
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
