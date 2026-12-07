# Eval client view — mixed-case2 (5k)

**25/27** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | 0.39782 | 0.41537 | 0.39237 | 0.087 / 0.088 / 0.063 |
| fedtgp | client_proto | 0.30054 | 0.29554 | 0.30081 | 0.034 / 0.028 / 0.030 |
| tinyproto | client_proto | 0.39974 | 0.41394 | 0.40313 | 0.135 / 0.138 / 0.137 |
| pfedes | client | 0.41696 | 0.42328 | 0.42523 | 0.065 / 0.068 / 0.068 |
| v2x_htfl | client | 0.45431 | 0.44995 | 0.45072 | 0.139 / 0.135 / 0.142 |
| MobiHet DT | client | 0.74869 | 0.75074 | 0.75314 | 0.612 / 0.607 / 0.610 |
| DT abl. G0 | client | 0.45982 | 0.46476 | 0.45571 | 0.111 / 0.111 / 0.109 |
| DT abl. NB | client | 0.75039 | 0.75182 | 0.75404 | 0.616 / 0.608 / 0.611 |
| DT abl. NC | client | 0.74845 | chờ | chờ | 0.613 / — / — |
