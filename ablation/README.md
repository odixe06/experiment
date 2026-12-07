# Ablation MobiHet (phiên bản DT)

Ba ablation độc lập từ [MobiHet (phiên bản DT)](../docs/research/mobihet.md), cùng giao thức, chín kịch bản và seed 41/42/43.
G0, NB và NC giữ huấn luyện cộng tác. A1/A2/A4 thuộc [archive MobiHet](../archive/docs/mobihet-pre-dt/mobihet-ablation.md).

| arm | bỏ | thay đổi | byte |
|---|---|---|---|
| G0 | sinh data (copula, KM, codec bootstrap, dòng synthetic) | mọi dòng thật mỗi round, không floor; CE + KL(Q[y] ‖ p) trên dòng thật từ r2; gói Q như MobiHet | 64 B lên (count) + gói Q |
| NB | ngân sách dòng (liều theo tầng + trần dòng thật) | mọi xe 64 thật + 64 synthetic mỗi step; **giữ floor 16** | như DT |
| NC | nén (bootstrap + Q) | fp32 không lượng tử, không entropy coder; giữ giao thức ước lượng (64 bin, K=6, km2_frac/tau) | bootstrap fp32, Q 1.024 B mỗi chiều |

Code: [methods/mobihet_dtabl.py](../methods/mobihet_dtabl.py) (hp `dtabl`, bảng `HP`), mixed
[methods/mobihet_dtabl_mixed.py](../methods/mobihet_dtabl_mixed.py) + `scripts/run_mixed_dtabl.py`. Builder: `--dtabl <arm>` ở
`scripts/build_l4_fl.py`, `scripts/build_bert_l4_ablation.py`, `scripts/build_mixed_l4.py`; audit `scripts/audit_gen.py` (manifest `dtabl`).
`km2_bootstrap(raw=False)` là source `_kmeans` của `mobihet_lite` thêm nhánh codec (trùng bit). NC rút dòng `tri` bằng tổng khối
tất định: với bảng fp32, `index_add` (atomics CUDA) làm run GPU không lặp lại (~1e-6); bảng fp16 của DT che điều đó.

Kiểm chứng (`tests/test_mobihet_dtabl.py`, `tests/test_mobihet_dtabl_bert.py`): `none` = DT bit-exact (MLP/TabM/SAE/DAGSNet, mixed
case2); G0 không bảng generator, bước = Σ⌈n/64⌉, loss/gradient = CE + KL; NB real_frac 1, dòng sinh gấp ~3× DT; NC moment hỗn
hợp theo lớp lệch 0,7 % so với codec, bootstrap 2,6 MB vs 0,42 MB (panel 20 xe), Q 1.024 B; resume r1→r2 = chạy liền (G0, NC, GPU).
Kết quả audit và tiến độ wave 11/12 tại [bàn giao mobihet](../../mobihet/docs/operations/continue.md).

**Compute đo trực tiếp (02/12, model nhỏ)** — harness của [compute](../compute/README.md) (panel 200, `group_rows` 4.096, bootstrap + r1 +
49 × r2, bỏ eval), chia FedAvg trong `compute/results/<kịch bản>/compute-detail.csv`; trace + `report.py` ở
`../mobihet/runs/compute-dtabl-20261202/`. Hạng = trong 15 phương pháp FL (thấp = rẻ).

| arm | TabM | SAE | MLP |
|---|---|---|---|
| DT | 0,930× (#2) | 0,967× (#2) | 0,949× (#2) |
| G0 | 1,007× (#6) | 1,007× (#3) | 1,005× (#3) |
| NB | 2,019× (#14) | 2,016× (#13) | 2,015× (#14) |
| NC | 0,930× (#2) | 0,969× (#2) | 0,950× (#2) |

Đọc: bỏ sinh data (G0) **không rẻ hơn** DT (train mọi dòng thật = 1 epoch như FedAvg, +4–8 %); bỏ ngân sách (NB) gấp ~2,1× DT;
NC = DT về compute (chỉ khác byte). DT đo trực tiếp khớp ước tính từ chi phí mỗi dòng (GEN 01/12).

**Compute g1 trên 2×T4 (06/12)** dùng panel 200 xe, seed 42, `group_rows` 64. Tổng TFLOP = bootstrap + R1 + 49 × R2,
gồm FLOP công thức và ước tính số học. [CSV theo exact ref](../compute/results/mobihet-compute.csv).

- Đã audit đủ 4 arm cho **9/9 kịch bản** (6 backbone đơn + ba mixed case; chốt 08/12). Trong mixed, NB gấp 1,98–2,08× DT, NC làm tròn 1,00× DT.
  [CSV g4096 cũ đã thay](../archive/compute-g4096/mobihet-dt-compute-5k.csv).

| arm (× FedAvg g1) | DAGSNet | FeatureBERT | TabM | SAE | MLP | CNN-BiGRU |
|---|---|---|---|---|---|---|
| DT | 0,974× | 0,973× | 1,014× | 1,131× | 1,076× | 0,973× |
| G0 | 1,000× | 1,000× | 1,007× | 1,007× | 1,005× | 1,000× |
| NB | 2,014× | 2,022× | 2,098× | 2,302× | 2,206× | 2,021× |
| NC | 0,974× | 0,973× | 1,015× | 1,135× | 1,078× | 0,973× |

| arm (TFLOPs panel 200 g1 / × FedProto) | Mixed case 1 | Mixed case 2 | Mixed case 3 |
|---|---:|---:|---:|
| DT | 1963,19 (0,969×) | 9,42 (1,006×) | 947,69 (1,026×) |
| G0 | 2025,04 (1,000×) | 9,30 (0,993×) | 923,68 (1,000×) |
| NB | 4088,06 (2,019×) | 19,05 (2,034×) | 1873,54 (2,028×) |
| NC | 1963,19 (0,969×) | 9,43 (1,007×) | 947,70 (1,026×) |
- Mixed case1 DT/G0 và case3 NC lấy từ `anduyvo06/kestrel-count-c1a/1`. Mixed case1 NB/NC lấy từ `huygia1611/heron-count-c1b/1`.
  Hai notebook báo lỗi cell verify do tên file thiếu hậu tố. Audit trace đã kiểm lại panel, nguồn, packing và tổng op theo pha.

## Performance R50 (Macro-F1 ± SD)

[CSV MobiHet (27/27 PASS R50)](../results/mobihet/results.csv) · [CSV ablation G0/NB/NC (81/81 PASS R50)](results.csv) (đủ **108/108 PASS R50** lúc 03/12/2026).

| Kịch bản | MobiHet (DT) | G0 | NB | NC |
|---|---|---|---|---|
| DAGSNet | 0.9056 ± 0.0003 | 0.8723 ± 0.0008 | **0.9075 ± 0.0001** | 0.9058 ± 0.0002 |
| FeatureBERT | 0.9129 ± 0.0004 | 0.8728 ± 0.0022 | **0.9149 ± 0.0002** | 0.9129 ± 0.0004 |
| TabM | **0.8373 ± 0.0037** | 0.7951 ± 0.0016 | 0.8349 ± 0.0040 | 0.8372 ± 0.0038 |
| SAE | **0.7284 ± 0.0069** | 0.6712 ± 0.0050 | 0.7237 ± 0.0085 | 0.7280 ± 0.0070 |
| MLP | 0.8759 ± 0.0011 | 0.8370 ± 0.0013 | **0.8779 ± 0.0010** | 0.8759 ± 0.0011 |
| CNN-BiGRU | 0.8641 ± 0.0013 | 0.8018 ± 0.0013 | **0.8720 ± 0.0012** | 0.8640 ± 0.0013 |
| Mixed case 1 | 0.8954 ± 0.0002 | 0.8491 ± 0.0011 | **0.8992 ± 0.0003** | 0.8952 ± 0.0002 |
| Mixed case 2 | 0.8580 ± 0.0007 | 0.8201 ± 0.0006 | **0.8606 ± 0.0004** | 0.8577 ± 0.0010 |
| Mixed case 3 | 0.8761 ± 0.0002 | 0.8366 ± 0.0000 | **0.8800 ± 0.0005** | 0.8760 ± 0.0004 |

## Communication R50

[CSV MobiHet](../results/mobihet/communication.csv) · [CSV ablation](communication.csv). KB thập phân mỗi xe, bootstrap + uplink/downlink 50 round, từ `bytes_per_vehicle` trong biên nhận
`../mobihet/runs/gen-full/pulls/<owner>/<slug>/gen-audit.json` có audit PASS (đủ 3 seed cả 9 kịch bản). Đây là payload giao thức.

| Kịch bản | MobiHet (DT) | G0 | NB | NC |
|---|---:|---:|---:|---:|
| DAGSNet | 354,30 | 13,97 | 353,31 | 2.373,48 |
| FeatureBERT | 358,46 | 18,06 | 357,41 | 2.373,48 |
| TabM | 362,00 | 21,55 | 361,44 | 2.373,48 |
| SAE | 362,75 | 21,94 | 362,45 | 2.373,48 |
| MLP | 360,71 | 20,67 | 359,70 | 2.373,48 |
| CNN-BiGRU | 360,35 | 19,66 | 359,52 | 2.373,48 |
| Mixed case 1 | 357,93 | 17,44 | 356,96 | 2.373,48 |
| Mixed case 2 | 361,35 | 21,06 | 360,54 | 2.373,48 |
| Mixed case 3 | 359,98 | 20,12 | 359,10 | 2.373,48 |

DT chi khoảng 340,7 KB/xe cho bootstrap. G0 còn 64 B bootstrap và khoảng 21 KB tổng.
NB giữ codec, tổng chênh dưới 0,3% so với DT cùng seed. NC tốn 2.271,08 KB bootstrap và
102,4 KB gói Q, tổng 6,54–6,58× MobiHet (DT) trên các cặp trong bảng. [Payload MobiHet 10k](../../experiment_10k_clients/results/mobihet/communication.csv).

Đo lại 04/12: tính lại cả 108 hàng từ `config.json` (bootstrap codec trên 5.343 xe) và `rounds.jsonl` (byte gói Q mỗi xe mỗi round)
của đúng exact ref, khớp CSV tới 1e-6, không hàng nào lệch. Payload không phụ thuộc backbone nên mixed bằng backbone đơn. Bootstrap
case2 thấp hơn case1/3 24 B do mã Cholesky nén entropy (KM gộp theo nhóm backbone cộng khác thứ tự).
