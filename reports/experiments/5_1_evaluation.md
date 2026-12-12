# Báo cáo Task 5.1: Tổng hợp đánh giá và trả lời RQ1 đến RQ4

- **Dữ liệu:** kết quả đã commit của [Task 4.1a](../graph/4_1a_baselines_gnn.md), [4.1b và 4.1c](../graph/4_1b_gcn_tuning.md), [4.2](../graph/4_2_ggnn_tuning.md), [4.3](../graph/4_3_paper_experiments.md), [4.5](../graph/4_5_text_baseline.md) và bốn nhánh của [Task 5.3](5_3_edge_ablation.md). Task 5.1 không huấn luyện mô hình nào.
- **Mã:** `src/evaluation/synthesis.py` và `src/evaluation/statistics.py`. Kết quả trong `5_1_results/` chạy ở commit `faa075ab0e07`.
- **Notebook:**
  - [5_1_evaluation.ipynb](../../notebooks/5_1_evaluation.ipynb): notebook nguồn.
  - [5_1_evaluation_run.ipynb](5_1_evaluation_run.ipynb): bản đầy đủ, chạy trên máy cá nhân.
  - [5_1_evaluation_run_kaggle.ipynb](5_1_evaluation_run_kaggle.ipynb): bản chạy lại baseline trên Kaggle CPU.
- **Kết quả:** [bảng và hình](5_1_results/).

> **Nguồn số liệu.** Mọi số tính từ tệp đã commit, nên chạy ở đâu cũng trùng nhau.
>
> **Baseline 4.1a.** Task 4.1a không commit confusion matrix của baseline. Vì vậy baseline được chạy lại trên **máy CPU của Kaggle**, với dataset `DiverseVul 9077 - Joern code graphs`. Lần chạy lại **trùng tuyệt đối** cả 48 dòng kết quả đã commit (lệch lớn nhất 0, xem [baseline_reproduction.csv](5_1_results/baseline_reproduction.csv)). Confusion matrix của lần chạy lại nằm trong [baselines_rerun/](5_1_results/baselines_rerun/), và là nguồn của khoảng tin cậy bootstrap cho baseline.

## 1. Thiết kế đánh giá

### 1.1. Vì sao không dùng một con số

Mọi task trước kết luận bằng một quy tắc: chênh lệch Macro-F1 trung bình phải vượt độ lệch chuẩn lớn hơn giữa hai bên qua ba seed. Quy tắc này chỉ đo **một** nguồn bất định là việc huấn luyện. Nó bỏ qua nguồn thứ hai là tập test nhỏ:
- `project_wise` có 936 mẫu test, `seen_project` có 763, chia cho 23 lớp.
- Trong đó 12 lớp có ít hơn 15 mẫu test.
- Chỉ một hai mẫu đổi nhãn dự đoán là F1 của lớp đó nhảy mạnh, kéo theo Macro-F1.

Task 5.1 vì vậy yêu cầu **ba nguồn bằng chứng độc lập** cho mọi kết luận "A khác B":

| Nguồn | Câu hỏi | Cách đo |
| :--- | :--- | :--- |
| Theo seed | Chênh lệch có vượt dao động do huấn luyện không? | `|Δ| >` độ lệch chuẩn lớn hơn qua 3 seed (quy tắc cũ) |
| Theo mẫu test | Chênh lệch có vượt dao động do tập test nhỏ không? | CI 95% bootstrap của Δ không chứa 0 |
| Theo metric | Các metric khác có cùng chiều không? | Đa số trong weighted-F1, MCC, accuracy, macro recall cùng dấu với Δ Macro-F1 |

| Kết luận | Điều kiện |
| :--- | :--- |
| **khác biệt vững** | Cả ba nguồn cùng đạt |
| **khác biệt yếu** | Quy tắc seed hoặc bootstrap đạt, nhưng không đủ cả ba |
| **không phân biệt được** | Cả quy tắc seed lẫn bootstrap đều không đạt, kể cả khi metric phụ cùng dấu |

Metric phụ cùng dấu **không bao giờ** tự nó thành bằng chứng, vì cùng chiều mà không vượt nhiễu thì vẫn là nhiễu.

### 1.2. Bootstrap từ confusion matrix

Sáu metric (Macro-F1, weighted-F1, accuracy, MCC, macro precision, macro recall) đều chỉ phụ thuộc vào confusion matrix. Vì vậy, rút lại mẫu test có hoàn lại tương đương đúng với rút đa thức trên các ô của confusion matrix. Nhờ đó 5.1 tính được khoảng tin cậy mà không cần prediction từng mẫu. Hàm `scores_from_confusion` được kiểm thử khớp tuyệt đối với `classification_report` của đồ án.

- **Chỉ có seed 42.** Các task trước chỉ lưu confusion matrix của seed 42, nên CI tính trên seed 42.
- **Rút độc lập.** Khi so hai mô hình, hai bên được rút **độc lập**. Hai mô hình chấm trên cùng tập test thường tương quan dương, nên cách này cho khoảng **rộng hơn** bootstrap ghép cặp, tức là thận trọng. Task 5.3 có prediction từng mẫu nên dùng được bootstrap ghép cặp trên cả ba seed; mục 4.2 cho thấy cách đó chặt hơn đáng kể.
- **Kiểm tra toàn vẹn.** Có 40 confusion matrix: 20 phương pháp × 2 protocol. Mỗi ma trận được tính lại thành metric và so với dòng seed 42 trong `results.csv`. Tất cả khớp tuyệt đối ([confusion_check.csv](5_1_results/confusion_check.csv)). Nếu một ma trận thuộc lần chạy khác, notebook đã dừng.

### 1.3. So sánh khai báo trước

Danh sách phép so sánh nằm trong `synthesis.py` (`RQ1_REFERENCES`, `RQ2_PAIRS`, `ABLATION_PAIRS`) và được viết trước khi nhìn bảng. RQ1 so **mọi** mô hình học được với từng baseline, không chọn mô hình tốt nhất trên test ra để so.

### 1.4. Nhóm lớp đầu, giữa, đuôi

Nhóm được tính **chỉ từ số mẫu train** của từng protocol, theo tỷ lệ cộng dồn kiểu LIVABLE:
- **Nhóm đầu:** các lớp nhiều mẫu nhất, cộng dồn tới 50% tập train.
- **Nhóm giữa:** các lớp tiếp theo, cộng dồn tới 80%.
- **Nhóm đuôi:** các lớp còn lại.

Ranh giới 50% trùng với `head_class_mask` mà loss thích nghi của Task 4.3 dùng, nên "nhóm đầu" mang cùng nghĩa ở hai task. Cả hai protocol cho 5 CWE đầu, 6 CWE giữa, 12 CWE đuôi.

Cách chia này khác bảng nhóm trong báo cáo 4.3 và 4.5. Hai báo cáo đó chia theo **số mẫu test**, khiến CWE-416 (593 mẫu train, chỉ 32 mẫu test) rơi vào nhóm giữa, trong khi với mô hình nó là lớp lớn. Chia theo train phản ánh đúng lượng dữ liệu mô hình được học.

## 2. Bảng tổng hợp

### 2.1. Test `project_wise`

- **Hai nhóm mô hình graph.** Có 14 biến thể GNN:
  - 10 của Phase 4: bốn mô hình mặc định của 4.1a, GCN-A tinh chỉnh, GCN-B L1, GGNN-B tinh chỉnh, và ba nhánh của 4.3;
  - 4 nhánh của Task 5.3.
- **Cột Macro-F1:** trung bình ± độ lệch chuẩn qua 3 seed, `ddof = 0`.
- **Cột seed 42:** điểm của seed 42 cùng CI 95% bootstrap, 2.000 lần rút.

| Phương pháp | Macro-F1 | Seed 42 [CI 95%] | weighted-F1 | MCC | accuracy | macro recall | CWE F1 = 0 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CodeBERT 4 đoạn (4.5) | **0,1008 ± 0,0042** | 0,105 [0,081; 0,125] | 0,1637 | 0,0930 | 0,1788 | 0,1068 | 12,3 |
| token_nodes (4.1a) | 0,1000 ± 0,0000 | 0,100 [0,077; 0,120] | 0,1495 | 0,0868 | 0,1656 | 0,1205 | 10,0 |
| token_method (4.1a) | 0,0875 ± 0,0000 | 0,088 [0,068; 0,105] | 0,1418 | 0,0727 | 0,1528 | 0,1042 | 10,0 |
| CodeBERT 2 đoạn (4.5) | 0,0813 ± 0,0269 | 0,106 [0,080; 0,129] | 0,1316 | 0,0690 | 0,1578 | 0,0914 | 12,7 |
| GGNN-B mặc định (4.1a) | 0,0712 ± 0,0049 | 0,077 [0,060; 0,094] | 0,1099 | 0,0372 | 0,1111 | 0,0771 | 10,3 |
| A3 chỉ AST (5.3) | 0,0690 ± 0,0022 | 0,067 [0,047; 0,086] | 0,1145 | 0,0406 | 0,1207 | 0,0749 | 10,0 |
| GCN-A mặc định (4.1a) | 0,0664 ± 0,0088 | 0,055 [0,033; 0,074] | 0,0897 | 0,0342 | 0,0905 | 0,0859 | 8,0 |
| GGNN-A mặc định (4.1a) | 0,0663 ± 0,0075 | 0,060 [0,040; 0,080] | 0,1072 | 0,0374 | 0,1129 | 0,0779 | 9,3 |
| F0 đủ ba loại cạnh (5.3) | 0,0653 ± 0,0032 | 0,068 [0,050; 0,087] | 0,1043 | 0,0366 | 0,0994 | 0,0806 | 8,0 |
| GCN-B L1 (4.1c) | 0,0650 ± 0,0049 | 0,060 [0,044; 0,076] | 0,1069 | 0,0307 | 0,1058 | 0,0716 | 9,0 |
| A2 bỏ DATA_DEP (5.3) | 0,0606 ± 0,0081 | 0,065 [0,049; 0,081] | 0,1053 | 0,0386 | 0,1083 | 0,0760 | 10,7 |
| GGNN-B tinh chỉnh L1 (4.2) | 0,0579 ± 0,0106 | 0,060 [0,045; 0,075] | 0,1043 | 0,0292 | 0,1075 | 0,0621 | 11,3 |
| GCN-A tinh chỉnh L1 (4.1b) | 0,0552 ± 0,0051 | 0,051 [0,038; 0,065] | 0,1088 | 0,0324 | 0,1122 | 0,0597 | 11,3 |
| GCN-B mặc định (4.1a) | 0,0551 ± 0,0121 | 0,061 [0,042; 0,080] | 0,0830 | 0,0216 | 0,0823 | 0,0694 | 9,7 |
| A1 bỏ CFG (5.3) | 0,0547 ± 0,0196 | 0,073 [0,055; 0,088] | 0,0972 | 0,0323 | 0,1086 | 0,0693 | 11,7 |
| P1 khởi tạo CodeBERT (4.3) | 0,0532 ± 0,0025 | 0,050 [0,036; 0,063] | 0,0939 | 0,0413 | 0,0994 | 0,0718 | 11,0 |
| P2 loss thích nghi (4.3) | 0,0532 ± 0,0097 | 0,042 [0,031; 0,052] | 0,0948 | 0,0296 | 0,1015 | 0,0630 | 11,3 |
| C0 đối chứng (4.3) | 0,0520 ± 0,0099 | 0,052 [0,036; 0,068] | 0,0796 | 0,0178 | 0,0819 | 0,0670 | 10,3 |
| random (4.1a) | 0,0393 ± 0,0039 | 0,035 [0,026; 0,046] | 0,0777 | 0,0016 | 0,0755 | 0,0422 | 11,3 |
| majority (4.1a) | 0,0100 ± 0,0000 | 0,010 [0,009; 0,012] | 0,0301 | 0,0000 | 0,1303 | 0,0435 | 22,0 |

Bảng `seen_project` đầy đủ ở [master_seen_project.csv](5_1_results/master_seen_project.csv). Thứ tự ở đó:
- **Đầu bảng:** token_method 0,1701, token_nodes 0,1541, CodeBERT 2 đoạn 0,1458, CodeBERT 4 đoạn 0,1358.
- **Mọi GNN:** từ 0,1188 (P1) xuống 0,0897 (GCN-B mặc định).

![Macro-F1 kèm hai loại bất định](5_1_results/forest_macro_f1.png)

### 2.2. Nguồn bất định lớn nhất là tập test, không phải seed

Đây là phát hiện quan trọng nhất của task này về phương pháp đánh giá.

| Protocol | Độ lệch chuẩn theo seed, trung vị | Độ rộng CI 95% bootstrap, trung vị | Tỷ lệ |
| :--- | ---: | ---: | ---: |
| project_wise | 0,0075 | 0,0337 | ≈ 4,5 lần |
| seen_project | 0,0060 | 0,0443 | ≈ 7,4 lần |

**Bất định do tập test lớn gấp 4 đến 7 lần bất định do seed.** Quy tắc "vượt độ lệch chuẩn" của các task trước vì thế dễ dãi. Nó có thể tuyên bố một chênh lệch 0,01 là thật, trong khi chỉ riêng việc rút lại tập test đã làm Macro-F1 dao động khoảng ±0,017. Trên hình, CI bootstrap của mọi biến thể GNN chồng lên nhau ở cả hai protocol.

Có một nguồn bất định thứ ba: **phiên chạy**. Cùng cấu hình GGNN-B L1, cùng ba seed, nhưng chạy ở ba phiên khác nhau, cho ba giá trị:

| Phiên chạy | Macro-F1 `project_wise` |
| :--- | ---: |
| Task 4.2 | 0,0579 |
| C0 của Task 4.3 | 0,0520 |
| F0 của Task 5.3 | 0,0653 |

Ba giá trị trải rộng 0,013, ngang với mọi chênh lệch giữa các biến thể GNN. Đây là lý do 4.3 và 5.3 bắt buộc chạy lại nhóm đối chứng trong cùng phiên.

### 2.3. Các metric có đồng thuận không

Bảng dưới là tương quan hạng Spearman giữa xếp hạng theo Macro-F1 và xếp hạng theo từng metric khác, trên 20 phương pháp:

| Metric | project_wise | seen_project |
| :--- | ---: | ---: |
| macro recall | 0,896 | 0,982 |
| macro precision | 0,893 | 0,955 |
| weighted-F1 | 0,884 | 0,934 |
| MCC | 0,835 | 0,931 |
| **accuracy** | **0,645** | 0,873 |

**Thứ hạng không phải sản phẩm riêng của Macro-F1.** Macro-F1, MCC, weighted-F1 và hai metric macro xếp hạng gần giống nhau.

**Accuracy lệch nhiều nhất, và lý do thấy ngay trong bảng 2.1.** Baseline majority luôn đoán CWE-476. Trên `project_wise`:
- accuracy của nó là 0,1303, **cao hơn cả 14 biến thể GNN** (cao nhất là A3 với 0,1207);
- trong khi Macro-F1 chỉ 0,0100 và MCC đúng bằng 0.

Accuracy không dùng được để xếp hạng trên dữ liệu mất cân bằng này. Lựa chọn Macro-F1 làm metric chính từ Task 1.4 là đúng.

**Validation có dùng được để chọn mô hình không.** Trên 18 phương pháp có validation, Spearman giữa Macro-F1 validation và Macro-F1 test là:
- **0,441 trên `project_wise`**;
- 0,837 trên `seen_project`.

Trên protocol chính, thứ hạng ở validation dự báo thứ hạng test rất kém. Điều này khớp với phân tích độ nhạy của Task 4.2 (Spearman 0,36 giữa bảy cấu hình). Nó cũng giải thích vì sao tinh chỉnh bằng validation ở 4.1b và 4.2 không cải thiện test.

## 3. RQ1. Biểu diễn graph có hơn baseline chỉ dùng mã nguồn và token không?

**Không.** Bảng dưới đếm kết luận cho 14 biến thể GNN và 2 cấu hình CodeBERT ([rq1_vs_baselines.csv](5_1_results/rq1_vs_baselines.csv)):

| So với | Protocol | GNN thấp hơn, vững | GNN thấp hơn, yếu | CodeBERT 4 đoạn | CodeBERT 2 đoạn |
| :--- | :--- | ---: | ---: | :--- | :--- |
| token_nodes | project_wise | **13** | 1 | không phân biệt được | không phân biệt được |
| token_nodes | seen_project | **14** | 0 | thấp hơn, yếu | không phân biệt được |
| token_method | project_wise | 7 | 7 | cao hơn, yếu | không phân biệt được |
| token_method | seen_project | **14** | 0 | thấp hơn, yếu | thấp hơn, yếu |

| So với random | Protocol | GNN cao hơn, vững | GNN cao hơn, yếu | Cả hai CodeBERT |
| :--- | :--- | ---: | ---: | :--- |
| random | project_wise | 8 | **6** | cao hơn, vững |
| random | seen_project | **14** | 0 | cao hơn, vững |

- **Không biến thể GNN nào cao hơn hay ngang baseline token, ở cả hai protocol.**
  - So với token_nodes: 27 trên 28 phép so là "thấp hơn, vững". Phép so còn lại là GGNN-B mặc định trên `project_wise`, Δ = −0,029, CI [−0,049; +0,006], chỉ đạt "yếu".
  - So với token_method trên `project_wise`: một nửa chỉ đạt "yếu". Lý do là token_method yếu hơn token_nodes, nên khoảng cách nhỏ hơn: từ −0,016 đến −0,036.
- **Có GNN chưa tách được khỏi baseline ngẫu nhiên.** Trên `project_wise`, 6 trên 14 GNN chỉ hơn random ở mức "yếu", vì CI bootstrap của Δ chứa 0. Đó là GCN-A mặc định, GCN-A tinh chỉnh, C0, P1, P2 và A1. Riêng P2: Δ = +0,014, CI [−0,009; +0,020]. Trên `seen_project`, cả 14 GNN hơn random một cách vững.
- **Mô hình text CodeBERT chỉ ngang baseline token.**
  - Trên `project_wise`, CodeBERT 4 đoạn ngang token_nodes (Δ = +0,0008, không phân biệt được).
  - So với token_method, Δ = +0,013 vượt độ lệch chuẩn nhưng CI [−0,012; +0,045] chứa 0, nên chỉ là "yếu". Bản 5.1 trước, khi chưa có CI cho baseline, đã gọi chênh lệch này là "vững". **CI của baseline đã hạ kết luận đó xuống.**
  - Trên `seen_project`, cả hai cấu hình CodeBERT thấp hơn token_method ở mức "yếu".

Kết luận: trên split chống leakage của nhóm, **biểu diễn graph không cải thiện phân loại CWE so với baseline token**. Trên `project_wise`, nhiều biến thể GNN còn chưa tách vững được khỏi dự đoán ngẫu nhiên. Mô hình pretrained trên văn bản mới chỉ bắt kịp baseline token.

## 4. RQ2. AST kèm CFG và DATA_DEP có hơn chỉ AST không, và tốn thêm bao nhiêu?

### 4.1. Ba cặp Graph A với Graph B của Phase 4

Δ = Graph B trừ Graph A. Dương nghĩa là Graph B cao hơn. Hai graph của mỗi cặp chạy ở hai phiên khác nhau.

| Cặp | Protocol | Δ Macro-F1 | Quy tắc seed | CI 95% bootstrap | Metric phụ cùng dấu | Kết luận |
| :--- | :--- | ---: | :--- | :--- | ---: | :--- |
| GCN mặc định | project_wise | −0,0113 | trong độ lệch chuẩn | [−0,021; +0,034] | 4/4 | không phân biệt được |
| GCN mặc định | seen_project | −0,0136 | thấp hơn | [−0,052; +0,008] | 4/4 | khác biệt yếu |
| GGNN mặc định | project_wise | +0,0049 | trong độ lệch chuẩn | [−0,008; +0,044] | 1/4 | không phân biệt được |
| GGNN mặc định | seen_project | −0,0033 | trong độ lệch chuẩn | [−0,045; +0,019] | 4/4 | không phân biệt được |
| GCN L1 (4.1b, 4.1c) | project_wise | **+0,0098** | cao hơn | **[−0,014; +0,031]** | **1/4** | khác biệt yếu |
| GCN L1 (4.1b, 4.1c) | seen_project | +0,0026 | trong độ lệch chuẩn | [−0,054; +0,014] | 1/4 | không phân biệt được |

**Không cặp nào cho khác biệt vững.** Bốn trên sáu không phân biệt được. Hai cặp còn lại chỉ là khác biệt yếu và **ngược chiều nhau**.

Đáng chú ý là cặp GCN L1 trên `project_wise`. Báo cáo 4.2, sau khi gộp 4.1c, gọi đây là "tín hiệu dương duy nhất cho Graph B trong toàn Phase 4". Dưới ba nguồn bằng chứng, tín hiệu đó không đứng vững:
- CI bootstrap chứa 0;
- **ba trên bốn metric phụ đi ngược chiều**: weighted-F1 −0,0020, MCC −0,0017, accuracy −0,0064. Chỉ macro recall cùng chiều (+0,0118).

Báo cáo 4.1b mục 6 đã nghi điều này; 5.1 xác nhận bằng số.

### 4.2. Ablation loại cạnh của Task 5.3, cùng phiên

Task 5.3 tách riêng CFG và DATA_DEP trên GGNN cấu hình L1. Bốn nhánh chạy trong **cùng một phiên**:

| Nhánh | Cạnh giữ lại |
| :--- | :--- |
| F0 | AST, CFG, DATA_DEP |
| A1 | AST, DATA_DEP (bỏ CFG) |
| A2 | AST, CFG (bỏ DATA_DEP) |
| A3 | chỉ AST, tức GGNN-A cấu hình L1 |

Nhờ có prediction từng mẫu, 5.3 dùng được **bootstrap ghép cặp gộp ba seed**. Cùng các cặp đó, hai cách bootstrap cho kết luận khác nhau:

| F0 so với | Protocol | Δ (F0 − nhánh) | Bootstrap độc lập, seed 42 (5.1) | Bootstrap ghép cặp, 3 seed (5.3) |
| :--- | :--- | ---: | :--- | :--- |
| A1 bỏ CFG | project_wise | +0,0106 | [−0,029; +0,021], không phân biệt được | [−0,001; +0,021], không phân biệt được |
| A1 bỏ CFG | seen_project | −0,0148 | [−0,047; +0,018], yếu | **[−0,028; −0,001], vững** |
| A2 bỏ DATA_DEP | project_wise | +0,0047 | [−0,022; +0,030], không phân biệt được | [−0,007; +0,017], không phân biệt được |
| A2 bỏ DATA_DEP | seen_project | −0,0070 | [−0,038; +0,021], yếu | [−0,023; +0,009], yếu |
| A3 chỉ AST | project_wise | −0,0036 | [−0,025; +0,030], yếu | [−0,018; +0,011], yếu |
| A3 chỉ AST | seen_project | −0,0176 | [−0,051; +0,014], yếu | **[−0,030; −0,005], vững** |

**Hai chỗ đổi kết luận đều theo chiều ngược giả thuyết.** Bỏ CFG (A1) hoặc bỏ cả CFG lẫn DATA_DEP (A3) cho Macro-F1 **cao hơn** F0 trên `seen_project`, và chênh lệch này vững. Trên `project_wise`, không nhánh nào khác F0 một cách vững.

CI ghép cặp hẹp hơn CI độc lập khoảng 2,2 lần (độ rộng trung bình 0,026 so với 0,058). Điều này xác nhận nhận định ở mục 1.2: bootstrap độc lập của 5.1 là thận trọng, và kết luận "không phân biệt được" ở mục 4.1 một phần do thiếu prediction từng mẫu. Chi tiết ở [báo cáo 5.3](5_3_edge_ablation.md).

### 4.3. Chi phí

Graph A sang Graph B ở ba cặp Phase 4:

| Cặp | Giây/lần A → B | VRAM đỉnh A → B (MB) |
| :--- | ---: | ---: |
| GCN mặc định | 112 → 199 (+78%) | 889 → 1.897 (×2,1) |
| GGNN mặc định | 142 → 252 (+77%) | 1.130 → 1.989 (×1,8) |
| GCN L1 | 106 → 157 (+48%) | 979 → 1.431 (×1,5) |

Trong 5.3, cùng một phiên:
- **Thời gian mỗi epoch:** A3 4,3 đến 4,6 giây, F0 7,1 đến 7,5 giây, tức thêm khoảng 65%.
- **VRAM đỉnh:** A3 khoảng 885 MB, F0 khoảng 1.395 MB, tức ×1,6.

Theo [báo cáo 3.3](../graph/3_3_extraction.md):
- Graph B có 13,3 triệu cạnh, so với 2,78 triệu cạnh AST của Graph A, tức **gấp 4,8 lần**. Phần lớn đến từ DATA_DEP (8,0 triệu).
- Số graph vượt ngưỡng kích thước là 997, so với 554.
- Bước trích graph bằng Joern là chung cho hai graph.

**Trả lời RQ2: không.** Chưa có bằng chứng CFG và DATA_DEP cải thiện phân loại CWE.
- Phép so mạnh nhất (5.3, cùng phiên, bootstrap ghép cặp) cho kết quả ngược lại: **chỉ AST vững hơn đủ ba loại cạnh trên `seen_project`**, và ngang nhau trên `project_wise`.
- Trong khi đó chi phí của cạnh ngữ nghĩa chắc chắn có: thêm 48% đến 78% thời gian huấn luyện, 1,5 đến 2,1 lần bộ nhớ, và gấp 4,8 lần số cạnh.

## 5. RQ3. Kết quả thay đổi thế nào giữa seen-project và unseen-project?

**Mọi mô hình học được và cả hai baseline token đều cao hơn trên `seen_project`.**

| Phương pháp | project_wise | seen_project | Chênh | Tỷ lệ | CI 95% bootstrap của chênh |
| :--- | ---: | ---: | ---: | ---: | :--- |
| token_method | 0,0875 | 0,1701 | +0,0826 | 1,94 | [+0,044; +0,117] |
| P1 khởi tạo CodeBERT | 0,0532 | 0,1188 | +0,0655 | 2,23 | [+0,023; +0,081] |
| CodeBERT 2 đoạn | 0,0813 | 0,1458 | +0,0645 | 1,79 | [−0,003; +0,072] |
| token_nodes | 0,1000 | 0,1541 | +0,0541 | 1,54 | [+0,016; +0,091] |
| C0 đối chứng | 0,0520 | 0,1026 | +0,0506 | 1,97 | [+0,016; +0,068] |
| A3 chỉ AST | 0,0690 | 0,1115 | +0,0426 | 1,62 | [+0,011; +0,071] |
| CodeBERT 4 đoạn | 0,1008 | 0,1358 | +0,0350 | 1,35 | [−0,005; +0,063] |
| F0 đủ ba loại cạnh | 0,0653 | 0,0939 | +0,0286 | 1,44 | [−0,007; +0,049] |
| GGNN-B mặc định | 0,0712 | 0,0977 | +0,0264 | 1,37 | [−0,009; +0,044] |

Bảng đủ 20 phương pháp ở [rq3_protocol_gap.csv](5_1_results/rq3_protocol_gap.csv). Với 18 phương pháp học được:
- **Chênh lệch luôn dương:** từ +0,026 đến +0,083, tức điểm trên `seen_project` cao gấp 1,35 đến 2,23 lần.
- **Theo quy tắc seed:** cả 18 đều cao hơn.
- **Theo bootstrap seed 42:** 11 trên 18 có CI không chứa 0.

Baseline majority và random không đổi giữa hai protocol. Vậy chênh lệch không đến từ việc tập test `seen_project` dễ hơn về phân bố lớp.

Hai điểm đáng chú ý:

- **Baseline token hưởng lợi nhiều nhất** (token_method gấp 1,94 lần). Túi token học được từ vựng riêng của project: tên hàm, tên macro, tiền tố định danh. Khi project của test đã có trong train, những từ vựng đó trở thành tín hiệu.
- **Ba mô hình lệch ít nhất** (gấp 1,35 đến 1,44 lần): CodeBERT 4 đoạn, GGNN-B mặc định và F0. Hai mô hình GGNN-B này dùng đủ ba loại cạnh. Cả ba đều có CI của chênh lệch chứa 0.

**Trả lời RQ3:** đánh giá trên project đã thấy thổi phồng điểm từ 1,35 đến 2,2 lần. Đây là lý do nhóm chọn `project_wise` làm protocol chính, và là lý do không được so số của nhóm với các bài báo chia ngẫu nhiên.

## 6. RQ4. CWE nào tốt, CWE nào kém?

### 6.1. Theo nhóm lớp

Test `project_wise`. Hai số đo cho mỗi nhóm:
- **Acc:** accuracy gộp của nhóm, tức tổng số mẫu đúng chia tổng số mẫu, theo cách LIVABLE báo.
- **F1:** F1 trung bình của các lớp trong nhóm.

| Phương pháp | Acc đầu | Acc giữa | Acc đuôi | F1 đầu | F1 giữa | F1 đuôi |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| CodeBERT 4 đoạn | **0,215** | 0,171 | 0,058 | **0,178** | 0,111 | 0,063 |
| token_nodes | 0,178 | **0,177** | 0,078 | 0,161 | **0,122** | **0,064** |
| A3 chỉ AST (5.3) | 0,181 | 0,071 | 0,035 | 0,150 | 0,070 | 0,035 |
| GGNN-B mặc định | 0,134 | 0,103 | 0,046 | 0,131 | 0,085 | 0,040 |
| F0 đủ ba loại cạnh (5.3) | 0,107 | 0,096 | 0,081 | 0,114 | 0,073 | 0,041 |
| C0 đối chứng | 0,091 | 0,068 | **0,090** | 0,093 | 0,053 | 0,034 |
| random | 0,121 | 0,039 | 0,009 | 0,111 | 0,041 | 0,008 |

Bảng đủ ở [rq4_groups.csv](5_1_results/rq4_groups.csv). Nhóm đuôi gồm 12 CWE nhưng chỉ chiếm khoảng 20% dữ liệu train. **Ở nhóm đuôi, không mô hình nào vượt 0,10 accuracy hay 0,07 F1.**

C0 có accuracy đuôi cao nhất (0,090), nhưng F1 đuôi chỉ 0,034. Nó đoán lớp đuôi thường xuyên nên trúng được vài mẫu, đổi lại precision rất thấp. Đây là ví dụ cụ thể vì sao phải đọc accuracy cạnh F1.

### 6.2. Theo CWE

![F1 theo CWE](5_1_results/rq4_per_cwe.png)

- **F1 theo CWE tương quan dương với số mẫu train ở mọi mô hình.** Spearman là 0,454 với CodeBERT 4 đoạn, 0,468 với token_nodes, và từ 0,606 đến 0,672 với ba cấu hình GGNN-B. GNN phụ thuộc vào kích thước lớp nhiều hơn mô hình đọc token.
- **Bốn CWE không mô hình nào nhận ra** trong năm mô hình ở hình: CWE-835 (vòng lặp vô hạn), CWE-400, CWE-401 và CWE-770. Cả bốn thuộc họ tài nguyên và rò rỉ bộ nhớ, đều ở nhóm đuôi, và chỉ có 4 đến 10 mẫu test.
- **CWE-59 và CWE-22 (đường dẫn tệp) được mô hình đọc token nhận ra tốt hơn hẳn.**
  - CWE-59: token_nodes 0,345, CodeBERT 0,426. Ba GNN trong hình chỉ từ 0 đến 0,032.
  - CWE-22: token_nodes 0,375, CodeBERT 0,311. Ba GNN trong hình từ 0,137 đến 0,230.

  Báo cáo 4.5 đã giải thích: Task 4.0 hạ chữ thường và thay chuỗi ký tự bằng `<STR>`, nên graph mất đúng dấu hiệu từ vựng của hai lớp này.
- **CWE-189 và CWE-369 (số học) thì ngược lại.** GNN có điểm (GGNN-B mặc định 0,116 và 0,068), trong khi token_nodes và CodeBERT đều bằng 0. Đây là chỗ duy nhất GNN nhỉnh hơn mô hình token một cách nhất quán, gợi ý cấu trúc phép tính có ích cho lỗi số học. Với 27 và 13 mẫu test, đây chỉ là quan sát, chưa phải kết luận.

### 6.3. Mẫu bị loại ở bước trích graph

Task 3.3 loại 1.278 trên 9.077 mẫu (14,1%). Nhưng **tỷ lệ loại rất khác nhau theo CWE**: từ 1,0% (CWE-295) tới 29,1% (CWE-400), 24,8% (CWE-120) và 23,0% (CWE-415) ([rq4_extraction_failure.csv](5_1_results/rq4_extraction_failure.csv)). Các lớp mất nhiều mẫu nhất đều là lớp đuôi vốn đã ít mẫu.

Mô hình text của 4.5 dùng đúng 7.799 mẫu như GNN, nên so sánh vẫn công bằng. Tuy vậy, tập dữ liệu sau trích xuất **lệch hơn** tập gốc. Task 5.2 kiểm tra mối liên hệ giữa tỷ lệ bị loại và F1 theo CWE.

## 7. Giới hạn

- **CI bootstrap của Phase 4 chỉ dựa trên seed 42**, vì các task trước chỉ lưu confusion matrix của seed đầu tiên. Bootstrap so hai mô hình là bootstrap độc lập nên thận trọng. Mục 4.2 cho thấy bootstrap ghép cặp ba seed cho khoảng hẹp hơn khoảng 2,2 lần, nên một số kết luận "không phân biệt được" hay "yếu" giữa các GNN có thể là "vững" nếu có prediction từng mẫu. Các kết luận "vững" của RQ1 không bị ảnh hưởng, vì bootstrap độc lập chỉ có thể làm khoảng rộng ra.
- **Baseline token phải chạy lại trên máy CPU.** Hồi quy logistic của baseline lệch ở chữ số thập phân thứ ba khi đổi loại CPU: máy GPU của Kaggle lệch 0,0028 trong Task 5.2. Lần chạy lại cho 5.1 làm trên máy CPU nên trùng tuyệt đối.
- **Ba seed là ít.** Độ lệch chuẩn theo seed chỉ là ước lượng thô.
- **Phiên chạy là nguồn bất định riêng.** Cùng cấu hình, cùng seed, ba phiên lệch tới 0,013 (mục 2.2). Các so sánh trong bảng 2.1 giữa các task khác nhau đều mang thêm nguồn nhiễu này.
- **Ranh giới nhóm lớp 50% và 80%** là một lựa chọn. Ranh giới 50% lấy theo Task 4.3. Ranh giới 80% không có trong bài LIVABLE mà do nhóm đặt.
- **Rò rỉ nhỏ ở `seen_project`:** một cặp hàm trùng giữa validation và test (Task 4.4), chiếm 0,13% tập test. Không ảnh hưởng `project_wise`.
- **Không so trực tiếp với bài báo.** Các bài Devign, ReVeal, LIVABLE, Vul-LMGNNs và EMNLP 2024 dùng split ngẫu nhiên, dataset hoặc tập CWE khác, và nhiều bài báo accuracy hay weighted-F1. RQ3 cho thấy chỉ riêng việc cho project lặp lại đã làm điểm tăng tới 2,2 lần. Số của nhóm chỉ so được qua các baseline chạy trên cùng split.

## 8. Kết luận

1. **RQ1: không.**
   - Cả 14 biến thể GNN đều thấp hơn baseline token_nodes, 27 trên 28 phép so ở mức vững.
   - Trên `project_wise`, 6 GNN còn chưa tách vững được khỏi dự đoán ngẫu nhiên.
   - CodeBERT 4 đoạn chỉ ngang token_nodes (0,1008 so với 0,1000). Chênh lệch "vững" với token_method từng báo trước đây không còn khi baseline có khoảng tin cậy.
2. **RQ2: không có bằng chứng cạnh ngữ nghĩa giúp ích.**
   - Không cặp Graph A với Graph B nào của Phase 4 cho khác biệt vững.
   - "Tín hiệu dương" GCN L1 của 4.1c không qua được bootstrap, và bị ba trên bốn metric phụ phủ định.
   - Ablation cùng phiên của 5.3 cho chiều ngược lại: chỉ AST vững hơn đủ ba loại cạnh trên `seen_project`.
   - Chi phí của Graph B thì chắc chắn: thêm 48% đến 78% thời gian, 1,5 đến 2,1 lần bộ nhớ, gấp 4,8 lần số cạnh.
3. **RQ3: đánh giá trên project đã thấy thổi phồng điểm 1,35 đến 2,2 lần.** Baseline token hưởng lợi nhiều nhất. CodeBERT 4 đoạn và GGNN-B đủ ba loại cạnh hưởng lợi ít nhất.
4. **RQ4: kích thước lớp quyết định phần lớn, nhất là với GNN.**
   - Nhóm đuôi gồm 12 CWE, không mô hình nào vượt 0,07 F1.
   - Lớp có dấu hiệu từ vựng rõ như CWE-22 và CWE-59 được mô hình đọc token nhận ra tốt hơn hẳn.
   - Lớp số học CWE-189 và CWE-369 là chỗ duy nhất GNN nhỉnh hơn.
5. **Về phương pháp đánh giá:**
   - Bất định do tập test lớn gấp 4 đến 7 lần bất định do seed. Bất định do phiên chạy (0,013) cũng ngang mọi chênh lệch giữa các GNN. Quy tắc "vượt độ lệch chuẩn" của các task trước nên luôn đi kèm bootstrap, và tốt nhất là bootstrap ghép cặp trên prediction từng mẫu.
   - Accuracy không dùng được để xếp hạng: baseline majority có accuracy cao hơn cả 14 GNN trên `project_wise`.
   - Validation `project_wise` dự báo thứ hạng test kém (Spearman 0,441), nên tinh chỉnh bằng validation trên protocol này có giá trị hạn chế.
