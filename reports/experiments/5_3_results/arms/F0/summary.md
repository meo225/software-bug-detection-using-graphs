# Kết quả GGNN graph_b (cấu hình F0)

Trung bình ± độ lệch chuẩn theo seed.

| Protocol | Graph | Model | Split | Macro-F1 | Weighted-F1 | MCC | Accuracy | Tham số | Giây/seed |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| project_wise | graph_b | ggnn | test | 0.0653 ± 0.0032 | 0.1043 ± 0.0102 | 0.0366 ± 0.0061 | 0.0994 ± 0.0076 | 3456407 | 137 |
| project_wise | graph_b | ggnn | validation | 0.0642 ± 0.0084 | 0.1245 ± 0.0340 | 0.0430 ± 0.0089 | 0.1164 ± 0.0288 | 3456407 | 137 |
| seen_project | graph_b | ggnn | test | 0.0939 ± 0.0051 | 0.1366 ± 0.0064 | 0.0712 ± 0.0082 | 0.1437 ± 0.0071 | 3533079 | 241 |
| seen_project | graph_b | ggnn | validation | 0.1598 ± 0.0081 | 0.2223 ± 0.0065 | 0.1520 ± 0.0045 | 0.2182 ± 0.0043 | 3533079 | 241 |
