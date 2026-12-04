# MobiHet DT

MobiHet DT là phương pháp chính từ 02/12/2026. Mỗi xe giữ model riêng. Xe trao thống kê copula/K-means khi bootstrap
và gói Q theo lớp mỗi round. Cấu hình dùng `MOBIHET_HP` với `la_mode=off`, thêm `gen_mode=demand` và `gen_row=tri`.
Bộ sinh chỉ tạo dòng được chọn và dùng phép nhân tam giác để giảm phép tính trong phép lấy mẫu.

- [Giao thức chung](protocol.md), 50 round, seed 41/42/43 trên chín kịch bản.
- [CSV 10 metric và exact ref của các ô R50 đã audit](../../experiments/mobihet-dt-results.csv).
- [Payload truyền thông đã audit theo exact ref](../../experiments/mobihet-dt-communication.csv).
- [Thiết kế, screening và kết quả DT đã audit](../../../mobihet/docs/research/screening-gen.md).
- [Ablation G0/NB/NC](mobihet-ablation.md).
- [Trạng thái run](../../../mobihet/docs/operations/continue.md) và [backup](../../../mobihet/docs/operations/backup.md).
- [MobiHet và ablation trước DT](../archive/mobihet-pre-dt/README.md).

Code đơn backbone ở `methods/mobihet_gen.py`, mixed ở `methods/mobihet_gen_mixed.py`.
Notebook dùng `--gen DT` với builder đơn backbone, BERT hoặc mixed. Audit theo exact ref bằng `scripts/audit_gen.py`.
