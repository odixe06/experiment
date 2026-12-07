> Snapshot 05/12/2026 11:20 (+07) của bàn giao trước đợt chạy lại 05/12. Trạng thái sống: [continue](../../docs/operations/continue.md).

# Bàn giao — experiment, 04/12/2026 12:35 +07 (tạm dừng toàn bộ, tắt máy)

Bản đầy đủ trước khi rút gọn: [continue-20261204-before-shutdown](continue-20261204-before-shutdown.md)
(eval 5k từng hàng, train/audit, backup 03–04/12). [CONTEXT](../../CONTEXT.md) · [Protocol](../../docs/research/protocol.md) ·
[Luồng MobiHet](../../../mobihet/docs/operations/continue.md) · [Luồng 10k](../../../experiment_10k_clients/docs/operations/continue.md).
**Mọi job nền chết khi tắt máy.** Kernel Kaggle vẫn chạy; khởi động lại chỉ cần bật lại collector/backup (mục "Bật lại").

## Quyết định owner 04/12

- Tên thống nhất: `{5k|10k}-{backbone|mixed-caseN}-{phương pháp|dt-<arm>}-s{seed}-r{round:03d}-{file}` cho asset Release,
  thư mục local, DVC. Bản local/DVC đã có trên Release thì xóa. Slug kernel Kaggle giữ tên ngẫu nhiên. Repo `mobihet`: không theo quy chuẩn tên.
- Lượt bị bỏ / bản dư: nhãn trong [index Release](../../runs/release-index-dec04/README.md); bản giống hệt thì xóa bớt một.
- Chạy lại 14 ô baseline (bank R50 mất) và 8 ô DT (checkpoint mất theo account chết); metric DT cập nhật theo bản chạy lại.
- Collect luôn lấy cả checkpoint (skill `kaggle-training-notebook` mọi repo + `kaggle-push` đã sửa).
- Draft Release được phép công khai nếu cần. `mobihet-dt-5k-20261202` đã công khai.
- 5 account chuchuotdaubep, dinhan20t, khunglongtrex, telannass, yellowbalm: bỏ, credential đã xóa khỏi máy.
- **Phạm vi eval full-test từng client 5k (owner 04/12 12:40):**
  - Nhỏ — MLP, SAE, TabM, mixed-case2: đủ 3 seed, chạy trên account còn ít quota.
  - Lớn — DAGSNet, CNN-BiGRU, BERT, mixed-case1, mixed-case3: **chỉ s42**, thứ tự MobiHet DT → G0 → 8 phương pháp có model
    client (APFed, NILM, pFedES, PerFed-SKD, TinyProto, FedProto, FedTGP, V2X-HtFL). **Bỏ NB/NC** cho nhóm lớn.
- Thêm account **`hango2011`** (token KGAT ở `~/.kaggle/accounts-veremi/`, 04/12 12:33): introspect active, username khớp; quota
  30/30 h GPU, reset 05/12 07:00 +07. **Chưa qua assert 2×T4** — kernel đầu tiên trên account này phải là probe hoặc job ngắn có assert.
- 10k BERT pFedES s43: ref chính thức `nguynkhacao/bert-10k-fl-pfedes-s43-resume-r26/1` (override CSV, `METRICS_PENDING`).

## Trạng thái khi dừng — 12:35 +07

Mọi job local **đã dừng có chủ đích** (owner tắt máy); kernel Kaggle vẫn chạy. Không job nào bị dừng ở bước không làm lại được.

- **Kết quả mới**: eval full-test MLP G0 PASS cả 3 seed (`nlphk252/juniper-sandspit/1`, 5.343 model). Macro-F1 theo model / CM gộp:
  s41 0,428580 / 0,457708 · s42 0,427532 / 0,458237 · s43 0,434792 / 0,465542 → `runs/client-full-eval-dec04/kaggle-mlp-g0-s4*-joined.json`.
- `nguyenminhtran060113/lupine-cairn/1` (SAE NC s43) **COMPLETE nhưng pull lỗi mạng** → collect lại đầu tiên.
- Count compute: case2 xong (bảng dưới); c1 `minhgia2026/fernbrake-count-c1/1`, c3 `anduyvo06/marram-count-c3/1` chưa collect.
- **Đổi tên Release** (`runs/release-rename-dec04/<tag>.log`): xong 6 release 10k — tabm, supplement, mobihet-dt, dagsnet (xóa 10 starter), sae, mlp.
  Dở: `checkpoints-10k-mobihet-v1` (9 asset + 11 JSON), `checkpoints-10k-mixed-v1` (57 mục). Chưa bắt đầu: cnn-bigru-attention, bert,
  `results-10k-single-v1`, `checkpoints-5k-official-client-banks-20261203`. `apply_rename.py` chạy tiếp được (JSON đã upload mà bản cũ còn
  → kiểm digest rồi xóa). Chạy `verify_refs.py` cho từng release sau khi xong. Chưa đổi `mobihet-dt-5k-20261202`, `dvc-backup-20261129` (eval đang tải theo tên cũ).
- **Backup mobihet** `runs-20261204` (public): 54/223 gói; staging trống; chạy lại `backup_runs.py` là nối tiếp.
- Commit (chưa push): experiment `a2078c4` + `cd06458`, mobihet `940e6b9`, 10k `53bee7b`, mobihet-features `18f9fce`
  (8 file bảo trì cũ ở mobihet-features chưa commit — chờ owner).
- Mọi notebook eval đã được nhận (17 kernel), gồm lượt push lại `sonlebaodac/clover-headland/1`, `sunny070306/heron-flagstone/1`, `thuyanh316/lichen-boardwalk/1`.

## Kernel Kaggle đang chạy (exact ref → việc)

Eval full-test DT (`runs/client-full-eval-dec04/`, builder `build-kaggle-gpu-dt.py`, collector `collect-gpu-dt.py`, intent `<slug>-push-intent.json`):
G0 — MLP×3 `nlphk252/juniper-sandspit/1`, SAE×3 `gialut/marigold-causeway/1`, TabM s41 `huygia1611/tamarind-weirpool/1`,
s42 `sonlebaodac/clover-headland/1`, s43 `trtai0111/pewter-kestrel/1`, mixed-case2 s41 `odixe0502/saffron-millpond/1`,
s43 `tamnp2807/cobble-orchard/1`, s42 `thuyanh316/lichen-boardwalk` (push lại, xem `push-retry-2.log`).
DT/NB/NC nhỏ — SAE DT×3 `levanloc1806/quillwort-estuary/1`, SAE NB×3 `hiulhuy/bramble-sextant/1`, SAE NC s41/s42
`sunny070306/heron-flagstone` (push lại), SAE NC s43 `nguyenminhtran060113/lupine-cairn/1`, MLP DT×3 `emtrangtri/cinder-meadowlark/1`,
MLP NB×3 `tuntrnhvminh/walnut-signal/1`, MLP NC×3 `dinhan25/osprey-thimble/1`. Kết quả ghép: `kaggle-<kịch bản>-<arm>-s<seed>-joined.json`.

Chạy lại DAGSNet (phiên 1 giới hạn 8 h, `runs/rerun-dec04/`): TinyProto s41 `minhgia2026/garnet-spillway/1`, FedTGP s41
`anduyvo06/thistle-gantry/1`, V2X s43 `huynhkyy/copper-fenwick/1`. Sau khi COMPLETE: state lên draft `checkpoints-5k-rerun-20261204`,
nối phiên 2 cùng owner (mẫu `notebooks/fl2-nilm-r2s2`, chờ 15 phút sau COMPLETE).

Count compute mixed g1: `minhgia2026/fernbrake-count-c1/1`, `anduyvo06/marram-count-c3/1` đang chạy; case2 xong →
`runs/compute-mixed-g1-dec04/mixed-case2-g1-r50.csv` (×FedProto: DT 1,006, G0 0,993, NB 2,034, NC 1,007; V2X 2,78, FedTGP 1,47,
TinyProto 1,42, pFedES 1,30). Chiếu bằng `scripts/compute/report_mixed_g1.py`.

## Bật lại sau khi khởi động

Bỏ qua ref nào đã có `kaggle-<kịch bản>-<arm>-s<seed>-joined.json` đủ seed.

```bash
cd ~/project/experiment; PY=/home/odixe/Tools/miniconda3/envs/nckh/bin/python; W=runs/client-full-eval-dec04
for i in $W/*-push-intent.json; do ref=$(jq -r .exact_ref $i); [ "$ref" = null ] && continue; s=$(basename $i -push-intent.json)
  [ "$s" = juniper-sandspit ] && continue   # MLP G0 đã ghép đủ 3 seed
  nohup $PY $W/collect-gpu-dt.py --ref $ref --scenario $(jq -r .scenario $i) --arm $(jq -r .arm $i) \
    --seeds $(jq -r .seeds $i | tr , ' ') > $W/collect-$s.log 2>&1 &
done
nohup bash runs/compute-mixed-g1-dec04/collect-only.sh > runs/compute-mixed-g1-dec04/collect-only.log 2>&1 &      # count c1/c3
nohup bash runs/rerun-dec04/push-and-collect.sh runs/rerun-dec04/dagsnet-wave1.plan >> runs/rerun-dec04/dagsnet-wave1.log 2>&1 &  # đã push: chỉ collect
(cd ../mobihet && nohup $PY runs/github-release-20261204/backup_runs.py >> runs/github-release-20261204/backup.log 2>&1 &)  # nối theo receipt
for t in checkpoints-10k-mobihet-v1 checkpoints-10k-mixed-v1 checkpoints-10k-cnn-bigru-attention-v1 checkpoints-10k-bert-v1 results-10k-single-v1 checkpoints-5k-official-client-banks-20261203; do
  grep -q RELEASE_RENAMED runs/release-rename-dec04/$t.log 2>/dev/null || python3 runs/release-rename-dec04/apply_rename.py $t; done
```

`collect-only.sh` đã bỏ case2 (đã pull); collector chạy lại DAGSNet thấy intent có `exact_ref` nên chỉ collect, không push lại.

## Việc tiếp theo (theo thứ tự)

0. **(04/12 12:45, sau khởi động)** Collector đã bật lại; 19 file joined (MLP DT/G0/NB ×3, MLP NC s41/s42, SAE G0/NB ×3,
   SAE NC s41/s42). `dinhan25/osprey-thimble/1` (MLP NC) COMPLETE nhưng **s43 chỉ commit 4.224/5.343 model** →
   `GPU_KAGGLE_PARTIAL_AUDITED` (budget 2.500 s quá ngắn). Owner duyệt: chấm lại cả s43 trên account mới
   `hango2011/fennel-quayside/1` (accepted 12:37, budget 3.600 s, collector chạy, log `collect-fennel-quayside.log`); kernel này
   cũng là lần kiểm 2×T4 của `hango2011`.
   **Owner 04/12 13:10: kiểm nghiệm tăng tốc eval trên T4 trước, chưa push wave lớn.** `hango2011/wren-tidewater/1` ERROR
   (lỗi builder: placeholder `SCENARIO`, đã sửa). Wave chia shard `split-wave.py` đã dừng trước khi push
   (`osier-headwall` chưa tạo, intent → `.cancelled`). Sweep 13:20 (`push-sweep-1320.sh`, builder chung
   `build-kaggle-dagsnet-tile-sweep.py --scenario … --configs GxB[c]`, collector → `tile-sweep-t4-<slug>.json`):
   DAGSNet `hango2011/quarry-lanternfield` (8/16/32×4096c, 16×8192c), mixed-case2 `gialut/mallow-ferrygate`,
   CNN-BiGRU `trietbackup/pipit-saltmarsh`, TabM `hango2011/thrift-gullyhead/1` (push lại 13:46 sau connect timeout) (mốc = tile hiện tại, thêm G/B lớn và compile).
   Chọn tile mới khi nhanh rõ + CM lệch không đáng kể so với mốc; rồi sửa bảng tile trong `build-kaggle-gpu-dt.py` và chạy
   `split-wave.py` (account ngắn chia shard theo quota; `join-row.py` ghép hàng từ nhiều kernel).

0b. **(05/12 00:15)** Sweep T4 xong 4/4 (`tile-sweep-t4-*.json`). Owner: **eager 16×4096** cho TabM + mixed-case2
   (CM khớp 100 %, nhanh 3,5–3,9×; bỏ compile), DAGSNet giữ 8×4096c, CNN-BiGRU 4×1024; bảng tile trong `build-kaggle-gpu-dt.py`.
   Tốc độ production đo được: mixed-case2 ~2,7 s/model (wall 2×T4), TabM ~0,9. Ước nhóm lớn s42: DAGSNet ~38 h/ô, CNN-BiGRU ~59 h/ô.
   Wave 22:03 (`wave-2215.log`, 20 kernel, collector mỗi ref) + `huynhkyy/garnet-millrace/1` (mixed-case2 NC s41, `wave-0015.log`).
   `split-wave.py` giờ bỏ qua shard đang nằm trong kernel chưa collect. Còn ~3.006 shard (TabM NB/NC, mixed-case2 NC s42/s43,
   đuôi mixed G0) + mixed-case2 NB s43 (chờ receipt `thuyanh316--kingcup-archway`) → `split-wave.py` sau reset 07:00.
   ORICO: đối soát + xóa bản đã có trên Release live (`runs/orico-archive-dec04/`, `deleted-*.jsonl`), ORICO trống 214 GB;
   phần chưa có trên Release đang lên draft `archive-5k-orico-20261204` / `archive-10k-orico-20261204` (`backup_orico.py`, nối được).
   Giữ trên ORICO: summit R38, glimmer R37, relay damask/summit/glimmer (nối DT).
1. **Sau reset quota 07:00 05/12**: push chạy lại còn lại — DAGSNet APFed s42 (`fl2-apfed-r2`), TinyProto s42 (`fl2-tinyproto-r4`),
   NILM s42 (`fl2-nilm-r2`), PerFed-SKD s43; BERT V2X s41/s43, TinyProto s42, pFedES s42, FedTGP s41, PerFed-SKD s43, FedProto s43
   (2–4 phiên/ô, notebook `bert/notebooks/flb-*`); 8 ô DT: G0 BERT s42, DAGSNet s43, mixed-case3 s41/s43; NB DAGSNet s43;
   NB BERT s41 **nối từ `heykewtiie/damask-grange` R34**; NB mixed-case1 s42 nối từ `summit-bastion` R38, s43 từ `glimmer-cairnfield` R37.
   Rồi eval nhóm lớn s42 theo phạm vi owner 04/12 (DT → G0 → client view; DAGSNet ~28 h compiled/ô).
2. Hoàn tất đổi tên Release: `apply_rename.py` các release còn lại, `verify_refs.py`; sau khi eval DT xong đổi `mobihet-dt-5k-20261202`
   (sửa `release-receipts`), sau eval baseline đổi `dvc-backup-20261129` (sửa `backup-manifest.json`), rồi `kaggle-*-recovery-*`.
3. Xóa bản giống hệt / duplicate theo index; xóa local đã có trên Release bằng `runs/release-rename-dec04/reclaim_local.py`.
4. Backup DT còn thiếu (24 ref) khi có ORICO hoặc chuyển staging sang SSD; `bergamot-rotunda`, `snowdrop-quonset`, `damask-grange`
   có bản trong backup mobihet `runs-20261204`.
5. Thay bảng compute mixed (`mobihet-ablation.md`, `compute.md`, `experiments/mobihet-dt-compute-5k.csv`) khi đủ case1/case3.
6. 10k: collector mixed (`scripts/kaggle_mixed_10k.py`) chưa lấy state — repo của bạn owner.
