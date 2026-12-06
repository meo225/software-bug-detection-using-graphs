# Kết quả GGNN graph_b (cấu hình A1)

Trung bình ± độ lệch chuẩn theo seed.

| Protocol | Graph | Model | Split | Macro-F1 | Weighted-F1 | MCC | Accuracy | Tham số | Giây/seed |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| project_wise | graph_b | ggnn | test | 0.0547 ± 0.0196 | 0.0972 ± 0.0378 | 0.0323 ± 0.0276 | 0.1086 ± 0.0332 | 3456407 | 143 |
| project_wise | graph_b | ggnn | validation | 0.0653 ± 0.0021 | 0.1414 ± 0.0351 | 0.0440 ± 0.0096 | 0.1365 ± 0.0296 | 3456407 | 143 |
| seen_project | graph_b | ggnn | test | 0.1087 ± 0.0073 | 0.1518 ± 0.0035 | 0.0845 ± 0.0041 | 0.1555 ± 0.0045 | 3533079 | 194 |
| seen_project | graph_b | ggnn | validation | 0.1607 ± 0.0156 | 0.2117 ± 0.0184 | 0.1432 ± 0.0189 | 0.2059 ± 0.0180 | 3533079 | 194 |
