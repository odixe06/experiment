# Khả thi TPU cho đánh giá toàn test theo client

Ngày kiểm nguồn 03/12/2026 (+07).

## Khối lượng cần đo

Mỗi model riêng của client chấm độc lập trên cùng fold test 20% đã khóa. VeReMi 5k có **5.343 × 9.347.679 = 49.944.648.897** cặp model–dòng cho mỗi run, seed và luật suy luận. Một run hoàn thành trong 12 giờ cần thông lượng gộp **1,16 triệu cặp/s** trước chi phí nạp và compile. Thời lượng 12 giờ ở đây là ví dụ tính ngân sách. Tập feature FP32 chiếm khoảng 2,88 GB thô, chưa tính nhãn, padding và bộ nhớ làm việc. [Protocol và số dòng](protocol.md) · [Dataset và fold](../../knowledge/dataset.md).

## Runtime

| Nền tảng | Điều kiện để chạy pilot |
|---|---|
| Kaggle | Ưu tiên TPU v5e-8 (`TpuV5E8`). CLI còn liệt kê `TpuV6E8` và các accelerator hạn chế theo quyền. Kiểm quota TPU và slot của account. Maintainer ghi nhận tối đa một batch TPU đang chạy/chờ mỗi account. Khi chuyển notebook GPU/CPU sang TPU, bỏ `kernel-metadata.json` → `docker_image` và `.ipynb` → `metadata.kaggle` cũ. Image pin GPU/CPU có thể chạy CPU dù thiết lập chọn TPU. [Thông báo v5e-8](https://www.kaggle.com/discussions/product-announcements/607202) · [CLI kernels](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md) · [Kaggle maintainer #1197](https://github.com/Kaggle/kaggle-cli/issues/1197) |
| Colab | Dùng pilot ngắn khi có runtime TPU tương thích. Availability, loại TPU, idle timeout và giới hạn phiên thay đổi. Notebook TPU chính thức có trong repo TorchTPU. [Colab FAQ](https://research.google.com/colaboratory/faq.html) · [TorchTPU notebooks](https://github.com/google-pytorch/torch_tpu#user-guide-and-interactive-notebooks) |
| Google Cloud | Dùng VM TPU v5e hoặc v6e nếu có project được cấp quota và ngân sách. Kiểm zone và giá theo **chip-giờ**. v5e ghi 16 GiB HBM vật lý mỗi chip, phần ứng dụng dùng được thấp hơn. Spot có thể bị thu hồi giữa phiên. Đây là phương án trả phí cần người dùng duyệt trước khi cấp tài nguyên. [Cloud TPU v5e](https://docs.cloud.google.com/tpu/docs/v5e) · [Kế hoạch và quota](https://docs.cloud.google.com/tpu/docs/plan-tpus) · [Bảng giá](https://cloud.google.com/tpu/pricing) |

**TorchTPU** là backend PyTorch native hiện hành (`torch.device("tpu")`, `torch.compile(..., backend="tpu")`). Upstream đánh dấu **PyTorch/XLA deprecated** và khuyến nghị TorchTPU cho workload mới. Giữ XLA/PJRT làm đường tương thích chỉ khi image TPU đang dùng đã có cặp `torch`/`torch_xla` phù hợp và smoke thật đạt. Máy local có CUDA, thiếu thiết bị TPU và hai backend này. CPU eager kiểm đúng logic, còn XLA CPU nếu được cài chỉ kiểm đường compile. Thiết bị và thông lượng TPU cần đo trên phiên TPU thật. [PyTorch trên Cloud TPU](https://docs.cloud.google.com/tpu/docs/pytorch-on-tpu) · [PyTorch/XLA thông báo deprecation](https://docs.pytorch.org/xla/master/runtime.html) · [TorchTPU compiler](https://torchtpu.readthedocs.io/en/latest/how_torchtpu_works/).

## Pilot thiết bị thật

Trên VM TPU với Python tương thích, cài trong env riêng nếu backend chưa có. Dùng thiết lập TPU mới trên Kaggle rồi gửi qua push guard của repo. Ghi phiên bản Python, `torch`, `torch_tpu`, `libtpu`, loại chip và số thiết bị thực thấy. [Cài đặt TorchTPU](https://github.com/google-pytorch/torch_tpu#installation) · [TPU VM quickstart](https://torchtpu.readthedocs.io/en/latest/get_started_on_a_vm/).

```bash
python -m venv .venv-tpu
. .venv-tpu/bin/activate
python -m pip install torch_tpu --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip check
python - <<'PY'
import importlib.metadata as md
import torch

print({p: md.version(p) for p in ('torch', 'torch_tpu', 'libtpu')})
torch.set_float32_matmul_precision('highest')
device = torch.device('tpu:0')
x = torch.ones((256, 256), dtype=torch.float32, device=device)
matmul = torch.compile(torch.mm, backend='tpu', fullgraph=True)
y = matmul(x, x)
torch.accelerator.synchronize()
assert y.device.type == 'tpu'
torch.testing.assert_close(y.cpu(), torch.full((256, 256), 256.0), rtol=0, atol=0)
print('TPU_OK', y.device, torch.accelerator.device_count())
PY
```

Pilot tiếp theo dùng checkpoint và dòng test thật. So một model eager chuẩn với TPU trước, rồi nhóm nhiều client. Giữ input test chung theo block tĩnh, gom theo backbone, cấu hình tensor và luật suy luận. Mỗi lần chạy giữ cố định số model trong nhóm và số dòng trong tile. Pad nhóm và tile cuối rồi loại padding khỏi confusion matrix. Reuse forward grouped của repo sau kiểm parity, hoặc dùng `torch.func.functional_call` với state tách tham số/buffer và `vmap(..., in_dims=(0, 0, None))`. `vmap` không xử lý mọi op hoặc shape phụ thuộc dữ liệu. Kiểm CNN-BiGRU sớm vì upstream vẫn xếp GRU vào nhóm thử nghiệm. Nếu vướng recurrent op, thử đường recurrence đã đối chiếu trong repo hoặc chạy backend khác theo cùng audit, giữ nguyên mô hình và checkpoint. [PyTorch stack_module_state](https://docs.pytorch.org/docs/stable/generated/torch.func.stack_module_state.html) · [Giới hạn vmap](https://docs.pytorch.org/docs/2.15/func.ux_limitations.html) · [TorchTPU feature set](https://torchtpu.readthedocs.io/en/latest/feature_set/).

Chốt ngưỡng parity trước pilot. So logits, argmax, CM và đủ 10 metric so với CPU/GPU FP32 trên cùng model, buffer, input, view và thứ tự nhãn. Ưu tiên `highest` cho chuẩn TPU FP32. TorchTPU có thể chạy phép nhân input `float32` bằng BF16 ở chế độ `medium`, nên chỉ thử `high`, `medium` hoặc BF16 sau khi có bằng chứng sai số. So riêng lớp hiếm và những mẫu sát biên argmax. [TorchTPU numerical precision](https://torchtpu.readthedocs.io/en/latest/numerical_precision/).

Đo compile nguội riêng. Synchronize trước/sau khi đo, giữ cả thông lượng ổn định và đầu-cuối, HBM, thời gian I/O, số graph compile và phép toán rơi về host qua profiler. Chia model ID thành các shard rời giữa thiết bị (mỗi shard đọc cùng fold), lưu CM `int64` và biên nhận theo model ID. Mỗi CM phải có tổng đúng **9.347.679**. Một run hoàn tất khi phủ đúng ID, từng CM khớp histogram nhãn, và shard resume không đếm trùng. Có thể tính cả chỉ số từ CM gộp và phân phối chỉ số từng model. Tránh xuất toàn bộ logits. [TorchTPU execution](https://torchtpu.readthedocs.io/en/latest/torchtpu_execution_model/) · [TorchTPU profiling](https://torchtpu.readthedocs.io/en/latest/performance_profiling_with_xprof/).

Sau pilot, chỉ kết luận cho từng backbone/view đã chạy. Ước tính thời gian bằng `số cặp / thông lượng đầu-cuối + setup`, dùng thông lượng đa chip đã đo. Tại thời điểm viết chưa có biên nhận `TPU_OK` hoặc thông lượng end-to-end trên model chính thức, nên chưa có ETA TPU được xác minh.
