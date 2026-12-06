# Bàn giao 5k + 10k — cập nhật 06/12/2026 12:00 (+07); mục cũ hơn bên dưới giữ làm lịch sử

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](lessons.md), [protocol](../research/protocol.md).
Lịch sử: [bàn giao Codex 17:20](../archive/continue-20261205-1720-codex-handoff.md) (lệnh, refs, log trước đó) ·
[trước khi chốt](../archive/continue-20261205-before-final-handoff.md) · [10k trước khi rút gọn](../../../experiment_10k_clients/docs/archive/continue-10k-20261205-before-cleanup.md).

## Trạng thái 06/12 12:00 (phiên Claude, đọc trước mục 01:00)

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
- **Danh sách checkpoint:** [5k](checkpoint-inventory.csv) 421/423 VERIFIED (2 ô đang chạy lại), [10k](../../../experiment_10k_clients/docs/operations/checkpoint-inventory.csv)
  329/333 (4 ô DT đang chạy); trung gian 5k 31/31, 10k 20/21; quy tắc ở [backup](backup.md#danh-sách-checkpoint-chính-thức--06122026-1330-07).
- **Owner 06/12: dừng push mới trên `dinhan25`, `annhannh331`, `emtrangtri`, `chuchimnon`** (kernel đang chạy vẫn chạy, được collect).
  Danh sách `~/.kaggle/kernel-push-locks/paused-accounts.txt`; `push_guard.py` từ chối, vòng v3 bỏ qua. Mở lại = xóa dòng (owner quyết).
- **5k rerun:** đã thay 23 ô (15 baseline + 8 DT); [archive](../../experiments/archive/superseded-20261205/README.md). Còn mở (RUNNING)
  `buidinh0303/quillwort-sluice/1` (BERT pFedES s42 phiên 3, R47→50; phiên 2 hollyhock-weir dừng R47, state R47 trên Release) và `gialut/osier-weighbridge/1` (DAGSNet NILM s42 s2, R37→50).
  Event `R50_COLLECTED` → baseline: thêm dòng vào `promote-verified-baselines.py`, chạy `github-checkpoint-inventory-now.py`, promote,
  `promote-plan-ref.py`; DT: `promote-dt.py <ref>` (chạy lệnh riêng). `NEEDS_CONTINUATION` → build từ template `*-p2`/`*-r2s2` (kiểm round
  hardcode), `push.py`, `kernel_registry.py note`. Collector `runs/rerun-dec05/collect.py` (khởi động `start-collector.sh`).
- **10k:** BERT 42/42 xong. DT (driver `remaining-dec05.py`): **PASS 11/15** — CNN-BiGRU s41/42/43, DAGSNet s41/42/43, mixed3 s41/42/43, BERT s42,
  mixed1 s42 (`hunhtnduytn/causey-moorland1`). Còn: mixed1 s41 `sunny070306/cress-savanna` + s43 `takids1909/gentian-causey` và BERT s43
  `khanhmay0304/shelduck-pergola` (RUNNING), **BERT s41** phiên 2 qua relay `heykewtiie/bittern-relayhouse/1` (QUEUED; relay dataset private
  `heykewtiie/dt10k-relay-bert-s41-r049`, script `runs/mobihet-dt-single-10k-20261202/relay-bert-s41.py`). Đủ 15 → `report-final.py --remaining`.
- **Backup:** checkpoint 5k + 10k (kể cả lịch sử `models/` DT cũ, smoke R2) đều trên Release, local đã xóa; sim-gen mobihet đã xóa sau xác minh.
  Git: commit không trailer, push sau mỗi thay đổi đáng kể.

## Cập nhật 06/12 01:00 (sau reboot, phiên Claude)

- Đã chạy lại mọi job ở mục "Bật máy lại" (APFed R042 xong trước). Copper Fenwick có receipt → **đã thay số DAGSNet V2X s43**
  (`huynhkyy/copper-fenwick/1`, archive + plan eval đã đổi ref). History `models/` thistle-gantry đã lên Release.
- **Owner 06/12: `v4npy/` (cache dataset BERT ~7,2 GB/run) giữ một bản trên Release rồi xóa local; collector không pull v4npy nữa**
  (`PATTERN` của `collect.py`, `prepull*.sh`). Upload: `runs/rerun-dec05/backup-v4npy.py` (log cùng tên, receipt `runs/rerun-dec04/receipts/5k-bert-v4npy.json`).
- Owner 06/12: bản đã xác minh trên Release thì xóa local (collector/release-states đã tự xóa state + `models/` sau receipt).
- SSD còn ít: pull trước lên ORICO bằng `runs/rerun-dec05/prepull-orico.sh <ref>` (symlink `pulls/<slug>`); russet-pylon/slate-gannet đã dời ORICO.
- Thay số: baseline `python runs/rerun-dec05/promote-verified-baselines.py` (thêm dòng) rồi `promote-plan-ref.py <sc> <method> <seed> <ref> "<nhãn>"`;
  ô DT/ablation: `python runs/rerun-dec05/promote-dt.py <exact ref>` (audit_gen, ledger mobihet `supersedes`, bảng DT + communication, plan eval).
  Đã thay 06/12 (đến 09:30): 14 baseline + 8 DT; chi tiết ở [archive](../../experiments/archive/superseded-20261205/README.md). DAGSNet APFed s42 giờ có checkpoint (`dinhan25/thimble-orchard/1`) nên vào bảng eval (296 ô).
- 06/12 04:40 Git: ba repo đã commit + push (experiment `81718b1`, mobihet `eba245e`, 10k merge `35f5538`). Remote 10k có commit 03/12
  của dangvanhoang1711 (gói CM BERT): đã gộp; ô trùng khớp tuyệt đối. **BERT 10k còn thiếu đúng pFedES s42** (bảng 41/42);
  eval TinyProto s42 / V2X s43 đang chạy chỉ là kiểm chéo (publish bỏ qua vì ô không còn PENDING).
- Eval CPU 5k: collector chỉ audit shard; **ghép ô đủ 5.343 ID giờ tự động** bằng `runs/client-full-eval-dec05-cpu/join-loop.sh`
  (30 phút/lượt, log `join-loop.log`, gọi `join-complete.py` rồi `build_eval_client_view.py`). 06/12 06:15 ghép thêm 9 ô (TabM 6, mixed2 3) → 109/295.
- DAGSNet APFed s42 `willow-forge` SIGKILL khi ghi state R50 (pin 903ac42) → chạy lại pin 36ac7ff `dinhan25/thimble-orchard/1`.
- lilac-quarry (BERT V2X s41) dừng R44 → phiên nối `anduyvo06/quince-falconry/1` (session 2, push 00:56, ledger + registry note).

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
- Full-test từng model client chỉ ở 5k (view CLIENT, ID thiếu, CPU). BERT 10k lấy 10 metric chuẩn từ tám checkpoint R50.
- Kiểm GitHub trước khi pull checkpoint; xóa bản local trùng digest với Release. Chưa commit/push Git (owner chưa yêu cầu).

## Đang chạy (kiểm 18:30)

| Nhóm | Tiến trình / exact ref | Việc của phiên sau |
|---|---|---|
| 5k train lại 21 run | collector `runs/rerun-dec05/collect.py` PID 38417, [ledger](../../runs/rerun-dec05/ledger.jsonl), [events](../../runs/rerun-dec05/events.jsonl) | Xem bên dưới |
| 5k eval CPU 200 kernel | 5 collector: `recover-production.py --collect` / `--fill-collect`, `client-production.py --collect`, `client-production-supplement.py --collect`, `tabm-production.py --collect` | Khi collector thoát: audit receipt, ghép ID, cập nhật số |
| 5k eval GPU cũ | `collect-gpu.py`/`collect-gpu-dt.py` cho thyme-gully, misty-lea, frosty-bastion, hazy-mere, woody-estuary, pale-wold, jade-quay, ochre-dingle, ember-pool | Auto-wave GPU giữ tắt |
| 5k backup | `backup-apfed-r042.py`, `retry-copper-fenwick-backup.py`, `finish-states.sh`, `finish-history.sh`, `compute-mixed-g1-dec04/collect-only.sh` | Kiểm log trước khi chạy lại |
| 10k DT 15 ô | driver `remaining-dec05.py` PID 38418 (collect, nối, backfill mỗi 20 phút) | Đủ 15/15 đã push |
| 10k BERT 8 ô | `prepare.py` (staging) + `build_push_collect.py` | Tự push khi dataset ready, tự audit |
| 10k FLOP mixed g1 | `runs/mixed-10k-compute-g1-dec05/build_push_collect.py` | — |

Sau reboot: các script đọc lại state từ file, chạy lại là nối. 5k: `bash runs/rerun-dec05/start-collector.sh`; argv từng job ở
`~/.codex/long-jobs/jobs/<job>/state.json`. ORICO phải mount tại /run/media/odixe/ORICO trước staging/backup.

## 5k — train lại và thay số

- Baseline đủ **315/315**. Đã thay số bằng bản thay thế (dòng cũ + exact ref cũ ở [archive](../../experiments/archive/superseded-20261205/README.md),
  plan eval `runs/client-full-eval-dec03/official-plan-live-dec03.json` đã đổi ref):
  BERT APFed s41 `khanhmay0304/russet-pylon/1`, DAGSNet TinyProto s41 `minhgia2026/garnet-spillway/1`,
  **BERT APFed s43 `chuchimnon/slate-gannet/1`** (19:40) và **DAGSNet FedTGP s41 `anduyvo06/thistle-gantry/1`** (19:45).
- Quy trình thay số: event `R50_COLLECTED` + receipt Release → thêm một dòng vào `runs/rerun-dec05/promote-verified-baselines.py`,
  làm mới `runs/rerun-dec05/github-checkpoint-inventory-now.py`, chạy promote (audit asset SHA, config, R1–R50, AMP skip < 1%,
  CM 5.343 × 9.347.679 dòng, 10 metric), thêm dòng vào README archive và plan eval, rồi `python3 scripts/experiments_status.py`.
- DAGSNet V2X s43 `huynhkyy/copper-fenwick/1` (rerun 04/12): chờ receipt `runs/rerun-dec04/receipts/5k-dagsnet-v2x-htfl-s43-r050.json`
  từ `retry-copper-fenwick-backup.py`, rồi thay số theo quy trình trên (pulls `rerun-dec04`, run `fl2-v2x-htfl-s43`).
- `emtrangtri/copper-thrush/1` (DAGSNet TinyProto s42) COMPLETE 17:54, chờ collector pull.
- Còn lại theo ledger (poll 14:04–14:24): RUNNING lilac-quarry, basalt-heron, cobalt-wren, fennel-dock, maple-cairn, tidal-orchid,
  ember-lattice, willow-forge, meadow-quill, cedar-spindle, pewter-marsh, harbor-sedge; QUEUED plume-anvil, birch-lantern,
  sable-orchard, willow-bend, ridge-clover, larch-cove.
- Collector chỉ ghi event. Agent làm tay: promote ô baseline R50 (như trên), cập nhật bảng DT cho ô DT, và push nối khi event
  `NEEDS_CONTINUATION` (relay/continuation theo `runs/rerun-dec05/push.py`, 15 phút sau COMPLETE). `FAILED` cần người xem.

## 5k — eval CPU

- **Owner 05/12 20:55: tạm tiếp tục chỉ dùng CPU** cho eval (GPU cho nhóm nặng chỉ khi owner cho phép; ước tính ~500–600 giờ GPU
  so với ~20 đợt CPU, khoảng 10 ngày). Plan còn 3.994 job / 77.294 ID (CNN-BiGRU ~39k, mixed3 ~15k, DAGSNet ~9,5k, mixed1 ~6k, s42).
- Đợt v3 (`runs/client-full-eval-dec05-cpu/client-production-v3.py`): slot lấy từ kernel registry, receipt `client-production-v3-receipts/`
  (đã thêm vào danh sách giữ chỗ của `audit_plan()`). 20:58 push 4/4 (`client-cpu-w3-*`). `--loop` (PID 280810, log `-v3-loop.log`)
  làm mới registry rồi lấp slot trống mỗi ~40 phút tới khi plan rỗng; `client-production-v3-collect-keeper.sh` (PID 280917) giữ
  một collector v3 sống. Collector v2 có hạn 13 h (tới ~04:00 06/12): nếu thoát với `CPU_PRODUCTION_DEADLINE` khi còn receipt mở,
  chạy lại đúng lệnh trong state job Codex.

- Kết quả đã ghép (đủ 5.343 ID, đúng ref plan) gom ở [eval_client_view/](../../eval_client_view/README.md): 100/295 ô lúc 20:40
  (MLP 36, SAE 36, TabM 21, mixed2 7). Collector CPU/GPU chỉ audit shard. Khi một ô đủ 5.343 ID: ghép bằng
  `python scripts/audit_client_eval.py join --reports <shard receipts> --out runs/client-full-eval-dec04/kaggle-<sc>-<arm>-s<seed>-joined.json`
  (planner CPU chỉ tìm file ghép ở `dec03`/`dec04`, sai chỗ sẽ bị chấm lại), rồi `python scripts/build_eval_client_view.py` (`--check` liệt kê ô thiếu).

- 200 kernel CPU chạy từ lần quét 16:56; 198 kernel v2 giữ 22.475 cặp checkpoint–ID, hai refill TabM NILM s42.
  Phiên Claude có watcher báo khi một collector thoát; phiên mới phải tự kiểm PID các collector trên.
- Audit SHA, test hash, class support, view, ref, dải ID; ghép đủ 5.343 ID. Quét slot bằng registry trước khi push wave mới.
  [Collector chính](../../runs/client-full-eval-dec05-cpu/client-production-v2-collect.log) ·
  [Fill](../../runs/client-full-eval-dec05-cpu/client-production-v2-fill-collect.log) ·
  [Kế hoạch](../../runs/client-full-eval-dec05-cpu/client-production-post-probe-plan.json) · [Skill CPU](../../.agents/skills/federated-cpu-evaluation/SKILL.md).

## 10k — DT bổ sung (15 ô)

| Ô | Exact ref | Trạng thái |
|---|---|---|
| CNN s42 / DAGSNet s42 / mixed3 s42 | starling-barometer, sandpiper-outlook, honeysuckle-promenade | PASS R50 (DAGSNet đang backfill state) |
| mixed1 s42 | `hunhtnduytn/yarrow-causey/1` | RUNNING 17:20 (thay teasel-causeway) |
| BERT s42 | `minhtrit06/bullfinch-clearing/1` | RUNNING |
| CNN s41 | `takids1909/mallard-embankment/1` | RUNNING |
| mixed1 s41 | `sunny070306/cress-savanna/1` | QUEUED |
| DAGSNet s41 | `sunny0703/oystercatcher-lagoon/1` | RUNNING |
| mixed3 s41 | `odixe0502/marjoram-ridge/1` | QUEUED |
| BERT s41 | `outlookcheck/bittern-colonnade/1` | RUNNING |
| CNN s43 | `tamnp2807/pipit-seafront/1` | RUNNING |
| mixed1 s43 | `takids1909/gentian-causey/1` | QUEUED, push 18:05 |
| DAGSNet s43 | `outlookcheck/plover-weir/1` | QUEUED, push 18:05 |
| mixed3 s43 | `minhtrit06/betony-palazzo/1` | QUEUED, push 18:05 |
| BERT s43 | `khanhmay0304/shelduck-pergola/1` | QUEUED, push 18:54 (khanhmay0304 bỏ khỏi EXCLUDED cho lượt này: chuỗi 5k russet-pylon đã R50) |

Ledger: [submissions](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-submissions.json) ·
[collection](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-collection.json) ·
[log push 18:05](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/launch-s43-claude-1805.log).
Push tay một lượt: `python runs/mobihet-dt-single-10k-20261202/launch-during-backup.py 38418 <pid con đang transfer> --owners ...`
(từ repo 10k; tạm dừng driver bằng SIGSTOP, dùng chung STATE nên không trùng). Account EXCLUDED trong driver giữ cho chuỗi 5k.
Đủ 27 endpoint DT (12 cũ + 15) thì chạy `report-final.py --remaining`.

## 10k — tám ô BERT

**0/8 có metric**, bảng baseline 289/297. [Ref chính thức](../../../experiment_10k_clients/reports/10k-bert-official-checkpoint-overrides.csv) ·
[jobs](../../../experiment_10k_clients/runs/bert-10k-metrics-dec05/jobs.json).

| Ô | Owner eval | Trạng thái 18:30 |
|---|---|---|
| NILM s43 | tuntrnhvminh | `tuntrnhvminh/kestrel-almanac/1` QUEUED (push ~17:35) |
| PerFed-SKD s43 | fuocs2k6 | `fuocs2k6/heron-tabulate/1` QUEUED |
| pFedES s41 | hunhtnduytn | Staging từ GitHub (~0,7 MB/s) |
| pFedES s42 / s43 | sunny0703 / trietbackup | Chờ staging |
| TinyProto s42 | thuyanh316 | Chờ staging |
| V2X-HtFL s42 | minhtriethihi | 19:15 chuyển khỏi tamnp2807 (2/2 GPU); staging riêng `prepare-v2x-s42.py` (log cùng tên), prepare cũ sẽ `DONE_BEFORE` |
| V2X-HtFL s43 | odixe0502 | Chờ staging |

Kết quả audit vào `results/<m>-s<seed>.json`; sau mỗi ô chạy `python3 runs/bert-10k-metrics-dec05/publish.py` rồi
`python3 scripts/experiments_status.py` từ repo 10k. Dừng khi bảng 297/297.

## Backup và GitHub

- 539 model trung gian 10k đã có trên Release (bỏ qua khi pull). Hai cha APFed R42 5k (flb-apfed-s41-p2, s43-p2) đang kéo,
  [log](../../runs/rerun-dec05/backup-apfed-r042.log). Copper Fenwick retry chỉ upload phần thiếu, [log](../../runs/rerun-dec05/retry-copper-fenwick-backup.log).
- Upload chung ~2,4 MB/s cho GitHub + dataset Kaggle: backup và staging BERT tranh băng thông.

## Bật máy lại — làm theo thứ tự (owner 21:05: dừng phiên, upload bổ sung khi bật máy)

Tắt máy làm dừng mọi job nền. Mount ORICO tại /run/media/odixe/ORICO trước. Mọi script đọc lại state từ file và nối tiếp được.
Trước khi chạy lại, kiểm log cuối của từng job; kiểm sổ kernel bằng `python .agents/skills/kaggle-push/scripts/kernel_registry.py active --refresh`.

1. **Upload dang dở (bước đầu tiên):**
   - `python runs/rerun-dec05/backup-apfed-r042.py`: hai checkpoint cha APFed R042 (s43 đang upload config/rounds, state đã kiểm hai rank).
   - `python runs/rerun-dec05/retry-copper-fenwick-backup.py`: DAGSNet V2X s43, chỉ upload phần thiếu → khi có receipt
     `runs/rerun-dec04/receipts/5k-dagsnet-v2x-htfl-s43-r050.json` thì thay số (mục 5k ở trên).
   - `bash runs/rerun-dec04/finish-history.sh` (lịch sử `models/` ba run DAGSNet, đang kéo garnet-spillway).
   - BERT 10k staging: `python ../experiment_10k_clients/runs/bert-10k-metrics-dec05/prepare-v2x-s42.py` (V2X s42 → minhtriethihi)
     và `python ../experiment_10k_clients/runs/bert-10k-metrics-dec05/prepare.py` (các ô còn lại; ô đã có receipt bỏ qua).
2. **Collector 5k:** `bash runs/rerun-dec05/start-collector.sh`. Pre-pull song song: `runs/rerun-dec05/prepull.sh hango2011/plume-anvil/1`
   và `... heykewtiie/meadow-quill/1` (nối file `.part`; chỉ giao cho collector khi chưa có `pulls/<slug>`).
3. **Eval CPU 5k:** collector v2 theo argv trong `~/.codex/long-jobs/jobs/experiment-dec05-client-cpu-{v2-collect,v2-fill-collect,large-collect,supplement-collect}/state.json`
   và `experiment-dec05-tabm-cpu-production-collect`; đợt v3: `nohup python runs/client-full-eval-dec05-cpu/client-production-v3.py --loop &`
   và `nohup runs/client-full-eval-dec05-cpu/client-production-v3-collect-keeper.sh &`. Collector GPU eval cũ:
   `runs/client-full-eval-dec04/collect-gpu-dt.py --ref <exact>` cho các ref còn mở trong registry.
4. **10k:** `python runs/mobihet-dt-single-10k-20261202/remaining-dec05.py` (driver DT), `python runs/bert-10k-metrics-dec05/build_push_collect.py`
   (từ repo 10k, log cùng tên).
5. **Chưa làm:** promote V2X s43; chạy `python scripts/build_eval_client_view.py` sau mỗi lần ghép; **commit + push Git ba repo**
   (experiment, experiment_10k_clients, mobihet, không trailer Co-Authored-By) sau khi upload xong; gỡ symlink tạm
   `~/.agents/skills/kaggle-push/scripts` khi không còn driver cũ.

## Việc tay

Không có.
