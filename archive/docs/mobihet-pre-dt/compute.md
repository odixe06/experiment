# Archive MobiHet — phép đo compute

- MobiHet L4 (20/11): DAGSNet/BERT dùng trace lịch sử `dags-mh-l4` / `bert-mh-l4` (cùng harness; BERT đếm 2048, quy về executed của
  time run như FedAvg BERT); TabM/SAE/MLP/mixed case2 đếm local trong `runs/compute-20261120/` (`run_queue.py --only …mobihet_l4`);
  CNN-BiGRU + mixed case1/3: Kaggle `goilaaiudi/exp-count-l4-g4096` (source nhúng). Model nhỏ đắt hơn FedAvg vì chi phí synthetic cố
  định (LESSONS 20/11); mixed panel 200 đệm L4 gấp đôi FedProto (độ rộng compact = max nhóm grouped), chưa đo full-scale.
  Sinh lại từ repo chính bằng `python scripts/compute/report.py`.

## MobiHet L4 và độ nhạy theo backbone

**24/11/2026:** MobiHet = L4 bỏ LA. Các số L4 dưới đây là lịch sử; hàng `mobihet_l4` đã rời `experiments/*/compute*.csv`
(archive `../mobihet/archive/l4-la-20261124/`). Kế hoạch đếm tại mốc 24/11 dùng trace `<prefix>-mobihet` và `<prefix>-mhabl-a*`:
Kaggle `exp-count-mh-*` cho DAGSNet/BERT/CNN-BiGRU/mixed case1/3, local cho TabM/SAE/MLP/mixed case2. Bỏ LA không đổi shape
tensor nào, nên kỳ vọng đếm op trùng L4; số chính thức là trace mới.

25/11, kernel `khunglongtrex/exp-count-mh-main2/1` đã audit PASS hai trace `mixed-case1-mobihet` và `mixed-case3-mobihet`.
SHA-256 và exact ref lưu trong `runs/compute-detailed-v3/kaggle/exp-count-mh-main2/count-audit.json`.

Ước tính lịch sử dùng cùng panel cho từng cặp. CNN-BiGRU L4 đạt 0,917× FedAvg. Mixed case1/case2/case3 lần lượt đạt 1,879×, 2,202× và 1,874× FedProto. BERT L4 lịch sử nhân **phần train** với 5.092.288 / 3.045.792 = 1,672 khi chuyển từ 2.048 lên 4.096. Bootstrap, eval và phần round ngoài train vẫn giữ phép đo ở layout nguồn. Tỷ lệ 0,917× là ước tính theo dòng. Job BERT chi tiết đo trực tiếp 4.096 trên source native đã đóng băng.

| Kịch bản | L4 (TFLOPs, ngoại suy 50 round) | Baseline (TFLOPs, ngoại suy) | Tỷ lệ chi tiết | Tỷ lệ lịch sử |
|---|---:|---:|---:|---:|
| DAGSNet | 3.537,92 | FedAvg 3.856,93 | 0,917× | 0,920× |
| BERT | 10.697,68 | FedAvg 11.680,44 | 0,916× | 0,917× |
| TabM | 29,84 | FedAvg 28,38 | 1,051× | 1,310× |
| SAE | 10,07 | FedAvg 6,86 | 1,469× | 2,445× |
| MLP | 13,42 | FedAvg 10,52 | 1,276× | 1,952× |
| CNN-BiGRU | 6.438,42 | FedAvg 7.027,27 | 0,916× | 0,917× |
| Mixed case1 | 19.863,96 | FedProto 10.563,72 | 1,880× | 1,879× |
| Mixed case2 | 187,26 | FedProto 91,82 | 2,039× | 2,202× |
| Mixed case3 | 12.446,72 | FedProto 6.645,45 | 1,873× | 1,874× |

Đủ **114/114 hàng chi tiết** gồm 108 trace eager FL và 6 probe centralized. Hai kernel `hoangdang20t/exp-flops-v3-cnnbigru/1` và
`hoangdang20t/exp-flops-v3-mixed13/1` bổ sung 15 trace CNN-BiGRU và 12 trace mixed. Audit đối chiếu notebook exact version,
SHA-256 source và log, panel 200 xe, số dòng thực thi theo backbone, FLOP backward và tổng theo scope với bộ đếm coarse.
Trace FL đo trực tiếp hai round, còn mỗi tổng 50 round trong bảng là ngoại suy. BERT chi tiết dùng phép đếm trực tiếp với yêu cầu
`group_rows=4096`. Nhóm BERT trong mixed có giới hạn riêng 256.

Synthetic tốn khoảng 3,65 TFLOPs cho mỗi backbone TabM, SAE và MLP, và 9,06 TFLOPs cho mixed case2. Với SAE, chi phí synthetic riêng đã bằng khoảng 53% tổng FedAvg. Phép nhân ma trận forward/backward của FedAvg MLP ở r2 khớp trace lịch sử, tổng 195,08 GFLOPs. Cộng lại indexing, copy, RNG, sắp xếp và công việc phần tử khác cho bốn trace L4 của TabM, SAE, MLP và mixed case2 tái tạo tổng lịch sử với sai số dưới 0,003 Tops. Một phần lớn chênh lệch xuất phát từ các thao tác này trong lấy mẫu copula/KM.

Grouped chọn chiều rộng compact theo xe có quota lớn nhất còn gộp trong nhóm. Panel 200 có ít xe mỗi backbone. Nhiều bước mixed case2 chạy chiều rộng 64 thật + 64 synthetic dù mask kích hoạt ít hơn. Chi phí đó lặp lại theo từng nhóm backbone và phụ thuộc phân bố số dòng trên xe. So sánh này dùng panel 200. Định lượng padding ở 5.343 xe cần phép đo panel rộng hơn hoặc full-scale.

Big-O trong CSV là chi phí mỗi round trừ khi biểu thức ghi số vòng. `E` là dòng thực thi kể cả đệm, `F` chi phí backbone mỗi dòng, `U` số bước grouped thực thi tính theo số client, `P` tham số, `K` client, `C` lớp, `H` chiều prototype, `D` số feature, `B` số bin CDF và `S` epoch server. Mixed dùng tổng qua các nhóm backbone. Bootstrap L4 xét riêng, gồm thống kê feature và KM với số sample, chiều feature, số cụm và số vòng Lloyd.
