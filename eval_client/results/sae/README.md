# Eval client view — sae (5k)

**36/36** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | 0.32964 | 0.34095 | 0.33276 | 0.169 / 0.131 / 0.165 |
| fedtgp | client_proto | 0.44484 | 0.44267 | 0.43642 | 0.354 / 0.258 / 0.308 |
| tinyproto | client_proto | 0.37257 | 0.36768 | 0.37029 | 0.135 / 0.135 / 0.135 |
| pfedes | client | 0.31956 | 0.32259 | 0.33070 | 0.024 / 0.024 / 0.024 |
| v2x_htfl | client | 0.42739 | 0.44092 | 0.44395 | 0.100 / 0.104 / 0.101 |
| apfed | client | 0.76280 | 0.77978 | 0.75838 | 0.751 / 0.770 / 0.741 |
| nilm | client | 0.33727 | 0.33423 | 0.33693 | 0.024 / 0.024 / 0.024 |
| perfedskd | client | 0.51115 | 0.51619 | 0.51256 | 0.254 / 0.260 / 0.259 |
| MobiHet DT | client | 0.43949 | 0.44131 | 0.44504 | 0.143 / 0.150 / 0.154 |
| DT abl. G0 | client | 0.30806 | 0.31134 | 0.31596 | 0.024 / 0.024 / 0.024 |
| DT abl. NB | client | 0.45342 | 0.45455 | 0.45983 | 0.206 / 0.217 / 0.220 |
| DT abl. NC | client | 0.43945 | 0.44116 | 0.44478 | 0.143 / 0.150 / 0.154 |
