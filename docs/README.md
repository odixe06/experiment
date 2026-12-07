# Bản đồ tài liệu

Tài liệu nghiên cứu và vận hành nằm dưới `docs/`. Dữ kiện bất biến ở [knowledge/](../knowledge/README.md), dossier bài báo ở
[papers/](../papers/README.md), số liệu theo kịch bản ở [experiments/](../experiments/README.md). [Chỉ mục dự án](../INDEX.md).

## Chung mọi kịch bản

| tài liệu | nội dung |
|---|---|
| [research/protocol.md](research/protocol.md) | cấu hình chung: client = xe, 50 round, 1 epoch, batch 64, AdamW cosine, cách chấm, 10 metric |
| [research/client-model-full-test.md](research/client-model-full-test.md) | đánh giá riêng từng model client R50 trên toàn test, kiểm TPU/GPU; kết quả chính thức gom ở [eval_client_view/](../eval_client_view/README.md) |
| [research/methods.md](research/methods.md) | 14 phương pháp FL + centralized, bài gốc, view headline |
| [research/aligned-fl-v2.md](research/aligned-fl-v2.md) | căn chỉnh protocol cho các backbone ngoài DAGSNet |
| [research/compute.md](research/compute.md) | chi phí tính toán (FLOP) mọi kịch bản, cách đo |
| [research/cost.md](research/cost.md) | byte truyền / chi phí đo trên toy (DAGSNet) |
| [methods/](methods/) | ghi chú riêng: [global-baselines](methods/global-baselines.md), [tinyproto](methods/tinyproto.md) |

## Theo kịch bản

| kịch bản | tài liệu |
|---|---|
| DAGSNet | [research/dagsnet/results.md](research/dagsnet/results.md), audit: [research/dagsnet/audits/](research/dagsnet/audits/) |
| FeatureBERT | [bert/](bert/README.md): [results](bert/research/results.md), [comparison](bert/research/comparison.md), [protocol](bert/research/protocol.md), [cost](bert/research/cost.md), [v2-parity](bert/research/v2-parity.md) |
| TabM / SAE / MLP / CNN-BiGRU | [research/backbones/](research/backbones/): [bảng 4 backbone](research/backbones/four-backbone-seed-results-live.md), [audit code](../archive/docs/cleanup-20261204/research/backbones/four-backbone-code-alignment-audit-20261116.md), [centralized](research/backbones/central-backbones.md), [TabM](research/backbones/tabm-single-model-baselines.md), [SAE](research/backbones/sae-single-model-baselines.md), [CNN-BiGRU FL](research/backbones/dense-recurrent-fl.md) |
| Mixed case 1–3 | [research/mixed/](research/mixed/): [thiết kế](research/mixed/mixed-model-cases.md), [kết quả](research/mixed/mixed128-all-results.md) |
| MobiHet (phiên bản DT) trên 9 kịch bản | [Phương pháp và kết quả](research/mobihet.md), [G0/NB/NC](../ablation/README.md) |

## Vận hành

| tài liệu | nội dung |
|---|---|
| [operations/continue.md](operations/continue.md) | **bàn giao sống**: job đang chạy, bước tiếp, việc tay |
| [operations/lessons.md](operations/lessons.md) | bài học vận hành (Kaggle, notebook, Git/DVC) |
| [operations/kaggle.md](operations/kaggle.md), [operations/notebook-errors.md](operations/notebook-errors.md) | account, quota, sổ lỗi kernel |
| [operations/backup.md](operations/backup.md) | Git/DVC backup |
| [operations/checkpoint-coverage.csv](operations/checkpoint-coverage.csv) | phủ checkpoint từng run chính thức (DVC / chỉ Kaggle / mất account / thiếu), sinh bằng `runs/checkpoint-coverage-20261127/run.sh` |
| [operations/checkpoint-request-codex.csv](../archive/docs/cleanup-20261204/operations/checkpoint-request-codex.csv) | checkpoint baseline còn nằm trên account Kaggle nhánh codex, cần pull + đẩy DVC |
| [operations/checkpoint-runs.csv](operations/checkpoint-runs.csv), [operations/checkpoint-files.csv](operations/checkpoint-files.csv) | tra checkpoint theo exact ref và từng file (MD5, pointer) |
| [operations/notion-results.md](../archive/docs/cleanup-20261204/operations/notion-results.md) | báo cáo Notion |
| [bert/operations/](bert/operations/README.md) | vận hành riêng phần FeatureBERT (trước khi gộp repo) |

## Archive

[archive](../archive/docs/mobihet-pre-dt/README.md) giữ MobiHet và ablation trước DT.

[archive/](../archive/docs/) giữ các mốc bàn giao, CONTEXT cũ và lịch sử FeatureBERT.
