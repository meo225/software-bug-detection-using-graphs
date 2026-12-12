# Kết quả baseline không dùng graph (Task 4.1a)

Giá trị là trung bình ± độ lệch chuẩn theo seed.

| Protocol | Split | Model | Macro-F1 | Weighted-F1 | MCC | Accuracy |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| project_wise | test | majority | 0.0100 ± 0.0000 | 0.0301 ± 0.0000 | 0.0000 ± 0.0000 | 0.1303 ± 0.0000 |
| project_wise | test | random | 0.0393 ± 0.0039 | 0.0777 ± 0.0079 | 0.0016 ± 0.0063 | 0.0755 ± 0.0059 |
| project_wise | test | token_method | 0.0875 ± 0.0000 | 0.1418 ± 0.0000 | 0.0727 ± 0.0000 | 0.1528 ± 0.0000 |
| project_wise | test | token_nodes | 0.0997 ± 0.0000 | 0.1486 ± 0.0000 | 0.0855 ± 0.0000 | 0.1645 ± 0.0000 |
| project_wise | validation | majority | 0.0206 ± 0.0000 | 0.1476 ± 0.0000 | 0.0000 ± 0.0000 | 0.3110 ± 0.0000 |
| project_wise | validation | random | 0.0394 ± 0.0041 | 0.0979 ± 0.0042 | -0.0014 ± 0.0048 | 0.0840 ± 0.0047 |
| project_wise | validation | token_method | 0.0504 ± 0.0000 | 0.1195 ± 0.0000 | 0.0445 ± 0.0000 | 0.1115 ± 0.0000 |
| project_wise | validation | token_nodes | 0.0652 ± 0.0000 | 0.1048 ± 0.0000 | 0.0237 ± 0.0000 | 0.0997 ± 0.0000 |
| seen_project | test | majority | 0.0102 ± 0.0000 | 0.0309 ± 0.0000 | 0.0000 ± 0.0000 | 0.1324 ± 0.0000 |
| seen_project | test | random | 0.0383 ± 0.0033 | 0.0731 ± 0.0067 | -0.0024 ± 0.0073 | 0.0743 ± 0.0061 |
| seen_project | test | token_method | 0.1701 ± 0.0000 | 0.2073 ± 0.0000 | 0.1505 ± 0.0000 | 0.2110 ± 0.0000 |
| seen_project | test | token_nodes | 0.1549 ± 0.0000 | 0.1956 ± 0.0000 | 0.1359 ± 0.0000 | 0.1992 ± 0.0000 |
| seen_project | validation | majority | 0.0115 ± 0.0000 | 0.0407 ± 0.0000 | 0.0000 ± 0.0000 | 0.1531 ± 0.0000 |
| seen_project | validation | random | 0.0372 ± 0.0034 | 0.0720 ± 0.0026 | -0.0081 ± 0.0038 | 0.0716 ± 0.0022 |
| seen_project | validation | token_method | 0.1738 ± 0.0000 | 0.2268 ± 0.0000 | 0.1734 ± 0.0000 | 0.2317 ± 0.0000 |
| seen_project | validation | token_nodes | 0.1717 ± 0.0000 | 0.2302 ± 0.0000 | 0.1789 ± 0.0000 | 0.2382 ± 0.0000 |
