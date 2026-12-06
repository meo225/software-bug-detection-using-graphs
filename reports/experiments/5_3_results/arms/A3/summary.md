# Kết quả GGNN graph_b (cấu hình A3)

Trung bình ± độ lệch chuẩn theo seed.

| Protocol | Graph | Model | Split | Macro-F1 | Weighted-F1 | MCC | Accuracy | Tham số | Giây/seed |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| project_wise | graph_b | ggnn | test | 0.0690 ± 0.0022 | 0.1145 ± 0.0048 | 0.0406 ± 0.0119 | 0.1207 ± 0.0080 | 3456407 | 131 |
| project_wise | graph_b | ggnn | validation | 0.0732 ± 0.0174 | 0.1366 ± 0.0204 | 0.0361 ± 0.0202 | 0.1290 ± 0.0203 | 3456407 | 131 |
| seen_project | graph_b | ggnn | test | 0.1115 ± 0.0112 | 0.1607 ± 0.0141 | 0.0974 ± 0.0161 | 0.1686 ± 0.0167 | 3533079 | 138 |
| seen_project | graph_b | ggnn | validation | 0.1622 ± 0.0065 | 0.2236 ± 0.0042 | 0.1597 ± 0.0026 | 0.2260 ± 0.0040 | 3533079 | 138 |
