# Bàn giao — experiment, 04/12/2026 12:35 +07 (tạm dừng toàn bộ, tắt máy)

Bản đầy đủ trước khi rút gọn: [continue-20261204-before-shutdown](../archive/continue-20261204-before-shutdown.md)
(eval 5k từng hàng, train/audit, backup 03–04/12). [CONTEXT](../../CONTEXT.md) · [Protocol](../research/protocol.md) ·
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

1. **Sau reset quota 07:00 05/12**: push chạy lại còn lại — DAGSNet APFed s42 (`fl2-apfed-r2`), TinyProto s42 (`fl2-tinyproto-r4`),
   NILM s42 (`fl2-nilm-r2`), PerFed-SKD s43; BERT V2X s41/s43, TinyProto s42, pFedES s42, FedTGP s41, PerFed-SKD s43, FedProto s43
   (2–4 phiên/ô, notebook `bert/notebooks/flb-*`); 8 ô DT: G0 BERT s42, DAGSNet s43, mixed-case3 s41/s43; NB DAGSNet s43;
   NB BERT s41 **nối từ `heykewtiie/damask-grange` R34**; NB mixed-case1 s42 nối từ `summit-bastion` R38, s43 từ `glimmer-cairnfield` R37.
   Rồi eval G0 BERT/DAGSNet/CNN, mixed-case1/3 (DAGSNet ~28 h compiled/ô).
2. Hoàn tất đổi tên Release: `apply_rename.py` các release còn lại, `verify_refs.py`; sau khi eval DT xong đổi `mobihet-dt-5k-20261202`
   (sửa `release-receipts`), sau eval baseline đổi `dvc-backup-20261129` (sửa `backup-manifest.json`), rồi `kaggle-*-recovery-*`.
3. Xóa bản giống hệt / duplicate theo index; xóa local đã có trên Release bằng `runs/release-rename-dec04/reclaim_local.py`.
4. Backup DT còn thiếu (24 ref) khi có ORICO hoặc chuyển staging sang SSD; `bergamot-rotunda`, `snowdrop-quonset`, `damask-grange`
   có bản trong backup mobihet `runs-20261204`.
5. Thay bảng compute mixed (`mobihet-ablation.md`, `compute.md`, `experiments/mobihet-dt-compute-5k.csv`) khi đủ case1/case3.
6. 10k: collector mixed (`scripts/kaggle_mixed_10k.py`) chưa lấy state — repo của bạn owner.
