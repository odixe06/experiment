# Bàn giao 5k + 10k — 08/12/2026 (+07): compute 9/9, reorg đợt 3 xong, eval tạm dừng, Release `5k-eval-result`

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

## Eval CPU 5k client — TẠM DỪNG (owner 08/12)

- Coverage ghép cuối: **130/297** ô (`mlp` 36/36, `sae` 36/36, `tabm` 33/36, `mixed-case2` 25/27). 5 ô thiếu của TabM/mixed-case2 là
  arm **NC** (ngoài phạm vi owner 06/12) → 4 kịch bản này đủ trong phạm vi.
- DAGSNet 0/36 ô (đã có shard cho ~10k model, mỗi ô cần 5.343). BERT, CNN-BiGRU, mixed-case1/3 chưa chạy. Owner 08/12: dừng ở đây.
- Collector `client-production-v3.py --collect` đã dừng lúc 08/12 ~01:15 sau khi kéo 696 receipt. **38 kernel CPU DAGSNet** (receipt mở trong
  `runs/client-full-eval-dec05-cpu/client-production-v3-receipts/`) vẫn chạy trên Kaggle tới hết phiên, chưa kéo; không ảnh hưởng ô nào đã ghép.
  Nếu owner mở lại: chạy lại collector rồi `join-complete.py` + `eval_client/src/build_eval_client_view.py`.

## Release `5k-eval-result` (08/12)

[`[FINAL] 5k — bảng kết quả, compute g1 & eval từng client`](https://github.com/odixe06/experiment/releases/tag/5k-eval-result), 9 asset,
SHA-256 khớp `MANIFEST.json`: `5k-results-tables.zip`, `5k-run-dossiers.zip` (405 run), `5k-compute-g1.zip`, `5k-eval-client.zip`
(130 ô, gồm CM từng client `.npz`), CSV MobiHet/ablation/compute, `5k-eval-client-coverage.md`. Đã vào `docs/operations/releases.csv`.

## Rà soát Google Drive — XONG 08/12 01:45 (+07)

Thư mục Drive `1AHt-h76DmJIgqMSqgzP2pvSXqT2FZ0jR` (25 Google Sheets; đọc/ghi qua `rclone` remote `gdrive:` + Drive API).
- Đối chiếu repo: Performance 5k 114 + 10k 108 dòng, Ablation 378 + 270 ô, Compute 5k 114 + 10k 108 dòng, Communication 5k/10k 108 + 108 dòng → **0 lệch** sau sửa.
- Đã sửa trên Drive (cập nhật đè đúng file ID; bản cũ còn trong lịch sử phiên bản Drive):
  Communication MobiHet "Tổng quy đổi MB/xe", "Tổng GB", "SD GB" (5k 9 dòng; 10k điền ô trống TabM/SAE/MLP, sửa mixed-case2);
  10k FeatureBERT PerFed-SKD theo ref s43 chính thức (repo 10k `9c68746`, Release `results-10k-final` đã thay 2 CSV).
- Định dạng 6 file tổng hợp: chỉ in đậm dòng MobiHet; ablation in đậm giá trị tốt hơn (metric cao hơn, compute/byte thấp hơn);
  hàng bảng cao 18 (tiêu đề hai dòng 32); bỏ cột Heterogeneity ở mixed; bỏ hàng/cột nguồn. Centralized để riêng, không xếp hạng.
- **Chưa sửa:** 18 file Per-round (03–06/12) lệch repo ở 101/747 khối R50: đa số < 1e-4; lệch lớn ở ô đã rerun/thay ref
  (5k DAGSNet APFed s42, G0 s43, BERT PerFed-SKD/FedProto s43…; 10k BERT 8 ô thay ref, mixed FedTGP s43 case2). Cần sinh lại từ `rounds.jsonl` chính thức.
- Repo: Centralized compute khôi phục, tách khỏi xếp hạng (`3071077`).

## Quyết định chờ owner

- Repo 10k vẫn private (public cần quét lịch sử).

## Quy tắc đang áp dụng (owner)

- Không push kernel mới (08/12). Push nếu mở lại: chỉ qua guard + kernel registry (skill `kaggle-push`).
- Pull/push đa luồng tối đa. Collect = output + checkpoint + receipt Release.
- Full-test từng model client chỉ ở 5k, CPU. Commit + push sau thay đổi đáng kể, không trailer Co-Authored-By.

## Việc tay

Không có.
