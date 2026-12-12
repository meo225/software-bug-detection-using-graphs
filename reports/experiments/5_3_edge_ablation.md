# Báo cáo Task 5.3: Ablation loại cạnh của GGNN trên Graph B

- **Mã:** `src/training/edge_ablation.py`.
- **Notebook:** [5_3_edge_ablation.ipynb](../../notebooks/5_3_edge_ablation.ipynb), ghim commit `7f02c3553dc7`. Bản đã chạy trên Kaggle GPU T4: [5_3_edge_ablation_run.ipynb](5_3_edge_ablation_run.ipynb).
- **Kết quả:**
  - [5_3_results/](5_3_results/): bảng và hình;
  - [5_3_results/arms/](5_3_results/arms/): kết quả từng nhánh, gồm `predictions.csv` của từng mẫu test.

Mục 1 đến 3 là thiết kế và giả thuyết, viết **trước** khi chạy và giữ nguyên. Kết quả ở mục 4.

## 1. Vì sao cần task này

Task 5.1 cho thấy chưa cặp Graph A với Graph B nào khác biệt vững. Có hai lý do khiến các cặp đó khó kết luận:
- **Hai graph chạy ở hai phiên khác nhau.** Task 4.2 đo được cùng một cấu hình, chạy ở hai phiên, lệch tới 0,011 Macro-F1.
- **Không tách được đóng góp riêng** của CFG với DATA_DEP.

Task 5.3 sửa cả hai điểm. Mọi nhánh chạy **trong cùng một phiên**, cùng cấu hình, và chỉ khác nhau ở tập loại cạnh.

## 2. Thiết kế

**Đo tác động, không chọn cấu hình.** Cách làm giống Task 4.3:
- Bốn nhánh được đăng ký trước, cùng giả thuyết, trong `src/training/edge_ablation.py`.
- Mỗi nhánh chạy ba seed (42, 43, 44) trên hai protocol, tổng 24 lần chạy.
- Test được báo cho **cả bốn** nhánh. Không thêm bớt nhánh sau khi thấy kết quả.

Mọi nhánh dùng cấu hình C0 của Task 4.3, tức cấu hình L1 của Task 4.2: GGNN, 2 lớp, dim 128, class-weighted cross-entropy, không khởi tạo CodeBERT.

| Nhánh | Cạnh giữ lại | `--edge-types` | Giả thuyết |
| :--- | :--- | :--- | :--- |
| **F0** | AST, CFG, DATA_DEP | `0 1 2` | Đối chứng, huấn luyện lại trong cùng phiên |
| **A1** | AST, DATA_DEP | `0 2` | Nếu luồng điều khiển mang tín hiệu riêng cho CWE thì bỏ CFG làm Macro-F1 giảm |
| **A2** | AST, CFG | `0 1` | Nếu phụ thuộc dữ liệu mang tín hiệu riêng, nhất là cho lỗi bộ nhớ và số học, thì bỏ DATA_DEP làm Macro-F1 giảm |
| **A3** | AST | `0` | Nếu cạnh ngữ nghĩa nói chung có ích thì chỉ giữ AST làm Macro-F1 giảm |

**A3 chính là GGNN-A ở cấu hình L1**, ô còn thiếu khi so Graph A với Graph B ở Task 4.2.
- **Cách kiểm tra:** với từng mẫu test, notebook so tập cạnh AST của Graph B với tập cạnh của Graph A, rồi báo số mẫu trùng hoàn toàn.
- **Kết quả:** **936/936** mẫu trên `project_wise` và **763/763** trên `seen_project`.

**Thiết kế 2 × 2.** Bốn nhánh là bốn ô của bảng có hoặc không CFG × có hoặc không DATA_DEP. Ngoài phép so từng nhánh với F0, notebook ước lượng thêm:
- **tác động chính của CFG:** trung bình của (F0 − A1) và (A2 − A3);
- **tác động chính của DATA_DEP:** trung bình của (F0 − A2) và (A1 − A3);
- **tương tác:** (F0 − A1) − (A2 − A3).

## 3. Cách kết luận

Mỗi nhánh được so với F0 bằng **ba nguồn bằng chứng**, cùng khung với Task 5.1:

1. **Theo seed.** Quy tắc của đồ án: |Δ Macro-F1 trung bình| phải vượt độ lệch chuẩn lớn hơn của hai nhánh.
2. **Theo mẫu test.** Dùng bootstrap **ghép cặp**: mỗi lần rút cùng một tập chỉ số mẫu test cho cả hai nhánh và cả ba seed, rồi tính Δ trung bình qua seed. Yêu cầu CI 95% của Δ không chứa 0.
3. **Theo metric.** Đa số trong weighted-F1, MCC, accuracy, macro recall phải cùng dấu với Δ Macro-F1.

Kết luận gồm ba mức:
- **khác biệt vững:** cả ba nguồn đạt;
- **khác biệt yếu:** chỉ seed hoặc bootstrap đạt;
- **không phân biệt được:** cả seed lẫn bootstrap đều không đạt.

## 4. Kết quả

### 4.1. Bốn nhánh

Trung bình ± độ lệch chuẩn qua 3 seed:

| Nhánh | Validation `project_wise` | Test `project_wise` | Validation `seen_project` | Test `seen_project` |
| :--- | ---: | ---: | ---: | ---: |
| F0 đủ ba loại cạnh | 0,0642 ± 0,0084 | 0,0653 ± 0,0032 | 0,1598 ± 0,0081 | 0,0939 ± 0,0051 |
| A1 bỏ CFG | 0,0653 ± 0,0021 | 0,0547 ± 0,0196 | 0,1607 ± 0,0156 | 0,1087 ± 0,0073 |
| A2 bỏ DATA_DEP | 0,0591 ± 0,0089 | 0,0606 ± 0,0081 | 0,1575 ± 0,0220 | 0,1010 ± 0,0055 |
| A3 chỉ AST | **0,0732 ± 0,0174** | **0,0690 ± 0,0022** | **0,1622 ± 0,0065** | **0,1115 ± 0,0112** |

**A3 chỉ giữ AST có Macro-F1 cao nhất ở cả bốn cột**, kể cả validation. Như vậy kết quả này không phải do chọn trên test.

![Macro-F1 test theo nhánh](5_3_results/effect_test_macro_f1.png)

### 4.2. So với F0

Bảng dưới là [effect_vs_f0.csv](5_3_results/effect_vs_f0.csv). Δ = F0 − nhánh: **âm nghĩa là bỏ cạnh làm điểm cao lên**.

| Nhánh | Protocol | Δ Macro-F1 | Quy tắc seed | Bootstrap ghép cặp 95% | Metric phụ cùng dấu | Kết luận |
| :--- | :--- | ---: | :--- | :--- | ---: | :--- |
| A1 bỏ CFG | project_wise | +0,0106 | trong độ lệch chuẩn | [−0,001; +0,021] | 3/4 | không phân biệt được |
| A2 bỏ DATA_DEP | project_wise | +0,0047 | trong độ lệch chuẩn | [−0,007; +0,017] | 1/4 | không phân biệt được |
| A3 chỉ AST | project_wise | −0,0036 | vượt | [−0,018; +0,011] | 3/4 | khác biệt yếu |
| A1 bỏ CFG | seen_project | **−0,0148** | vượt | **[−0,028; −0,001]** | 4/4 | **khác biệt vững** |
| A2 bỏ DATA_DEP | seen_project | −0,0070 | vượt | [−0,023; +0,009] | 4/4 | khác biệt yếu |
| A3 chỉ AST | seen_project | **−0,0176** | vượt | **[−0,030; −0,005]** | 4/4 | **khác biệt vững** |

Bootstrap ghép cặp cho từng metric ([paired_bootstrap.csv](5_3_results/paired_bootstrap.csv)):
- **A3 trên `seen_project`:** cả sáu metric đều có CI không chứa 0, cùng chiều A3 cao hơn F0.
- **A3 trên `project_wise`:** Macro-F1 không khác, nhưng **accuracy của A3 cao hơn một cách vững**: Δ = −0,021, CI [−0,037; −0,006].
- **A1 trên `project_wise`:** macro precision của F0 cao hơn một cách vững, Δ = +0,020, CI [+0,005; +0,035]. Đây là chỗ duy nhất trong 36 ô mà đủ ba loại cạnh tốt hơn có ý nghĩa.

![Bootstrap ghép cặp](5_3_results/paired_bootstrap.png)

**Đối chiếu với giả thuyết đăng ký trước:**

| Giả thuyết | `project_wise` | `seen_project` | Kết luận |
| :--- | :--- | :--- | :--- |
| A1: bỏ CFG làm giảm | Δ đúng chiều nhưng không phân biệt được. A1 không ổn định giữa các seed (độ lệch chuẩn 0,0196) | Ngược chiều, vững | **Không được ủng hộ** |
| A2: bỏ DATA_DEP làm giảm | Không phân biệt được | Ngược chiều, yếu | **Không được ủng hộ** |
| A3: bỏ cả hai làm giảm | Ngược chiều, yếu | Ngược chiều, vững | **Bị bác bỏ trên `seen_project`** |

### 4.3. Thiết kế 2 × 2

Trên Macro-F1 test, theo [factorial_effects.csv](5_3_results/factorial_effects.csv). Dương nghĩa là thêm loại cạnh đó làm điểm cao lên.

| Protocol | Tác động chính của CFG | Tác động chính của DATA_DEP | Tương tác | F0 − A3 |
| :--- | ---: | ---: | ---: | ---: |
| project_wise | +0,0011 | −0,0048 | +0,0189 | −0,0036 |
| seen_project | **−0,0127** | −0,0049 | −0,0042 | **−0,0176** |

- **Trên `seen_project`:** cả hai loại cạnh đều làm điểm giảm, và gần như cộng dồn (tương tác −0,004). CFG làm giảm nhiều hơn DATA_DEP.
- **Trên `project_wise`:** hai tác động chính gần 0. Tương tác +0,019 trông lớn, nhưng nó gần như hoàn toàn đến từ A1, nhánh có độ lệch chuẩn 0,0196 giữa các seed. Không nên đọc đây là bằng chứng hai loại cạnh bổ sung nhau.

### 4.4. Theo nhóm lớp và họ CWE

Bảng dưới là F1 trung bình theo nhóm lớp ([group_scores.csv](5_3_results/group_scores.csv)). Nhóm tính từ số mẫu train, cùng ranh giới với Task 5.1.

| Nhánh | `project_wise` đầu | giữa | đuôi | `seen_project` đầu | giữa | đuôi |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| F0 | 0,114 | 0,073 | **0,041** | 0,160 | 0,117 | 0,055 |
| A1 | 0,111 | 0,067 | 0,025 | 0,186 | 0,125 | **0,069** |
| A2 | 0,121 | **0,085** | 0,023 | 0,185 | 0,121 | 0,056 |
| A3 | **0,150** | 0,070 | 0,035 | **0,199** | **0,136** | 0,063 |

**Phần lợi của A3 nằm ở nhóm đầu:** +0,035 F1 trên `project_wise` và +0,039 trên `seen_project` so với F0. Trên `project_wise`, F0 có F1 nhóm đuôi cao nhất (0,041). Nhưng nhóm đuôi có 12 CWE với tổng 115 mẫu test, nên chênh lệch 0,006 đến 0,018 giữa các nhánh nằm trong nhiễu.

Giả thuyết A2 nói riêng về lỗi bộ nhớ và số học. Bảng dưới là Δ F1 trung bình theo họ CWE so với F0, test `project_wise` ([family_delta_f1.csv](5_3_results/family_delta_f1.csv)). **Âm nghĩa là bỏ cạnh làm giảm.**

| Họ | A1 bỏ CFG | A2 bỏ DATA_DEP | A3 chỉ AST |
| :--- | ---: | ---: | ---: |
| bộ đệm | −0,017 | −0,008 | +0,002 |
| con trỏ và vòng đời bộ nhớ | −0,013 | −0,003 | +0,025 |
| số học | −0,012 | −0,009 | **−0,025** |
| tài nguyên và từ chối dịch vụ | −0,008 | −0,006 | −0,021 |
| kiểm tra đầu vào và điều kiện lỗi | +0,003 | +0,017 | −0,004 |
| quyền và lộ thông tin | −0,004 | +0,001 | +0,043 |
| đường dẫn tệp | −0,027 | −0,035 | +0,010 |

- **Bỏ DATA_DEP làm F1 hai họ bộ nhớ và họ số học giảm**, đúng chiều giả thuyết A2. Nhưng mức giảm chỉ 0,003 đến 0,009, nhỏ hơn nhiều so với dao động F1 theo lớp. Không đủ để kết luận.
- **Họ số học là họ duy nhất giảm ở cả ba nhánh, và giảm nhiều nhất ở A3** (−0,025). Điều này khớp với quan sát ở Task 5.1: CWE-189 và CWE-369 là chỗ duy nhất GNN nhỉnh hơn mô hình đọc token. Cạnh ngữ nghĩa có thể có ích riêng cho lỗi số học. Với 3 CWE và khoảng 130 mẫu test, đây là giả thuyết cho việc tiếp theo, chưa phải kết quả.

![Δ F1 theo CWE](5_3_results/per_cwe_delta.png)

### 4.5. Chi phí

Bảng dưới là [cost.csv](5_3_results/cost.csv), cùng một phiên trên Kaggle T4. Giây/epoch tính bằng giây mỗi lần chạy chia cho số epoch đã chạy.

| Nhánh | Cạnh/graph test (`project_wise`) | Giây/epoch `project_wise` | Giây/epoch `seen_project` | VRAM đỉnh (MB) |
| :--- | ---: | ---: | ---: | ---: |
| F0 | 2.446 | 7,1 | 7,5 | 1.380 đến 1.408 |
| A1 | 2.025 | 6,2 | 6,6 | 1.281 đến 1.285 |
| A2 | 886 | 5,1 | 5,5 | 903 đến 939 |
| A3 | 465 | 4,3 | 4,6 | 880 đến 892 |

- **Phần lớn cạnh là DATA_DEP.** Bỏ nó (A2) giảm 64% số cạnh và khoảng một phần ba VRAM.
- **Mỗi epoch, A3 rẻ hơn F0 khoảng 40%.** Tổng thời gian mỗi lần chạy thì khác theo protocol, do dừng sớm:
  - trên `project_wise`, gần bằng nhau (131 so với 137 giây), vì A3 chạy nhiều epoch hơn trước khi dừng (30 so với 19);
  - trên `seen_project`, A3 nhanh hơn 43% (138 so với 241 giây).

## 5. Kết luận

1. **Không có bằng chứng CFG hay DATA_DEP cải thiện phân loại CWE** trên cấu hình L1 của nhóm.
   - Cả ba giả thuyết đăng ký trước đều không được ủng hộ.
   - Trên `seen_project`, giữ đủ ba loại cạnh còn **kém** chỉ giữ AST một cách vững: −0,018 Macro-F1, cả sáu metric cùng chiều. Bỏ riêng CFG cũng cho kết quả tương tự.
   - Trên `project_wise`, protocol chính, bốn nhánh không phân biệt được về Macro-F1. Chỉ AST có accuracy cao hơn một cách vững.
2. **Kết quả này khớp với Task 5.1** (RQ2: không cặp A/B nào của Phase 4 khác biệt vững), và **mạnh hơn** vì:
   - các nhánh chạy cùng phiên;
   - bootstrap ghép cặp ba seed cho CI hẹp hơn bootstrap độc lập của 5.1 khoảng 2,2 lần.
3. **Chi phí thì rõ ràng.** Đủ ba loại cạnh tốn 5,3 lần số cạnh, khoảng 1,6 lần VRAM và 1,65 lần thời gian mỗi epoch so với chỉ AST.
4. **Gợi ý cho Phase 6.** Mô hình demo dùng GGNN chỉ AST (A3) không mất gì về chất lượng so với Graph B, mà rẻ hơn. Nó vẫn thua baseline token theo Task 5.1, nên báo cáo phải nói rõ điều này.

## 6. Giới hạn

- **Chỉ một kiến trúc.** GCN bỏ qua loại cạnh vì `edge_type` không dùng khi truyền tin. Ablation loại cạnh vì thế chỉ có nghĩa với GGNN.
- **Bỏ cạnh làm đổi hai thứ cùng lúc:** cấu trúc graph và phạm vi lan truyền thông tin. Với 2 lớp, một node trong A3 chỉ thấy lân cận AST cách 2 bước. Δ đo tổng hiệu ứng của loại cạnh với cấu hình này. Nó không tách được "thông tin ngữ nghĩa" khỏi "kết nối xa hơn". Một giải thích khả dĩ cho việc nhiều cạnh lại kém: cạnh DATA_DEP và CFG nối các node xa nhau, nên với 2 lớp, biểu diễn bị làm mịn quá mức. Nhóm **chưa kiểm chứng** giải thích này.
- **Cấu hình L1 được chọn trên Graph B.** Các nhánh ít cạnh hơn có thể cần cấu hình khác. Đây là lựa chọn có chủ ý để chỉ đổi một yếu tố, và nó có lợi cho F0 chứ không có lợi cho A3.
- **Biến động giữa các phiên.** Cùng cấu hình F0, Task 4.2 cho 0,0579 và C0 của 4.3 cho 0,0520 trên `project_wise`, còn phiên này cho 0,0653. Vì vậy chỉ so các nhánh **trong** phiên này với nhau, không so với số của Phase 4.
- **A1 không ổn định trên `project_wise`:** độ lệch chuẩn 0,0196, gấp 6 lần F0. Seed 44 chỉ đạt 0,0275 Macro-F1, trong khi seed 42 và 43 đạt 0,073 và 0,064. Bỏ seed 44 thì A1 ngang F0. Ba seed không đủ để biết đây là điểm yếu thật của nhánh hay chỉ một lần huấn luyện hỏng.
