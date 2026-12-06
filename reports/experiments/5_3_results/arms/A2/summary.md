# Kết quả GGNN graph_b (cấu hình A2)

Trung bình ± độ lệch chuẩn theo seed.

| Protocol | Graph | Model | Split | Macro-F1 | Weighted-F1 | MCC | Accuracy | Tham số | Giây/seed |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| project_wise | graph_b | ggnn | test | 0.0606 ± 0.0081 | 0.1053 ± 0.0182 | 0.0386 ± 0.0043 | 0.1083 ± 0.0155 | 3456407 | 108 |
| project_wise | graph_b | ggnn | validation | 0.0591 ± 0.0089 | 0.1586 ± 0.0277 | 0.0490 ± 0.0179 | 0.1426 ± 0.0318 | 3456407 | 108 |
| seen_project | graph_b | ggnn | test | 0.1010 ± 0.0055 | 0.1460 ± 0.0113 | 0.0798 ± 0.0136 | 0.1481 ± 0.0158 | 3533079 | 155 |
| seen_project | graph_b | ggnn | validation | 0.1575 ± 0.0220 | 0.2124 ± 0.0167 | 0.1424 ± 0.0151 | 0.2059 ± 0.0164 | 3533079 | 155 |
