# Bàn giao 5k + 10k — 08/12/2026 (+07): compute xong 9/9, reorg đợt 3 xong cả hai repo, không push kernel mới

Hai repo: ~/project/experiment (5.343 client) và ~/project/experiment_10k_clients (10.003 subclient); ../mobihet giữ ledger DT 5k.
Đọc [CONTEXT](../../CONTEXT.md), [LESSONS](../../LESSONS.md), [bài học vận hành](lessons.md), [protocol](../research/protocol.md),
[kế hoạch tổ chức lại](reorg-plan.md). Lịch sử: [bàn giao 07/12 15:55](../../archive/docs/continue-20261207-1555-before-final.md) ·
[06/12 18:50](../../archive/docs/continue-20261206-1850-before-stop.md).

**Owner 08/12: kernel compute cuối đã xong → không push thêm kernel nào; chỉ pull kernel CPU đã chạy và chốt số.**

## Đã chốt 08/12

- **10k — HOÀN TẤT 100%** ([bàn giao 10k](../../../experiment_10k_clients/docs/operations/continue.md)): 297/297 baseline + 27/27 MobiHet DT,
  checkpoint 333/333, FLOP g1 84/84 + 15/15 + 9/9, payload 90/90, hồ sơ run 324/324, Release `results-10k-final`.
  Reorg đợt 3 (`7ca3520`, 07/12). 08/12 sửa link tài liệu BERT archive sang repo 5k.
- **5k FLOP g1 — 9/9 kịch bản.** Trace cuối `cnn-bigru-nilm-g1` từ `levanloc1806/willow-ferry/1` (COMPLETE, pull 00:33, 4/4 file).
  Ledger `runs/compute-single-g1-dec06/ledger.json` 18/18 trace `done`. CNN-BiGRU FedAvg 1.873,8 Tops; NILM-FL 2,000×.
  MobiHet/ablation g1 đủ 6 backbone ([ablation](../../ablation/README.md)): DT 0,973–1,131× FedAvg, NB 2,01–2,30×.
  Bảng g4096 CNN-BiGRU lưu ở `archive/compute-g4096/cnn-bigru/`.
- **5k reorg đợt 3** ([kế hoạch](reorg-plan.md#đợt-chuyển-thứ-ba--10k-0712-1820-7ca3520-5k-0812-07)): `results/`, `compute/{src,results}`,
  `eval_client/{src,results}`, `ablation/`, `archive/`. 179 bảng trùng SHA-256 trước/sau; sinh lại không đổi byte.
- Hồ sơ run 405/405 (`results/<kịch bản>/runs/`), checkpoint 423/423 VERIFIED (không đổi).

## Eval CPU 5k client — collector đang kéo, không push thêm

- Coverage ghép: **130/297** ô (`mlp` 36/36, `sae` 36/36, `tabm` 33/36, `mixed-case2` 25/27). 5 ô thiếu của TabM/mixed-case2 đều là
  arm **NC** (ngoài phạm vi owner 06/12) → trong phạm vi đã đủ cho 4 kịch bản này.
- DAGSNet: đã có receipt cho ~10.016 model đã chấm, còn ~2.144 model trên các kernel CPU RUNNING (chỉ DAGSNet). Một ô cần 5.343 model nên
  DAGSNet chưa ghép được ô nào (0/36) và **không thể xong nếu không push thêm**. BERT, CNN-BiGRU, mixed-case1/3 chưa chạy (ngoài phạm vi).
- Collector nền: `python -u runs/client-full-eval-dec05-cpu/client-production-v3.py --collect` (log `runs/client-full-eval-dec05-cpu/dec08-5k-eval-v3.log`),
  tự thoát `CPU_PRODUCTION_COLLECT_DONE` khi mọi receipt terminal (kernel CPU tối đa 12 h → muộn nhất ~06:30 08/12).
  Sau khi xong: `python runs/client-full-eval-dec05-cpu/join-complete.py` rồi `python eval_client/src/build_eval_client_view.py`, commit + push.
  `join-complete.py` / `join-loop.sh` đã đổi sang `eval_client/src/`.

## Quyết định chờ owner

- Eval DAGSNet/BERT/CNN-BiGRU/mixed-case1/3 trên toàn test cần thêm kernel → owner quyết có mở lại hay dừng ở phạm vi hiện tại.
- Release `results-5k-final` (bảng kết quả, compute g1, eval client, ZIP rounds) chưa tạo.
- Repo 10k vẫn private (public cần quét lịch sử).

## Quy tắc đang áp dụng (owner)

- Không push kernel mới (08/12). Push nếu mở lại: chỉ qua guard + kernel registry (skill `kaggle-push`).
- Pull/push đa luồng tối đa. Collect = output + checkpoint + receipt Release.
- Full-test từng model client chỉ ở 5k, CPU. Commit + push sau thay đổi đáng kể, không trailer Co-Authored-By.

## Việc tay

Không có.
