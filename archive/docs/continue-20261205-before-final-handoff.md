> Snapshot. Bàn giao hiện hành tại [continue.md](../../docs/operations/continue.md).

# Bàn giao — experiment, 05/12/2026 12:11 +07 (đợt chạy lại checkpoint + eval tuần mới)

Snapshot trước đợt này: [continue-20261205-before-reruns](continue-20261205-before-reruns.md) (trạng thái 04/12, lệnh cũ).
[CONTEXT](../../CONTEXT.md) · [Protocol](../../docs/research/protocol.md) · [Luồng MobiHet](../../../mobihet/docs/operations/continue.md).
Quota reset 05/12 07:00 (+07): 40 account × 30 h, reset tiếp 12/12 07:00. **Mọi job nền chết khi tắt máy** → mục "Bật lại".

## Quyết định owner 05/12

- **Số liệu chính thức = lượt run có checkpoint.** Bản chạy lại/nối (có checkpoint) thay số cũ trong `results.csv` /
  `mobihet-dt-results.csv` sau khi audit; lượt cũ thành `trial` trong index Release.
- Có state phiên cha thì **nối** thay vì chạy lại (BERT APFed s41/s43 nối p3 từ p2 R42).
- Notebook chạy lại baseline **tắt W&B** (notebook cũ dùng lại run id W&B chính thức). 3 rerun DAGSNet 04/12 đã lỡ ghi vào run W&B cũ.
- Eval: ưu tiên G0, MobiHet DT, phương pháp có client view; **tạm bỏ NC** (nén). NB vẫn chấm cho backbone nhỏ. Nhóm lớn chỉ s42 (04/12).
- Từ 04/12 (vẫn hiệu lực): tên Release `{5k|10k}-{backbone}-{phương pháp|dt-<arm>}-s{seed}-r{round:03d}-{file}`; collect = output
  + checkpoint + receipt Release; bản local đã có trên Release thì xóa.

- **Owner 05/12 trưa**: (1) push xong wave eval 5k đang chạy thì **dừng auto-waves** (`stop-after-wave.sh`), không wave mới;
  (2) thử nghiệm **eval trên kernel CPU** (đỡ quota GPU) — probe `runs/client-full-eval-dec05-cpu/`; (3) **lấy tối đa checkpoint**:
  cả lịch sử `models/` từng round + state mỗi phiên, đẩy lên Release (`release-states.py` đóng gói `models.tar`, `--history-only`);
  (4) 10k: chạy lại DT còn thiếu, tính metric 8 ô BERT, đếm lại FLOP mixed 10k (g1), đổi tên đồng nhất; run 10k backup lên repo 10k.
- Băng thông đo 05/12: upload ~2,4 MB/s tổng (GitHub + Kaggle dataset dùng chung), tải ~6 MB/s → upload là nút thắt.

## Đang chạy (05/12)

| Việc | Thư mục / log | Ghi chú |
|---|---|---|
| Train lại 18 ô (BERT 7 + APFed p3 ×2, DAGSNet 4, DT 5) | `runs/rerun-dec05/` `ledger.jsonl`, `push-wave1.log` | 18/18 push được nhận; poll 12:00–12:01: 10 RUNNING, 8 QUEUED |
| Collector rerun | `runs/rerun-dec05/collect.log` → `events.jsonl` | pull cả state → `release-states.py` → draft `checkpoints-5k-rerun-20261204` → xóa `.pt` local |
| Relay checkpoint DT nối (damask R34, summit R38, glimmer R37) | `runs/rerun-dec05/relay.log`, `relay-public-{dispatch,summit-slot,glimmer-slot}.log` | Owner yêu cầu mở public cả ba dataset relay và chuyển account. Kaggle xác nhận public, dataset ID giữ nguyên. Đã nhận đủ 3/3 trước 15:14: Damask `ohkazu/willow-bend/1`, Summit `gialut/ridge-clover/1`, Glimmer `hango2011/larch-cove/1`. |
| State 3 rerun DAGSNet 04/12 (V2X s43, TinyProto s41, FedTGP s41; đều R50) | `runs/rerun-dec04/pulls/` | inventory cũ `NO_STATE` sai (listing trang 1); chạy `finish-states.sh` |
| Count FLOP mixed còn thiếu (case1 DT/G0/NB/NC, case3 NC) | `runs/compute-mixed-g1-dec05/` | `nguyenminhtran060113/quartz-tally-c1`, `nlphk252/heather-abacus-c1`, `--job-timeout 20000` |
| Eval DT/G0/NB wave 1205-1112 | `runs/client-full-eval-dec04/wave-1205-1112.log`, collector `collect-<slug>.log` | Push kết thúc 12:22, 18/20 ref khớp biên nhận. `dusky-outfall` và `noble-yard` bị từ chối do đủ 2 session GPU. Dispatcher đã dừng. |
| Collect thêm eval GPU 5k mixed-case2 G0 s41 | `runs/client-full-eval-dec04/collect-coral-gill-retry.log` | Pull lại `hunhtnduytn/coral-gill/1`, đủ 719 ID mới. Ghép với `dove-saltpan` và `saffron-millpond`: đủ 5.343 ID, `kaggle-mixed-case2-g0-s41-joined.{json,npz}`. |
| Eval baseline nhỏ (MLP 5, TabM 9 hàng) | `runs/client-full-eval-dec03/wave-dec05-small.log` | builder dec03; collector `kaggle-gpu-collector-*.log` |
| Probe eval CPU (6 kernel: DAGSNet/CNN/mixed1/mixed3 4 model, mixed2/TabM 16) | `runs/client-full-eval-dec05-cpu/push-and-collect.log` | `compare.py` so CM với shard GPU cùng ref → `compare-<slug>.json` |
| Probe CPU đã sửa v2, đủ sáu kịch bản | `runs/client-full-eval-dec05-cpu/fixed-wave-{push,collect}.log` | Đã audit 6/6, đủ 48 cặp checkpoint–client ID. Đo full-test cho bốn backbone nặng, giảm cap và nhịp ghi ở wave kế. Biên nhận đối chiếu GPU có cho 4/6 probe. |
| Tuning CPU với ref GPU có sẵn, TabM và mixed-case2 | `runs/client-full-eval-dec05-cpu/tuning-wave-{push,collect}.log` | Đã audit đủ 2/2. TabM 10,81 s/model, mixed-case2 19,69 s/model; L1 CM GPU/CPU 6 và 4. Config mixed-case2 mới áp dụng khi có ID thiếu chưa giữ chỗ. |
| Eval CPU TabM, chỉ ID thiếu | `runs/client-full-eval-dec05-cpu/client-production-v2-{resume,collect}.log` | View `client`: NILM s43, V2X s41 và PerFed-SKD s42, tối đa 2.048 ID/kernel, ghi mỗi khối ≤128 ID. Smoke FedTGP s42 chấm đủ 9.347.679 dòng bằng view chính thức `client_proto`, giữ riêng ngoài wave. |
| Wave CPU 5k mở rộng, view `client` | `runs/client-full-eval-dec05-cpu/client-production-v2-{resume,collect,fill-resume,fill-collect}.log` | Đã audit hai smoke TabM NILM s43 và mixed-case1 DT s42. Wave chính nhận đủ 115/115 lúc 14:24, phủ 19.643 cặp checkpoint–client ID thiếu. Wave bổ sung nhận đủ 83/83 lúc 14:25 trên 17 account khác, phủ 2.832 cặp. Hai wave có 198 biên nhận đã đối chiếu SHA notebook và 22.475 cặp rời nhau. Collector đang chạy. 24 hàng còn cần builder hoặc checkpoint. Giữ seed 42 cho nhóm lớn. |
| Bổ sung `models/` 3 rerun DAGSNet 04/12 | `runs/rerun-dec04/finish-history.log` | chạy sau `finish-states.sh` |
| 10k: DT còn thiếu + backup state | `../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec05.log` | xem bàn giao 10k |
| 10k: metric 8 ô BERT | `../experiment_10k_clients/runs/bert-10k-metrics-dec05/` | Hoàn tất metric chuẩn từ checkpoint R50. Đã bật lại hai job `experiment10k-bert-metrics-{prepare,collect}-owner-resume`. Chấm full-test từng model chỉ áp dụng 5k. |
| Collect lại 12 eval baseline 03–04/12 (collector chết sau reboot) | `runs/client-full-eval-dec03/kaggle-gpu-collector-*-<slug>.log` | 2 kernel trên account bỏ (satinflower-dyke, thistle-boathouse) → push lại trong wave nhỏ |

Phân account đợt train lại: xem `runs/rerun-dec05/wave1.json`. Chuỗi BERT cần phiên 2 **cùng owner** (kernel_sources private).

Rà 17:00: bảng baseline 5k đủ 315/315 ô metric. Trong 21 phiên train/nối đang theo dõi, 3 `COMPLETE`, 15 `RUNNING`, 3 `QUEUED`.
Job `experiment-dec05-backup-apfed-r042` kéo hai state cha APFed s41/s43 R42 sau kiểm GitHub; archive ORICO chỉ có cache và metadata của hai phiên cha.
Copper Fenwick có state local, job retry tiếp tục upload part thiếu sau job 04/12. Không pull lại state R50 đó.
CPU quét 16:56 có đủ 200 kernel đang chạy. [Audit hai repo](../../runs/rerun-dec05/two-repo-audit-dec05.json).

## Việc tiếp theo (cập nhật 05/12 12:30)

0. Probe CPU v1 lỗi `NameError: SCENARIO` ở ba kernel đã đọc log. Builder đã sửa, thêm sweep FP32 và tách notebook mới khỏi glob
   của dispatcher v1. Sáu probe đã sửa đang chạy. Khi collect, kiểm CM và s/model trên từng CPU đích. Với cấu hình qua kiểm,
   lập shard ID không trùng, giữ headroom dưới giới hạn 12 h và đẩy tối đa 5 batch CPU đồng thời/account theo slot thật.
   Benchmark local DAGSNet V2X đã xong: 545,89 s cho client 0 × full test, ~810 giờ worker nếu cả 5.343 model cùng tốc độ.
   Probe Kaggle v2: TabM và mixed-case2 đã so GPU, lệch L1 CM 6 và 4 trên 149.562.864 cặp mỗi probe. Macro-F1 lệch cỡ 1e−9,
   CPU 14,31 và 23,92 s/model. Owner chấp nhận độ lệch quan sát được, giữ receipt backend từng shard. Rà 18 hàng
   DT/G0/NB TabM và mixed-case2: ID đã hoàn tất hoặc có GPU giữ chỗ, không push trùng.
   Dùng receipt Kaggle của từng backbone để lập wave.
   [Skill CPU eval](../../.agents/skills/federated-cpu-evaluation/SKILL.md). **Không push wave eval GPU mới** (owner 05/12).
   V2 dispatcher và collector gọi lại cùng phiên Codex khi kết thúc. Đối chiếu `RECONCILE` qua status/metadata đúng slug trước retry.
   DAGSNet NB s42 `annhtnt/client-cpu-b60cfe75fa/1` lỗi download giữa asset, không có CM. Kaggle đã nhận bản retry `annhtnt/client-cpu-retry-60d343f4c3/1`
   lúc 14:29, đúng 48 ID từ 240 đến 287, có tải tiếp theo byte và kiểm SHA-256. Biên nhận nằm cùng thư mục collector wave chính.
   Quét 14:43: 197 kernel CPU `RUNNING`, 2 smoke `COMPLETE` đã audit, 2 `ERROR` không có CM. CNN-BiGRU V2X s42 cũng đứt tải, đã push bản retry
   `anduyvo06/client-cpu-retry-eb81d1a8d3/1` cho đúng 32 ID chưa có CM.
   Khi tính wave kế, giữ chỗ cho phạm vi trong `client-production-v2-smokes.json`, `client-production-v2-selected.json` và
   `client-production-v2-fill-selected.json` nếu dispatcher tương ứng còn sống.


1. Khi `events.jsonl` có `NEEDS_CONTINUATION`: sau ≥ 15 phút, dựng phiên tiếp từ template p2 (`bert/notebooks/flb-*-p2`,
   DAGSNet NILM `notebooks/fl2-nilm-r2s2`) bằng `build.py` (kind baseline, `kernel_sources` = phiên trước, cùng owner), push `push.py`.
2. Ba relay DT dùng `launch-public-relays.py` và các plan `wave2-resume-public*.built.json`. Notebook mới giữ nguyên SHA và SHA checkpoint,
   đổi owner/slug trong metadata. Chỉ ba dataset relay chuyển public. Collector `runs/rerun-dec05/collect.py` đọc exact ref từ ledger.
3. Mỗi ô `R50_COLLECTED`: audit, thay số trong `results.csv`/`mobihet-dt-results.csv`, cập nhật `official-plan-live-dec03.json`
   (ref + bank) rồi mới eval ô đó (DAGSNet APFed/TinyProto/NILM s42 nằm trong 8 phương pháp nhóm lớn s42).
4. Count về → `scripts/compute/report_mixed_g1.py runs/compute-mixed-g1-dec04/pulls runs/compute-mixed-g1-dec05/pulls`, thay bảng mixed
   trong `docs/research/mobihet-ablation.md`, `docs/research/compute.md`, `experiments/mobihet-dt-compute-5k.csv`. Case2 xong; case1 5 baseline
   + case3 8/9 đã có (bảng dry-run 05/12).
5. Eval còn thiếu không có builder: **BERT** (DT/G0/baseline) và **baseline mixed-case1/2/3** (`build-kaggle-gpu.py` chỉ mlp/sae/dagsnet/tabm/cnn-bigru;
   `eval_client_models.py` đã hỗ trợ bert/mixed). Baseline nhóm lớn s42 cần chia shard nhiều kernel (DAGSNet ~44 h/hàng). Quota tuần này
   chủ yếu cho train lại + DT/G0 nhóm lớn (~400 h).
6. Việc tồn từ 04/12 (snapshot): đổi tên Release còn lại, backup mobihet `runs-20261204`, xóa bản trùng, backup DT còn thiếu (ORICO đã cắm).

## Bật lại sau khi khởi động

```bash
cd ~/project/experiment; PY=/home/odixe/Tools/miniconda3/envs/nckh/bin/python
bash runs/rerun-dec05/start-collector.sh                                                    # collector rerun (flock)
nohup bash runs/rerun-dec04/finish-history.sh >> runs/rerun-dec04/finish-history.log 2>&1 &   # models/ 3 rerun 04/12
nohup bash runs/client-full-eval-dec05-cpu/push-and-collect.sh >> runs/client-full-eval-dec05-cpu/push-and-collect.log 2>&1 &  # đã push: chỉ collect
nohup $PY runs/rerun-dec05/relay.py >> runs/rerun-dec05/relay.log 2>&1 &                     # nối theo receipt relay-*.json
nohup bash runs/rerun-dec04/finish-states.sh >> runs/rerun-dec04/finish-states.log 2>&1 &   # .part nối tiếp
nohup bash runs/compute-mixed-g1-dec05/push-and-collect.sh >> runs/compute-mixed-g1-dec05/push-and-collect.log 2>&1 &  # đã push: chỉ collect
# Không bật lại auto-waves-dec05; kiểm ledger wave 1205-1112 nếu reboot giữa lúc push.
# collector eval DT: mỗi *-push-intent.json chưa có _AUDITED trong collect-<slug>.log → collect-gpu-dt.py (lệnh trong snapshot)
```
