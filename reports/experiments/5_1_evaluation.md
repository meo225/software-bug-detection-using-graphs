# Báo cáo Task 5.1: Tổng hợp đánh giá và trả lời RQ1 đến RQ4

Dữ liệu: kết quả đã commit của [Task 4.1a](../graph/4_1a_baselines_gnn.md), [4.1b và 4.1c](../graph/4_1b_gcn_tuning.md), [4.2](../graph/4_2_ggnn_tuning.md), [4.3](../graph/4_3_paper_experiments.md), [4.5](../graph/4_5_text_baseline.md). Không huấn luyện lại mô hình nào.
Mã: `src/evaluation/synthesis.py` và `src/evaluation/statistics.py`. Kết quả trong `5_1_results/` chạy ở commit `863e43cbc0d9`; notebook ghim commit `7f02c3553dc7`, chỉ khác ở việc bỏ một hàm không dùng.
Notebook nguồn: [5_1_evaluation.ipynb](../../notebooks/5_1_evaluation.ipynb). Notebook đã thực thi: [bản chạy trên máy cá nhân](5_1_evaluation_run.ipynb).
Kết quả: [bảng và hình](5_1_results/).

> **Trạng thái.** Mọi số trong báo cáo này tính từ tệp đã commit nên trùng nhau dù chạy ở đâu. Riêng **khoảng tin cậy bootstrap của bốn baseline 4.1a** cần chạy notebook trên Kaggle với dataset `DiverseVul 9077 - Joern code graphs`, vì Task 4.1a không commit confusion matrix của baseline. Bản hiện tại so với baseline bằng hai nguồn bằng chứng (seed và metric phụ) thay vì ba. Phần ablation của RQ2 chờ Task 5.3.

## 1. Thiết kế đánh giá

### 1.1. Vì sao không dùng một con số

Mọi task trước kết luận bằng một quy tắc: chênh lệch Macro-F1 trung bình phải vượt độ lệch chuẩn lớn hơn giữa hai bên qua ba seed. Quy tắc này chỉ đo **một** nguồn bất định là việc huấn luyện. Nó bỏ qua nguồn thứ hai: tập test chỉ có 936 mẫu (`project_wise`) và 763 mẫu (`seen_project`) chia cho 23 lớp, trong đó 12 lớp có ít hơn 15 mẫu test. Một hai mẫu đổi nhãn dự đoán là F1 của lớp đó nhảy mạnh, kéo theo Macro-F1.

Task 5.1 vì vậy yêu cầu **ba nguồn bằng chứng độc lập** cho mọi kết luận "A khác B":

| Nguồn | Câu hỏi | Cách đo |
| :--- | :--- | :--- |
| Theo seed | Chênh lệch có vượt dao động do huấn luyện không? | `|Δ| >` độ lệch chuẩn lớn hơn qua 3 seed (quy tắc cũ) |
| Theo mẫu test | Chênh lệch có vượt dao động do tập test nhỏ không? | CI 95% bootstrap của Δ không chứa 0 |
| Theo metric | Các metric khác có cùng chiều không? | Đa số trong weighted-F1, MCC, accuracy, macro recall cùng dấu với Δ Macro-F1 |

| Kết luận | Điều kiện |
| :--- | :--- |
| **khác biệt vững** | Mọi nguồn có mặt cùng đạt |
| **khác biệt yếu** | Quy tắc seed hoặc bootstrap đạt, nhưng không đủ mọi nguồn |
| **không phân biệt được** | Cả quy tắc seed lẫn bootstrap đều không đạt, kể cả khi metric phụ cùng dấu |

Metric phụ cùng dấu **không bao giờ** tự nó thành bằng chứng, vì cùng chiều mà không vượt nhiễu thì vẫn là nhiễu.

### 1.2. Bootstrap từ confusion matrix

Macro-F1, weighted-F1, accuracy, MCC, macro precision và macro recall đều chỉ phụ thuộc vào confusion matrix. Rút lại mẫu test có hoàn lại vì thế tương đương đúng với rút đa thức trên các ô của confusion matrix. Nhờ đó 5.1 tính được khoảng tin cậy mà không cần prediction từng mẫu. Hàm `scores_from_confusion` được kiểm thử khớp tuyệt đối với `classification_report` của đồ án.

Các task trước chỉ lưu confusion matrix của **seed 42**, nên CI tính trên seed 42. Khi so hai mô hình, hai bên được rút **độc lập**. Hai mô hình chấm trên cùng tập test thường tương quan dương, nên cách này cho khoảng **rộng hơn** bootstrap ghép cặp, tức là thận trọng. Task 5.3 lưu prediction từng mẫu nên dùng được bootstrap ghép cặp chặt hơn.

**Kiểm tra toàn vẹn trước khi dùng.** 24 confusion matrix (12 phương pháp học được × 2 protocol) đều được tính lại thành metric và so với dòng seed 42 trong `results.csv`. Tất cả khớp tuyệt đối ([confusion_check.csv](5_1_results/confusion_check.csv)). Nếu một ma trận thuộc lần chạy khác, notebook đã dừng.

### 1.3. So sánh khai báo trước

Danh sách phép so sánh nằm trong `synthesis.py` (`RQ1_REFERENCES`, `RQ2_PAIRS`, `ABLATION_PAIRS`) trước khi nhìn bảng. RQ1 so **mọi** mô hình học được với từng baseline, không chọn ra mô hình tốt nhất trên test để so.

### 1.4. Nhóm lớp đầu, giữa, đuôi

Nhóm được tính **chỉ từ số mẫu train** của từng protocol theo tỷ lệ cộng dồn, kiểu LIVABLE: các lớp nhiều mẫu nhất cộng dồn tới 50% tập train là nhóm đầu, tới 80% là nhóm giữa, còn lại là nhóm đuôi. Ranh giới 50% trùng với `head_class_mask` mà loss thích nghi của Task 4.3 dùng, nên "nhóm đầu" mang cùng nghĩa ở hai task. Cả hai protocol cho 5 CWE đầu, 6 CWE giữa, 12 CWE đuôi.

Lưu ý khác với bảng nhóm trong báo cáo 4.3 và 4.5: hai báo cáo đó chia theo **số mẫu test**. Chia theo test làm CWE-416 (593 mẫu train, chỉ 32 mẫu test) rơi vào nhóm giữa, trong khi với mô hình nó là lớp lớn. Chia theo train phản ánh đúng lượng dữ liệu mô hình được học.

## 2. Bảng tổng hợp

### 2.1. Test `project_wise`

Trung bình ± độ lệch chuẩn qua 3 seed, `ddof = 0`. Cột seed 42 cho điểm của seed 42 cùng CI 95% bootstrap, 2.000 lần rút.

| Phương pháp | Macro-F1 | Seed 42 [CI 95%] | weighted-F1 | MCC | accuracy | macro recall | CWE F1 = 0 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CodeBERT 4 đoạn (4.5) | **0,1008 ± 0,0042** | 0,105 [0,081; 0,125] | 0,1637 | 0,0930 | 0,1788 | 0,1068 | 12,3 |
| token_nodes (4.1a) | 0,1000 ± 0,0000 | chờ Kaggle | 0,1495 | 0,0868 | 0,1656 | 0,1205 | 10,0 |
| token_method (4.1a) | 0,0875 ± 0,0000 | chờ Kaggle | 0,1418 | 0,0727 | 0,1528 | 0,1042 | 10,0 |
| CodeBERT 2 đoạn (4.5) | 0,0813 ± 0,0269 | 0,106 [0,080; 0,129] | 0,1316 | 0,0690 | 0,1578 | 0,0914 | 12,7 |
| GGNN-B mặc định (4.1a) | 0,0712 ± 0,0049 | 0,077 [0,060; 0,094] | 0,1099 | 0,0372 | 0,1111 | 0,0771 | 10,3 |
| GCN-A mặc định (4.1a) | 0,0664 ± 0,0088 | 0,055 [0,033; 0,074] | 0,0897 | 0,0342 | 0,0905 | 0,0859 | 8,0 |
| GGNN-A mặc định (4.1a) | 0,0663 ± 0,0075 | 0,060 [0,040; 0,080] | 0,1072 | 0,0374 | 0,1129 | 0,0779 | 9,3 |
| GCN-B L1 (4.1c) | 0,0650 ± 0,0049 | 0,060 [0,044; 0,076] | 0,1069 | 0,0307 | 0,1058 | 0,0716 | 9,0 |
| GGNN-B tinh chỉnh L1 (4.2) | 0,0579 ± 0,0106 | 0,060 [0,045; 0,075] | 0,1043 | 0,0292 | 0,1075 | 0,0621 | 11,3 |
| GCN-A tinh chỉnh L1 (4.1b) | 0,0552 ± 0,0051 | 0,051 [0,038; 0,065] | 0,1088 | 0,0324 | 0,1122 | 0,0597 | 11,3 |
| GCN-B mặc định (4.1a) | 0,0551 ± 0,0121 | 0,061 [0,042; 0,080] | 0,0830 | 0,0216 | 0,0823 | 0,0694 | 9,7 |
| P1 khởi tạo CodeBERT (4.3) | 0,0532 ± 0,0025 | 0,050 [0,036; 0,063] | 0,0939 | 0,0413 | 0,0994 | 0,0718 | 11,0 |
| P2 loss thích nghi (4.3) | 0,0532 ± 0,0097 | 0,042 [0,031; 0,052] | 0,0948 | 0,0296 | 0,1015 | 0,0630 | 11,3 |
| C0 đối chứng (4.3) | 0,0520 ± 0,0099 | 0,052 [0,036; 0,068] | 0,0796 | 0,0178 | 0,0819 | 0,0670 | 10,3 |
| random (4.1a) | 0,0393 ± 0,0039 | chờ Kaggle | 0,0777 | 0,0016 | 0,0755 | 0,0422 | 11,3 |
| majority (4.1a) | 0,0100 ± 0,0000 | chờ Kaggle | 0,0301 | 0,0000 | 0,1303 | 0,0435 | 22,0 |

Bảng `seen_project` đầy đủ ở [master_seen_project.csv](5_1_results/master_seen_project.csv). Thứ tự đầu bảng ở đó: token_method 0,1701, token_nodes 0,1541, CodeBERT 2 đoạn 0,1458, CodeBERT 4 đoạn 0,1358, rồi mọi GNN từ 0,1188 (P1) xuống 0,0897 (GCN-B mặc định).

![Macro-F1 kèm hai loại bất định](5_1_results/forest_macro_f1.png)

### 2.2. Nguồn bất định lớn nhất là tập test, không phải seed

Đây là phát hiện quan trọng nhất của task này về phương pháp đánh giá.

| Protocol | Độ lệch chuẩn theo seed, trung vị | Độ rộng CI 95% bootstrap, trung vị | Tỷ lệ |
| :--- | ---: | ---: | ---: |
| project_wise | 0,0075 | 0,0335 | ≈ 4,5 lần |
| seen_project | 0,0059 | 0,0443 | ≈ 7,5 lần |

**Bất định do tập test lớn gấp 4 đến 7 lần bất định do seed.** Quy tắc "vượt độ lệch chuẩn" của các task trước vì thế dễ dãi: nó có thể tuyên bố một chênh lệch 0,01 là thật trong khi chỉ riêng việc rút lại tập test đã làm Macro-F1 dao động ±0,017. Trên hình, CI bootstrap của mọi biến thể GNN chồng lên nhau ở cả hai protocol.

### 2.3. Các metric có đồng thuận không

Tương quan hạng Spearman giữa xếp hạng theo Macro-F1 và theo metric khác, trên 16 phương pháp:

| Metric | project_wise | seen_project |
| :--- | ---: | ---: |
| weighted-F1 | 0,903 | 0,924 |
| macro precision | 0,897 | 0,947 |
| macro recall | 0,897 | 0,974 |
| MCC | 0,882 | 0,932 |
| **accuracy** | **0,691** | 0,853 |

Macro-F1, MCC, weighted-F1 và macro recall xếp hạng gần như giống nhau, nên thứ hạng ở mục 2.1 không phải là sản phẩm riêng của Macro-F1. **Accuracy lệch nhiều nhất**, và lý do thấy ngay trong bảng: baseline majority, luôn đoán CWE-476, có accuracy 0,1303, **cao hơn 8 trên 12 biến thể GNN** trong khi Macro-F1 chỉ 0,0100 và MCC đúng bằng 0. Accuracy không dùng được để xếp hạng trên dữ liệu mất cân bằng này. Lựa chọn Macro-F1 làm metric chính từ Task 1.4 là đúng.

**Validation có dùng được để chọn mô hình không.** Spearman giữa Macro-F1 validation và test qua 14 phương pháp có validation là **0,495 trên `project_wise`** và 0,842 trên `seen_project`. Trên protocol chính, thứ hạng ở validation chỉ dự báo được một nửa thứ hạng ở test. Điều này khớp với phân tích độ nhạy của Task 4.2 (Spearman 0,36 giữa bảy cấu hình) và giải thích vì sao tinh chỉnh bằng validation ở 4.1b và 4.2 không cải thiện test.

## 3. RQ1. Biểu diễn graph có hơn baseline chỉ dùng mã nguồn và token không?

**Không.** Đếm kết luận trên cả 12 GNN và 2 cấu hình CodeBERT ([rq1_vs_baselines.csv](5_1_results/rq1_vs_baselines.csv)):

| So với | Protocol | Thấp hơn, vững | Không phân biệt được | Cao hơn, vững |
| :--- | :--- | ---: | ---: | ---: |
| token_nodes | project_wise | **10** (mọi GNN) | 2 (hai CodeBERT) | 0 |
| token_nodes | seen_project | **11** (mọi GNN, CodeBERT 4 đoạn) | 1 (CodeBERT 2 đoạn) | 0 |
| token_method | project_wise | **10** (mọi GNN) | 1 (CodeBERT 2 đoạn) | 1 (CodeBERT 4 đoạn) |
| token_method | seen_project | **12** (mọi mô hình) | 0 | 0 |
| random | cả hai | 0 | 0 | **12** (mọi mô hình) |

- **Mọi biến thể GNN thua cả hai baseline token** ở cả hai protocol. Mỗi phép so đều vượt độ lệch chuẩn và cả bốn metric phụ cùng chiều. Khoảng cách tới token_nodes trên `project_wise` từ −0,029 (GGNN-B mặc định, GNN tốt nhất) đến −0,048 (C0).
- **Mọi mô hình học được hơn baseline ngẫu nhiên** một cách vững, nên mô hình graph có học được tín hiệu. Tín hiệu đó yếu hơn một túi token với hồi quy logistic.
- **Mô hình text CodeBERT 4 đoạn ngang token_nodes trên `project_wise`** (Δ = +0,0008, không phân biệt được) và hơn token_method một cách vững (Δ = +0,0133). Trên `seen_project` nó thua cả hai baseline token.

Kết luận: trên split chống leakage của nhóm, **biểu diễn graph không cải thiện phân loại CWE so với baseline token**, và mô hình pretrained trên văn bản mới chỉ bắt kịp baseline token. Lưu ý: vì baseline token xác định (độ lệch chuẩn 0), so sánh hiện dựa vào độ lệch chuẩn của phía mô hình; CI bootstrap của baseline sẽ được thêm khi chạy trên Kaggle. Với khoảng cách 0,03 đến 0,05 và CI bootstrap của mọi GNN nằm dưới 0,095 ở `project_wise`, kết luận về GNN khó đổi chiều.

## 4. RQ2. AST kèm CFG và DATA_DEP có hơn chỉ AST không, và tốn thêm bao nhiêu?

### 4.1. Ba cặp Graph A với Graph B cùng mô hình, cùng cấu hình

Δ = Graph B trừ Graph A. Dương nghĩa là Graph B cao hơn.

| Cặp | Protocol | Δ Macro-F1 | Quy tắc seed | CI 95% bootstrap | Metric phụ cùng dấu | Kết luận |
| :--- | :--- | ---: | :--- | :--- | ---: | :--- |
| GCN mặc định | project_wise | −0,0113 | trong độ lệch chuẩn | [−0,021; +0,034] | 4/4 | không phân biệt được |
| GCN mặc định | seen_project | −0,0136 | thấp hơn | [−0,052; +0,008] | 4/4 | khác biệt yếu |
| GGNN mặc định | project_wise | +0,0049 | trong độ lệch chuẩn | [−0,008; +0,044] | 1/4 | không phân biệt được |
| GGNN mặc định | seen_project | −0,0033 | trong độ lệch chuẩn | [−0,045; +0,019] | 4/4 | không phân biệt được |
| GCN L1 (4.1b, 4.1c) | project_wise | **+0,0098** | cao hơn | **[−0,014; +0,031]** | **1/4** | khác biệt yếu |
| GCN L1 (4.1b, 4.1c) | seen_project | +0,0026 | trong độ lệch chuẩn | [−0,054; +0,014] | 1/4 | không phân biệt được |

**Không cặp nào cho khác biệt vững.** Bốn trên sáu không phân biệt được, hai cặp còn lại chỉ là khác biệt yếu và **ngược chiều nhau**.

Đáng chú ý là cặp GCN L1 trên `project_wise`, mà báo cáo 4.2 sau khi gộp 4.1c gọi là "tín hiệu dương duy nhất cho Graph B trong toàn Phase 4". Dưới ba nguồn bằng chứng, tín hiệu đó không đứng vững: CI bootstrap chứa 0, và **ba trên bốn metric phụ đi ngược chiều** (weighted-F1 −0,0020, MCC −0,0017, accuracy −0,0064; chỉ macro recall +0,0118). Báo cáo 4.1b mục 6 đã nghi điều này; 5.1 xác nhận bằng số.

### 4.2. Chi phí

| Cặp | Giây/lần A → B | VRAM đỉnh A → B (MB) |
| :--- | ---: | ---: |
| GCN mặc định | 112 → 199 (+78%) | 889 → 1.897 (×2,1) |
| GGNN mặc định | 142 → 252 (+77%) | 1.130 → 1.989 (×1,8) |
| GCN L1 | 106 → 157 (+48%) | 979 → 1.431 (×1,5) |

Theo [báo cáo 3.3](../graph/3_3_extraction.md), Graph B có 13,3 triệu cạnh so với 2,78 triệu cạnh AST của Graph A, **gấp 4,8 lần**, chủ yếu do DATA_DEP (8,0 triệu). Số graph vượt ngưỡng kích thước là 997 so với 554. Bước trích graph bằng Joern là chung cho hai graph: cùng một lượt chạy cho ra cả A và B, cùng 1.278 mẫu thất bại, và thí điểm 3.2 đo trung vị 36,9 giây cho mỗi hàm.

**Trả lời RQ2:** chưa có bằng chứng CFG và DATA_DEP cải thiện phân loại CWE, trong khi chi phí huấn luyện tăng 48% đến 78% thời gian và 1,5 đến 2,1 lần bộ nhớ. Task 5.3 sẽ tách riêng đóng góp của CFG và DATA_DEP trên cùng một cấu hình, trong cùng một phiên, với bootstrap ghép cặp.

## 5. RQ3. Kết quả thay đổi thế nào giữa seen-project và unseen-project?

**Mọi mô hình học được và cả hai baseline token đều cao hơn trên `seen_project`.**

| Phương pháp | project_wise | seen_project | Chênh | Tỷ lệ | CI 95% bootstrap của chênh |
| :--- | ---: | ---: | ---: | ---: | :--- |
| token_method | 0,0875 | 0,1701 | +0,0826 | 1,94 | chờ Kaggle |
| P1 khởi tạo CodeBERT | 0,0532 | 0,1188 | +0,0655 | 2,23 | [+0,023; +0,081] |
| CodeBERT 2 đoạn | 0,0813 | 0,1458 | +0,0645 | 1,79 | [−0,003; +0,072] |
| token_nodes | 0,1000 | 0,1541 | +0,0541 | 1,54 | chờ Kaggle |
| C0 đối chứng | 0,0520 | 0,1026 | +0,0506 | 1,97 | [+0,016; +0,068] |
| CodeBERT 4 đoạn | 0,1008 | 0,1358 | +0,0350 | 1,35 | [−0,005; +0,063] |
| GGNN-B mặc định | 0,0712 | 0,0977 | +0,0264 | 1,37 | [−0,009; +0,044] |

Bảng đủ 16 phương pháp ở [rq3_protocol_gap.csv](5_1_results/rq3_protocol_gap.csv). Chênh lệch luôn dương, từ +0,026 đến +0,083, tức điểm trên `seen_project` cao gấp 1,35 đến 2,23 lần. Theo quy tắc seed, cả 14 phương pháp học được và baseline token đều cao hơn; theo bootstrap seed 42, 6 trên 12 mô hình có CI không chứa 0. Baseline majority và random không đổi giữa hai protocol, nên chênh lệch không đến từ việc tập test `seen_project` dễ hơn về phân bố lớp.

Hai điểm đáng chú ý:

- **Baseline token hưởng lợi nhiều nhất** (token_method gấp 1,94 lần). Một túi token học được từ vựng riêng của project: tên hàm, tên macro, tiền tố định danh. Khi project của test đã có trong train, những từ vựng đó trở thành tín hiệu.
- **Mô hình đọc nhiều ngữ cảnh nhất lệch ít nhất**: CodeBERT 4 đoạn gấp 1,35 lần, GGNN-B mặc định 1,37 lần. Đây là hai mô hình tổng quát tốt nhất sang project chưa thấy.

**Trả lời RQ3:** đánh giá trên project đã thấy thổi phồng điểm từ 1,35 đến 2,2 lần. Đây là lý do nhóm chọn `project_wise` làm protocol chính, và là lý do không được so số của nhóm với các bài báo chia ngẫu nhiên.

## 6. RQ4. CWE nào tốt, CWE nào kém?

### 6.1. Theo nhóm lớp

Test `project_wise`, accuracy gộp của nhóm (tổng số mẫu đúng chia tổng số mẫu, cách LIVABLE báo) và F1 trung bình trong nhóm:

| Phương pháp | Acc đầu | Acc giữa | Acc đuôi | F1 đầu | F1 giữa | F1 đuôi |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| CodeBERT 4 đoạn | **0,215** | 0,171 | 0,058 | **0,178** | 0,111 | 0,063 |
| token_nodes | 0,178 | **0,177** | 0,078 | 0,161 | **0,122** | **0,064** |
| GGNN-B mặc định | 0,134 | 0,103 | 0,046 | 0,131 | 0,085 | 0,040 |
| GGNN-B tinh chỉnh L1 | 0,120 | 0,113 | 0,044 | 0,107 | 0,080 | 0,026 |
| C0 đối chứng | 0,091 | 0,068 | **0,090** | 0,093 | 0,053 | 0,034 |
| random | 0,121 | 0,039 | 0,009 | 0,111 | 0,041 | 0,008 |

Bảng đủ ở [rq4_groups.csv](5_1_results/rq4_groups.csv). Nhóm đuôi gồm 12 CWE nhưng chỉ chiếm khoảng 20% dữ liệu train. **Ở nhóm đuôi, không mô hình nào vượt 0,10 accuracy hay 0,07 F1.** C0 có accuracy đuôi cao nhất (0,090) nhưng F1 đuôi chỉ 0,034: nó đoán lớp đuôi thường xuyên nên trúng vài mẫu, nhưng đổi lại precision rất thấp. Đây là ví dụ cụ thể vì sao phải đọc accuracy cạnh F1.

### 6.2. Theo CWE

![F1 theo CWE](5_1_results/rq4_per_cwe.png)

- **F1 theo CWE tương quan dương với số mẫu train** ở mọi mô hình: Spearman 0,454 (CodeBERT 4 đoạn), 0,468 (token_nodes), 0,606 đến 0,672 (ba cấu hình GGNN-B). GNN phụ thuộc vào kích thước lớp nhiều hơn mô hình đọc token.
- **Bốn CWE không mô hình nào nhận ra** trong năm mô hình ở hình: CWE-835 (vòng lặp vô hạn), CWE-400, CWE-401, CWE-770. Cả bốn thuộc họ tài nguyên và rò rỉ bộ nhớ, đều ở nhóm đuôi, và có 4 đến 10 mẫu test.
- **CWE-22 và CWE-59** (đường dẫn tệp) là hai lớp đuôi duy nhất được nhận ra tốt, nhưng **chỉ bởi mô hình đọc token**: token_nodes 0,375 và 0,345, CodeBERT 0,311 và 0,426, trong khi C0 chỉ 0,137 và 0. Báo cáo 4.5 đã giải thích: Task 4.0 hạ chữ thường và thay chuỗi ký tự bằng `<STR>` nên graph mất đúng dấu hiệu từ vựng của hai lớp này.
- **CWE-189 và CWE-369** (số học) ngược lại: GNN có điểm (GGNN-B mặc định 0,116 và 0,068) trong khi cả token_nodes và CodeBERT đều bằng 0. Đây là chỗ duy nhất GNN nhỉnh hơn mô hình token một cách nhất quán, gợi ý cấu trúc phép tính có ích cho lỗi số học. Với 27 và 13 mẫu test, đây chỉ là quan sát, chưa phải kết luận.

### 6.3. Mẫu bị loại ở bước trích graph

Task 3.3 loại 1.278 trên 9.077 mẫu (14,1%), nhưng **tỷ lệ loại rất khác nhau theo CWE**: từ 1,0% (CWE-295) tới 29,1% (CWE-400), 24,8% (CWE-120), 23,0% (CWE-415) ([rq4_extraction_failure.csv](5_1_results/rq4_extraction_failure.csv)). Các lớp mất nhiều mẫu nhất đều là lớp đuôi vốn đã ít mẫu. Mô hình text của 4.5 dùng đúng 7.799 mẫu như GNN nên so sánh vẫn công bằng, nhưng tập dữ liệu sau trích xuất **lệch hơn** tập gốc. Task 5.2 kiểm tra mối liên hệ giữa tỷ lệ bị loại và F1 theo CWE.

## 7. Giới hạn

- **Baseline 4.1a chưa có CI bootstrap** trong bản chạy hiện tại. Cần chạy notebook trên Kaggle với dataset Joern code graphs; notebook tự kiểm tra baseline tái lập đúng từng chữ số trước khi dùng.
- **CI bootstrap chỉ dựa trên seed 42**, vì các task trước chỉ lưu confusion matrix của seed đầu tiên. Bootstrap so hai mô hình là bootstrap độc lập nên thận trọng; bootstrap ghép cặp cần prediction từng mẫu, có ở Task 5.2 và 5.3.
- **Ba seed là ít.** Độ lệch chuẩn theo seed được ước lượng thô.
- **Ranh giới nhóm lớp 50% và 80%** là một lựa chọn. Ranh giới 50% lấy theo Task 4.3; ranh giới 80% không có trong bài LIVABLE mà do nhóm đặt.
- **Rò rỉ nhỏ ở `seen_project`**: một cặp hàm trùng giữa validation và test (Task 4.4), 0,13% test. Không ảnh hưởng `project_wise`.
- **Không so trực tiếp với bài báo.** Các bài Devign, ReVeal, LIVABLE, Vul-LMGNNs và EMNLP 2024 dùng split ngẫu nhiên, dataset hoặc tập CWE khác, và nhiều bài báo accuracy hoặc weighted-F1. RQ3 cho thấy chỉ riêng việc cho project lặp lại đã làm điểm tăng tới 2,2 lần. Số của nhóm chỉ so được qua các baseline chạy trên cùng split.

## 8. Kết luận

1. **RQ1: không.** Cả 12 biến thể GNN thua hai baseline token với khoảng cách vững ở cả hai protocol, dù đều hơn baseline ngẫu nhiên. Mô hình text CodeBERT bắt kịp baseline token trên `project_wise` (0,1008 so với 0,1000) nhưng không vượt.
2. **RQ2: chưa có bằng chứng.** Không cặp Graph A với Graph B nào cho khác biệt vững. "Tín hiệu dương" GCN L1 của 4.1c không qua được bootstrap và bị ba trên bốn metric phụ phủ định. Chi phí của Graph B thì chắc chắn: thêm 48% đến 78% thời gian, 1,5 đến 2,1 lần bộ nhớ, gấp 4,8 lần số cạnh.
3. **RQ3: project đã thấy thổi phồng điểm 1,35 đến 2,2 lần**, nhiều nhất ở baseline token, ít nhất ở hai mô hình đọc nhiều ngữ cảnh nhất.
4. **RQ4: kích thước lớp quyết định phần lớn**, nhất là với GNN. Nhóm đuôi gồm 12 CWE không mô hình nào vượt 0,07 F1. Lớp có dấu hiệu từ vựng rõ như CWE-22, CWE-59 chỉ được mô hình đọc token nhận ra; lớp số học CWE-189, CWE-369 là chỗ duy nhất GNN nhỉnh hơn.
5. **Về phương pháp đánh giá: bất định do tập test lớn gấp 4 đến 7 lần bất định do seed.** Quy tắc "vượt độ lệch chuẩn" của các task trước nên luôn đi kèm bootstrap. Accuracy không dùng được để xếp hạng: baseline majority có accuracy cao hơn 8 trên 12 GNN. Validation `project_wise` chỉ dự báo được thứ hạng test ở mức Spearman 0,495, nên tinh chỉnh bằng validation trên protocol này có giá trị hạn chế.
