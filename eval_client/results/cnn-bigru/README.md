# Eval client view — cnn-bigru (5k)

**0/36** ô chính thức đã ghép đủ 5.343 model × 9.347.679 dòng test. Macro-F1 gộp từ CM của mọi model client; `p10` = phân vị 10 của macro-F1 theo client. Sinh bằng `python eval_client/src/build_eval_client_view.py`; số đầy đủ ở [results.csv](results.csv).

| Phương pháp | View | s41 F1 macro | s42 F1 macro | s43 F1 macro | p10 client (s41/s42/s43) |
|---|---|---|---|---|---|
| fedproto | client_proto | chờ | chờ | chờ | — / — / — |
| fedtgp | client_proto | chờ | chờ | chờ | — / — / — |
| tinyproto | client_proto | chờ | chờ | chờ | — / — / — |
| pfedes | client | chờ | chờ | chờ | — / — / — |
| v2x_htfl | client | chờ | chờ | chờ | — / — / — |
| apfed | client | chờ | chờ | chờ | — / — / — |
| nilm | client | chờ | chờ | chờ | — / — / — |
| perfedskd | client | chờ | chờ | chờ | — / — / — |
| MobiHet DT | client | chờ | chờ | chờ | — / — / — |
| DT abl. G0 | client | chờ | chờ | chờ | — / — / — |
| DT abl. NB | client | chờ | chờ | chờ | — / — / — |
| DT abl. NC | client | chờ | chờ | chờ | — / — / — |
