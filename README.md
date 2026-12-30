# experiment

Federated IDS cho V2X trên VeReMi NextGen v4: **5.343 client = 5.343 xe nhận**, 16 lớp, 77 feature. Repo gom mọi lần chạy
14 phương pháp FL (FedAvg, FedProx, AFPHA, FD-IDS, APFed, LwFedNIDS, V2X-HtFL, CANPerFL, TinyProto, pFedES, NILM-FL, FedTGP,
PerFed-SKD, FedProto) + centralized trên nhiều kiến trúc, **cùng một protocol** ([docs/research/protocol.md](docs/research/protocol.md)).
Trước 20/11/2026 là hai repo `fl_dagsnet_veremi_v2` (DAGSNet, 4 backbone, mixed) và `fl_veremi_bert` (FeatureBERT).

- [Chỉ mục dự án](INDEX.md) · [Kết quả theo kịch bản](results/README.md) · [Bắt đầu phiên](CONTEXT.md).
- Phương pháp chính là [MobiHet (phiên bản DT)](docs/research/mobihet.md). [Nghiên cứu trước phiên bản DT](archive/docs/mobihet-pre-dt/README.md).
- Dataset: Kaggle [`trietbackup/veremi-nextgen-v4-scaled-per-vehicle`](https://www.kaggle.com/datasets/trietbackup/veremi-nextgen-v4-scaled-per-vehicle) — [mô tả](knowledge/dataset.md).
- Env: conda `nckh` ([environment.yml](environment.yml)).

```
results/      KẾT QUẢ CHÍNH THỨC: <kịch bản>/{README.md (sinh), results.csv, runs/<phương pháp>-s<seed>/ (hồ sơ run)},
              mobihet/ (MobiHet phiên bản DT), scenarios.json, mixed-model-v1/ (bảng gán xe → model)
ablation/     MobiHet ablation G0/NB/NC: results.csv, communication.csv, README.md
compute/      README.md (cách đo), src/ (đếm FLOP), results/<kịch bản>/compute*.csv + mobihet-compute.csv (chỉ g1)
eval_client/  README.md (runbook), src/ (chấm từng model client trên toàn test), results/<kịch bản>/ (5k, CPU)
core/         DAGSNet + TabM/SAE/MLP/CNN-BiGRU, engine grouped (nhiều client/bước), mixed backbones, eval, metric
methods/      một file mỗi phương pháp (engine DAGSNet, dùng chung cho 4 backbone); methods/mixed.py cho mixed case
scripts/      run_fl.py, run_mixed_fl.py, run_central*.py, builder notebook Kaggle, audit, experiments_status.py, release
bert/         FeatureBERT FL (repo fl_veremi_bert cũ, giữ lịch sử): core/, methods/, scripts/, tests/ — chạy với cwd bert/
tests/        test tương đương / đơn vị
knowledge/    dữ kiện bất biến (máy, dataset, DAGSNet; knowledge/bert/ cho FeatureBERT)
papers/       dossier bài báo (PDF không đưa lên Git)
docs/         tài liệu sống: research/, operations/, methods/, bert/
archive/      mọi thứ không chính thức: kết quả/tài liệu cũ, compute g4096, script one-off
```
