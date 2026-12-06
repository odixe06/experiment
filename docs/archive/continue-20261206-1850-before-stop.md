> Snapshot 06/12 18:50 trước khi owner dừng phiên. Trạng thái sống: [continue.md](../operations/continue.md).

# Bàn giao 5k + 10k — 06/12/2026 15:00 (+07), đã bật máy lại

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](../operations/lessons.md), [protocol](../research/protocol.md).
Lịch sử: [chi tiết trước khi tắt máy 06/12](../archive/continue-20261206-before-shutdown.md) · [bàn giao Codex 17:20](../archive/continue-20261205-1720-codex-handoff.md) (lệnh, refs, log trước đó) ·
[trước khi chốt](../archive/continue-20261205-before-final-handoff.md) · [10k trước khi rút gọn](../../../experiment_10k_clients/docs/archive/continue-10k-20261205-before-cleanup.md).

## 06/12 16:45 — đang làm (Claude): đo lại compute chuẩn + Release công khai cho teammate

**Quyết định owner 06/12:** đo lại compute mọi phương pháp cùng một cấu hình: panel 200, seed 42, 2 round eager,
`group_rows` 64 (1 client/bước, không đệm), R50 = bootstrap + R1 + 49×R2, eval riêng. Gồm đơn model 5k + 10k (14 baseline),
DT 5k (DT/G0/NB/NC đơn model) và DT 10k (9 kịch bản, kể cả ô DT bổ sung). Push account ít queue nhất (lịch sử registry), pull `-j 64`.
Chạy thử local đều PASS: TabM FedAvg/CANPerFL/DT 5k g1 (đệm 0,4–0,7 %), DT MLP 10k g1 (R50 12,154 → 2,099 TFLOP: bản cũ đệm 6,5×).

Kernel đang chạy (collector):
- 5k mixed arm: `huygia1611/heron-count-c1b/1` ERROR ở cell verify (tên thiếu `-g1`), trace NB/NC mixed-case1 hợp lệ, đã kéo về
  `runs/compute-mixed-g1-dec04/pulls/`; `anduyvo06/kestrel-count-c1a/1` RUNNING (sẽ ERROR cùng lỗi, trace dùng được) → `collect-only.sh`.
- 10k V2X g1a4: `hiulhuy/mix128-10k-case1-v2x-htfl-s42-g1a4-flops/1`, `datninhz/…case3…g1a4-flops/1` →
  `runs/mixed-10k-compute-g1-dec05/build_push_collect.py` (xong: `publish.py` + `scripts/experiments_status.py`, cwd 10k).
- 10k DT g1: `nlphk252/dt10k-g1count-a/1` (DAGSNet|BERT), `trietbackup/dt10k-g1count-b/1` (CNN-BiGRU|mixed2,tabm,sae,mlp),
  `hiulhuy/dt10k-g1count-c/1` (mixed1|mixed3); builder `runs/mobihet-dt-single-10k-20261202/build-count-dt-g1.py`
  (ledger `count-dt-g1-submissions.json`), collector `collect-count-dt-g1.py` (→ `count-dt-g1-r50.csv`, rồi publish vào
  `reports/10k-mobihet-dt-compute.csv`).
- 5k đơn model g1: 11 kernel `runs/compute-single-g1-dec06/drive.py push` (log `push.log`, ledger `ledger.json`), rồi
  `drive.py collect` (chạy nền từ 17:15, log `collect.log`). Bảng: `scripts/compute/report.py`/`report_detail.py` (đã nhận `-g1`; DT single cần thêm vào CSV DT).
- 10k BERT s43 DT: owner hủy `khanhmay0304/pergola-moorland1/1`; relay `tamnp2807/shelduck-quayside/1` RUNNING (dataset
  `tamnp2807/dt10k-relay-bert-s43-r048`, script `relay-bert-s43.py`), đã vào ledger + `SUPERSEDED` của driver.

**Tổ chức lại repo + Release (owner 06/12, kế hoạch `docs/operations/reorg-plan.md`):** đã xong chỉ mục asset
(`docs/operations/releases.csv` ở cả 2 repo, `scripts/release_index.py`) + đổi tiêu đề/nhãn mọi Release
(`scripts/release_relabel.py --apply`, tag giữ nguyên). **Chưa làm:** chuyển thư mục (đợi collector xong), đổi nhãn DT → MobiHet
trong bảng, README + INDEX mới, release `results-5k-final`/`results-10k-final`. 4 release trống
`kaggle-10k-recovery-20261202-013…016` đã xóa (owner 06/12).

**10k QUEUED (17:31, owner chọn chờ, không hủy/push lại):** `datninhz/…case3-v2x-htfl-s42-g1a4-flops/1` (push 15:49),
`nlphk252/dt10k-g1count-a/1`, `hiulhuy/dt10k-g1count-c/1` (16:17–16:19), `tamnp2807/single10k-count-cnn-bigru-attention-g1a/1`,
`minhtran0601/single10k-count-small-g1/1` (16:38–16:40). Collector nền tự kéo khi chạy xong.

**Teammate (rounds.jsonl) — xong 17:10:** trên Release công khai `checkpoints-5k-rerun-20261204`:
`5k-single-mobihet-nb-nc-rounds.zip` (54/54), `5k-dagsnet-baseline-rounds.zip` (39/39), `5k-bert-baseline-rounds.zip` (39/39);
mỗi file đủ R1–50, F1 macro + accuracy R50 khớp bảng (6 chữ số), sha duy nhất, `MANIFEST.json` ghi ref. Builder
`runs/teammate-rounds-dec06/build_zip.py` (nguồn thêm: `dvc-restore/` khôi phục từ `dvc-backup-20261129`, `kaggle-pulls/`
= `outlookcheck/flb-pfedes-s41-p4/2` — BERT pFedES s41 trong DVC chỉ có checkpoint). CANPerFL 50 round = FedAvg.

**Release công khai (owner):** mọi Release đã public (orico do owner publish 17:20): quét 15 bundle tar
(`runs/release-publish-dec06/scan_tar_release.py`, log `scan-orico.log`): 1 hit = dòng cảnh báo wandb "Consider setting the
WANDB_API_KEY…" (đã xem trong bundle, không có key) → sạch. 
Repo 10k `dangvanhoang1711/experiment_10k_clients` vẫn PRIVATE: đổi visibility cần owner quyết + quét lịch sử.

**Truyền tải:** `scripts/release_fetch.py` tải asset Release song song 16 range (1,53 GB: 117 s ≈ 13 MB/s, trước ≈ 2,4 MB/s);
`scripts/restore_release_backup.py` và `scan_tar_release.py` dùng nó. 10k đơn model g1: đã push, collector
`scripts/compute/collect_single_10k_count.py --loop 1200 --run runs/single-10k-cost-g1 --report-args "--group-rows 64 --expect 84
--out reports/10k-single-model-compute-g1.csv"` (cwd 10k, log `runs/single-10k-cost-g1/collect.log`).

## Phiên 06/12 chiều (Claude, sau khi bật máy) — job nền đang chạy

- Đã bật lại theo mục *Bật máy lại*: `finish-nilm-s42.sh` (đang upload rank1 part002 + `models.tar` song song), collector rerun 5k
  (`collect.py`), driver 10k `remaining-dec05.py`, eval CPU (`client-production.py`/`-supplement.py`/`tabm-production.py --collect`,
  `client-production-v3.py --loop` + keeper, `join-loop.sh`), FLOP mixed g1 `collect-only.sh`. Owner: phiên này (Claude).
- **Owner 06/12: pull/push luôn đa luồng tối đa.** `runs/rerun-dec04/release-states.py` nay hash tuần tự rồi upload các part
  song song (`--jobs`, mặc định 8, mỗi luồng ≤1,9 GB staging), xác minh digest qua API sau cùng; test mock PASS. Driver 10k
  pull `-j 12` → `-j 64` (áp dụng khi driver khởi động lại; pull `shelduck-pergola` lúc 14:5x còn chạy `-j 12`).
- **DAGSNet NILM s42 xong 15:1x:** R50 `RELEASE_STATES_VERIFIED` (5 file, receipt `runs/rerun-dec04/receipts/5k-dagsnet-nilm-s42-r050.json`),
  event `R50_COLLECTED`, `.pt` local đã xóa, ô vào plan eval (`PLAN_REF`). Checkpoint 5k **422/423** (còn BERT pFedES s42).
- **BERT pFedES s42 (5k) R50 đã thay số:** `buidinh0303/quillwort-sluice/1` (Macro-F1 0,884685 → 0,884072), dòng cũ ở archive
  superseded; receipt Release đã xác minh. **5k checkpoint 423/423 VERIFIED — hết rerun 5k.** BERT chưa có đường eval CPU nên không vào plan.
- **10k DT PASS 12/15:** thêm BERT s41 relay `minhtriethihi/bittern-quayside/1` R50. Phiên nối mixed1 s43 đã push
  `takids1909/gentian-moorland1/1` (RUNNING, từ R42; driver sửa slug trùng `causey-moorland1` với mixed1 s42). BERT s43
  `khanhmay0304/shelduck-pergola/1` dừng R48 (state trên Release) → driver tự push nối vòng sau (≥15 phút). Còn chạy: mixed1 s41 `sunny070306/savanna-moorland1/1`.
- **Compute mixed g1 (06/12):** 5k: 15 baseline g1 đã vào `experiments/mixed-case*/compute*.csv` + bảng `compute.md`.
  Đếm bù 5 arm DT (timeout 5.400 s cũ): `anduyvo06/kestrel-count-c1a/1` (case1 DT + G0, case3 NC) và `huygia1611/heron-count-c1b/1`
  (case1 NB + NC), collector `runs/compute-mixed-g1-dec04/collect-only.sh` (pull về `pulls/<slug>`). Xong → cập nhật
  `experiments/mobihet-dt-compute-5k.csv` + đoạn compute trong `mobihet-ablation.md` từ trace g1 (case2 đã đủ, CSV tạm `mixed-case2-g1-r50.csv`).
  10k: 13/15 baseline g1 đã thay trong `reports/10k-mixed-10k-compute.csv` (bản cũ ở `reports/archive/`). V2X-HtFL case1 lỗi gate AMP vì
  build từ source a3 → build lại từ source a4 (loss scale 1024): `hiulhuy/...case1-v2x-htfl-s42-g1a4-flops/1`, case3 cùng lý do
  `datninhz/...case3-v2x-htfl-s42-g1a4-flops/1`; collector `runs/mixed-10k-compute-g1-dec05/build_push_collect.py`, xong thì
  `python runs/mixed-10k-compute-g1-dec05/publish.py && python scripts/experiments_status.py` (cwd 10k). Chọn account theo lịch sử
  queue registry (push → RUNNING đầu tiên).
- `kernel_registry.py active --refresh` chết vì `TimeoutExpired` một account (`_query`); `active` (cache) đọc được.

## Trạng thái 06/12 14:00 (phiên Claude, trước khi tắt máy)

- **Eval CPU 5k — phạm vi owner 06/12:** chấm mọi phương pháp có model riêng từng client (view `client` + `client_proto`), cả 3 seed,
  bỏ NC; 112/296 ô đã ghép ([eval_client_view](../../eval_client_view/README.md)). Thứ tự `audit_plan()` trong
  `runs/client-full-eval-dec05-cpu/client-production.py`: mixed-case2 + tabm → seed 42 các kịch bản còn lại → seed 41/43; trong mỗi tầng
  kịch bản tốn ít giờ CPU nhất trước (s/model đo 06/12: DAGSNet 952 < mixed3 1.410 < CNN-BiGRU 1.670 < mixed1 2.024, `SECONDS_PER_MODEL`).
  - Nguồn checkpoint: layout `baseline` = DVC md5 trên release `dvc-backup-20261129` (plan live, mixed thêm `config.json` từ DVC `.dir`);
    `dt` = release mobihet; `receipt` (mới 06/12) = receipt rerun `runs/rerun-dec04/receipts/<cell>-r050.json` hoặc receipt bank chính thức
    `runs/client-full-eval-dec03/receipts/` (release `checkpoints-5k-official-client-banks-20261203`); builder `build-kaggle-gpu.py --receipt`.
  - **Kiểm checkpoint 06/12:** mọi ô eval có checkpoint R50 trên Release, trừ DAGSNet NILM s42 + BERT pFedES s42 (đang train lại).
    Còn chặn: **BERT 33 ô** (chưa có đường eval CPU, cần probe giá trước khi chạy) và NILM s42 (chưa có ref).
  - Job: 5 collector v2/tabm, `client-production-v3.py --loop` + keeper, `join-loop.sh` (30 phút ghép + sinh view, gồm `client_proto`).
    Vòng v3 tự khởi động lại sau lượt push đang chạy để nạp code mới. Kernel đầu tiên của layout mới (mixed baseline, `receipt`) cần soi kết quả.
- **Owner 06/12 13:00: tạm dừng eval 5k client sau DAGSNet** — `ACTIVE_SCENARIOS` trong `client-production.py` chỉ còn mixed-case2,
  tabm, dagsnet; hết job thì vòng v3 tự thoát (`CLIENT_CPU_V3_PLAN_EMPTY`). Kernel kịch bản khác đã push vẫn chạy hết và được collect.
  DAGSNet NILM s42 vào plan khi rerun đạt R50 (chạy lại vòng v3). Mở lại kịch bản khác = owner quyết.
- **Danh sách checkpoint:** [5k](../operations/checkpoint-inventory.csv) 421/423 VERIFIED (pFedES s42 đang chạy lại, NILM s42 backup dở), [10k](../../../experiment_10k_clients/docs/operations/checkpoint-inventory.csv)
  329/333 (4 ô DT đang chạy); trung gian 5k 31/31, 10k 22/23; NILM s42 `BACKUP_PENDING` (số đã thay); quy tắc ở [backup](../operations/backup.md#danh-sách-checkpoint-chính-thức--06122026-1330-07).
- **Owner 06/12: dừng push mới trên `dinhan25`, `annhannh331`, `emtrangtri`, `chuchimnon`** (kernel đang chạy vẫn chạy, được collect).
  Danh sách `~/.kaggle/kernel-push-locks/paused-accounts.txt`; `push_guard.py` từ chối, vòng v3 bỏ qua. Mở lại = xóa dòng (owner quyết).
- **5k rerun:** đã thay **24 ô** (16 baseline + 8 DT); [archive](../../experiments/archive/superseded-20261205/README.md).
  - **DAGSNet NILM s42** `gialut/osier-weighbridge/1` R50: **đã thay số** (Macro-F1 0,884596 → 0,884557, owner 06/12: thay số trước,
    backup sau). Backup R50 lỗi tạm thời `gh api` lúc 13:31 → chạy lại `bash runs/rerun-dec05/finish-nilm-s42.sh` (tái dùng phần đã
    upload; xong thì ghi event `R50_COLLECTED`, xóa `.pt` local đã xác minh, `promote-plan-ref.py` đưa ô vào plan eval). Nếu tắt máy
    trước khi log `finish-nilm-s42.log` có `FINISH_NILM_S42_DONE` thì chạy lại lệnh đó khi bật máy.
  - Còn mở: `buidinh0303/quillwort-sluice/1` (BERT pFedES s42 phiên 3, R47→50; state R47 trên Release).
  - Event `R50_COLLECTED` → baseline: thêm dòng vào `promote-verified-baselines.py` (chạy được khi chưa có receipt: in
    `BACKUP_PENDING`), `promote-plan-ref.py` sau khi có receipt; DT: `promote-dt.py <ref>` (chạy lệnh riêng). `NEEDS_CONTINUATION` →
    build từ template `*-p2`/`*-r2s2` (kiểm round hardcode), `push.py`, `kernel_registry.py note`. Collector `runs/rerun-dec05/collect.py`.
- **10k:** BERT 42/42 xong. DT (driver `remaining-dec05.py`): **PASS 11/15** — CNN-BiGRU s41/42/43, DAGSNet s41/42/43, mixed3 s41/42/43, BERT s42,
  mixed1 s42 (`hunhtnduytn/causey-moorland1`). Còn: mixed1 s41 phiên 2 `sunny070306/savanna-moorland1/1` (RUNNING, từ R44), mixed1 s43
  `takids1909/gentian-causey/1` dừng R42 (state R42 trên Release, **chưa push nối** — driver tự nối khi bật lại), BERT s43
  `khanhmay0304/shelduck-pergola` (RUNNING), **BERT s41** phiên 2 qua relay `minhtriethihi/bittern-quayside/1` (RUNNING từ 13:30; bản
  `heykewtiie/bittern-relayhouse/1` QUEUED lâu, owner đã hủy, nằm trong `SUPERSEDED` của driver; relay dataset private
  `minhtriethihi/dt10k-relay-bert-s41-r049`, `RELAY_OWNER`/`RELAY_SLUG` chọn account, script `runs/mobihet-dt-single-10k-20261202/relay-bert-s41.py`). Đủ 15 → `report-final.py --remaining`.
- **Backup:** checkpoint 5k + 10k (kể cả lịch sử `models/` DT cũ, smoke R2) đều trên Release, local đã xóa; sim-gen mobihet đã xóa sau xác minh.
  Git: commit không trailer, push sau mỗi thay đổi đáng kể.

## Quy tắc đang áp dụng (owner)

- **Kernel registry** (05/12, skill kaggle-push): mọi push qua guard được ghi tự động vào `~/.kaggle/kernel-registry/events.jsonl`.
  Chọn account bằng `python ~/project/experiment/.agents/skills/kaggle-push/scripts/kernel_registry.py slots --owner ... --refresh`, xem kernel bằng
  `active`/`show`, gán collector bằng `note`. Không quét status hàng loạt (17:30 bị Kaggle chặn 404 mọi status ~25 phút).
  18:50 đã backfill đủ 40 account và gán collector cho mọi kernel GPU đang mở.
- Skill `kaggle-push` (19:20, owner: chỉ ở repo này, không global) nằm ở [.agents/skills/kaggle-push](../../.agents/skills/kaggle-push/SKILL.md);
  repo 10k, mobihet và `~/.local/bin/kaggle` trỏ tới đây. `~/.agents/skills/kaggle-push/scripts` chỉ là symlink tạm cho driver
  đang chạy đã nạp đường dẫn cũ (không có SKILL.md); gỡ thư mục đó sau khi các driver 05/12 dừng hoặc khởi động lại.
- Dùng số của bản thay thế sau khi audit checkpoint R50 và metric. Lưu dòng cũ và exact ref vào archive trước khi thay bảng
  (5k: [superseded-20261205](../../experiments/archive/superseded-20261205/README.md)). Asset cũ giữ trên Release.
- Collect = output + checkpoint đã pull + receipt Release; ref đã ghi ledger thì collect kể cả QUEUED. Nối khi state tương thích,
  ≥15 phút sau khi cha COMPLETE. Push khi còn slot GPU trên bất kỳ account đủ điều kiện, không chờ account cố định.
- Full-test từng model client chỉ ở 5k, CPU: view `client` + `client_proto`, cả 3 seed, bỏ NC; đang tạm dừng sau DAGSNet (owner 06/12).
- Kiểm GitHub trước khi pull checkpoint; xóa bản local trùng digest với Release. Checkpoint chính thức + trung gian (cuối phiên, cha,
  lịch sử `models/`) đều lên Release. Commit + push Git sau thay đổi đáng kể, không trailer Co-Authored-By.

## Bật máy lại — làm theo thứ tự (cập nhật 06/12 trước khi tắt máy)

**06/12 ~14:10 owner dừng phiên: đã dừng mọi job nền.** Kernel Kaggle vẫn chạy: BERT pFedES s42 phiên 3 `buidinh0303/quillwort-sluice/1`,
10k mixed1 s41 `sunny070306/savanna-moorland1/1`, BERT s43 `khanhmay0304/shelduck-pergola/1`, BERT s41 `minhtriethihi/bittern-quayside/1`,
các kernel eval CPU v3. **Việc dở phải hoàn tất trước tiên:**
- ~~`finish-nilm-s42.sh`~~ — xong 06/12 chiều (`FINISH_NILM_S42_DONE`).
- Driver 10k (bước 2) sẽ tự push phiên nối mixed1 s43 từ R42 và collect các kernel trên.

Tắt máy làm dừng mọi job nền; kernel Kaggle vẫn chạy. Mount ORICO tại /run/media/odixe/ORICO trước. Mọi script đọc lại state từ
file và nối tiếp được (upload Release dang dở: release-states tái dùng asset đã có, chỉ gửi phần thiếu).
Trước khi chạy lại: `python .agents/skills/kaggle-push/scripts/kernel_registry.py active --refresh` (không quét status hàng loạt).
Python = `/home/odixe/Tools/miniconda3/envs/nckh/bin/python`; cwd = repo tương ứng; log ghi cùng tên `.log` cạnh script.

1. **Collector 5k rerun** (cwd experiment): `bash runs/rerun-dec05/start-collector.sh`. Đang mở: `buidinh0303/quillwort-sluice/1`
   (BERT pFedES s42 phiên 3, R47→50). Event `R50_COLLECTED` → thay số (mục 5k ở trên), `NEEDS_CONTINUATION` → build + `push.py`.
2. **10k DT driver** (cwd experiment_10k_clients): `nohup python runs/mobihet-dt-single-10k-20261202/remaining-dec05.py >>
   runs/mobihet-dt-single-10k-20261202/remaining-dec05.log 2>&1 &` — tự collect, backup Release, tự push phiên nối (≥15 phút,
   cùng account). Ô mở: mixed1 s41/s43, BERT s43, BERT s41 relay `minhtriethihi/bittern-quayside/1` (RUNNING; bản heykewtiie đã hủy). Đủ 15 → `report-final.py --remaining`.
3. **Eval CPU 5k** (cwd experiment, mỗi lệnh `nohup … >> <log> 2>&1 &`):
   - `python runs/client-full-eval-dec05-cpu/client-production.py --collect` (log `client-production-collect.log`),
     `client-production-supplement.py --collect`, `tabm-production.py --collect`;
   - `python runs/client-full-eval-dec05-cpu/client-production-v3.py --loop` (log `client-production-v3-loop.log`) +
     `bash runs/client-full-eval-dec05-cpu/client-production-v3-collect-keeper.sh`;
   - `bash runs/client-full-eval-dec05-cpu/join-loop.sh` (ghép ô đủ 5.343 ID + sinh `eval_client_view/`).
   Phạm vi đang chạy: chỉ mixed-case2, tabm, dagsnet (`ACTIVE_SCENARIOS`); hết job vòng v3 tự thoát.
4. **FLOP mixed g1:** `bash runs/compute-mixed-g1-dec04/collect-only.sh >> runs/compute-mixed-g1-dec04/collect-only.log 2>&1 &`.
5. **Sau mỗi thay đổi:** `python runs/rerun-dec05/github-checkpoint-inventory-now.py && python scripts/checkpoint_inventory.py`
   (danh sách checkpoint 2 repo), `python scripts/build_eval_client_view.py`; commit + push Git ba repo (không trailer Co-Authored-By).

## Việc tay

Không có.
