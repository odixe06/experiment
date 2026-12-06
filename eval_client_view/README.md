# Eval client view 5k — kết quả chính thức

Mỗi model client R50 chấm trên toàn bộ test 9.347.679 dòng của 5.343 xe; chỉ các ô có model theo client.
Đã ghép **112/297** ô. Phạm vi và cách chấm: [client-model-full-test](../docs/research/client-model-full-test.md). Sinh lại sau mỗi kết quả ghép mới: `python scripts/build_eval_client_view.py` (`--check` liệt kê ô thiếu). File `.npz` (CM từng model) là hardlink tới bản trong `runs/`, không đưa vào Git.
Phạm vi owner 06/12: mọi phương pháp có model riêng từng client (view `client` và `client_proto`), cả ba seed, bỏ NC. Thứ tự: mixed-case2 và tabm trước, rồi seed 42 các kịch bản còn lại, rồi xong gọn từng kịch bản (ít việc nhất trước).

| Kịch bản | Đã ghép |
|---|---|
| [dagsnet](dagsnet/README.md) | 0/36 |
| [bert](bert/README.md) | 0/36 |
| [cnn-bigru](cnn-bigru/README.md) | 0/36 |
| [mlp](mlp/README.md) | 36/36 |
| [sae](sae/README.md) | 36/36 |
| [tabm](tabm/README.md) | 30/36 |
| [mixed-case1](mixed-case1/README.md) | 0/27 |
| [mixed-case2](mixed-case2/README.md) | 10/27 |
| [mixed-case3](mixed-case3/README.md) | 0/27 |
