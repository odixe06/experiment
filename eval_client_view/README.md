# Eval client view 5k — kết quả chính thức

Mỗi model client R50 chấm trên toàn bộ test 9.347.679 dòng của 5.343 xe; chỉ các ô có model theo client.
Đã ghép **109/295** ô. Phạm vi và cách chấm: [client-model-full-test](../docs/research/client-model-full-test.md). Sinh lại sau mỗi kết quả ghép mới: `python scripts/build_eval_client_view.py` (`--check` liệt kê ô thiếu). File `.npz` (CM từng model) là hardlink tới bản trong `runs/`, không đưa vào Git.
Phạm vi owner 05/12: đợt eval tiếp theo chỉ view `client`, chỉ ID còn thiếu, nhóm nặng chỉ seed 42, bỏ NC; ô ngoài phạm vi đó vẫn liệt kê để thấy độ phủ, không phải việc còn nợ.

| Kịch bản | Đã ghép |
|---|---|
| [dagsnet](dagsnet/README.md) | 0/34 |
| [bert](bert/README.md) | 0/36 |
| [cnn-bigru](cnn-bigru/README.md) | 0/36 |
| [mlp](mlp/README.md) | 36/36 |
| [sae](sae/README.md) | 36/36 |
| [tabm](tabm/README.md) | 27/36 |
| [mixed-case1](mixed-case1/README.md) | 0/27 |
| [mixed-case2](mixed-case2/README.md) | 10/27 |
| [mixed-case3](mixed-case3/README.md) | 0/27 |
