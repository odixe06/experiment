# Bài học vận hành MobiHet

- 12/12 dọn staging Release theo ủy quyền: chỉ xóa bản cục bộ sau khi khớp byte và SHA-256 với asset live, có biên nhận và kiểm dựng model. Tách bản nguồn khỏi model suy luận; hai state gốc CNN-BiGRU đã dọn chỉ sau khi khớp SHA-256 từng file với manifest nguồn còn khôi phục được trên Release. Giữ biên nhận và log.

- 12/12 reboot giữa lúc đóng gói Release: kiểm PID và thời điểm boot trước khi tin trạng thái `running`; đối chiếu biên nhận với hai draft trước khi chạy lại. Tái dùng tệp nguồn tải dở theo vùng có dữ liệu và kiểm SHA-256 từng phần lẫn cả tệp. Nếu một phần sai digest, tải lại vùng đã tái dùng của phần đó. Tệp suy luận đã dựng xong trước reboot phải qua CRC, ánh xạ client và kiểm suy luận lại trước khi tái dùng.

- 12/12 kiểm Release sau khi job hoàn tất: một asset SAE global đã có biên nhận upload nhưng vắng trong danh sách live. Đối chiếu lại mọi asset theo ID Release, kích thước và SHA-256, gồm model phụ đi kèm. Với upload HTTP 502 để lại asset `starter` chưa có digest, xác minh đúng tên và ID trước khi xóa mục rỗng và thử lại.

- 11/12 đóng gói checkpoint Release: khi nhiều tải Range và ghép file trên ORICO cùng lúc, ổ USB bận 75–103%, độ trễ ghi 0,43–0,87 s, còn NVMe bận 2–4%. Đo bằng `iostat -xdm`, `sar -n DEV` và log từng pha. Dùng NVMe cho lô lớn, ghi từng Range thẳng vào offset của checkpoint, kiểm SHA-256 mỗi phần và cả file, rồi tải shard của rank đã dựng xong trong lúc tải rank tiếp theo.

- 08/12 Drive `files.update` (upload xlsx đè Google Sheet) **cấp gid mới cho mọi tab** → mọi `HYPERLINK(...#gid=…)` từ file khác trỏ vào
  file đó hỏng (Performance "Xem 3 seed", Index). Sau mỗi lần upload: đọc gid mới từ `https://docs.google.com/spreadsheets/d/<id>/htmlview`
  (Bearer token, `items.push({name, gid})`), sửa link theo tên tab, upload file chứa link **sau** file đích; link về chính file
  đang upload thì bỏ gid. Kiểm: xuất lại, mọi gid trong link phải có trong htmlview của file đích.

- 08/12 ZIP `rounds.jsonl` 10k (07/12) chọn lịch sử theo F1/accuracy R50 gần đúng → 2 ô mixed nhận file của run khác (case1 cho case2;
  bản `-a3` cũ thay replay) mà vẫn ghi `EXACT`. Chọn nguồn theo đường dẫn chứa slug ref chính thức trước, rồi bắt buộc đủ round và
  mọi metric chung khớp bảng tới nửa đơn vị chữ số cuối; bảng ghi `0.958000` (4 chữ số đệm 0) tính dung sai theo số chữ số thật.
- 08/12 lịch sử round của run resume trên account cộng tác viên đã mất vẫn còn trong `round_history` của manifest checkpoint
  (`10k-bert-checkpoint-manifest-*.json` trên Release); `state.pt` không lưu lịch sử. Tìm ở manifest trước khi kết luận lịch sử đã mất.

- 08/12 sửa Google Sheets bằng openpyxl rồi `files.update` (Drive API, upload xlsx, giữ file ID): `delete_rows` không viết lại tham chiếu
  công thức (`=E5+…`, `=C5/$C$6`) → xóa một hàng ghi chú phía trên bảng Compute 10k làm tổng/tỷ lệ lệch hàng trên Drive (~2 phút, đã sửa).
  Chỉ xóa hàng dưới mọi hàng công thức; xuất lại sau khi tải lên và chạy bộ đối chiếu số. Sheets API tắt ở project OAuth của rclone.
- 08/12 `release_index.py --repo <10k>` chạy với `--root` mặc định (repo 5k) đã gắn nhãn theo inventory 5k: 550 asset chính thức 10k
  thành `SUPERSEDED` (commit 10k `283ffcf`), sau đó dossier sinh lại sẽ mất nhãn FINAL. Luôn truyền `--root` là checkout của đúng repo;
  script giờ từ chối khi tên repo và thư mục lệch nhau. So số đếm category với bản index trước khi commit.
- 08/12 `build_run_dossiers.py --verify` **ghi lại** mọi hồ sơ trước khi kiểm. Chạy khi worktree sạch và đọc `git diff` trước commit.
- 06/12 backup Release: `release-states.py` upload từng part tuần tự (một `gh release upload` mỗi lần) — checkpoint 2×4 GB
  và `models.tar` mất hàng chục phút. Hash tuần tự, upload part song song (`--jobs`), xác minh digest qua API một lần sau cùng.
  `kernel_registry.py active --refresh` không bắt `TimeoutExpired` của `_query` → cả lệnh chết; đọc `active` (cache) rồi thử lại owner lỗi.
- 06/12 phiên nối tái dùng notebook nối chính thức (`fl2-nilm-r2s2`) giữ preflight hardcode round cha (`== 36`, cha cũ);
  cha mới dừng R37 nên `gialut/nettle-boathouse/1` ERROR ở preflight (chưa train). Trước khi tái dùng template nối, grep số round
  cố định so với `rounds.jsonl` của cha thật. Bản sửa chỉ đổi 36→37: `notebooks/fl2-nilm-r2s2-r37`, push `gialut/osier-weighbridge/1`.
- 06/12 rerun DAGSNet APFed s42 (`dinhan25/willow-forge/1`) dựng lại từ notebook chính thức `fl2-apfed-r2` với pin `903ac42`.
  Run train đủ R50, ghi CM nhưng SIGKILL khi ghi state R50 (RAM host, lỗi 30/10 đã sửa ở `bda3c07`). Kết quả: ERROR, không checkpoint.
  Notebook chính thức tái dùng phải kiểm pin có các bản sửa vận hành (lưu state, resume) đã biết. Chạy lại với pin `36ac7ff`
  (pin seed 41/43; APFed train/eval y hệt): `dinhan25/thimble-orchard/1`. Lịch sử `models/` bản cũ lên Release `…-willow-forge-r050`.
- 05/12 17:30 kiểm slot GPU bằng `kernels status` cho ~850 ref ghép từ log (6 luồng × 40 account) → Kaggle trả 429 rồi **404 cho mọi
  status**, kể cả kernel đang chạy và các collector nền. Không quét hàng loạt; dùng ledger exact ref đang mở của từng job và chỉ hỏi
  status những ref đó. Khi status 404 hàng loạt, coi là `QUERY_ERROR`, dừng query và chờ hồi phục trước khi push (hồi sau ~25 phút).
- 05/12 `cpu-slots.py`/`dt-account-slots.py` dựa vào `kernels list --mine`, có lúc thiếu kernel đang chạy
  (`outlookcheck/bittern-colonnade/1` RUNNING mà listing báo 0 GPU). Ledger dự án ghi ref không kèm version, rải nhiều file.
  Sửa: **kernel registry** của skill kaggle-push ghi mọi push qua guard (exact ref, accelerator, project); `slots --refresh`
  chỉ hỏi ref đang mở, 1 lần/giây; account chưa `backfill` hiện `NO_BACKFILL`.

- 05/12: inventory GPU cần tách CPU đã xác minh khỏi lượt batch GPU. Quota dương và một lần đọc slot chỉ tạo ứng viên. Lượt 17:13 mất xác nhận khi đọc lại, giữ plan chờ và không ghi receipt. Lượt hẹp 17:17 xác minh lại slot/count và input rồi ghi từng exact version.


- 05/12 `release-states.py --history-only`: nếu tar nhỏ hơn một part, basename asset trùng file tar trong staging.
  Upload đã xác minh nhưng bước cleanup xóa tar qua biến tạm rồi xóa lần nữa, gây `FileNotFoundError` trước receipt.
  Dùng thẳng tar khi đường dẫn trùng và cleanup một lần. Retry đối chiếu asset live và phục hồi receipt, tránh upload lại.
- 05/12 probe CPU 5k restore checkpoint và cache rồi lỗi `NameError: SCENARIO`. Builder GPU thay placeholder trước khi notebook CPU
  chèn lại tên biến. `compile()` vẫn pass vì lỗi ở runtime. Chạy cell đã render tới lệnh subprocess bằng fixture trước push.
  Listing `ERROR` có thể trả 0 file dù worker log còn traceback. Kéo log và kiểm cặp receipt/CM trước khi đánh dấu đã collect.
  [Skill CPU eval](../../.agents/skills/federated-cpu-evaluation/SKILL.md).
- 05/12 collector chạy lại DAGSNet 04/12 kiểm state bằng `kaggle kernels files` (chỉ trang đầu, ~50 CM chiếm hết) → ghi `NO_STATE` cho cả 3 run dù output có `state.pt`/`state_rank1.pt` R50, và bước backup lọc `LISTED_BANK` nên báo `STATE_BACKED_UP` mà không upload gì. Kiểm state bằng `pull_kernel_output.py --pattern` (đi hết các trang) và chỉ báo đã backup khi có receipt Release theo từng file. Timeout pull phải theo kích thước: state DAGSNet ~5 GB/shard, ~3 MB/s → `timeout 1800` cắt giữa chừng (`.part` nối được).
- 05/12 count FLOP mixed case1 trên Kaggle: mỗi job `run_queue.py` có `timeout 5400` cứng; DT case1 một round ~3.900 s nên 4 arm DT case1 + NC case3 không xong và kernel chạm giới hạn 12 h. Job baseline vẫn ghi `status: done` trước khi bị cắt (đủ r1/r2). Ước giờ/job trước khi xếp nhiều job vào một GPU; timeout giờ là `COUNT_TIMEOUT` (`build_kaggle_count.py --job-timeout`).
- 05/12 `auto-waves.py` `slugs(n)` cần n slug mà mỗi từ chỉ dùng một lần (24 từ) → treo im lặng khi > 24 account đủ quota (sau reset tuần). Giới hạn account mỗi wave.
- 04/12 lặp lại lỗi 27/11: collector DT (`../mobihet/runs/gen-full/watch.py`) vẫn loại `state*.pt` vì skill dặn "giữ state trên Kaggle, pull khi cần". Khi 5 account chết, mất checkpoint của 14 ô baseline 5k và 8 ô DT dù metric đã PASS. **Owner 04/12: collect phải lấy cả checkpoint** (state cuối + config, bỏ lịch sử `models/` và compile cache), rồi backup ngay; chỉ xóa local khi có receipt Release. Đã sửa skill `kaggle-training-notebook` (bước 7, `pull-outputs.md`, `multi-account.md`) và `PATTERN` của `watch.py`.
- 04/12: Kaggle `SaveKernel` trả **400 Bad Request** khi notebook ~3,3 MB (nhúng ~250 shard CM để nối). Không tạo kernel. Notebook nối chỉ mang danh sách shard thiếu (~0,24 MB). `kernels list --search <slug>` có thể trả dòng ẩn `[Private Notebook]` không có ref; chỉ coi slug đã tồn tại khi có đúng `owner/slug`.
- 04/12: refresh token của chuchuotdaubep, dinhan20t, khunglongtrex, telannass, yellowbalm **DEAD** (`kaggle_account.py health`). Owner 04/12: bỏ hẳn 5 account này (mất quyền truy cập). Chạy `health` trước khi phân account cho wave.
- 03/12 eval client toàn test 5k. Cache test FP16 và số dòng train theo client một lần mỗi host. Mở mmap chung cho các
  shard model, rồi giữ test trên thiết bị khi HBM đủ. Đo riêng thời gian mở mapping, quét cả mảng, chuyển HBM và suy luận.
  [Biên nhận và quy trình](../../eval_client/README.md).
- 03/12 image Kaggle 2×T4 đã cấp đủ GPU nhưng thiếu lệnh `zstd`. Notebook eval dừng ở bước khôi phục pack Release.
  Khôi phục bằng Python `zstandard`, cài riêng gói đã pin khi image thiếu. Kiểm hàm giải nén từ notebook sinh ra trên
  archive có checksum, với PATH không có `zstd`. [Log kernel](../../runs/client-full-eval-dec03/kaggle-gpu-output-s41/fennel-bellcourt.log).

- 29/11 GitHub Releases: asset đang upload có thể hiện `starter` với kích thước đích. Chỉ ghi biên nhận khi API trả
  `uploaded` và SHA-256 khớp bản đóng gói. Kiểm thêm đường khôi phục bằng tải lại mẫu từ release.
- 30/11 GitHub Releases: notebook lịch sử `fl2-tinyproto-r3.ipynb` trong DVC chứa credential W&B nhúng.
  Bản công khai đã che khóa cần MD5 mới và ánh xạ trong manifest, để khôi phục đúng đường dẫn notebook.
  Sau reboot, đối chiếu biên nhận với GitHub trước khi nối. Job local có thể giữ trạng thái `running` cũ dù tiến trình đã dừng.
- 30/11 OneDrive tải xa có thể nghẽn trên một TCP connection dù Wi-Fi link nhanh. Benchmark cùng byte và
  SHA-256 giữa các mức range song song trước khi tăng worker. [Số đo](backup.md#github-releases-5k--29112026).

- 27/11: khi Kaggle hủy giữa phiên, mốc metric đã audit có thể mới hơn mốc checkpoint. CNN-BiGRU A4 s42 audit R23 nhưng cả hai shard full state ở R20. Đọc round và đối chiếu config trong từng shard, rồi dựng prefix lịch sử tới round checkpoint trước khi nối.

- 27/11 mất account Kaggle kéo theo mất checkpoint. Collector ablation cố ý bỏ `state*.pt` và `models/` khi pull, còn backup DVC chạy theo đợt. Vì vậy 25 ô MobiHet/ablation đã audit PASS mất checkpoint, nằm trên 15 account không còn truy cập. Trong đó 11 account bị gỡ ngày 25/11, `bestyorn` và `sampanh` không có credential, `nocknnock` và `shippertocdo` mất quyền ngày 27/11. Kết quả vẫn còn vì CM và metrics đã pull. Sau mỗi audit PASS, pull checkpoint và đẩy DVC ngay, đừng đợi đợt backup sau. Dùng `checkpoint-backup-20261125/inventory.py` rồi `direct-backup.py`.
- 27/11 trước khi tin `runs/round-metrics/index.json` để biết phủ checkpoint, đối chiếu với `experiments/*/results.csv`. Index vẫn ghi `mobihet_l4` (L4 có LA, đã loại) và trỏ checkpoint `runs/mixed-l4/` đã xóa. Pointer DVC còn có thể chỉ chứa metrics, không có `.pt` (`runs/pulls/fl2-{fedavg,fedprox,fedproto}.dvc`). Vì vậy phải liệt kê `.pt` trong manifest `.dir`, đừng chỉ dựa vào việc pointer tồn tại.

- 25/11 DVC OneDrive: upload rclone bị ngắt để lại object 0 byte dưới tên MD5 hợp lệ. Kiểm kích thước toàn bộ object theo manifest và index gốc, kể cả bundle đã có receipt. Xác minh MD5 bản gốc trước khi chuyển object lỗi vào quarantine. Đọc lại object đã phục hồi từ cloud và so MD5.
- 26/11 OneDrive trả `activityLimitReached` với `Retry-After` tới 55 giây. Tái dùng snapshot kích thước và kiểm trực tiếp các object vừa ghi. Giãn nhịp khi Graph giới hạn truy cập, tránh chạy lại listing đệ quy giữa các đợt ghi cùng kho.
- 26/11 kiểm checksum OneDrive: rclone 1.60 ở máy trả SHA1 trống. Bản 1.76 chạy riêng so QuickXor local với `lsjson --stat --hash` trên OneDrive. Dùng đường dẫn đã resolve khi `hashsum` gặp file staging qua symlink. [Rclone OneDrive](https://rclone.org/onedrive/)
- 25/11 backup checkpoint: size từ `kernels files` có thể là của mô tả file (~900 B), đồng thời mất đường dẫn run.
  Lấy đường dẫn qua output listing với exact version, đo byte từ `Content-Range` hoặc `Content-Length` của URL output trước khi chọn dung lượng.
  Không lưu signed URL vào biên bản. Giữ checkpoint dưới thư mục run có version riêng.
- 25/11: controller có thể báo job collector đã khởi động trước khi worker ghi PID. Kiểm PID collector sống trước khi mở waiter.
  Waiter thoát 3 với `WATCHER_NOT_RUNNING` ở bước này là lỗi thứ tự startup. Kiểm collector, receipt và số dòng ack trước khi mở lại waiter.
- 22/11 collector nền. Một bản duy nhất (`flock`), lọc trùng ref, khóa theo exact version: chống pull hai lần vào cùng thư mục. Chờ tiến trình con bằng `pgrep -P <pid>`; `pgrep -f "a|b"` trong `until` khớp chính dòng lệnh shell đó nên treo mãi. Phiên dừng dưới đích hoặc pilot → sự kiện `handoff.jsonl`, phiên agent chờ bằng background task đọc file local (không polling Kaggle/model). Ack theo số dòng đã xử lý, không theo độ dài file lúc ack.
- 20/11 Kaggle API có ConnectTimeout xen kẽ. Đường `www.kaggle.com/api/v1` theo từng tiến trình xác minh được roster, pull và push. Khi SaveKernel trả 400 với notebook nhúng 1,19 MB, kiểm slug chưa tồn tại rồi đóng gói source BERT gọn hơn. Phản hồi lần hai lên v1.

- 20/11 `pkill -f "<chuỗi>"` trong cùng lệnh bash có chuỗi đó ⇒ khớp chính shell, giết lệnh (exit 144), phần sau không chạy.
  Dùng `pgrep -f` + kill PID cụ thể, hoặc lệnh riêng. `kaggle kernels list -m` có thể trả rỗng dù account có kernel RUNNING:
  kiểm slot bằng status từng ref đã biết; push trả "Maximum batch GPU session count of 2" là bằng chứng chắc nhất.
- 20/11 builder đếm FLOP Kaggle clone GitHub tại SHA đã push; code chưa push ⇒ `build_kaggle_count.py --embed` (nhúng source
  worktree, sha256 kiểm trong notebook). Panel nhỏ: compile gate `G = group_rows/64` client > số xe nhóm ⇒ đệm client rỗng ⇒
  BN NaN ⇒ gate FAIL giả; gate dùng `G = min(4, K_nhóm)`.

- 19/11 terminal resume: `ERROR`/`CANCEL_ACKNOWLEDGED` không tự chứng minh có checkpoint dùng được.
  Chỉ resume khi tải được marker + checkpoint + history liên tục và fingerprint khớp; nếu child terminal
  thiếu artifact, quay về parent `COMPLETE` gần nhất có committed round, không suy round từ tên slug.

- 19/11 checkpoint transfer: multi-GB GET can fail midstream with ChunkedEncodingError. Resume notebook now uses existing fetch helper, .part + validated Content-Range and bounded retries; a server ignoring Range restarts the partial instead of appending. Tested both interrupted206 continuation and ignored-Range200 cases. Never print signed URLs on retry.

- 19/11 quota admission: a fixed1.1h minimum left usable short quotas idle. Match each continuation to persisted t_train+t_eval with startup/save margins; check remaining time after restore/cache. Running does not prove progress, especially cold compile on sub-hour sessions. Do not change model/round horizon to fit quota.
- 21/11. Dùng lại cache v4 NPY khi exact ref, manifest và mọi file qua SHA-256. Centralized resume so toàn bộ `config.data`, gồm hai metadata gốc ngoài 10 NPY. Listing API xác nhận quyền đọc output. Notebook kiểm mount thực và fingerprint trước train. Đo riêng thời gian mount, kiểm SHA và round đầu khi tính budget.

- 17/11 mixed diagnostic: Kaggle nhận notebook nhưng bỏ `kernel_sources` trỏ tới
  production ERROR (cả ref thường và ref/version); SDK trả invalid_kernel_sources
  dù notebook vẫn RUNNING/QUEUED. Phải kiểm phản hồi + metadata nguồn, không suy
  push thất bại nghĩa là không tạo session. Chuyển checkpoint bằng URL output
  tạm thời exact-version; notebook private, URL chỉ nằm trong runs/notebooks ignored.

- 15/11/2026 — Kaggle quota30h và push accepted không chứng minh account được cấp GPU. `iamabighotdog`
  nhận0 GPU ở4 notebook độc lập, chết đúng gate `torch.cuda.device_count()==2`. Sau owner phone-verify,
  probe private xác nhận đúng2 TeslaT4 capability7.5; mới mở khóa và retry version2 cùng scientific slug.
  Luôn giữ gate2×T4; không sửa model hoặc bỏ assert để tận dụng CPU.
- 14/11/2026 — Kaggle output > một trang phải kéo bằng `pull_kernel_output.py`; CLI một trang từng làm FD-IDS s42
  trông như chỉ có26 CM dù remote đủ50. Helper version-pinned kéo117/117 file,0 missing.
- 14/11/2026 — COMPLETE/ERROR có thể còn giữ batch-GPU slot; `kernels push` vẫn trả maximum2 sessions. Không coi
  status terminal là slot đã nhả; retry sau, không tạo slug né giới hạn.

> Kế thừa từ repo `mobihet` / `mobihet-features` (29/10/2026): mục lịch sử là bằng chứng của các run cũ, không phải trạng thái repo này.

Đọc cùng [LESSONS kỹ thuật](../../LESSONS.md) sau [CONTEXT](../../CONTEXT.md). Lỗi kernel cụ thể (triệu chứng → cách tránh) ở
[sổ lỗi kernel](notebook-errors.md); quy trình account/quota ở [kaggle](kaggle.md), Git/DVC ở [backup (repo mobihet-features)](https://github.com/odixe06/mobihet-features/blob/main/docs/operations/backup.md).
Bài học ở đây là quy tắc rút ra khi chạy thí nghiệm và hạ tầng; bài học về phương pháp/train/đánh giá ghi ở LESSONS.

## Thiết lập host

- 14/11 Windows: `kaggle_account.py` import `fcntl` ngay khi khởi động làm cả lệnh chỉ đọc `list/quota` chết trước API.
  Dùng `fcntl.flock` trên Unix, `msvcrt.locking` một byte trên Windows; không bỏ khóa hoặc dùng credential global song song.

- 26/10: nhận diện máy từ cả OS nền và desktop session: `/etc/os-release` báo Ubuntu nhưng
  session là Lubuntu/LXQt. RAM vật lý và swap phải đo riêng; không kế thừa hạn mức WSL cũ.
  Số đo và đường dẫn hiện tại chỉ giữ tại [local-env](../../knowledge/local-env.md).
- 25/10: lỗi DNS/NVIDIA-SMI trong sandbox không chứng minh mạng hoặc driver host hỏng. Đối chiếu terminal
  host với quyền phiên; sau khi owner bật quyền, Git clone và CUDA hoạt động.
- Đích OneDrive hiện là rclone mount. Kiểm mount trước push để tránh ghi nhầm thư mục local bên dưới;
  kiểm cloud bằng rclone độc lập với VFS cache. [Remote và bằng chứng (repo mobihet-features)](https://github.com/odixe06/mobihet-features/blob/main/docs/operations/backup.md).

- 13/12: quota REST GitHub (5.000 call/giờ) dùng chung mọi tiến trình `gh` của user. Tải hàng loạt manifest bằng `gh release download`
  đã đốt hết quota và làm job Zenodo mirror (tải asset draft qua `gh api`) lỗi 403. Khi job dài đang dùng `gh api`, tải asset release
  public qua `https://github.com/<repo>/releases/download/<tag>/<name>` (không tính quota REST) và mọi bước tải phải retry chờ reset.
- 13/12: Zenodo giới hạn **50e9 byte** (≈46,57 GiB) mỗi record, không phải 50 GiB; PUT vượt → `400 BAD REQUEST`. Chia record ≤ 46 GiB.
- 13/12: sau reboot, record `codex-long-jobs` của job chết vẫn ghi `status=running`. Đối soát bằng
  `identity_alive` của supervisor/worker/child rồi chốt trạng thái (script mẫu: marker trong log → succeeded, có cancel → cancelled, còn lại failed).

## Kaggle, notebook và đường pipeline

- 05/12 eval CPU production 5k. Bộ lọc cell init bỏ `assert torch.cuda.device_count` nhưng sót `assert all(torch.cuda.get_device_capability(...))`.
  CPU worker lỗi trước restore. Chạy thật cell init với `CUDA_VISIBLE_DEVICES=''` cho từng builder, rồi audit một CM ở exact ref trên Kaggle trước wave.
  Nếu đọc inventory/status trả 401 hoặc 404 trên tuyến mặc định, kiểm qua tuyến `www` có timeout bằng cùng account và exact ref đã biết.
- 05/12 relay 5k. Kiểm lại session GPU sau cooldown cùng account. Inventory có thể thiếu một kernel đang chờ, nên tính cả session `QUEUED`
  và gộp các ref đang hoạt động từ hai tuyến đọc khi cả hai trả kết quả. Khi Kaggle từ chối do hết slot, kiểm slug rồi lưu intent cũ.
  Dispatcher tiếp tục kiểm các relay độc lập trong lúc chờ đối chiếu push chưa rõ.
- 05/12 relay checkpoint eval qua GitHub Release có thể đứt giữa asset dù đã nhận HTTP 200. Khi streaming, tiếp tục bằng HTTP Range
  từ byte cuối đã nhận, xác minh `206`/`Content-Range`, rồi kiểm SHA-256 toàn part và từng state trước eval. Kernel DAGSNet NB s42
  `annhtnt/client-cpu-b60cfe75fa/1` lỗi ở restore, exact output không có CM. Chỉ retry phạm vi thiếu sau khi xác nhận artifact.

- 14/11 Kaggle image có package top-level `tests` sẵn; thư mục `tests/` local không có `__init__.py` có thể bị che khi gọi
  `python -m tests.x`. Chạy file `python tests/x.py` với `PYTHONPATH` trỏ source root, hoặc biến local thành package rõ ràng.
  Probe TabM v1 chết trước train vì lỗi import này; v2 chỉ sửa launcher test.

- 31/10 RelKD val v1: `state_rank1.pt` cố ý chỉ giữ round/method_state/RNG; metadata chung `method/cfg/hp/gen` chỉ ở
  rank0 `state.pt`. Smoke checker không được assert `state["method"]` trên mọi rank. V1 đã train+resume smoke r1–2 khỏe rồi ERROR
  ở checker này; sửa assertion rank-aware, không đổi model/gate/data và repush cùng slug.

- 31/10 P0 eval-only: cùng checkpoint nhưng eager và compiled eval lệch vài dự đoán (accuracy ~1,2e-6, macro-F1 ~4,6e-6),
  làm percentile p10 client lệch ~5e-4. Assertion tái lập không dùng tolerance 1e-12 qua backend; khóa tolerance theo metric.
  Kernel ERROR sau khi đã ghi CM/JSON vẫn có thể audit artifact hợp lệ; không rerun chỉ để đổi nhãn terminal.

- 30/10: owner tắt W&B cho MobiHet mới. `gen_notebook.py --no-wandb` bỏ login cell và cờ `--wandb`;
  không cần nhúng key. CLI2.2.4 stream log có hậu tố `/version` trả404, cùng slug không version đọc được live log;
  vẫn giữ version cụ thể khi status/pull. Xác nhận version đang chạy trước khi diễn giải stream latest.

- **20/10 final startup crash:** test `--smoke --final` vẫn đọc pilot fixture, không chứng minh đường production final-only.
  Gaussian legacy còn hash cứng pilot manifest ⇒ r24 zc/zi crash trước round1. Test bắt buộc: không tồn tại pilot,
  Gaussian đọc final manifest; đối chiếu context pilot với legacy. Notebook phải lan truyền exit code subprocess,
  không biến `rc=1, epochs=0` thành Kaggle COMPLETE. Source đã push giữ nguyên; sửa ở tag mới.
- **20/10 upload source:** `datasets create` có thể exit1/JSON parse error dù server đã tạo dataset ready.
  Đọc status, verify manifest names/sizes trước retry; không upload/push trùng từ exit code đơn lẻ.
- **Sửa 20/10: CLI hiện tại đọc được log live bằng `kaggle kernels logs <owner/slug> --follow` (SSE).** Đã đọc W&B auth và
  `Prepared real pilot … old cut: 0` khi r24 vẫn RUNNING; lệnh không `--follow` có thể vẫn rỗng. Dùng account-scoped, đọc có timeout;
  exit 124 do hết thời gian đọc không phải kernel ERROR. Các ghi chú cũ "chỉ có W&B khi đang chạy" không còn đúng ở môi trường này.
  [Bằng chứng startup](https://github.com/odixe06/mobihet/blob/main/docs/archive/operations/final-r24-2026-10-20/final-startup-2026-10-20.json). Log/status chưa thay terminal artifact audit.
- Fixture được fingerprint phải chính là fixture driver đọc. `--final` trước 20/10 chọn dữ liệu final ở Run nhưng main hash pilot; chưa có run final production. Dùng chung `fixture_path`, và evaluator từ chối manifest khác training. Smoke dùng pilot không phát hiện được sai đường dẫn production.
- Exact-resume fixture phải cover state của cả local/control và FL arm. CrossClientRank pooled replay PASS
  đã bỏ sót CE empty-byte state, khiến production verifier dừng dù r3 hợp lệ;
  [repro và recovery](notebook-errors.md) giữ nguyên weights/source, không cần SGD lại.

- **29/10: `kaggle datasets files` trả tối đa 200 file/trang**, kể cả với `--page-size 1000`, và in dòng `Next Page Token = …` lẫn vào đầu ra
  `--csv`. Đối chiếu dataset nhiều file phải lặp `--page-token` tới khi hết token, rồi so tập tên với thư mục local (v3: 823/823).

## Collect, poll và máy local

- 15/11 GitHub Actions dispatcher: Kaggle SDK2.2.4/0.1.37 `kernels_list_with_response`
  có thể trả `enable_gpu=False`/`current_version_number=0` mặc định dù kernel GPU/version1 thật.
  Không dùng các field listing này để suy slot trống hoặc version parent; lấy metadata kernel cho version.
  `next_page_token` rỗng vẫn có trang2 khi trang1 đủ100: phải hỗ trợ `page=2` và chặn trang lặp.
  Status404 của draft phải đối chiếu metadata (version0), không coi mọi404 là không có job.
  Query status hàng loạt gây429: throttle và cache terminal theo ref/last_run_time, không retry push mù.
  GitHub runner sạch cần khai báo `six` cho stack Kaggle này; local cài sẵn che mất dependency thiếu.
  Phản hồi `save_kernel` không đủ để xác nhận identity/version: đã gặp job version1 QUEUED/RUNNING
  nhưng gate dựa ref/URL/version response báo review giả. Khi không có explicit error/invalid inputs,
  đọc lại kernel thật, so toàn bộ cell source, private/GPU và current_version_number; chỉ khi khớp mới ghi success.
  Draft status404 + metadata current_version0 không phải batch session; không để draft GPU cũ khóa account mãi.

- 14/11 Windows: đọc notebook UTF-8 bằng `Path.read_text()` mặc định có thể thành mojibake trong docstring, tạo source mismatch giả dù manifest/hash remote đúng. Dùng `encoding="utf-8"` khi đọc notebook/source để audit; không normalize hoặc sửa bytes artifact để ép khớp. Đã gặp khi audit CNN-BiGRU version1.

- 13/11/2026 Windows CPU test centralized gặp `WinError 5` khi rename thư mục epoch vừa ghi, kể cả ngoài sandbox. Retry có giới hạn 2 giây cho `PermissionError` trên Windows giữ thao tác commit nguyên tử và giúp 8 test hoàn tất, gồm resume. Lỗi cleanup memmap trong traceback là hậu quả của exception còn giữ tensor. Linux vẫn raise ngay. [Runner](../../scripts/run_central_backbones.py).

- Máy local ngủ (WSL) làm poll nền dừng, Kaggle vẫn chạy. Sau khi thức đừng để watcher mở collector cho mọi session cùng
  lúc (mỗi audit đỉnh ~4 GB): chia nhóm session rời nhau cho 2–4 tiến trình `collect_fd.py --only`, pull ~20 s/session.
- Collector có thể thoát 0 mà chưa pull nếu thiếu `PUSHED`. Kiểm `AUDITED.json` và completion cụ thể; chỉ dựng lại marker sau khi
  xác nhận đúng kernel từ status account-scoped, rồi vẫn đối chiếu executed source trước audit (ya-v2, 20/10).
- **Không tạm dừng (SIGSTOP) tiến trình pull; giới hạn audit song song theo RAM còn trống.** 22/10: dừng pull để ưu tiên kernel khác làm đứt
  stream (`ChunkedEncodingError`); cùng lúc audit lớn (~2,6–4 GB mỗi audit 100 client) với tác vụ khác của owner đẩy RAM trống còn ~600 MiB
  và bộ canh RAM dừng hai collector. Ưu tiên bằng thứ tự hàng đợi, tối đa 2 audit cùng lúc trên máy 10 GB; pull nối tiếp được từ `.part`.

## Git, DVC và lưu trữ cloud

- SHA của `.git/index` khác chưa có nghĩa nội dung staged đổi. Kiểm staged tree và HEAD riêng; ghi cả byte identity và content identity,
  không khôi phục index chỉ để ép SHA trùng snapshot cũ (20/10).
- 30/10: resume state của phương pháp per-client phải ghi **theo rank** (mỗi rank giữ bank client riêng); bản cũ chỉ rank 0 ghi ⇒
  resume sai lặng lẽ. Bank W = 1 ≈ 4,2 GB/rank, ghi atomic giữ 2 bản ⇒ vượt ~20 GB `/kaggle/working`: chỉ ghi khi dừng budget,
  xóa bản copy vào sau khi nạp. Quyết định dừng budget phải đồng thuận giữa các rank (all_reduce), không thì treo collective.
- 30/10: owner cấm trailer `Co-Authored-By:` trong commit (skill repo-backup); quy tắc này thắng reminder attribution của harness.
  Commit trước 30/10 ~02:00 còn trailer này — không sửa lịch sử (force-push đã bị từ chối).
- 30/10: `gen_notebook.py` chép `--set` thô vào literal Python `"..."` rồi shell, `run_fl.py` đọc bằng `json.loads` ⇒ giá trị chuỗi
  cần `--set "k='\\\"v\\\"'"`. Luôn `ast.parse` mọi cell + `shlex.split` lệnh trước khi push (bản đầu fl2-canperfl lỗi cú pháp).
- 30/10: method giữ tensor per-client trên host (APFed θ pinned ~4 GB/rank) không được tạo bản tạm cùng cỡ trong `state()`
  (`1 − θ` fp32): 2 rank × (θ + bank copy + tạm) vượt 30 GB RAM Kaggle ⇒ SIGKILL ở lần ghi state cuối, sau khi train xong. Tính theo khối.
- 30/10: mạng tới `api.kaggle.com` chập chờn (ConnectTimeout lúc listing) ⇒ status trả rỗng / pull fail ngẫu nhiên: thử lại, đừng đọc
  status rỗng là lỗi kernel. Pull nhiều kernel song song (mỗi kernel một tiến trình, `-j 16`) nhanh hơn chuỗi tuần tự.
- 30/10: resume notebook cũ dùng `shutil.copy` cho mọi mục nên lỗi khi có thư mục `models/`. NILM session 2 đã sửa **trong notebook**:
  unique parent, kiểm state r36 cả hai rank trước decode, `copytree(..., copy_function=copyfile)` cho thư mục và `copyfile` cho file;
  giữ source train `903ac42`. Generator resume chung chưa sửa; không tái sinh notebook nối mà bỏ mất preflight này.
- 30/10: chạy source local chưa push Git bằng `gen_notebook.py --overlay methods/<file>.py`: clone base SHA bất biến, decode byte nhúng,
  kiểm SHA256, ghi `provenance/source_manifest.json` và source vào output. Audit phải kiểm **base + overlay**, không chỉ Git HEAD.
- 30/10: Notion connector đã tạo page + upload PDF local được. `replace_content` cần `new_str`, không phải `content`;
  giữ `<page url="...">` của mọi page con. Đọc lại kiểm bảng liên tục + 10 metric + PDF, xem [quy trình](../../archive/docs/cleanup-20261204/operations/notion-results.md).
- 26/11: Kaggle CLI `kernels list --mine --csv` có thể exit 0 và in đúng `Not found` khi tài khoản chưa có kernel. Dispatcher chỉ coi đây là danh sách rỗng sau khi chạy dưới credential đã xác minh và ledger không có phiên đã nhận của owner. Lỗi API hoặc stdout rỗng vẫn là unknown.

# 16/11/2026 — ledger/push aligned-v2

- Parent private thiếu quota không có nghĩa phải đợi reset. Có thể chạy trên account khác của owner bằng
  cách tải output từ phiên parent cố định qua signed URLs trong notebook private; không nhúng API token.
  Kiểm GET (HEAD có thể404), byte count, ghi atomic, lưu SHA256 receipt, xác minh source hashes và cả2rank
  checkpoint đúng round/method/seed trước train. URLs có hạn: giữ trong runs/notebooks gitignored,
  không log URL hoặc raw exception chứa URL. Chỉ được gọi transfer PASS khi worker đã xác nhận restore.

- Không chạy hai launcher cùng ghi một JSON ledger song song: remote push đều thành công nhưng tiến trình ghi sau có thể
  làm mất entry của tiến trình kia. Chạy tuần tự hoặc dùng lock/append atomic; luôn đối chiếu biên nhận remote.
- Inventory cũ không được quyết định retry: entry `submitted` mới hơn mtime inventory phải chặn local để tránh tạo version
  trùng trước lần refresh tiếp theo.
- MLP + V2X-HtFL không qua smoke telemetry ở cả seed 41/42/43: `skipped_frac` r1 khoảng 39,7–40,8%,
  r2 khoảng 16,3–23,3%, vượt gate 1%. Đây là lỗi số học có lặp lại, không phải lỗi slot; không retry nguyên trạng.

## 20/11/2026 — gộp repo, centralized, compute

- Builder notebook nhúng **danh sách file cố định** (`build_central_backbones.py`): `core/central_backbones.py` đã chuyển sang
  `from core.tabm import TabM` nhưng danh sách không có `core/tabm.py` ⇒ 11 phiên version 1 ERROR ở cell test (mất vài phút quota mỗi
  account). Builder giờ dựng snapshot vào thư mục tạm và chạy test của nó trước khi ghi notebook; builder nhúng source khác cần guard tương tự.
- Khi chọn account cho phiên nối, kiểm quota và slot GPU riêng. Account có quota cao vẫn có thể hết slot vì job khác.
- Script Python đặt trong thư mục có `queue.py` (vd `runs/total-compute-20261119/`): thư mục script là `sys.path[0]` ⇒ `from queue import
  Queue` của stdlib (torch.fx) lấy nhầm file ⇒ ImportError. Bỏ thư mục đó khỏi `sys.path` trước khi import torch, nạp queue.py bằng importlib.
- Account Kaggle quota thấp: đặt `--max-hours` < quota live để runner dừng sạch ở biên epoch (nối tiếp được) thay vì bị Kaggle cắt.
- Test CPU một tiến trình không lộ lỗi chỉ có ở DDP 2 rank: `sae-ce` (decoder không vào loss CE) ⇒ DDP "parameters that were not used";
  `config.json` rank 0 đang ghi thì rank 1 đọc rỗng (JSONDecodeError, race có sẵn). Runner nhiều rank cần test `torchrun --nproc_per_node=2
  --cpu` (gloo) trên fixture trước khi push (`test_two_rank_ddp`).
- Dùng exact ref và version trong inventory để nối marker hoặc CM từ backup với results.csv. Một số lượt rerun dùng cấu hình khác dù
  trùng backbone, method và seed. Marker cuối có thể giữ đủ 10 metric. Ghi mức kiểm chứng marker hoặc CM vào cột `status`.
- Khi dời checkout sang ORICO exFAT, đo riêng kích thước logic của cache DVC và artifact. Hardlink trên SSD có thể làm
  `du` báo cache nhỏ khi đo chung hai cây. Giữ metadata và symlink trên SSD, kiểm SHA-256 bản dữ liệu trên ORICO trước khi bỏ bản trùng.
- 24/11: `setsid cmd & echo $! > pid` ghi PID của `setsid` cũ, không phải tiến trình sống khi setsid phải fork. Đọc PID thật bằng
  `ps -eo pid,args | grep "[s]lot_queue.py"` (mẫu `[x]` để không khớp chính lệnh grep; `pgrep -f "<chuỗi>"` khớp cả lệnh shell chứa chuỗi đó).
- 24/11: hàng đợi push gặp "Maximum batch GPU session count of 2 reached" dù batch chỉ có 1 kernel trên account (session khác không thấy
  qua listing). Lời từ chối rõ không tạo kernel: giữ notebook chờ, thử lại lượt sau (`runs/ablation-mh/slot_queue.py`). Chỉ dừng owner khi
  reply không rõ. Dừng hàng đợi chỉ lúc không có `push.sh`/`guarded_cli.py` con, và sửa state sau khi tiến trình đã dừng (nó ghi đè file).
- 24/11: repo cấu hình hook Git LFS nhưng máy không có `git-lfs` ⇒ `git push` bị hook pre-push chặn dù commit không có file LFS.

- **27/11/2026 — `.claude/skills` của repo này là symlink tới `.agents/skills`; ở repo 10k thì là hai thư mục riêng.** Một vòng sync
  kiểu `rm -rf <đích>; cp -r <nguồn> <đích>` đã xóa chính skill nguồn vì đích và nguồn trùng nhau. Trước khi sync, so `realpath` của nguồn
  và đích, và chỉ copy vào đích chưa tồn tại hoặc dùng `diff`/`cp` từng file, không `rm` đích.
- **27/11/2026 — account mới có quota 30 h vẫn có thể không có GPU.** 6/20 account nhận kernel với 0 hoặc 1 GPU, assert 2×T4 lỗi sau 20 s.
  Trước khi giao run dài, cần một kernel đã qua assert trên account đó, hoặc probe một cell in `torch.cuda.device_count()` (tốn khoảng 20 s).
- **27/11/2026 — MobiHet seed 42 (slug cũ `*-abl-a3-s42`) chạy 2 phiên: phiên 1 dừng ở R2 (`--stop-after 2`), phiên 2 là `-h2` cùng owner.** Khi chạy lại trên owner
  khác, phải đổi parent trong `kernel_sources` và trong manifest nhúng trong notebook. Audit hiện hành đã bỏ arm `a3`: dùng worktree
  `803a84f^` để audit.
- **28/11/2026 — `watch_collect.py` (ablation-mh) gọi thẳng `scripts/audit_ablation.py --record`, không qua `collect.sh`.**
  Muốn đổi cách ghi của collector đang chạy thì sửa `audit_ablation.py` (được nạp lại mỗi lần collect); sửa `collect.sh` không có tác dụng.
  Collector giữ state trong RAM và ghi đè `watch-collect.json` mỗi vòng: sửa state bằng tay chỉ khi collector đã dừng.
- **28/11/2026 — `rerun_dispatch.py` chỉ nối parent có `audit == PASS`; collector ablation-mh ghi run dừng trước R50 là `NEEDS_CONTINUATION`.**
  Phiên nối mixed phải build tay (`scripts/build_mixed_l4.py --session N+1 --parent … --npy-cache …`) và push bằng `push.sh` sau ≥ 15 phút.
- **28/11/2026 — `handoff.ack` là con trỏ số dòng của `handoff.jsonl`, không phải log.** Chỉ đổi bằng `wait_handoff.py --ack N`.
- **28/11/2026 — tiến trình chạy làm background task của phiên agent sẽ chết khi phiên dừng.** Collector/loop cần sống qua phiên phải chạy
  `setsid nohup … &`; kiểm `ps` trước khi bật để không chạy trùng (mỗi collector giữ flock riêng).
- **28/11/2026 — worker 10k (`kaggle_mixed_10k.py run`) giữ `worker.lock` độc quyền:** collect-loop và worker không chạy song song; một loop
  (`runs/mixed-10k/mobihet-20261128/loop.sh`) chạy tuần tự collect → auto-continue → dispatch. Builder 10k từ chối phiên nối khi `source_hashes`
  khác parent, nên không sửa `core/`, `methods/`, `scripts/run_mixed_fl.py`, `compute/src/` khi còn run cần nối.
- **28/11/2026 — `dvc add --to-remote` vào mount rclone OneDrive (`--vfs-cache-mode=full`) giữ mọi object chưa upload trong
  `~/.cache/rclone/vfs/onedrive` trên SSD.** `--vfs-cache-max-size=10G` chỉ dọn file đã upload; backup 5k ghi nhanh hơn tốc độ upload,
  cache lên 54 GiB, ổ gốc còn 16 GB và `backup.py` báo `DVC_BLOCKED RuntimeError` (check_space ROOT). Theo dõi `du ~/.cache/rclone`
  khi backup lớn; tạm dừng driver (`kill -STOP`, sau đó `kill -CONT`) tới khi cache rút. Không xóa cache này (file chưa lên cloud).
  Phần lớn là file `.tmp` thừa: `dvc_objects` `put_file` chép vào `.<uuid>.tmp` rồi `os.replace`; trên mount này tên `.tmp` xuất hiện lại
  sau khi upload, rclone upload cả hai bản. Kiểm MD5 + kích thước với object `md5/xx/yyyy` rồi mới xóa (owner 28/11 cho phép,
  `upload_watchdog.sh`). Backup lớn về sau: đẩy thẳng bằng `rclone` lên cloud thay cho `dvc add --to-remote` qua mount.
- **28/11/2026 — rclone v1.60.1 (gói distro) upload OneDrive ~0,5 MB/s vì upload multipart liên tục lỗi `Unauthenticated` rồi làm
  lại từ đầu (`journalctl --user -u rclone-onedrive.service`); v1.76.0 (`rclone.org/install.sh`) đạt ~29 MB/s.** Thêm luồng
  song song trên bản cũ không giúp — đừng kết luận băng thông mạng thấp trước khi kiểm log lỗi và phiên bản rclone.
  Sau khi cập nhật binary phải `systemctl --user restart rclone-onedrive.service` (tiến trình mount cũ vẫn chạy bản cũ).
- **28/11/2026 — dọn `.tmp` DVC trên mount rclone phải xét cả cloud, không chỉ cache.** `.tmp` đã upload rời cache vẫn nằm trên OneDrive
  (1.186 file 45 GiB sau một ngày backup). Kiểm không cần tải: `rclone lsjson -R --hash --hash-type QuickXorHash` rồi so (kích thước,
  QuickXorHash) với object chính thức; quota OneDrive (`rclone about`) cập nhật chậm vài phút sau khi xóa.
  **Không coi `.tmp` không trùng là rác:** 22 object chính thức bị 0 byte và `.tmp` là bản đúng duy nhất. Tải `.tmp`, tính MD5 (= tên
  object DVC): object có đủ kích thước → xóa `.tmp`; object rỗng/thiếu → đổi tên `.tmp` thành object.

- **06/12 — Release asset tải song song + quét tar nhiều part.** `gh release download` một luồng ≈ 2,4 MB/s; `scripts/release_fetch.py`
  (16 range HTTP, ghi theo offset) ≈ 13 MB/s, digest khớp. Bundle tách part tên `X.partNNN.tar.zst`: gom part bằng
  `re.sub(r"\.part\d+(?=\.tar)", "", name)` rồi `cat` theo thứ tự trước `zstd` — giải nén từng part riêng báo "unsupported format".
  Pattern `wandb_api_key` trần khớp cả dòng cảnh báo của wandb ("Consider setting the WANDB_API_KEY…"): xem ngữ cảnh (che hex) trước khi kết luận.

- **06/12 — `heron-count-c1b/1` ERROR nhưng số đếm đúng.** Cell verify cuối notebook đếm (build_kaggle_count `--mixed-g1`) tìm
  `<job>.count.json`, queue mixed-g1 ghi `<job>-g1.count.json` → FileNotFoundError sau khi 2 job đã `rc 0`. Trace NB/NC:
  status done, panel 200, panel sha trùng mọi trace mixed-case1 g1, `group_rows 64`, đệm 0,24 %. ERROR của notebook đếm:
  đọc log tới cell lỗi trước khi coi là hỏng. Builder đã sửa (verify nhận cả hậu tố `-g1`); `kestrel-count-c1a/1` (build cũ) sẽ
  ERROR cùng cách — kiểm trace như trên rồi dùng.

- **06/12 — Khôi phục collector eval CPU theo receipt.** `CLIENT_CPU_V3_DONE` xác nhận dispatch xong. Mỗi ref đã push còn cần
  receipt `terminal` từ collector. Đếm exact ref thiếu `terminal` trước khi bật lại; vòng ghép kiểm đủ 5.343 client cho từng ô.

- **06/12 — Reboot làm mất tiến trình local dù trạng thái job cũ còn `running`.** Đối chiếu thời điểm boot, PID và ledger. Khôi phục job thiếu receipt với tên và log mới, giữ lock cũ chống chạy trùng.
- **06/12 — CANPerFL g1 10k phải chờ trace FedAvg cùng backbone.** Collector có thể nhận CANPerFL trước FedAvg. Bỏ hàng đó khỏi báo cáo tạm đến khi có cả hai và giữ cổng đủ 84 dòng.
- **06/12 (cập nhật nguyên nhân gốc 07/12) — Receipt Release cũ giữ tên asset trước đợt rename 04/12.** Hai bank DAGSNet V2X-HtFL s42 và pFedES s42 **không thiếu part trên Release**: toàn bộ 188 asset (gồm 128 part của 30 ref) đã đổi tên sang dạng `5k-<kịch bản>-<method>-s<seed>-r050-state*.partNN` ở `runs/release-rename-dec04/checkpoints-5k-official-client-banks-20261203.csv` và đều `uploaded` đủ byte/SHA-256 trên `checkpoints-5k-official-client-banks-20261203`. Lỗi 404 xảy ra do 60 receipt local ở `runs/client-full-eval-dec03/receipts/` chưa cập nhật tên mới. Đã cập nhật đồng bộ cả 60 file (128 part, đối chiếu live + size + SHA-256). Sau mọi đợt rename asset Release, phải đồng bộ cả thư mục receipt local của các pipeline downstream.
- **07/12 — Hủy kernel QUEUED: API/MCP không hủy được, `kaggle kernels delete` thì được.** `cancel_notebook_session` cần `kernelSessionId`, nhưng không API nào trả id này cho kernel push bằng CLI (`get_notebook_info` chỉ có `kernel_id`). `kaggle_as.py <owner> -- kaggle kernels delete -y <owner>/<slug>` xóa `anduyvo06/amber-creek/1` lúc QUEUED, quota giữ nguyên (12,66h). Sau đó status trả `kernels.get denied`. Ghi `CANCELLED` vào registry để slot không bị `QUERY_ERROR` chặn. Chỉ xóa kernel chưa có output/checkpoint cần giữ, và chỉ khi owner đồng ý.
- **11/12 — Tải repo anonymous.4open.science: dùng `/api/repo/<id>/zip`, không duyệt từng file.** API `files?path=`/`file/<path>` bị 429 (`retry-after: 30`) sau vài chục request; mirror 307 file mất hàng giờ. Một request `zip` (1,8 MB) đủ cả cây, `unzip -t` sạch. File `.py` trong zip là CRLF (chưa rõ do repo nguồn hay do zip): so code bằng AST hoặc `tr -d '\r'`, không `cmp`.
- **12/12 — Xác minh cache ORICO trước khi dọn.** Với gói backup tái tạo được, dựng luồng TAR hoặc TAR+Zstd trực tiếp từ tệp cache theo đúng manifest và tham số đóng gói gốc. Đối chiếu kích thước và SHA-256 với asset GitHub Release đang ở trạng thái `uploaded`. Cách này xác minh bản khôi phục mà không phải tải lại gói. Chỉ áp dụng cho tệp staging đã xác định và không còn job sử dụng.
- **12/12 — Audit checkpoint baseline mixed 10k theo manifest.** Đối chiếu ref và seed với hồ sơ run chính thức, kiểm `config_sha256` trùng ở hai rank và lấy bank từ `state["method"]["groups"]`. Kiểm ID client mỗi nhóm với bảng backbone của kịch bản. Sau lỗi audit, tái sử dụng tệp đã giải nén khi SHA-256 khớp manifest.
- **12/12 — Timeout khi đối chiếu GitHub sau upload checkpoint.** Với FedTGP mixed-case2 seed 43, cả sáu asset đã ở trạng thái `uploaded` dù lần đọc danh sách Release cuối bị timeout. Thử lại truy vấn có backoff, đối chiếu kích thước và SHA-256 từng shard để ghi receipt. Giữ checkpoint nguồn đã xác minh cho đến khi ghi receipt thành công.
- **12/12 — Tăng luồng tải Release đo theo tổng lưu lượng khi ORICO và NVMe chạy song song.** Bài đo 128 MiB cùng asset, cùng byte range, dùng chung URL chuyển hướng theo mỗi asset và đối chiếu SHA-256 từng range. Tổng RX trong sáu lượt 24/48/64 luồng nằm trong 25,6–27,3 MiB/s dù riêng bài đo thay đổi nhiều. Mở thêm kết nối có thể lấy băng thông từ job tải đang chạy. Job NVMe mới dùng 24 luồng mỗi rank, hai rank đồng thời, chunk 32 MiB. Kiểm Content-Range và SHA-256 toàn file trước khi dựng model. Giữ ORICO chạy song song.
- **12/12 — Gộp đối chiếu Release cho checkpoint MobiHet.** Exporter 5k cá nhân hóa, 10k APFed DAGSNet và 10k CNN/personal xác minh tên, số byte, SHA-256 và trạng thái `uploaded` từ phản hồi upload hoặc asset đã có. Sau khi mọi upload đã trả kết quả, ghi receipt và dùng `check-release-coverage.py` để đối chiếu theo lô. Bỏ lần quét toàn bộ asset lặp lại cho từng run. Mẫu đo một lần quét Release mất 4,84 giây.
- **12/12 — Tải trước checkpoint trong lúc dựng hoặc upload run hiện tại.** Khôi phục run tiếp theo vào thư mục cùng ổ có hậu tố `.prefetch`. Chỉ đổi tên sang thư mục đầu vào sau khi các byte range và SHA-256 nguồn đều khớp. Exporter đang chạy có thể dùng lại các tệp đã materialize, kiểm checksum theo manifest và tải bù nếu thiếu. Giữ cả lượt dựng và lượt tải trước trong dự toán dung lượng NVMe.
- **12/12 — Upload checkpoint MobiHet: nghẽn chuyển từ Wi-Fi sang RAM khi dùng Ethernet.** Ethernet 1 Gbps đo 274 Mbit/s upload (8 luồng tới Cloudflare), Wi-Fi trước đó khoảng 100. RX đạt 963 Mbit/s. Chạy lại 14 job cùng lúc trên máy 15 GB RAM gây swap: mỗi process giữ 0,4–0,6 GB, mỗi job `audit-10k-mixed-case2.py` giữ khoảng 2 GB. Kết quả là swap-out khoảng 100 MB/s, iowait 60% và TX tụt còn 95 Mbit/s. Khi giữ tối đa 2 job mixed chạy cùng lúc (chain nối tiếp trong `mixed-baselines-chain-dec12.sh`), RAM available lên 5,7 GB và TX đạt khoảng 200 Mbit/s. Tăng `RANGE_WORKERS` không giúp vì download đã gần kịch link. Thêm job chỉ có ích khi RAM còn chỗ.
- **12/12 — Mirror checkpoint sang Zenodo: tách tải và upload, chốt chặn dung lượng NVMe.** `MobiHet-release-stage/zenodo-mirror.py` chạy 20 luồng, trong đó tối đa 6 luồng tải từ GitHub và 12 luồng PUT lên bucket Zenodo cùng lúc. Cách này giữ TX khoảng 185–240 Mbit/s trong khi RX vẫn tải trước. Khi mỗi worker làm tuần tự tải rồi upload, cả 12 worker từng cùng tải nên TX chỉ còn 7 Mbit/s. `nvme-split-stage` của các job GitHub đang tạm dừng chiếm 131 GB, NVMe từng xuống 6,7 GB trống. Vì vậy script chỉ tải khi ổ còn kích thước file cộng 8 GB. ORICO qua USB chỉ chép được khoảng 30 MB/s nên không dùng làm thư mục tạm. Token Zenodo tạo bằng Chrome: JS lưu nội dung thành file tải về, chỉ trả độ dài, sau đó `install -m 600` vào `~/.config/zenodo/token` rồi `shred` bản tải về.
- 12/12: trước khi xóa repo/thư mục "đã backup", `grep` đường dẫn đó trong mọi script của job đang/ sắp chạy (`MobiHet-release-stage/*.py|sh`). Xóa `mobihet-features` + `MobiHet-configs.*` làm 11 job dựng checkpoint lỗi `FileNotFoundError`; khôi phục DVC qua mount FUSE OneDrive chỉ ~5 Mbit/s, `rclone copy <remote> .dvc/cache --transfers 32` rồi `dvc checkout <file>.dvc` mất ~8 phút cho 8,5 GB.
