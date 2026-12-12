# Kết quả GGNN graph_b (cấu hình L1)

Trung bình ± độ lệch chuẩn theo seed.

| Protocol | Graph | Model | Split | Macro-F1 | Weighted-F1 | MCC | Accuracy | Tham số | Giây/seed |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| project_wise | graph_b | ggnn | test | 0.0648 ± 0.0075 | 0.1131 ± 0.0033 | 0.0373 ± 0.0068 | 0.1168 ± 0.0053 | 3456407 | 212 |
| project_wise | graph_b | ggnn | validation | 0.0687 ± 0.0057 | 0.1381 ± 0.0327 | 0.0376 ± 0.0202 | 0.1290 ± 0.0318 | 3456407 | 212 |
| seen_project | graph_b | ggnn | test | 0.0952 ± 0.0111 | 0.1412 ± 0.0095 | 0.0754 ± 0.0127 | 0.1464 ± 0.0120 | 3533079 | 282 |
| seen_project | graph_b | ggnn | validation | 0.1621 ± 0.0095 | 0.2205 ± 0.0035 | 0.1511 ± 0.0027 | 0.2173 ± 0.0021 | 3533079 | 282 |
