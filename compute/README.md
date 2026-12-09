# Compute — FLOP mọi kịch bản

Owner 19/11/2026 (repo `../mobihet`, [harness gốc](../../mobihet/docs/research/compute-harness.md)): đo compute **cùng một cách**
cho mọi phương pháp. Owner 20/11: **chỉ dùng FLOP** (số op), bỏ GPU-time vì phụ thuộc phần cứng; job không vừa GPU local (4 GB)
thì đếm trên Kaggle T4 (cùng counter ⇒ cùng số op).

## Bảng per-round full-client & trace gốc (09/12)

- `compute/raw/`: 141 trace profiler gốc g1 (`*.count.json`), `experiment_manifest.json`, và `server-fullscale-measured.json` (đo trực tiếp full-scale `_server(P, y)` của `FedTGP` và `V2X-HtFL` tại `N_p = 69.993` bằng `compute/src/measure_server_fullscale.py`).
- [compute/results/per-round-compute.csv](results/per-round-compute.csv): bảng per-round (`bootstrap`, `R1`, `R2..R50`, tổng 50R) tách riêng **Client** vs **Server**, scale lên **full 5.343 client (`37.361.273` dòng)** — single-backbone nhân theo số dòng, mixed case dùng hệ số trọng số backbone, server tuyến tính nhân `5343/200`, riêng `FedTGP`/`V2X-HtFL` dùng số đo trực tiếp full-scale. Sinh lại: `python compute/src/build_per_round_costs.py --repo .`.

## Đọc bảng

- `compute.csv` dùng quy ước g1 (`group_rows` 64) cho **cả 9 kịch bản** (chốt 08/12; CNN-BiGRU NILM-FL cuối cùng từ `levanloc1806/willow-ferry/1`). `compute-detail.csv` lưu FLOP công thức, phần số học ước tính, công việc phần tử, attribution, nguồn và trạng thái kiểm chứng.
- Tổng chi tiết dùng FLOP công thức cộng ước tính số học, đơn vị 10¹². Cột `total_element_work_tops` ghi sao chép, index, sắp xếp, RNG và các op không nằm trong nhóm số học có công thức. Đọc `unattributed` để thấy phần chưa có biên client/server rõ. Các nhãn đều gán theo hoạt động đang chạy.
- Phép đo mới ghi ATen dispatch theo pha, scope, thiết bị và tên op. Tích lũy mỗi dispatch vào đúng một scope. Trình lập bảng kiểm tổng trace chi tiết bằng tổng coarse cho từng pha và thiết bị. TorchDispatchMode và scope được đưa vào từng luồng Lockstep. CUDA autograd dùng nhãn được chụp ở lệnh backward.
- Scope con bao gồm forward model, backward, optimizer, teacher, KD, proxy, prototype, server training, model aggregation, global statistics, synthetic data và codec khi có biên riêng trong code. Backward chung của NILM-FL được giữ trong nhóm private/proxy joint. Phép toán chuẩn bị checkpoint, hoạt động NumPy/zlib và network nằm ngoài công thức FLOP. Tensor ops preprocessing đi vào cột riêng. Evaluation báo riêng và được loại khỏi tổng huấn luyện.
- Tổng FL g1 = bootstrap + r1 + 49 × r2. Preprocessing và evaluation có cột riêng. Cosine của hai round đếm giữ horizon 50. CANPerFL cộng đường FedAvg 50 round và 10 vòng fine-tune (r1 + 9 × r2), mỗi stage có init riêng. Đây là phép chiếu từ panel, chất lượng phụ thuộc các đường hoạt động về sau.
- Centralized dùng probe thật 9 bước đầy đủ với batch mỗi rank 2.048, micro theo từng model và mỗi bước được áp dụng. Chiếu lên 2 rank và 50 epoch trên cùng panel train. Chi phí bước cuối dùng batch đầy đủ, sai số biên tối đa một global batch/epoch. Eval dựa trên mẫu validation riêng. Phép đo CPU dùng `no_grad` và SDPA math để dispatcher thấy linear, GRU và attention. Communications DDP nằm ngoài bảng.
- **Centralized là tham chiếu riêng (owner 08/12): không xếp hạng chung với phương pháp FL** (`rank` để trống); số lấy từ probe CPU `runs/compute-detailed-v3/centralized-*-cpu-math/` (không phụ thuộc `group_rows`).
- FedAvg là chuẩn chia trong từng backbone đơn. Mixed chia theo FedProto cùng case, cùng assignment và panel. `rank` chỉ xếp các hàng có trace mới. `legacy_rank` xếp riêng quy ước lịch sử. Cột legacy minus detailed ghi độ lệch tổng. Cột detailed with element work cho thấy ảnh hưởng của phép toán phần tử lên phép chiếu mới. Chỗ trống nghĩa là thiếu phép đo tương ứng.

| Kịch bản | Bảng chi tiết |
|---|---|
| DAGSNet | [compute-detail.csv](results/dagsnet/compute-detail.csv) |
| FeatureBERT | [compute-detail.csv](results/bert/compute-detail.csv) |
| TabM | [compute-detail.csv](results/tabm/compute-detail.csv) |
| SAE | [compute-detail.csv](results/sae/compute-detail.csv) |
| MLP | [compute-detail.csv](results/mlp/compute-detail.csv) |
| CNN-BiGRU | [compute-detail.csv](results/cnn-bigru/compute-detail.csv) |
| Mixed case1 | [compute-detail.csv](results/mixed-case1/compute-detail.csv) |
| Mixed case2 | [compute-detail.csv](results/mixed-case2/compute-detail.csv) |
| Mixed case3 | [compute-detail.csv](results/mixed-case3/compute-detail.csv) |

## Phép đo lịch sử

- Harness `compute/src/total_compute.py count OUT.json --repo . --panel 200 -- <script> ...` (chép từ `../mobihet/scripts/` 20/11,
  thêm wrap `methods.mixed`). Mỗi aten op dispatch trong một pha được đếm một lần, forward + backward (`compute/src/op_counter.py`):
  matmul/conv theo công thức `torch.utils.flop_counter`, op khác = 1 op/phần tử. GRU của CNN-BiGRU viết bằng `baddbmm` nên được đếm như matmul.
- Pha: **bootstrap** = constructor phương pháp; **train** = mọi `local_epoch` của round (forward/backward/optimizer của client);
  **ngoài train** = phần còn lại của round (server, gộp, codec, prototype); **eval** báo riêng, không cộng.
- Panel 200 xe (fold train 1.476.064 dòng, chọn theo 10 tầng kích thước, seed 7), 2 round eager, round 2 = trạng thái ổn định;
  **`group_rows` yêu cầu 4.096** (owner 20/11). Mixed áp cap riêng 256 cho nhóm BERT trong cả baseline và L4. Một số trace BERT lịch sử đếm ở 2.048 rồi quy đổi theo số dòng executed. Engine grouped đệm client theo nhóm ⇒ số dòng executed > dòng thật;
  cùng engine cho mọi phương pháp của một kịch bản nên tỷ lệ × FedAvg so sánh được.
- **Mixed đếm lại g1 (owner 04/12, vào bảng 06/12):** mỗi bước grouped chỉ một client (`group_rows` 64 = batch), dòng
  executed chỉ hơn dòng thật 0,48 % (bản 4.096 cũ: 6,6–19×). Trace `runs/compute-mixed-g1-dec04/pulls/` (`report.py`/`report_detail.py`
  nhận hậu tố `-g1`). Đối chiếu từng op: chi phí/dòng mixed = model gốc + adapter (projection → 128, classifier 128 → 16), khớp giải tích.
  Đơn model đếm lại cùng cấu hình (owner 06/12, `runs/compute-single-g1-dec06/`): đủ 14 baseline g1 cho cả 6 backbone (08/12). [Bảng g4096 đã thay](../archive/compute-g4096/).
- **Tổng FL** = bootstrap + 50 × (train + ngoài train). CANPerFL = tổng FedAvg + 10 epoch fine-tune (đếm bằng state FedAvg 1 round gắn nhãn
  r50; FLOP/epoch không phụ thuộc trọng số).
- Job OOM trên GPU local 4 GB (FeatureBERT, mixed, DAGSNet NILM, nửa CNN-BiGRU) đếm trên Kaggle T4 cùng harness ở 4.096
  (`compute/src/build_kaggle_count.py`, clone `5b9d0e3`): `odixeuit/exp-count-bert-g4096`, `nguyetquedo/exp-count-mixed-g4096`,
  `bestyorn/exp-count-cnnbigru-a`, `retired-account-redacted/exp-count-cnnbigru-b` (pull 20/11 06:20, bảng dưới sinh lại cùng ngày).
- Panel 200 đệm nặng hơn full-scale (FedAvg DAGSNet 3,77 dòng executed/dòng thật so với 1,087 full-scale) ⇒ dùng **tỷ lệ**, không nhân
  tuyệt đối lên 5.343 xe.

Số liệu từng phương pháp: `compute/results/<kịch bản>/compute.csv` (Tops = 1e12 op mỗi pha, tổng, × FedAvg, dòng thật/executed). Nguồn
JSON nằm trong `runs/compute-legacy/20261119/` và `runs/compute-20261120/` (gitignored).
Sinh lại: `python compute/src/report.py`.

## Bảng tổng

<!-- compute:begin (compute/src/report.py) -->

Tổng FL 50 round, đơn vị: **× FedAvg cùng kịch bản** (đơn model); mixed: **Tops = 1e12 op** (không có FedAvg). Panel 200 xe.

| Phương pháp | dagsnet | bert | tabm | sae | mlp | cnn-bigru | mixed-case1 | mixed-case2 | mixed-case3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| FedAvg | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | N/A | N/A | N/A |
| FedProx | 1.001 | 1.000 | 1.003 | 1.014 | 1.009 | 1.000 | N/A | N/A | N/A |
| AFPHA_EDL_CMSO | 1.001 | 1.000 | 1.003 | 1.015 | 1.009 | 1.000 | N/A | N/A | N/A |
| FD-IDS | 1.326 | 1.320 | 1.339 | 1.393 | 1.413 | 1.327 | N/A | N/A | N/A |
| APFed_LDwCBN | 1.975 | 1.980 | 1.967 | 1.922 | 1.945 | 1.979 | N/A | N/A | N/A |
| LwFedNIDS | 0.104 | 0.144 | 0.270 | 0.507 | 0.241 | 0.103 | N/A | N/A | N/A |
| V2X-HtFL | 1.434 | 1.382 | 1.520 | 5.223 | 1.824 | 1.395 | 2791.3 | 26.1 | 1271.1 |
| CANPerFL | 1.200 | 1.200 | 1.200 | 1.200 | 1.200 | 1.200 | N/A | N/A | N/A |
| TinyProto | 1.386 | 1.381 | 1.394 | 1.470 | 1.481 | 1.388 | 2778.7 | 13.3 | 1258.4 |
| pFedES | 2.646 | 2.753 | 2.901 | 3.745 | 3.449 | 2.670 | 5450.4 | 12.2 | 2474.2 |
| NILM-FL | 2.000 | 2.000 | 2.011 | 2.012 | 2.008 | 2.000 | N/A | N/A | N/A |
| FedTGP | 1.388 | 1.381 | 1.401 | 1.610 | 1.500 | 1.389 | 2779.1 | 13.7 | 1258.8 |
| PerFed-SKD | 1.705 | 1.694 | 1.718 | 1.809 | 1.869 | 1.709 | N/A | N/A | N/A |
| FedProto | 1.000 | 1.000 | 1.005 | 1.027 | 1.007 | 1.000 | 2025.1 | 9.4 | 923.7 |
| *FedAvg tổng (Tops)* | 1028.5 | 3114.6 | 7.6 | 1.8 | 2.8 | 1873.8 |  |  |  |

<!-- compute:end -->

## MobiHet

- [Compute MobiHet DT và G0/NB/NC](../ablation/README.md).
- [Phép đo MobiHet trước DT](../archive/docs/mobihet-pre-dt/compute.md).

## Tái lập

```bash
export V4_ROOT="$PWD/runs/compute-inputs/v4-cache"
export V4_CACHE="$V4_ROOT"
export MOBIHET_RECOVERY_DIR="$PWD/runs/compute-detailed-v3/recovery"
python compute/src/run_queue.py --only mlp-fedavg,mlp-mobihet_l4 --out "$PWD/runs/compute-detailed-v3"
python compute/src/count_central.py --model mlp --panel-cache "$V4_CACHE" --out runs/compute-detailed-v3/centralized-mlp-cpu-math --cpu
python compute/src/report.py
python compute/src/report_detail.py
```

Raw cho trace mới nằm trong `runs/compute-detailed-v3`. File `activity.csv` cung cấp tổng theo scope của các round đo thật. Mỗi hàng mới trong bảng giữ SHA-256 của file JSON nguồn. Notebook count Kaggle đóng gói cùng mã, lưu manifest thực thi và dùng bộ cache panel có hash. Bản chạy local giữ corpus panel và fold counts trong `runs/compute-inputs/v4-cache`.
