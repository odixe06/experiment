# Bàn giao — experiment, 04/12/2026 (+07)

Các mục sau mục 04/12 là ảnh chụp 03/12 **20:12 +07**, sau khi push xong đợt cuối. Host reboot lúc 17:20. Các job có hậu tố `-reboot` giữ nguyên phiên Kaggle và dùng log mới. State `running` trước reboot có thể thuộc PID đã mất. [CONTEXT](../../CONTEXT.md) · [Protocol](../../docs/research/protocol.md) ·
[Luồng MobiHet 5k](../../../mobihet/docs/operations/continue.md) · [Luồng 10k](../../../experiment_10k_clients/docs/operations/continue.md).
Kiểm state mới nhất tại `~/.codex/long-jobs/jobs/<job>/state.json` và đối chiếu log, biên nhận hoặc artifact trước khi nối.

## Phiên 04/12 (host reboot 02:27 +07, mọi worker cũ chết)

Collector, backup và push đã bật lại dưới tên `*-dec04*` trong `~/.codex/long-jobs/jobs/`. Job cũ `*-dec03*` còn ghi `running` là PID đã mất.

- **Eval client 5k**: thêm 19 hàng PASS đủ 5.343 model (MLP FedTGP s42/s43, NILM s42, PerFed-SKD s41/s42; SAE FedTGP s43, NILM s41/s42/s43, V2X s41/s43; TabM APFed s41, FedProto s41/s42, NILM s41, PerFed-SKD s41/s43, pFedES s41/s42). Joined ở `runs/client-full-eval-dec03/kaggle-<kịch bản>-<pp>-s<seed>-joined.json`.
- Đang chạy/chờ collector: TabM FedProto s43 `khunglongtrex/satinflower-dyke/1`, PerFed-SKD s42 `chuchuotdaubep/thistle-boathouse/1` (hai account token DEAD, chưa pull được); continuation APFed s42 `gialut/heron-weighbridge/1`, s43 `tamnp2807/copper-millrace/1`, FedTGP s41/s42/s43 (log `push-tabm-continuations-dec04b.log`). Chưa push: TabM NILM s42/s43, pFedES s43, TinyProto ×3, V2X ×3 (`tabm-wave2-dec04.json`, slot bận vì count mixed).
- **Nặng**: DAGSNet ~72–99 GPU-s/model eager (≈ 50 h quota/hàng), CNN-BiGRU tương tự; compile FP32 giảm ~1,8×. Partial: DAGSNet FedProto s42 976/5.343, CNN APFed s42 272, s43 240, CNN FedProto s41 560. CNN FedProto s42/s43 lỗi TAR/zstd cũ → cần push lại bằng builder mới. CNN APFed s41 chưa từng push (hai intent lỗi DNS, đã đối chiếu ở `reconciled-intents/`). BERT và mixed chưa có builder. **Chờ owner chốt** cách làm backbone nặng. [Số đo](../../eval_client/README.md#chi-phí-và-tối-ưu-gpu--04122026).
- **TPU**: pilot `cedar-azimuth/1` COMPLETE trên TPU nhưng BF16 mặc định gây lệch; đã ép `highest`. Probe `odixe0502/glacier-tamarack/1` QUEUED, collector `experiment-tpu-device-probe-dec04`. Owner: GPU là production.
- **Compute mixed**: số executed cũ bị bỏ. Đếm lại 1 client/nhóm (5 baseline + 4 arm) trên Kaggle: `minhgia2026/fernbrake-count-c1/1`, `huynhkyy/dovecote-count-c2/1`, `anduyvo06/marram-count-c3/1`, collector `experiment-compute-mixed-g1-kaggle-dec04b` → `runs/compute-mixed-g1-dec04/pulls/`. Sau khi về: chiếu R50 = preprocessing + bootstrap + R1 + 49×R2 (bỏ eval), thay bảng mixed trong `mobihet-ablation.md`, `compute.md` và `experiments/mobihet-dt-compute-5k.csv`.
- **Communication**: tính lại 108/108 hàng từ log gốc, khớp CSV. Không đổi số.
- **Backup**: worker bank chính `experiment-5k-official-bank-backup-dec03-dec04` báo `OFFICIAL_R50_BANKS_BACKED_UP`; bổ sung `experiment-5k-official-bank-additional-dec04b`; DT `mobihet-dt-release-resume-dec04`. 16 ô official không có bank client R50 (BERT APFed s41/s43, V2X s41/s43, TinyProto s42, pFedES s42, FedTGP s41, PerFed-SKD s43, FedProto s43; DAGSNet APFed s42, V2X s43, TinyProto s41/s42, NILM s42, FedTGP s41, PerFed-SKD s43). Quét 44 account: chỉ còn phiên p1/p2 của BERT APFed s41 (`khanhmay0304/flb-apfed-s41-p2`) và s43 (`chuchimnon/flb-apfed-s43-p2`) có `state.pt`/`state_rank1.pt` (cần tải kiểm round trước khi nối). 14 ô còn lại cần chạy lại để có checkpoint đầy đủ.

**Quyết định owner 04/12 (chiều)**
- Đặt tên thống nhất 5k/10k: `{5k|10k}-{backbone|mixed-caseN}-{phương pháp|dt-<arm>}-s{seed}-r{round:03d}` + tên file
  (`-state_rank1.pt.part001`). Áp dụng cho asset Release (đổi tên qua API, sửa manifest/receipt), thư mục local và DVC;
  bản local/DVC đã có trên Release thì xóa. Slug kernel Kaggle vẫn giữ tên ngẫu nhiên.
- Chạy lại cả 8 ô DT mất checkpoint, cập nhật metric theo bản chạy lại (mixed-case1 NB s42/s43 nối từ phiên cha trên Release).
- Chạy lại 14 ô baseline để có checkpoint. Đợt 1 DAGSNet (8 h/phiên, nối sau reset): `runs/rerun-dec04/dagsnet-wave1.plan`.
- 10k BERT pFedES s43: dùng ref mới `nguynkhacao/bert-10k-fl-pfedes-s43-resume-r26/1` (checkpoint R50 trong `checkpoints-10k-bert-v1`, manifest-42).
- Lượt bị bỏ/bản dư: gắn nhãn trong [index Release](../../runs/release-index-dec04/README.md); bản giống hệt thì xóa bớt một bản.
- Collect phải lấy cả checkpoint (đã sửa skill ở mọi repo + `kaggle-push`).
- Release `mobihet-dt-5k-20261202` đã công khai. Eval G0 + DT/NB/NC MLP/SAE đang chạy: `runs/client-full-eval-dec04/` (`push-g0-wave.log`, `push-wave2-small.log`, collector `collect-<slug>.log`).

**Account bỏ (owner 04/12)**: chuchuotdaubep, dinhan20t, khunglongtrex, telannass, yellowbalm mất quyền truy cập, loại khỏi pool. TabM FedProto s43 (`khunglongtrex/satinflower-dyke/1`) và PerFed-SKD s42 (`chuchuotdaubep/thistle-boathouse/1`) không pull được, cần push lại trên account khác.

**14 ô thiếu bank client R50 (tra 04/12 10:30)**: BERT V2X s41/s43, TinyProto s42, pFedES s42, FedTGP s41, PerFed-SKD s43, FedProto s43; DAGSNet APFed s42, V2X s43, TinyProto s41/s42, NILM s42, FedTGP s41, PerFed-SKD s43. Không có trên 4 Release của `odixe06/experiment` (1.007 asset), các repo khác của owner không có Release checkpoint. DVC/ledger (`checkpoint-files.csv`) chỉ có model toàn cục `models/r001–r050.pt`, chưa từng backup `state.pt`/`state_rank1.pt` (kể cả bundle ORICO). Muốn eval full-test cá nhân cho 14 ô này phải chạy lại. Chủ kernel: novahihi (BERT APFed s41, V2X s43), nguyetquedo (BERT V2X s41, FedTGP s41; DAGSNet TinyProto s41, FedTGP s41), anhtruong1909 (BERT pFedES s42; DAGSNet TinyProto s42 `fl2-tinyproto-r4`), keocaosu (BERT PerFed-SKD s43), odixeuit (DAGSNet V2X s43, PerFed-SKD s43), account retired (BERT APFed s43, TinyProto s42, FedProto s43); DAGSNet APFed s42 `fl2-apfed-r2` và NILM s42 `fl2-nilm-r2` chỉ có DVC legacy, không rõ owner. **Owner 04/12: bỏ, không khôi phục bank 14 ô này.**

**Backup DT lên Release (tra 04/12 10:45)**: draft `mobihet-dt-5k-20261202` có receipt cho 82/108 ô R50. Còn 32 ref chưa backup; 8 ref thuộc account bỏ (dinhan20t ×3, telannass, yellowbalm ×2, chuchuotdaubep ×2) không pull được nữa; 24 ref còn lại chờ ORICO (staging `release-dt.py` trên ORICO, SSD chỉ còn 16 GB). Job `mobihet-dt-release-resume-dec04` ghi `running` nhưng PID chết sau reboot 10:13, log dừng 09:40 lúc pull `minhtran0601/tarragon-lodge/1`. **Owner 04/12: chờ có ORICO rồi nối** bằng `../mobihet/runs/gen-full/restart-release-dec03.py`.

## Eval toàn bộ test 20% — repo 5k

Mỗi model cá nhân tại R50 chấm cùng **9.347.679 dòng test**, đủ **5.343 model/run**. Báo cáo riêng với kết quả hiện tại theo test
của từng client. CANPerFL dùng model toàn cục ở R50, checkpoint cá nhân xuất hiện sau fine-tune. Chọn GPU cho production.
Ưu tiên eval 5k trên Kaggle, tạm dừng GPU local theo yêu cầu owner. Giữ pilot TPU hiện có. Đã audit full-test **37/297 hàng R50**. Danh sách gồm 189 baseline và 108 DT/ablation.
DAGSNet TinyProto s42 đã xác minh ref `anhtruong1909/fl2-tinyproto-r4/1`, listing output trả 403.
DAGSNet APFed s42 dừng sau khi ghi metric R50, rank 0 bị SIGKILL lúc ghi checkpoint. DAGSNet NILM s42 có log nối
`fl2-nilm-r2s2` v1, owner bị che trong archive. [Quy trình và lệnh chạy](../../eval_client/README.md) ·
[Danh sách hiện tại](../../runs/client-full-eval-dec03/official-plan-live-dec03.json).

| Luồng | Job và trạng thái tại mốc kiểm |
|---|---|
| RTX 3050 · MLP pFedES s42 | `experiment-5k-local-gpu-mlp-resume-dec03` **PASS**. Ghép 42 shard, **5.343/5.343 model**, đúng R50 và đủ hỗ trợ từng lớp trên 9.347.679 dòng mỗi CM. Macro-F1 trung bình theo model 0,424019, macro-F1 từ CM gộp 0,455785. [Log](../../runs/client-full-eval-dec03/local-gpu-mlp-resume.log) · [Kết quả ghép](../../runs/client-full-eval-dec03/local-gpu-mlp-pfedes-s42/joined.json) |
| RTX 3050 · MLP pFedES s41 | `experiment-5k-tuned-gpu-mlp-s41-retry-dec03` **PASS**. Ghép 42 shard, **5.343/5.343 model**, đúng R50 và hỗ trợ từng lớp. Macro-F1 trung bình 0,414191, macro-F1 từ CM gộp 0,441046. [Kết quả ghép](../../runs/client-full-eval-dec03/local-gpu-mlp-pfedes-s41/joined.json) |
| Kaggle · MLP FedProto s42 | Bản sửa `buidinh0303/clematis-stepstone/1` **PASS trên 2×T4**, audit xong lúc **16:44:01 +07**. Đủ 42 shard, **5.343 model × 9.347.679 dòng**, đúng R50 FP32 của `qwerasdf3004/mlp-fl-fedproto-s42-a2/1`. Macro-F1 theo model 0,442346, từ CM gộp 0,470481. Lượt cũ `odixe0502/ironwood-keel/1` lỗi thiếu `zstd` và chưa có shard. [Kết quả](../../runs/client-full-eval-dec03/kaggle-mlp-fedproto-s42-joined.json) · [Log kernel cũ](../../runs/client-full-eval-dec03/kaggle-gpu-output/ironwood-keel.log) · [Collector](../../runs/client-full-eval-dec03/kaggle-gpu-collector-mlp-fedproto-s42-clematis-stepstone.log) |
| Kaggle · MLP FedProto s41/s43 | `nlphk252/gardenia-jettystone/1` và `telannass/sorrel-railbridge/1` đều **PASS**, đủ 5.343 model R50 FP32 mỗi seed. Macro-F1 theo model / CM gộp là 0,445690 / 0,478216 (s41) và 0,458809 / 0,484507 (s43). [Kết quả s41](../../runs/client-full-eval-dec03/kaggle-mlp-fedproto-s41-joined.json) · [Kết quả s43](../../runs/client-full-eval-dec03/kaggle-mlp-fedproto-s43-joined.json) |
| Kaggle · MLP APFed s41 | Bản sửa `levanloc1806/verbena-rivergate/1` **PASS trên 2×T4**. Ghép 42 shard, **5.343 model × 9.347.679 dòng**. Macro-F1 theo model 0,866203 và từ CM gộp 0,866149. [Kết quả](../../runs/client-full-eval-dec03/kaggle-mlp-apfed-s41-joined.json) · [Log audit](../../runs/client-full-eval-dec03/kaggle-gpu-collector-mlp-apfed-s41-verbena-rivergate.log) |
| Kaggle · MLP APFed s42/s43 | `levanloc1806/camellia-drawbridge/1` **PASS trên 2×T4**. Dùng chung pack và cache, khoảng 24 phút đến marker seed thứ hai. Mỗi seed đủ 42 shard, **5.343 model × 9.347.679 dòng**, đúng R50 FP32. Macro-F1 theo model / từ CM gộp là **0,873300 / 0,873219** (s42) và **0,867138 / 0,867067** (s43). [s42](../../runs/client-full-eval-dec03/kaggle-mlp-apfed-s42-joined.json) · [s43](../../runs/client-full-eval-dec03/kaggle-mlp-apfed-s43-joined.json) · [Collector](../../runs/client-full-eval-dec03/kaggle-gpu-collector-mlp-apfed-s42-camellia-drawbridge.log) |
| Kaggle · SAE FedProto s41/s43 | `levanloc1806/hyssop-floodgate/1` **PASS** hai seed, đủ 5.343 model R50 FP32 mỗi seed. Macro-F1 theo model / CM gộp là 0,297776 / 0,329644 (s41) và 0,304974 / 0,332762 (s43). [s41](../../runs/client-full-eval-dec03/kaggle-sae-fedproto-s41-joined.json) · [s43](../../runs/client-full-eval-dec03/kaggle-sae-fedproto-s43-joined.json) |
| Kaggle · sửa lỗi `zstd` | MLP pFedES s43 `lcsinh/tarragon-sluicegate/1` **PASS**, Macro-F1 theo model / CM gộp 0,426279 / 0,456447. SAE FedProto s42 `tamnp2807/feverfew-lochside/1` **PASS** lúc 20:13:23 +07, đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,311399 / 0,340948. [SAE FedProto s42](../../runs/client-full-eval-dec03/kaggle-sae-fedproto-s42-joined.json) [MLP pFedES s43](../../runs/client-full-eval-dec03/kaggle-mlp-pfedes-s43-joined.json) · [Log push](../../runs/client-full-eval-dec03/repair-known-queued-gpu-evals-reboot.log) |
| Kaggle · ba notebook sau reboot | MLP FedTGP s42/s43 `nlphk252/myrtle-stairway/1`, MLP TinyProto s41/s43 `buidinh0303/verbascum-weir/1` **PASS** lúc 20:23:40 +07 ([s41](../../runs/client-full-eval-dec03/kaggle-mlp-tinyproto-s41-joined.json), [s43](../../runs/client-full-eval-dec03/kaggle-mlp-tinyproto-s43-joined.json)) và SAE FedTGP s41/s42 `khanhmay0304/linden-lockbar/1`. Cả ba đã push và có collector. [Log push](../../runs/client-full-eval-dec03/push-post-reboot-spare-gpu-dec03.log) |
| Kaggle · toàn bộ slot đủ quota | **20 notebook đã được nhận** gồm 19 slot đợt chính và slot vừa trống của `levanloc1806/heather-spindle/1` dành cho MLP PerFed-SKD s43. Lượt PerFed-SKD s43 **PASS** lúc 20:17:20 +07, Macro-F1 theo model / CM gộp 0,662442 / 0,674182. [Kết quả](../../runs/client-full-eval-dec03/kaggle-mlp-perfedskd-s43-joined.json). Phạm vi 27 seed MLP/SAE và một phiên nối DAGSNet; **13 RUNNING, 7 QUEUED** tại thời điểm push xong. Đối chiếu SHA-256 notebook với ledger và lệnh của từng collector. [Kế hoạch](../../runs/client-full-eval-dec03/all-free-eval-wave-dec03.json) · [Log push](../../runs/client-full-eval-dec03/push-all-free-slots-dec03.log) · [Ledger](../../runs/client-full-eval-dec03/eval-push-ledger.jsonl) |
| Kaggle · MLP V2X-HtFL s41/s42 | `hiulhuy/poplar-embayment/1` **PASS** lúc 20:24:42 +07. Mỗi seed đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,412584 / 0,434079 (s41) và 0,418719 / 0,438692 (s42). [s41](../../runs/client-full-eval-dec03/kaggle-mlp-v2x_htfl-s41-joined.json) · [s42](../../runs/client-full-eval-dec03/kaggle-mlp-v2x_htfl-s42-joined.json) |
| Kaggle · MLP NILM s41/s43 | `chuchimnon/begonia-sill/1` **PASS** lúc 20:25:09 +07. Mỗi seed đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,456284 / 0,482370 (s41) và 0,462983 / 0,491813 (s43). [s41](../../runs/client-full-eval-dec03/kaggle-mlp-nilm-s41-joined.json) · [s43](../../runs/client-full-eval-dec03/kaggle-mlp-nilm-s43-joined.json) |
| Kaggle · SAE TinyProto s43 | `catbaochau/cedar-cutbank/1` **PASS**. Đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / CM gộp 0,349234 / 0,370290. [Kết quả](../../runs/client-full-eval-dec03/kaggle-sae-tinyproto-s43-joined.json) |
| Kaggle · SAE APFed s43 | `thuyanh316/bittersweet-keelson/1` **PASS**. Đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / CM gộp 0,757693 / 0,758381. [Kết quả](../../runs/client-full-eval-dec03/kaggle-sae-apfed-s43-joined.json) |
| Kaggle · SAE pFedES s43 | `chuchuotdaubep/maple-towpath/1` **PASS**. Đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / CM gộp 0,260769 / 0,330699. [Kết quả](../../runs/client-full-eval-dec03/kaggle-sae-pfedes-s43-joined.json) |
| Kaggle · SAE PerFed-SKD s42 | `outlookcheck/iris-sandbank/1` **PASS**. Đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / CM gộp 0,494332 / 0,516186. [Kết quả](../../runs/client-full-eval-dec03/kaggle-sae-perfedskd-s42-joined.json) |
| Kaggle · SAE V2X-HtFL s42 | `annhtnt/quince-crossing/1` **PASS**. Đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / CM gộp 0,399522 / 0,440924. [Kết quả](../../runs/client-full-eval-dec03/kaggle-sae-v2x_htfl-s42-joined.json) |
| Kaggle · SAE PerFed-SKD s41/s43 | `yellowbalm/serviceberry-archway/1` **PASS**. Mỗi seed đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,488895 / 0,511149 (s41) và 0,491778 / 0,512562 (s43). [s41](../../runs/client-full-eval-dec03/kaggle-sae-perfedskd-s41-joined.json) · [s43](../../runs/client-full-eval-dec03/kaggle-sae-perfedskd-s43-joined.json) |
| Kaggle · SAE FedTGP s41/s42 | `khanhmay0304/linden-lockbar/1` **PASS**. Mỗi seed đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,438853 / 0,444839 (s41) và 0,429403 / 0,442671 (s42). [s41](../../runs/client-full-eval-dec03/kaggle-sae-fedtgp-s41-joined.json) · [s42](../../runs/client-full-eval-dec03/kaggle-sae-fedtgp-s42-joined.json) |
| Kaggle · SAE pFedES s41/s42 | `trietbackup/cypress-drawwell/1` **PASS**. Mỗi seed đủ 5.343 model R50 FP32. [s41](../../runs/client-full-eval-dec03/kaggle-sae-pfedes-s41-joined.json) · [s42](../../runs/client-full-eval-dec03/kaggle-sae-pfedes-s42-joined.json) |
| Kaggle · SAE APFed s41/s42 | `minhtriethihi/larch-traversal/1` **PASS**. Mỗi seed đủ 5.343 model R50 FP32. Macro-F1 theo model / CM gộp 0,762585 / 0,762801 (s41) và 0,779743 / 0,779778 (s42). [s41](../../runs/client-full-eval-dec03/kaggle-sae-apfed-s41-joined.json) · [s42](../../runs/client-full-eval-dec03/kaggle-sae-apfed-s42-joined.json) |
| Kaggle · SAE TinyProto s41/s42 | `sunny070306/valerian-walkway/1` **PASS**. Mỗi seed đủ 5.343 model R50 FP32. [s41](../../runs/client-full-eval-dec03/kaggle-sae-tinyproto-s41-joined.json) · [s42](../../runs/client-full-eval-dec03/kaggle-sae-tinyproto-s42-joined.json) |
| Kaggle · DAGSNet FedProto s42 | `khanhmay0304/meadowsweet-gatehouse/1` **COMPLETE**, audit 12 shard với **192/5.343 model**. Phiên nối `trtai0111/crocus-tailrace/1` đã **RUNNING**. Notebook mang đủ 12 shard để bỏ qua ID hoàn tất sau khi kiểm bank và cache. Giữ shard 16 ID để nối tiếp nếu cần. [Audit lượt đầu](../../runs/client-full-eval-dec03/kaggle-gpu-collector-dagsnet-fedproto-s42-meadowsweet-gatehouse-reboot.log) · [Collector lượt nối](../../runs/client-full-eval-dec03/kaggle-gpu-collector-dagsnet-fedproto-s42-crocus-tailrace.log) |
| RTX 3050 · MLP | V2X-HtFL s43, TinyProto s42 và FedTGP s41 đều **PASS**, mỗi seed đủ 5.343 model R50 FP32 trên toàn test. Macro-F1 theo model / từ CM gộp lần lượt là 0,407258 / 0,421657, 0,431218 / 0,411147 và 0,390887 / 0,430824. Lượt FedTGP s41 kết thúc lúc **16:32:57 +07**, tiến trình eval local đã thoát. [V2X-HtFL s43](../../runs/client-full-eval-dec03/local-gpu-mlp-v2x_htfl-s43/joined.json) · [TinyProto s42](../../runs/client-full-eval-dec03/local-gpu-mlp-tinyproto-s42/joined.json) · [FedTGP s41](../../runs/client-full-eval-dec03/local-gpu-mlp-fedtgp-s41/joined.json) |
| RTX 3050 · tạm dừng sau lượt hiện tại | Job chờ `experiment-5k-eval-restored-light-banks-dec03` đã dừng lúc 16:28:27 +07 theo yêu cầu owner, trước khi lấy GPU. Chỉ bật lại khi owner yêu cầu nối eval local. Khi nối, tra ledger để bỏ qua các lượt đã giao Kaggle và kiểm các hàng `BANKS_NOT_STAGED` theo pack retry. [Log lượt nối](../../runs/client-full-eval-dec03/eval-restored-light-banks.log) · [Ledger](../../runs/client-full-eval-dec03/eval-push-ledger.jsonl) |
| Pull từ Release · MLP và SAE | Đã kiểm checksum **53 object** trên ORICO từ các pack 0200, 0209, 0210, 0212, 0213, gồm hai shard MLP pFedES s43. Lượt retry hết lần thử do DNS và reset kết nối. Còn **35 object** trong pack 0201, 0206, 0207, 0208, 0211. Probe pack 0208 đã trả HTTP 206, nhưng dung lượng trống 34,68 GiB thấp hơn ngưỡng staging 35,23 GiB của pack đó. Chờ nối cùng luồng eval local. [Log lượt đầu](../../runs/client-full-eval-dec03/restore-light-client-banks.log) · [Log retry](../../runs/client-full-eval-dec03/restore-light-client-banks-dns-retry.log) |
| Kaggle · pilot TPU | `odixe0502/cedar-azimuth/1` vẫn **QUEUED** khi kiểm trực tiếp. Job đầu fail do hết thời gian chờ collector. Watcher `experiment-5k-tpu-queue-watch-dec03-reboot` tiếp tục đúng version. `sierra-lattice` chỉ có notebook build local, Kaggle tìm không thấy. [Log timeout](../../runs/client-full-eval-dec03/tpu-collector.log) · [Watcher hiện hành](../../runs/client-full-eval-dec03/tpu-long-watch-reboot.log) |

- Cache tại `/run/media/odixe/ORICO/experiment-data/experiment/_shared/client-full-test-v4` đã qua SHA-256. Dung lượng 1,45 GB.
  Dựng trong 19,08 giây, nạp toàn bộ lên RTX 3050 trong 0,63 giây. Tái dùng cache và checkpoint đã xác minh.
  [Log cache](../../runs/client-full-eval-dec03/cache-build.log).
- DAGSNet FedProto s42 đã qua probe checkpoint thật. CPU và GPU FP32 khớp 256/256 dự đoán trên mẫu parity, FP16 lệch một dự đoán.
  GPU FP32 chấm xong một model trên toàn test, 73,13 giây. MLP pFedES s42 đạt khoảng 40 triệu cặp/s với 8 model × 4.096 dòng.
  [Parity](../../runs/client-full-eval-dec03/official-dagsnet-fp16-v-fp32.jsonl) ·
  [Biên nhận toàn test](../../runs/client-full-eval-dec03/dagsnet-r50-one-model-full-gpu.json).
- Sweep s41 chọn 128 model × 4.096 dòng với cache FP32, khoảng 40,93 triệu cặp/s trên panel. Shard đầu toàn test đạt
  23,20 triệu cặp/s, peak 3,18 GB. Đo lại trên cùng checkpoint và shard đầy đủ trước khi lấy tile của panel làm mặc định.
  [Sweep](../../runs/client-full-eval-dec03/local-mlp-tile-sweep-fp32.json) ·
  [Biên nhận shard đầu](../../runs/client-full-eval-dec03/local-gpu-mlp-pfedes-s41/clients-0000-0128.json).
- Pull một vùng 8 MiB từ cùng pack Release đạt 0,20 / 0,32 / 0,38 MB/s với 1 / 4 / 8 kết nối, cùng SHA-256.
  Worker restore hiện tại có retry nối byte tải dở và giới hạn dung lượng staging.
  [Số đo](../../runs/client-full-eval-dec03/release-range-speed.json).
- Skill đã có hướng dẫn batching, chọn precision, quét VRAM, hai GPU, OOM retry và resume. Hoàn thiện phần TPU khi artifact
  pilot đủ để đối chiếu fingerprint, dự đoán, CM, F1 từng lớp, compile time và throughput.
  [Skill GPU](../../.agents/skills/federated-evaluation-speed/SKILL.md) ·
  [Skill TPU](../../.agents/skills/tpu-client-model-evaluation/SKILL.md) · [Ghi chú khả thi](../../docs/research/tpu-evaluation-feasibility.md).

## Train, nối phiên và audit

- **5k đạt 108/108 ô R50** trong CSV, gồm 27/27 DT và 81/81 G0/NB/NC.
  `mobihet-dt-full-matrix-dec03-reboot` hoàn tất lúc 20:17:11 +07. Đã đối chiếu từng hàng với biên nhận audit của đúng kernel/version. [CSV](../results/superseded-20261208/mobihet-dt-results-all-arms.csv) ·
  [Log ma trận](../../../mobihet/runs/gen-full/finish-matrix-dec03-reboot.log) · [Log collect](../../../mobihet/runs/gen-full/watch.log).
- Baseline 5k đủ seed. FLOP DT/G0/NB/NC chốt **24/24 trace** trên 5k. [Bảng baseline](../../results/README.md) ·
  [CSV FLOP](../../compute/results/mobihet-compute.csv) · [CSV communication](../results/superseded-20261208/mobihet-dt-communication-all-arms.csv).
- Đã audit PASS R50 mixed case2 NB s43 `thuyanh316/kingcup-archway/1`, DAGSNet NC s43 `emtrangtri/sorrel-belfry/1`,
  mixed case3 NC s42 `catbaochau/wagtail-dovecote/1`, BERT NB s43 `minhtriethihi/nectar-islet/1` và BERT G0 s43 `huygia1611/quartz-larkspur/1`.
  Ba kernel bị thay thế đã được loại khỏi bảng chính thức theo ledger.
  [Ledger push](../../../mobihet/runs/gen-full/push-ledger.jsonl) ·
  [Audit R43](../../../mobihet/runs/gen-full/pulls/dinhan25/hemlock-mews/gen-audit.json) ·
  [Log nối R43](../../../mobihet/runs/gen-full/continue-hemlock-r43-dec03.log).
- Mixed case1 NB s43 nối R37 qua `dinhan20t/pumice-gazelle/1`, **PASS R50** lúc 19:58:43 +07, Macro-F1 0,898842. Listing đúng version có cả `state_rank0.pt` và `state_rank1.pt`.
  Phiên cha `takids1909/glimmer-cairnfield/1` đã có ba part và manifest trên draft Release.
  [Log relay](../../../mobihet/runs/gen-full/retry-r37-relay-ready-dec03.log) ·
  [Biên nhận checkpoint cha](../../../mobihet/runs/gen-full/release-receipts/takids1909--glimmer-cairnfield--1.json).
- **10k** đã audit 12/12 ô DT cũ và hai ô bổ sung, CNN-BiGRU s42 `chuchimnon/starling-barometer/1`, DAGSNet s42 `thuyanh316/sandpiper-outlook/1`.
  Bốn ô bổ sung đã push, gồm mixed case1 s42 `khunglongtrex/teasel-causeway/1` và mixed case3 s42 `huygia1611/honeysuckle-promenade/1`.
  `experiment10k-dt-remaining-dec03-retry-reboot` quản lý slot và audit, `experiment10k-dt-report-dec03-reboot` chờ đủ 27 ô.
  [Ledger 10k](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-submissions.json) ·
  [Log slot](../../../experiment_10k_clients/runs/mobihet-dt-single-10k-20261202/remaining-dec03-retry-reboot.log).

## Backup chính thức và dọn ổ

- Release DVC 5k `dvc-backup-20261129` đã công khai, kiểm đủ 507 asset theo SHA-256 và khôi phục hai mẫu. Đã chuyển
  21.186 object đối chiếu, 683,31 GB, vào Thùng rác OneDrive. Hai notebook gốc có bản che khóa được giữ lại.
  SSD thu hồi 12,92 GB, ORICO dọn 47 file trùng với tổng 34,61 GB. Ổ còn trống khoảng 16 GiB SSD và 33 GiB ORICO tại mốc bàn giao.
  [Sổ backup và phục hồi](backup.md#github-releases-5k--snapshot-29112026).
- **5k baseline** có artifact checkpoint của 315 ô đã đối chiếu với Release. Một số asset chỉ có state server.
  Rà 46 ô thiếu cặp shard client, tìm thấy 30 cặp trên Kaggle, 15 ô vướng quyền đọc hoặc không có cặp checkpoint xác minh được.
  Một ô DAGSNet NILM s42 thiếu owner exact. Worker `experiment-5k-official-bank-backup-dec03-reboot` tiếp tục đợt 24 cặp,
  `experiment-5k-official-bank-additional-dec03-reboot` chờ để xử lý sáu cặp tiếp. Draft `checkpoints-5k-official-client-banks-20261203`.
  [Đối chiếu 46 ô](../../runs/client-full-eval-dec03/legacy-bank-gaps-reconciled.json) ·
  [Audit theo shard](../../runs/client-full-eval-dec03/legacy-bank-release-audit.json) ·
  [Log chính](../../runs/client-full-eval-dec03/legacy-bank-backup-reboot.log) · [Log bổ sung](../../runs/client-full-eval-dec03/legacy-bank-additional-backup-reboot.log).
- **DT 5k** tiếp tục backup bằng `mobihet-dt-release-resume-dec03-reboot` từ staging. Đã ghi nhận ít nhất 24 endpoint R50 và hai checkpoint
  cha R37/R38. [Log](../../../mobihet/runs/gen-full/release-dt-resume-dec03-reboot.log) ·
  [Biên nhận từng endpoint](../../../mobihet/runs/gen-full/release-receipts/).
- Ba state cũ `mobihet-dt-collect-dec03-recovery`, `mobihet-dt-mixed-r37-retry-dec03` và `mobihet-dt-mixed-release-dec03`
  còn ghi `running` nhưng PID worker đã mất. Luồng collect hiện tại, relay R37 và backup đã có worker hoặc biên nhận nêu trên.
- **10k** đã xác minh **317/318** endpoint chính thức, gồm **250** từ manifest teammate. Owner chốt tám ref BERT thay thế vì đủ cả hai rank R50. Đã cập nhật bảng chính thức. V2X-HtFL s41 có metric đã audit. Bảy ref chờ metric vì Kaggle trả 403 khi pull output. **BERT pFedES s43 `onphct/bert-10k-fl-pfedes-s43-resume1/1`** chờ checkpoint owner bổ sung.
  DAGSNet V2X-HtFL s41 **PASS** lúc **17:07:22 +07**. Rank 0 dùng lại sáu part từ Release cũ, rank 1 đủ năm part trong draft `checkpoints-10k-official-supplement-20261203`. Đã kiểm size và SHA-256 của cả 11 part và đối chiếu manifest tải lại.
  [Đối chiếu 10k](../../runs/kaggle-checkpoint-recovery-dec03/remote-audit/10k-official-coverage-live-dec03.json) ·
  [Bảng ref BERT](../../../experiment_10k_clients/reports/10k-bert-official-checkpoint-overrides.csv) ·
  [Kết quả BERT](../../../experiment_10k_clients/experiments/bert/results.csv) ·
  [Manifest s41](../../runs/kaggle-checkpoint-recovery-dec03/remote-audit/dagsnet-v2x-htfl-s41-official-r050.json) ·
  [Log nối part 005](../../runs/kaggle-checkpoint-recovery-dec03/remote-audit/dagsnet-official-gap-part005-dec03.log).
- Backup chỉ checkpoint chính thức hoặc checkpoint cha đang cần nối. Hai worker pull hàng loạt đã dừng. Trước khi xóa bản
  local, đối chiếu exact ref, round, size, checksum và biên nhận Release. Tra [phủ checkpoint](checkpoint-coverage.csv),
  [exact ref](checkpoint-runs.csv), [shard](checkpoint-files.csv) và [layout ORICO](backup.md#dữ-liệu-local-theo-kịch-bản--27112026).
  `runs/round-metrics/index.json` là snapshot cũ. [Archive MobiHet trước DT](mobihet-pre-dt/README.md).

Đợt kế tiếp: job `experiment-5k-next-backbones-push-dec03` dùng 13 slot 2×T4 đã kiểm quota và quyền dữ liệu cho TabM/CNN-BiGRU. Mỗi lượt giữ shard 16 model để nối nếu hết thời gian. Kiểm số push thành công và collector trong ledger. [Kế hoạch](../../runs/client-full-eval-dec03/next-eval-wave.json) · [Log push](../../runs/client-full-eval-dec03/push-next-eval-wave.log).

CNN-BiGRU FedProto s41 `trietbackup/aspen-pontoon/1` lỗi vì hai pack Release là TAR thường nhưng notebook mở bằng Zstandard. Chưa có shard. Builder đã phân biệt TAR và TAR.ZST; job push sửa dùng slug `willow-caisson`. Các notebook đã gửi trước khi sửa có thể gặp cùng lỗi; kiểm log và shard theo exact ref trước khi gửi lại. [Log lỗi](../../runs/client-full-eval-dec03/kaggle-gpu-output-cnn-bigru-fedproto-s41/aspen-pontoon.log) · [Log push sửa](../../runs/client-full-eval-dec03/push-cnn-fedproto-s41-raw-tar.log).

## Nối phiên sau

1. Đối chiếu output Kaggle GPU theo gate đã dùng local. CM đủ 5.343 ID duy nhất, đúng hỗ trợ từng lớp và fingerprint.
   Cập nhật plan từ CSV audit và receipt mới trước khi chạy các hàng tiếp. Dùng checkpoint đúng ref, R50 và hai rank.
2. Kiểm cả state và PID của collector trước khi bật lại. Chạy lại lệnh đã lưu để giữ đúng ref/version và toàn bộ seed.
   Sau khi TPU có output, so parity cùng fixture với GPU FP32 rồi bổ sung số đo thật vào skill.
3. Kiểm các hàng 10k chờ slot theo ledger. Ưu tiên eval 5k. Khi backup có receipt mới, cập nhật độ phủ.
   BERT pFedES s43 chờ owner bổ sung hai rank R50. Bảy bản thay thế BERT chỉ cần config, lịch sử và CM đúng version để audit metric. Kiểm manifest teammate trước khi tải hoặc upload lại.

### Bật lại collector eval

Ví dụ dùng state của SAE FedProto sau khi collector đã dừng. Với lượt khác, chọn state của collector hoặc watcher đang phụ trách.
Backup nối từ draft và receipt hiện có theo [skill backup](../../.agents/skills/github-release-backup/SKILL.md).

```bash
controller=/home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs
job=experiment-5k-kaggle-gpu-sae-fedproto-s41-hyssop-floodgate-dec03-reboot
state="$HOME/.codex/long-jobs/jobs/$job/state.json"
job_suffix=$(date +%Y%m%d-%H%M%S)
mapfile -t command < <(jq -r '.command[]' "$state")
cd "$(jq -er '.cwd' "$state")" && bash "$controller" start --name "$job-retry-$job_suffix" \
  --log "runs/client-full-eval-dec03/$job-retry-$job_suffix.log" \
  --success-pattern "$(jq -er '.success_pattern' "$state")" --delivery auto --viewer none -- \
  "${command[@]}"
```

Ưu tiên owner cập nhật: hoàn thiện eval 5k trước, sau đó kiểm lại cách đếm FLOP mixed-case và đo lại ablation. Đối chiếu theo backbone, batch thực và padding, pha forward/backward và phạm vi train/eval trước khi thay số đã công bố.
