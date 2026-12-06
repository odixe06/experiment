# Ablation MobiHet DT

Ba ablation độc lập từ [MobiHet DT](mobihet-dt.md), cùng giao thức, chín kịch bản và seed 41/42/43.
G0, NB và NC giữ huấn luyện cộng tác. A1/A2/A4 thuộc [archive MobiHet](../archive/mobihet-pre-dt/mobihet-ablation.md).

| arm | bỏ | thay đổi | byte |
|---|---|---|---|
| G0 | sinh data (copula, KM, codec bootstrap, dòng synthetic) | mọi dòng thật mỗi round, không floor; CE + KL(Q[y] ‖ p) trên dòng thật từ r2; gói Q như MobiHet | 64 B lên (count) + gói Q |
| NB | ngân sách dòng (liều theo tầng + trần dòng thật) | mọi xe 64 thật + 64 synthetic mỗi step; **giữ floor 16** | như DT |
| NC | nén (bootstrap + Q) | fp32 không lượng tử, không entropy coder; giữ giao thức ước lượng (64 bin, K=6, km2_frac/tau) | bootstrap fp32, Q 1.024 B mỗi chiều |

Code: [methods/mobihet_dtabl.py](../../methods/mobihet_dtabl.py) (hp `dtabl`, bảng `HP`), mixed
[methods/mobihet_dtabl_mixed.py](../../methods/mobihet_dtabl_mixed.py) + `scripts/run_mixed_dtabl.py`. Builder: `--dtabl <arm>` ở
`scripts/build_l4_fl.py`, `scripts/build_bert_l4_ablation.py`, `scripts/build_mixed_l4.py`; audit `scripts/audit_gen.py` (manifest `dtabl`).
`km2_bootstrap(raw=False)` là source `_kmeans` của `mobihet_lite` thêm nhánh codec (trùng bit). NC rút dòng `tri` bằng tổng khối
tất định: với bảng fp32, `index_add` (atomics CUDA) làm run GPU không lặp lại (~1e-6); bảng fp16 của DT che điều đó.

Kiểm chứng (`tests/test_mobihet_dtabl.py`, `tests/test_mobihet_dtabl_bert.py`): `none` = DT bit-exact (MLP/TabM/SAE/DAGSNet, mixed
case2); G0 không bảng generator, bước = Σ⌈n/64⌉, loss/gradient = CE + KL; NB real_frac 1, dòng sinh gấp ~3× DT; NC moment hỗn
hợp theo lớp lệch 0,7 % so với codec, bootstrap 2,6 MB vs 0,42 MB (panel 20 xe), Q 1.024 B; resume r1→r2 = chạy liền (G0, NC, GPU).
Kết quả audit và tiến độ wave 11/12 tại [bàn giao mobihet](../../../mobihet/docs/operations/continue.md).

**Compute đo trực tiếp (02/12, model nhỏ)** — harness của [compute](compute.md) (panel 200, `group_rows` 4.096, bootstrap + r1 +
49 × r2, bỏ eval), chia FedAvg trong `experiments/<kịch bản>/compute-detail.csv`; trace + `report.py` ở
`../mobihet/runs/compute-dtabl-20261202/`. Hạng = trong 15 phương pháp FL (thấp = rẻ).

| arm | TabM | SAE | MLP |
|---|---|---|---|
| DT | 0,930× (#2) | 0,967× (#2) | 0,949× (#2) |
| G0 | 1,007× (#6) | 1,007× (#3) | 1,005× (#3) |
| NB | 2,019× (#14) | 2,016× (#13) | 2,015× (#14) |
| NC | 0,930× (#2) | 0,969× (#2) | 0,950× (#2) |

Đọc: bỏ sinh data (G0) **không rẻ hơn** DT (train mọi dòng thật = 1 epoch như FedAvg, +4–8 %); bỏ ngân sách (NB) gấp ~2,1× DT;
NC = DT về compute (chỉ khác byte). DT đo trực tiếp khớp ước tính từ chi phí mỗi dòng (GEN 01/12).

**Compute đo trên 2×T4 (03/12)** — 24 trace đạt audit cho DAGSNet, FeatureBERT, CNN-BiGRU và ba mixed case.
Mỗi giá trị trong [CSV theo exact ref](../../experiments/mobihet-dt-compute-5k.csv) là TFLOP của panel 200 xe seed 42,
chiếu đến R50 từ preprocessing + bootstrap + R1 + 49 × R2, bỏ eval và `element_work`.

- DAGSNet, FeatureBERT và CNN-BiGRU có G0 khoảng 1,09× DT, NB khoảng 2,18–2,19× DT.
- Ba mixed case có G0 khoảng 0,51–0,53× DT, NB khoảng 1,00–1,07× DT. **Bỏ (owner 04/12):** số mixed này đếm dòng executed
  có padding giữa client (DT/NC 13–19,4× dòng thật, G0 6,6–9,4×). Đếm lại với 1 client/nhóm trên Kaggle (`fernbrake`, `dovecote`,
  `marram`): 15 baseline đã vào bảng compute (06/12); arm đủ ở case2, case3 thiếu NC, case1 thiếu cả 4 (timeout 5.400 s/job).
  06/12 đếm bù `anduyvo06/kestrel-count-c1a/1` (case1 DT, G0 + case3 NC) và `huygia1611/heron-count-c1b/1` (case1 NB, NC), timeout 11 h.
- NC làm tròn 1,00× DT ở cả sáu kịch bản. Sáu gói trace và CSV đã được xác minh trên [GitHub Release draft](https://github.com/odixe06/experiment/releases/tag/untagged-a1fd98443308cec74429).

## Performance R50 (Macro-F1 ± SD)

[CSV theo exact ref](../../experiments/mobihet-dt-results.csv) (đủ **108/108 PASS R50** lúc 03/12/2026: 27/27 DT và 81/81 G0/NB/NC).

| Kịch bản | MobiHet (DT) | G0 | NB | NC |
|---|---|---|---|---|
| DAGSNet | 0.9056 ± 0.0003 | 0.8718 ± 0.0007 | **0.9075 ± 0.0001** | 0.9058 ± 0.0002 |
| FeatureBERT | 0.9129 ± 0.0004 | 0.8728 ± 0.0022 | **0.9149 ± 0.0002** | 0.9129 ± 0.0004 |
| TabM | **0.8373 ± 0.0037** | 0.7951 ± 0.0016 | 0.8349 ± 0.0040 | 0.8372 ± 0.0038 |
| SAE | **0.7284 ± 0.0069** | 0.6712 ± 0.0050 | 0.7237 ± 0.0085 | 0.7280 ± 0.0070 |
| MLP | 0.8759 ± 0.0011 | 0.8370 ± 0.0013 | **0.8779 ± 0.0010** | 0.8759 ± 0.0011 |
| CNN-BiGRU | 0.8641 ± 0.0013 | 0.8018 ± 0.0013 | **0.8720 ± 0.0012** | 0.8640 ± 0.0013 |
| Mixed case 1 | 0.8954 ± 0.0002 | 0.8491 ± 0.0011 | **0.8992 ± 0.0003** | 0.8952 ± 0.0002 |
| Mixed case 2 | 0.8580 ± 0.0007 | 0.8201 ± 0.0006 | **0.8606 ± 0.0004** | 0.8577 ± 0.0010 |
| Mixed case 3 | 0.8761 ± 0.0002 | 0.8367 ± 0.0001 | **0.8800 ± 0.0005** | 0.8760 ± 0.0004 |

## Communication R50

[CSV theo exact ref](../../experiments/mobihet-dt-communication.csv). KB thập phân mỗi xe, bootstrap + uplink/downlink 50 round, từ `bytes_per_vehicle` trong biên nhận
`../mobihet/runs/gen-full/pulls/<owner>/<slug>/gen-audit.json` có audit PASS (đủ 3 seed cả 9 kịch bản). Đây là payload giao thức.

| Kịch bản | DT | G0 | NB | NC |
|---|---:|---:|---:|---:|
| DAGSNet | 354,30 | 13,99 | 353,31 | 2.373,48 |
| FeatureBERT | 358,46 | 18,09 | 357,41 | 2.373,48 |
| TabM | 362,00 | 21,55 | 361,44 | 2.373,48 |
| SAE | 362,75 | 21,94 | 362,45 | 2.373,48 |
| MLP | 360,71 | 20,67 | 359,70 | 2.373,48 |
| CNN-BiGRU | 360,35 | 19,66 | 359,52 | 2.373,48 |
| Mixed case 1 | 357,93 | 17,44 | 356,96 | 2.373,48 |
| Mixed case 2 | 361,35 | 21,06 | 360,54 | 2.373,48 |
| Mixed case 3 | 359,98 | 20,11 | 359,10 | 2.373,48 |

DT chi khoảng 340,7 KB/xe cho bootstrap. G0 còn 64 B bootstrap và khoảng 21 KB tổng.
NB giữ codec, tổng chênh dưới 0,3% so với DT cùng seed. NC tốn 2.271,08 KB bootstrap và
102,4 KB gói Q, tổng 6,54–6,58× DT trên các cặp trong bảng. [Payload DT 10k](../../../experiment_10k_clients/reports/10k-mobihet-dt-communication.csv).

Đo lại 04/12: tính lại cả 108 hàng từ `config.json` (bootstrap codec trên 5.343 xe) và `rounds.jsonl` (byte gói Q mỗi xe mỗi round)
của đúng exact ref, khớp CSV tới 1e-6, không hàng nào lệch. Payload không phụ thuộc backbone nên mixed bằng backbone đơn. Bootstrap
case2 thấp hơn case1/3 24 B do mã Cholesky nén entropy (KM gộp theo nhóm backbone cộng khác thứ tự).
