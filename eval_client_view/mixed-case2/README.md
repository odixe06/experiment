# Eval client view — mixed-case2 (5k)

**11/27** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python scripts/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | chờ | chờ | chờ | — / — / — |
| fedtgp | client_proto | chờ | chờ | chờ | — / — / — |
| tinyproto | client_proto | chờ | chờ | chờ | — / — / — |
| pfedes | client | chờ | chờ | 0.42523 | — / — / 0.068 |
| v2x_htfl | client | chờ | chờ | chờ | — / — / — |
| MobiHet DT | client | 0.74869 | 0.75074 | 0.75314 | 0.612 / 0.607 / 0.610 |
| DT abl. G0 | client | 0.45982 | 0.46476 | 0.45571 | 0.111 / 0.111 / 0.109 |
| DT abl. NB | client | 0.75039 | 0.75182 | 0.75404 | 0.616 / 0.608 / 0.611 |
| DT abl. NC | client | 0.74845 | chờ | chờ | 0.613 / — / — |
