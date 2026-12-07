# Archive MobiHet — bàn giao rerun 27–29/11

Bản ghi lịch sử sau audit R50. Theo dõi công việc hiện hành ở [bàn giao](../../../docs/operations/continue.md).

## Rerun 27/11 — checkpoint mất

**Phương pháp chỉ có MobiHet. Ablation chỉ gồm A1, A2, A4.** Không dùng tên A3/L4 cho kết quả, bảng hay tài liệu.
Notebook MobiHet mới build bằng `--ablation none`, slug `<backbone>-mh-s<seed>` / `mixmh-<case>-s<seed>`.

| ô MobiHet | exact ref (push 27/11) — cả 11 PASS R50, đã ghi, đủ hai shard |
|---|---|
| bert s43 | `gialut/bert-mh-s43/1` |
| tabm s41 / s42 / s43 | `hunhtnduytn/tabm-abl-a3-s41/1`, `lcsinh/tabm-abl-a3-s42-h2/1`, `levanloc1806/tabm-abl-a3-s43/1` — cả ba PASS, đã ghi |
| sae s42 / s43 | `nlphk252/sae-abl-a3-s42-h2/1`, `ohkazu/sae-abl-a3-s43/1` — PASS, đã ghi |
| mlp s41 / s43 | `sunny0703/mlp-abl-a3-s41/1`, `sunny070306/mlp-abl-a3-s43/1` — PASS, đã ghi |
| dagsnet s42 | `tuntrnhvminh/dagsnet-abl-a3-s42-h2/1` (`replace_mobihet_rows.py`) |
| mixed-case3 s41 / s43 | `hunhtnduytn/mixmh-case3-s41/1`, `levanloc1806/mixmh-case3-s43/1` |

- 8 kernel có slug `*-abl-a3-*` push trước khi đổi tên. Kaggle không đổi tên được kernel đã push, nên owner chọn giữ chúng chạy.
  Slug cũ chỉ còn trong exact ref. Kết quả ghi là `mobihet`. Chúng chạy source MobiHet cũ, bit-exact với `ablation=none`.
  Vì vậy phải audit bằng worktree `runs/ablation-l4/legacy-audit-803a84f` (commit `803a84f^`), truyền qua `ABLATION_AUDIT` cho
  `runs/ablation-l4/collect.sh`, vì audit hiện hành chỉ nhận `none/a1/a2/a4`.
- Seed 42 của 3 kernel đó chạy 2 phiên: phiên 1 dừng ở R2, phiên 2 (`-h2`, cùng owner) chạy tới R50.
  Ledger giữ exact ref của hai phiên cho từng backbone. Cả ba parent đã PASS R2.
- Collector `runs/ablation-l4/watch_collect.py` (biến môi trường `ABLATION_NO_RECORD=1`) chỉ pull và audit. Sau khi PASS R50, thay dòng
  `mobihet` của ô đó bằng `scripts/replace_mobihet_rows.py`. `bert-mh-s43` và `mixmh-case3-*` đi qua collector ablation-mh: record sẽ báo
  `conflicting existing result` vì dòng cũ còn đó. Khi ấy chạy cùng script cho exact ref mới (receipt arm `none`).
- Dispatcher `runs/ablation-mh/rerun_dispatch.py` chạy nền (log `rerun-dispatch.log`). Khi kernel xong, collector pull và audit.
  Dispatcher đợi 15 phút rồi push phiên nối hoặc mục kế tiếp trong `rerun-pending.txt`
  (2 ablation thiếu, 2 mixed-case3 MobiHet, 14 ô ablation A1/A2/A4), lên account trong `rerun-accounts.txt`.
  Không giữ slot trước. Owner nào còn chờ phiên nối (MobiHet hoặc 10k) thì dispatcher để slot trống đó cho phiên nối.
## Checklist ở mốc bàn giao 29/11

Điều kiện bắt đầu: `runs/ablation-mh/active.txt` và `runs/ablation-l4/active.txt` đều rỗng, `rerun-pending.txt` và `rerun-continue.txt` cũng rỗng,
và `rerun_dispatch.py` đã ghi `DONE`. Làm theo thứ tự sau:

1. **results.csv**: với mỗi ô trong bảng rerun ở trên, chỉ giữ dòng `mobihet` của exact ref mới (cả `experiments/archive/mobihet/<kịch bản>/results.csv` và
   `experiments/archive/mobihet-ablation/<kịch bản>/results.csv`). Xóa dòng cũ, không archive (owner 28/11). Các ô ablation A1/A2/A4 rerun cũng làm như vậy.
   Cuối cùng chạy `python scripts/experiments_status.py` và `--check`.
2. **Dời output vào layout kịch bản**: `python3 runs/orico-reorg-20261127/apply.py file-new`. Đặt output của kernel slug cũ
   `*-abl-a3-*` vào `<kịch bản>/mobihet/s<seed>/`, không đặt dưới tên A3/L4.
3. **Backup checkpoint** của các run mới (`checkpoint-backup-20261125/backup.py`, `BACKUP_JOBS`), rồi sinh lại
   `checkpoint-coverage.csv` (`runs/checkpoint-coverage-20261127/run.sh`) và cập nhật `checkpoint-runs.csv`, `checkpoint-files.csv`.
4. **Dựng lại round-metrics index**: `PYTHONPATH=. python runs/round-metrics/audit/audit.py` (env `nckh`), rồi `verify.py` cùng thư mục.
   Đổi khóa cũ `mobihet_l4` thành `mobihet`, và trỏ trường `checkpoint` của 27 run MobiHet vào bundle mới hoặc bundle còn trên DVC.
5. **Bỏ tên cũ ở local**: sau khi bước 2–4 đã xong và đã kiểm:
   - gỡ worktree audit cũ bằng `git worktree remove runs/ablation-l4/legacy-audit-803a84f`;
   - bỏ `ABLATION_AUDIT` và `ABLATION_NO_RECORD` khỏi cách chạy collector;
   - tìm lại mọi chỗ trong tài liệu còn ghi `abl-a3` hoặc `mobihet_l4`, chỉ giữ lại trong exact ref.

