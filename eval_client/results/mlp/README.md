# Eval client view — mlp (5k)

**36/36** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | 0.47822 | 0.47048 | 0.48451 | 0.165 / 0.161 / 0.174 |
| fedtgp | client_proto | 0.43082 | 0.40162 | 0.44407 | 0.112 / 0.088 / 0.108 |
| tinyproto | client_proto | 0.41661 | 0.41115 | 0.42256 | 0.152 / 0.149 / 0.155 |
| pfedes | client | 0.44105 | 0.45579 | 0.45645 | 0.123 / 0.131 / 0.131 |
| v2x_htfl | client | 0.43408 | 0.43869 | 0.42166 | 0.133 / 0.138 / 0.139 |
| apfed | client | 0.86615 | 0.87322 | 0.86707 | 0.861 / 0.868 / 0.861 |
| nilm | client | 0.48237 | 0.48304 | 0.49181 | 0.129 / 0.127 / 0.132 |
| perfedskd | client | 0.67113 | 0.68577 | 0.67418 | 0.365 / 0.371 / 0.368 |
| MobiHet DT | client | 0.76850 | 0.77062 | 0.77781 | 0.712 / 0.713 / 0.726 |
| DT abl. G0 | client | 0.45771 | 0.45824 | 0.46554 | 0.128 / 0.126 / 0.132 |
| DT abl. NB | client | 0.76839 | 0.77002 | 0.77729 | 0.708 / 0.710 / 0.722 |
| DT abl. NC | client | 0.76794 | 0.77002 | 0.77710 | 0.711 / 0.712 / 0.725 |
