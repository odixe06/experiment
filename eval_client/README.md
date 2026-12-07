# Đánh giá từng model client trên toàn bộ test 20%

**Kết quả chính thức** gom theo kịch bản ở [eval_client/results/](results/README.md); sinh lại bằng `python eval_client/src/build_eval_client_view.py` sau mỗi lần ghép.

Phạm vi chốt 03/12/2026. Báo cáo riêng cho các phương pháp có model theo client ở R50, gồm các hàng chính thức trong bảng baseline và MobiHet đã audit R50. CANPerFL có checkpoint cá nhân sau fine-tune epoch 10. Giai đoạn FL R50 của nó dùng model toàn cục, nên nằm ngoài danh sách. Phép đo hiện tại vẫn dùng [protocol gốc](../docs/research/protocol.md).

Phạm vi chạy owner 06/12/2026: chấm mọi phương pháp có model riêng từng client, view `client` và `client_proto`, cả ba seed; NC ngoài phạm vi. Mọi model chấm trên cùng tập test chung. Chạy CPU trên Kaggle; tiến độ và ô thiếu ở [eval_client_view](results/README.md).

Với mỗi run, giữ checkpoint R50, thứ tự 77 feature và ánh xạ 16 lớp. Chấm từng model client trên cùng 9.347.679 dòng test của 5.343 xe. Mỗi seed/view cần 49.944.648.897 cặp model–dòng. Dùng luật suy luận của hàng kết quả gốc. APFed, NILM, pFedES và PerFed-SKD dùng head client. TinyProto dùng prototype cục bộ. FedProto và FedTGP dùng prototype toàn cục với encoder từng client. V2X-HtFL giữ ETF hoặc prototype theo view đã chọn. TabM lấy trung bình xác suất ensemble trước argmax. [Bảng phương pháp](../docs/research/methods.md).

## Pilot GPU và TPU

[Khả thi TPU và nguồn chính thức](../docs/research/tpu-evaluation-feasibility.md) · [Skill](../.agents/skills/tpu-client-model-evaluation/SKILL.md).

Owner chọn GPU còn slot cho production và giữ một pilot TPU chờ cấp phát. [Skill tối ưu GPU](../.agents/skills/federated-evaluation-speed/SKILL.md).

Fixture quét 4.096 dòng thật từ test, đủ 16 lớp. 128 dòng đầu có tám mẫu/lớp để bắt sai lệch lớp hiếm. Tỷ lệ lớp của fixture đã được điều chỉnh để kiểm parity. Dùng cùng một file NPZ trên hai backend và so SHA-256 của trọng số, buffer và input trước khi đối chiếu.

- GPU FP32 so CPU FP32 trên fixture chuẩn cho sáu backbone. GPU FP16 dùng autocast để đo ảnh hưởng precision. Probe riêng cho checkpoint DAGSNet FedProto seed 42 R50 kiểm nhánh prototype thật.
- TPU v5e-8 thử 2 model × 128 dòng trên cả sáu backbone. Tăng 4 × 1.024 cho MLP/SAE/TabM, 8 × 4.096 cho MLP/SAE, 4 × 256 cho DAGSNet/BiGRU/BERT và 4 × 1.024 cho DAGSNet. Ghi lỗi compile hoặc bộ nhớ theo từng cấu hình.
- So dự đoán, số ô CM thay đổi, đủ 10 metric và F1 từng lớp. Ghi riêng thời gian compile, thông lượng ổn định và end-to-end. Thông lượng microbenchmark dùng input đã nằm trên thiết bị. Cần đo thêm I/O, CM và đa chip trước khi ước tính lượt full test.
- Ưu tiên cấu hình FP32 khớp argmax trên mẫu kiểm đã chốt và checkpoint thật. Nếu có sai lệch, kiểm biên logits, lớp hiếm và tác động metric trước khi chọn precision hoặc backend. Kết quả CPU/GPU hiện là bằng chứng về đường suy luận và bộ chấm.

```bash
skill=.agents/skills/tpu-client-model-evaluation/scripts
python "$skill/sample_test.py" --out runs/client-full-eval/sample.npz
python "$skill/probe.py" --backend cuda --test runs/client-full-eval/sample.npz --out runs/client-full-eval/gpu-fp32.json
python "$skill/probe.py" --backend cuda --amp --test runs/client-full-eval/sample.npz --out runs/client-full-eval/gpu-fp16.json
python "$skill/compare_probe.py" runs/client-full-eval/gpu-fp32.json runs/client-full-eval/gpu-fp16.json
```

## Chạy và ghép

Kaggle chạy **2 Tesla T4, mỗi GPU 16 GB danh định**. Mỗi worker giữ một bản cache riêng trong VRAM và nhận dải model ID rời nhau. Dùng G model × B dòng mỗi tile. Quét G/B theo backbone và view, kiểm CM và dự đoán FP32, chọn throughput cao có dư VRAM. Bộ chạy tự thử lại shard chưa hoàn tất với nhóm nhỏ hơn khi CUDA báo OOM.

```bash
python eval_client/src/run_client_eval_gpu.py --help
python .agents/skills/federated-evaluation-speed/scripts/benchmark_gpu_tiles.py --help
```

Cache một lần mỗi phiên làm việc hoặc mount chung nguồn bất biến. Cache giữ test FP16, nhãn, ID, offset và số dòng train từng client. Mỗi shard mở lại cùng cache bằng mmap. Chuẩn bị cache bằng một worker để tránh nhiều tiến trình cùng giải mã parquet. Kiểm fingerprint sau khi di chuyển cache. Cache trên HBM giảm truyền dữ liệu khi đổi nhóm model, dung lượng mảng test FP16 khoảng 1,45 GB trước workspace.

Đo trên máy local ngày 03/12. Tạo cache 1.449.022.295 byte và kiểm hash mất 19,08 giây. Kiểm lại toàn bộ cache mất 1,49 giây. Mở mmap và chạm trang đầu có trung vị 0,59 ms qua 10 lần đo. Mốc mmap chỉ đo mở ánh xạ, chi phí đọc cả tập và chuyển HBM được đo riêng.
Mẫu nạp toàn cache tới RTX 3050 mất 0,63 giây và dùng 1,45 GB VRAM với padding batch 2.048.

DAGSNet FedProto s42 R50, client 0, RTX 3050 FP32, test resident, batch 2.048. Đủ 9.347.679 cặp và CM đúng hỗ trợ từng lớp. Inference và CM mất 73,13 giây, khoảng 128 nghìn cặp/s. Mốc này đo một model và loại thời gian hash checkpoint, mở cache và nạp HBM. [Biên nhận GPU](../runs/client-full-eval-dec03/dagsnet-r50-one-model-full-gpu.json).

MLP pFedES s42 trên RTX 3050, 8 × 4.096, đo khoảng 40 triệu cặp/s trên các shard 128 model đầu. Quét pilot 256 model × 32.771 dòng cho thấy G=256, B=4.096 vừa bộ nhớ với mức cư trú FP16, khoảng 2,02 GB gồm dung lượng dự trù cho toàn test. Candidate lớn cần đối chiếu tiếp với cấu hình production FP32. [Log GPU và sweep](../runs/client-full-eval-dec03/local-gpu-mlp-resume.log).

```bash
dataset=odixe0502/veremi-nextgen-v4-scaled-per-vehicle
python eval_client/src/cache_client_eval.py --dataset "$dataset" --out runs/client-full-eval/data-cache
python eval_client/src/cache_client_eval.py --dataset "$dataset" --out runs/client-full-eval/data-cache --verify-only
```

Tạo danh sách từ các bảng kết quả và [audit checkpoint](../docs/operations/backup.md#thu-hồi-checkpoint-kaggle-5k--03122026). Hàng thiếu exact ref cần đối chiếu nguồn chạy và manifest trước khi lên lịch.

```bash
python eval_client/src/audit_client_eval.py plan \
  --backup-audit runs/kaggle-checkpoint-recovery-dec03/remote-audit/5k-official-coverage.json \
  --dvc-directory-objects runs/github-release-migration-20261129/dvc-manifests/dvc-storage/files/md5 \
  --dt-receipts ../mobihet/runs/gen-full/release-receipts \
  --out runs/client-full-eval/official-plan.json
```

Dùng [evaluator](src/eval_client_models.py) với `--scenario`, `--method`, `--seed`, `--view`, `--ref`, `--states`, `--sha256` và `--out`. Mixed cần `--config` đúng phiên. Truyền state theo thứ tự rank training. Dùng `--probe-rows` cho mẫu. Với chạy thật, chia `--model-range FIRST_ID STOP_ID` thành các khoảng rời nhau, mỗi khoảng có output riêng. Truyền `--data-cache` để mở cache mmap và `--checkpoint-receipt` để tái dùng hash verified của cùng bộ file local. Thay đổi inode, kích thước hoặc timestamp sẽ buộc hash lại. Tùy HBM có thể giữ test FP16 bằng `--resident-test`. Nếu gián đoạn, chạy lại khoảng thiếu biên nhận.

```bash
python eval_client/src/audit_client_eval.py join \
  --reports runs/client-full-eval/shards/*.json \
  --out runs/client-full-eval/joined.json
```

Mỗi model trả một CM int64, tổng đúng 9.347.679 và hỗ trợ từng lớp khớp nhãn test. Output ghép yêu cầu đủ 5.343 ID mỗi ID một lần. Báo cáo đủ 10 metric từ CM gộp, trung bình 10 metric giữa các model và phân phối macro-F1. Chỉ giữ CM và biên nhận ở cấp run. Dữ liệu thử nghiệm dùng để đo parity nằm riêng.

## Chi phí và tối ưu GPU — 04/12/2026

GPU-s mỗi model trên toàn test, đo từ biên nhận shard Kaggle 2×T4 FP32 eager. MLP 0,19, SAE 0,36, TabM 5,4–5,9, DAGSNet 72–99. CNN-BiGRU cho 240–560 model mỗi phiên ~3,5 h, cùng cỡ DAGSNet. Quota một hàng xấp xỉ `5.343 × GPU-s ÷ 2 + setup`: TabM ~4–5 h, DAGSNet ~50 h eager. Quota tuần 04/12 tổng ~190 h GPU.

- Sweep G×B cho DAGSNet FedProto s42 R50 trên RTX 3050 phẳng ở ~124k cặp/s (8×2.048 đến 4×8.192), CM khớp nhau. Profile: GEMM ~31% thời gian, `cat` cửa sổ dịch và elementwise ~60%.
- FP32 `torch.compile` của tile dự đoán đạt 227–229k cặp/s (1,8×). Trên 16 model × toàn test, so với shard eager Kaggle cùng checkpoint, lệch 42 / 149.562.864 dự đoán, 13/16 model có ô CM đổi, macro-F1 gộp lệch 1,1e-8. Thời gian 41,9 s/model trên 3050 so với 72 s/model eager trên T4. G=16 lệch thêm 1 dự đoán trên panel, nên giữ G=8. [Biên nhận](../runs/client-full-eval-dec04/dagsnet-compile-parity/clients-0000-0016.json).
- FP16 autocast nhanh tương đương compile nhưng lệch 667 / 524.288 dự đoán. Không dùng.
- Builder bật `--compile` cho DAGSNet (G=8, B=4.096, shard 16). Shard cũ eager của cùng ref vẫn ghép được; receipt ghi `tile.compiled`.
- Phiên nối chỉ mang danh sách shard thiếu (`--only-shards`). Notebook nhúng CM shard cũ (~3,3 MB) bị Kaggle trả 400.

TPU: pilot `odixe0502/cedar-azimuth/1` chạy trên TPU (`torch_xla 2.8`, `libtpu 0.0.17`) nhưng matmul f32 mặc định một lượt BF16, lệch argmax hầu hết cấu hình. Evaluator đã ép `highest`. Probe phần cứng `odixe0502/glacier-tamarack/1` chờ cấp TPU. Owner 04/12: GPU là đường production, TPU chạy song song khi có slot. [Skill TPU](../.agents/skills/tpu-client-model-evaluation/SKILL.md).
