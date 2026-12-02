# Bàn giao — experiment, 02/12/2026 (+07)

[CONTEXT](../../CONTEXT.md) · [MobiHet DT](../research/mobihet-dt.md) · [archive](../archive/mobihet-pre-dt/README.md)

## Đang chạy

- MobiHet DT 5k và G0/NB/NC do [bàn giao mobihet](../../../mobihet/docs/operations/continue.md) quản lý.
- Backup DVC 5k đang nối vào draft `dvc-backup-20261129`. [Job, biên nhận và restore](backup.md#github-releases-5k--snapshot-29112026).
- Repo 10k dùng chung quota, theo [bàn giao 10k](../../../experiment_10k_clients/docs/operations/continue.md).

## Ma trận 5k

- Baseline đủ seed theo [experiments](../../experiments/README.md). BERT centralized P7 audit PASS E50 đủ ba seed.
  [Biên nhận](../../runs/recovery-20261120/after-boot/central-bert-p7-full.log).
- Kiểm checkpoint bằng [phủ theo ô](checkpoint-coverage.csv), [exact ref](checkpoint-runs.csv) và
  [từng shard](checkpoint-files.csv). Hồ sơ bao gồm baseline và các run lịch sử đã kiểm ở các mốc trước.
- Output ORICO sắp theo kịch bản, phương pháp và seed. [Layout và backup](backup.md#dữ-liệu-local-theo-kịch-bản--27112026).
- Index `runs/round-metrics/index.json` là ảnh chụp của ma trận cũ. Khóa `mobihet_l4` còn trỏ tới checkpoint
  đã dời. Tra MobiHet cũ theo exact ref trong [archive](../archive/mobihet-pre-dt/README.md) khi cần phục hồi.

## Việc tay

- Trailer `Co-Authored-By` ở `803a84f`, `288628e` chờ owner quyết.
