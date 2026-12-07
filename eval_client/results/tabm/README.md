# Eval client view — tabm (5k)

**33/36** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | 0.42310 | 0.42726 | 0.43186 | 0.141 / 0.164 / 0.138 |
| fedtgp | client_proto | 0.41571 | 0.39063 | 0.41389 | 0.066 / 0.065 / 0.071 |
| tinyproto | client_proto | 0.38286 | 0.37170 | 0.38347 | 0.094 / 0.092 / 0.104 |
| pfedes | client | 0.45663 | 0.46967 | 0.45995 | 0.101 / 0.108 / 0.106 |
| v2x_htfl | client | 0.44639 | 0.42220 | 0.43258 | 0.125 / 0.118 / 0.128 |
| apfed | client | 0.84286 | 0.84768 | 0.84336 | 0.839 / 0.844 / 0.839 |
| nilm | client | 0.47927 | 0.48669 | 0.48067 | 0.101 / 0.108 / 0.106 |
| perfedskd | client | 0.66653 | 0.67282 | 0.66785 | 0.355 / 0.363 / 0.359 |
| MobiHet DT | client | 0.70579 | 0.71500 | 0.71195 | 0.608 / 0.622 / 0.619 |
| DT abl. G0 | client | 0.45706 | 0.46336 | 0.45780 | 0.098 / 0.104 / 0.106 |
| DT abl. NB | client | 0.70698 | 0.71536 | 0.71267 | 0.616 / 0.625 / 0.626 |
| DT abl. NC | client | chờ | chờ | chờ | — / — / — |
