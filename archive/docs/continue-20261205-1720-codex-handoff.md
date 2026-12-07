> Snapshot 05/12/2026 17:20 (+07), bàn giao cuối phiên Codex. Trạng thái sống: [continue](../../docs/operations/continue.md).

# Bàn giao 5k + 10k — 05/12/2026 (+07)

Hai repo tại ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient). Repo ../mobihet giữ ledger và checkpoint DT. Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](../../docs/operations/lessons.md) và [protocol](../../docs/research/protocol.md). [Snapshot trước khi chốt](continue-20261205-before-final-handoff.md) giữ lệnh, refs và log trước đó.

## Quyết định owner

- Dùng số liệu bản thay thế sau audit checkpoint R50 và metric. Lưu dòng cũ và exact ref vào archive trước khi thay bảng. Trong index Release, phiên cũ đã thay là TRIAL, cha còn dùng để nối là PARENT. Giữ asset cũ để truy xuất.
- Nối nếu có state tương thích. Giữ data, HP, fingerprint, lịch 50 round. Chờ ≥15 phút từ khi cha COMPLETE đã xác minh. Kiểm quota, slot GPU, input access và ledger cả hai repo trước khi push có guard. QUERY_ERROR là chưa xác minh. Ref đã ghi ledger thì collect kể cả QUEUED. Reply mơ hồ cần đối chiếu remote trước retry.
- Full-test 9.347.679 dòng mỗi model client chỉ ở **5k**, view CLIENT, chỉ ID thiếu, nhóm nặng chỉ s42, bỏ NC. Chấp nhận chênh CPU/GPU nhỏ đã đo. Đợt eval 5k tiếp theo dùng CPU. **BERT 10k vẫn lấy 10 metric chuẩn** trên test từng subclient từ tám checkpoint R50 đã chốt.
- CPU tối đa 5 batch/account khi còn slot thật. Guard 10 s giữa hai push CPU khác account, 60 s cho cặp khác, 10 phút cùng account. Chỉ ba dataset relay DT 5k đã được duyệt public.
- Kiểm GitHub trước khi pull checkpoint. So exact ref, round, size, SHA-256 và manifest trong archive. Kéo phần thiếu, giữ receipts. Xóa bản local đã đối chiếu trùng digest với Release theo quyết định owner. Chưa commit/push Git.

## 1. 5k — Train, collect, promote

- Baseline đủ **315/315** ô metric. Đã dùng BERT APFed s41 từ khanhmay0304/russet-pylon/1 và DAGSNet TinyProto s41 từ minhgia2026/garnet-spillway/1. Đối chiếu Release size/SHA và CM R50 đủ 5.343 client, 9.347.679 dòng mỗi view. DAGSNet TinyProto s41 thiếu telemetry AMP skip. [Số và ref cũ](../results/superseded-20261205/README.md).
- Đợt 21 run train/nối đã push đủ, gồm bản thay thế cho cả bảy khoảng trống DT lịch sử. Snapshot 16:58 có 3 COMPLETE, 15 RUNNING, 3 QUEUED. Collector PID 38417 đang xử lý slate-gannet/1 (BERT APFed s43), sau đó copper-thrush/1 (DAGSNet TinyProto s42). [Ledger exact](../../runs/rerun-dec05/ledger.jsonl) · [Events](../../runs/rerun-dec05/events.jsonl) · [Log collect](../../runs/rerun-dec05/collect.log) · [Audit 21 run](../../runs/rerun-dec05/live-run-checkpoint-audit-dec05.json).
- Với R50_COLLECTED, kiểm receipt hai rank, config, R1–R50, CM và 10 metric, gate của phương pháp. Lưu dòng cũ rồi thay bảng baseline hoặc DT. Cập nhật ref/bank trong official-plan-live-dec03.json và Release index. Chạy python3 scripts/experiments_status.py. Script promote-verified-baselines.py trong runs/rerun-dec05 đã ghi hai ô qua audit.
- Với NEEDS_CONTINUATION hoặc FAILED, kiểm đúng version, round đã commit và state tương thích. Trước khi collect lại, xem log và tiến trình con để biết ref nào đang pull/upload. Ba relay DT đã nhận là ohkazu/willow-bend/1, gialut/ridge-clover/1, hango2011/larch-cove/1. Các đội GPU đang chạy giữ nguyên.
- Rerun DAGSNet 04/12: V2X s43 huynhkyy/copper-fenwick/1, TinyProto s41 minhgia2026/garnet-spillway/1, FedTGP s41 anduyvo06/thistle-gantry/1. V2X và FedTGP chờ đủ receipt trước khi dùng số thay thế. [Log state](../../runs/rerun-dec04/finish-states.log) · [Log history](../../runs/rerun-dec04/finish-history.log).

## 2. 5k — Eval CPU và collect GPU cũ

- Quét 16:56 có **200/200 CPU RUNNING**. 198 kernel v2 giữ 22.475 cặp checkpoint–ID rời nhau. Hai refill TabM NILM s42 ohkazu/client-cpu-refill-1567981198/1 (2.048 ID), outlookcheck/client-cpu-refill-d15f9124d2/1 (351 ID). Hai transfer retry annhtnt/client-cpu-retry-60d343f4c3/1 và anduyvo06/client-cpu-retry-eb81d1a8d3/1 đã nằm trong 200. Bản lỗi tải gốc có 0 CM.
- Collect COMPLETE và ERROR. Audit SHA, test hash, class support, view, ref và dải ID. Giữ shard đã commit kể cả kernel quá giờ. Ghép đúng 5.343 ID duy nhất. Quét slot lại, trừ ID đã audit hoặc được giữ chỗ trước khi push. [Collector chính](../../runs/client-full-eval-dec05-cpu/client-production-v2-collect.log) · [Collector fill](../../runs/client-full-eval-dec05-cpu/client-production-v2-fill-collect.log) · [Census](../../runs/client-full-eval-dec05-cpu/collect-now-dec05.json).
- Planner client-production.py và client-production-post-probe-plan.json ghi 72.160 ID chưa giữ chỗ có nguồn, 24 hàng thiếu checkpoint hoặc builder BERT/baseline mixed. Lập lại từ receipt mới. Cap/nhịp ghi DAGSNet 32/8, CNN 16/4, mixed1 8/2, mixed3 32/4. TabM G4/B1024, 1×2 luồng, mmap, cap 2.048. Mixed2 G1/B1024, 2×2 luồng, resident FP32, cap 1.536. [Skill CPU](../../.agents/skills/federated-cpu-evaluation/SKILL.md).
- Collect GPU đã push wave 1205-1112 và wave nhỏ dec03. Wave 1205-1112 nhận 18/20, hai lượt bị từ chối slot. Giữ auto-waves-dec05.py tắt. Mixed2 G0 s41 đã ghép đủ 5.343 ID, F1 macro 0,4598163432. Smoke FedTGP thuộc view client_proto, giữ riêng. [Receipt mixed2](../../runs/client-full-eval-dec04/kaggle-mixed-case2-g0-s41-joined.json).
- FLOP 5k: collect case1/case3 g1 trong runs/compute-mixed-g1-dec05/. Ghép qua report_mixed_g1.py với pulls 04/12, thay bảng khi audit đủ cùng packing. [Lệnh và báo cáo cũ](continue-20261205-before-final-handoff.md).

## 3. 10k — DT bổ sung

- **3/15 PASS R50**: CNN s42 chuchimnon/starling-barometer/1, DAGSNet s42 thuyanh316/sandpiper-outlook/1, mixed3 s42 huygia1611/honeysuckle-promenade/1. Driver remaining-dec05.py đang backfill state DAGSNet s42. Ba ref đã nhận trước lượt xác nhận cuối: mixed1 s42 hunhtnduytn/yarrow-causey/1, BERT s42 minhtrit06/bullfinch-clearing/1, CNN s41 takids1909/mallard-embankment/1. Cả ba QUEUED lúc 17:11.
- Chín ô thiếu trước pass cuối là mixed1 s41/s43, DAGSNet s41/s43, mixed3 s41/s43, BERT s41/s43 và CNN s43. Lượt 17:13 có hai ứng viên, lúc xác nhận lại chưa đủ bằng chứng nên 0 push. Lượt xác nhận hẹp kế tiếp xử lý từng ô theo ledger. [Trạng thái cuối phiên](#trạng-thái-dispatch-cuối-phiên) · [Ledger DT](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-submissions.json) · [Audit](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-collection.json) · [Log push](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/final-confirmed-candidates.log).
- Collect mọi ref đã nhận theo exact version. Phiên cũ teasel-causeway/1 (mixed1 s42, R43) đã có yarrow-causey/1 thay. Nếu dừng trước R50, tiếp từ receipt cha qua audit. Đủ 27 endpoint DT (12 cũ + 15 bổ sung) thì chạy report-final.py --remaining. FLOP mixed g1 tiếp tục qua runs/mixed-10k-compute-g1-dec05/.

## 4. 10k — Tám ô BERT

**8/8 ô có checkpoint R50 chính thức, 0/8 có metric mới ở lần kiểm cuối.** Bảng baseline 289/297. Đã sửa pFedES s43 thành METRICS_PENDING theo checkpoint thay thế trên Release và lưu dòng cũ vào archive. [Ref chính thức](../../../experiment_10k_clients/reports/10k-bert-official-checkpoint-overrides.csv) · [Archive](../../../experiment_10k_clients/archive/results/superseded-20261205/README.md).

| Ô | Trạng thái lúc bàn giao |
|---|---|
| NILM s43 | Dataset private ready. tuntrnhvminh đủ hai GPU. Push bị từ chối, đối chiếu kestrel-almanac/1 trả 404. Collector chờ slot rồi kiểm lại exact ref. |
| PerFed-SKD s43 | fuocs2k6/heron-tabulate/1 đã QUEUED. Collect đúng version. |
| pFedES s41 | Staging từ GitHub. State rank 0 qua SHA, còn rank 1 ở lần kiểm cuối. |
| pFedES s42, s43 | Chờ staging từ manifest đã khóa. |
| TinyProto s42 | Chờ staging. |
| V2X-HtFL s42, s43 | Chờ staging. |

- Prepare kiểm SHA manifest, tạo private dataset đúng owner và ghi receipt sau khi ready. Collector cũ đã thay bằng collector có lock, đối chiếu exact version trước retry và kiểm quota/slot trước push. [Prepare](../../../experiment_10k_clients/runs/bert-10k-metrics-dec05/prepare-owner-resume.log) · [Collector](../../../experiment_10k_clients/runs/bert-10k-metrics-dec05/collect-slot-reconcile.log) · [Jobs exact](../../../experiment_10k_clients/runs/bert-10k-metrics-dec05/jobs.json).
- Collect eval_r050.json và cms_eval_r050.npz. Kiểm 10.003 subclient, support test, hash state/dataset, tính lại đủ 10 metric/view. Sau mỗi result audited, chạy python3 runs/bert-10k-metrics-dec05/publish.py rồi python3 scripts/experiments_status.py từ repo 10k. Dừng khi bảng đủ 297/297 và ref khớp overrides.

## 5. Backup và đối chiếu GitHub

- Đã quét 37 release, 1.171 asset 5k và 10.599 asset 10k. Làm mới inventory trước lần pull tiếp. **539 model trung gian 10k đã có trên GitHub**: 441 R1–R49 của chín DT MLP/SAE/TabM đã kiểm danh mục ZIP qua Range, 98 từ CNN/DAGSNet s42. Mixed2 chỉ có R50 và smoke R2. Teasel R43 không truy cập được. [Audit chung](../../runs/rerun-dec05/two-repo-audit-dec05.json) · [Asset live](../../runs/rerun-dec05/github-live-checkpoint-assets-dec05.json) · [Danh mục ZIP](../../runs/rerun-dec05/github-10k-dt-history-verified-dec05.json).
- Đang kéo hai phiên cha APFed R42 5k khanhmay0304/flb-apfed-s41-p2/1 và chuchimnon/flb-apfed-s43-p2/1, chưa thấy checkpoint này trong GitHub hoặc archive ORICO. Lưu ORICO, kiểm hai rank rồi đẩy Release. [Log R42](../../runs/rerun-dec05/backup-apfed-r042.log).
- Copper Fenwick retry dùng hai file R50 local, chỉ upload phần thiếu. finish-history.sh kéo history ba run DAGSNet sau finish-states.sh. Trước khi chạy lại, kiểm receipt, GitHub và log. [Log retry](../../runs/rerun-dec05/retry-copper-fenwick-backup.log).
- 5 release 10k đổi tên xong. 1.032 tên mới đã xác minh. Năm cảnh báo .tar của verify_refs là archive ghép part, 12 part đã khớp size/SHA. [Bằng chứng](../../runs/release-rename-dec04/verify-10k-mixed-structured.json).

## 6. Tiếp quản job nền

- Kiểm tiến trình, ledger và ~/.codex/long-jobs/jobs/<name>/state.json trước khi bật lại. Một collector mỗi nhóm. Sau callback kiểm state, log và artifact. Dùng skill codex-long-jobs ở ~/.codex/skills/codex-long-jobs cho việc chuyển phiên. Mọi job nền cần phục hồi sau reboot máy.
- 5k: bash runs/rerun-dec05/start-collector.sh. Hồi CPU collector theo argv trong state experiment-dec05-client-cpu-v2-collect và experiment-dec05-client-cpu-v2-fill-collect. Kiểm hai refill refs. Rà backup-apfed-r042.py, finish-states.sh và finish-history.sh sau đối chiếu GitHub. Giữ auto-wave GPU tắt.
- 10k: remaining-dec05.py giữ ledger cũ, kiểm lượt experiment10k-dt-final-confirmed-candidates trước khi mở driver khác. BERT có experiment10k-bert-metrics-prepare-owner-resume và experiment10k-bert-metrics-collect-slot-reconcile. Recipe khác ở [bàn giao 10k](../../../experiment_10k_clients/docs/operations/continue.md).
- ORICO phải mount tại /run/media/odixe/ORICO trước khi hồi staging/backup. Upload đo ~2,4 MB/s dùng chung. Kiểm tiến độ bytes trước khi đánh giá transfer lâu. Chưa cần thao tác tay.

## Trạng thái dispatch cuối phiên

Snapshot 17:20:45 (+07). Trạng thái kernel ghi lúc nhận phiên, PASS từ audit.

| DT 10k | Exact ref hoặc intent | Trạng thái |
|---|---|---|
| cnn-bigru-attention s42 | `chuchimnon/starling-barometer/1` | PASS R50 |
| mixed-case1 s42 | `hunhtnduytn/yarrow-causey/1` | QUEUED |
| dagsnet s42 | `thuyanh316/sandpiper-outlook/1` | PASS R50 |
| mixed-case3 s42 | `huygia1611/honeysuckle-promenade/1` | PASS R50 |
| bert s42 | `minhtrit06/bullfinch-clearing/1` | QUEUED |
| cnn-bigru-attention s41 | `takids1909/mallard-embankment/1` | QUEUED |
| mixed-case1 s41 | `sunny070306/cress-savanna/1` | QUEUED |
| dagsnet s41 | `sunny0703/oystercatcher-lagoon/1` | RUNNING |
| mixed-case3 s41 | `odixe0502/marjoram-ridge/1` | QUEUED |
| bert s41 | `outlookcheck/bittern-colonnade/1` | QUEUED |
| cnn-bigru-attention s43 | `tamnp2807/pipit-seafront/1` | QUEUED |
| mixed-case1 s43 | — | Chưa push |
| dagsnet s43 | — | Chưa push |
| mixed-case3 s43 | — | Chưa push |
| bert s43 | — | Chưa push |
