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

## Communication R50 — snapshot 02/12/2026 15:28 (+07)

KB thập phân mỗi xe, bootstrap + uplink/downlink 50 round, từ `bytes_per_vehicle` trong biên nhận
`../mobihet/runs/gen-full/pulls/<owner>/<slug>/gen-audit.json` có audit PASS. Mỗi ô là trung bình ba seed,
trừ NB mixed case2 mới có seed 41/42. Đây là payload giao thức.

| Kịch bản | DT | G0 | NB | NC |
|---|---:|---:|---:|---:|
| TabM | 362,00 | 21,55 | 361,44 | 2.373,48 |
| SAE | 362,75 | 21,94 | 362,45 | 2.373,48 |
| MLP | 360,71 | 20,67 | 359,70 | 2.373,48 |
| Mixed case2 | 361,35 | 21,06 | 360,57 | 2.373,48 |

DT chi khoảng 340,7 KB/xe cho bootstrap. G0 còn 64 B bootstrap và khoảng 21 KB tổng.
NB giữ codec, tổng chênh dưới 0,3% so với DT cùng seed. NC tốn 2.271,08 KB bootstrap và
102,4 KB gói Q, tổng 6,54–6,58× DT trên các cặp đã audit. Chưa có bảng chi phí DT 10k.
