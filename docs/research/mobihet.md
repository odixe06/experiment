# MobiHet (phiên bản DT)

Phiên bản DT của MobiHet được dùng từ 02/12/2026. Mỗi xe giữ model riêng. Xe trao thống kê copula/K-means khi bootstrap
và gói Q theo lớp mỗi round. Cấu hình dùng `MOBIHET_HP` với `la_mode=off`, thêm `gen_mode=demand` và `gen_row=tri`.
Bộ sinh chỉ tạo dòng được chọn và dùng phép nhân tam giác để giảm phép tính trong phép lấy mẫu.

- [Giao thức chung](protocol.md), 50 round, seed 41/42/43 trên chín kịch bản.
- [CSV 10 metric và exact ref của các ô R50 đã audit](../../results/mobihet/results.csv) ([ablation G0/NB/NC](../../ablation/results.csv)).
- [Payload truyền thông đã audit theo exact ref](../../results/mobihet/communication.csv) ([ablation](../../ablation/communication.csv)).
- [Compute g1 (đủ 9/9 kịch bản: 0,973–1,131× FedAvg đơn backbone; 0,969–1,026× FedProto mixed)](../../compute/results/mobihet-compute.csv).
- [Thiết kế, screening và kết quả DT đã audit](../../../mobihet/docs/research/screening-gen.md).
- [Ablation G0/NB/NC](../../ablation/README.md).
- [Trạng thái run](../../../mobihet/docs/operations/continue.md) và [backup](../../../mobihet/docs/operations/backup.md).
- [MobiHet và ablation trước DT](../../archive/docs/mobihet-pre-dt/README.md).

Code đơn backbone ở `methods/mobihet_gen.py`, mixed ở `methods/mobihet_gen_mixed.py`.
Notebook dùng `--gen DT` với builder đơn backbone, BERT hoặc mixed. Audit theo exact ref bằng `scripts/audit_gen.py`.
