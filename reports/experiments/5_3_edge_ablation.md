# Báo cáo Task 5.3: Ablation loại cạnh của GGNN trên Graph B

Mã: `src/training/edge_ablation.py`, notebook ghim commit `7f02c3553dc7`. Notebook: [5_3_edge_ablation.ipynb](../../notebooks/5_3_edge_ablation.ipynb).

> **Trạng thái.** Báo cáo này chốt **thiết kế và giả thuyết đăng ký trước**, viết trước khi có kết quả như cách làm của Task 4.3. Mục kết quả để trống cho tới khi notebook chạy xong trên Kaggle GPU. Không có con số nào dưới đây là ước lượng.

## 1. Vì sao cần task này

Task 5.1 cho thấy chưa cặp Graph A với Graph B nào khác biệt vững. Tuy vậy, các cặp đó đều so hai graph **ở hai phiên chạy khác nhau**. Task 4.2 đã đo được cùng một cấu hình chạy ở hai phiên lệch tới 0,011 Macro-F1. Các cặp đó cũng không tách được đóng góp riêng của CFG với DATA_DEP. Task 5.3 sửa cả hai điểm: mọi nhánh chạy **trong cùng một phiên**, cùng cấu hình, và chỉ khác nhau ở tập loại cạnh.

## 2. Thiết kế

**Đo tác động, không chọn cấu hình.** Giống Task 4.3:

- Bốn nhánh được đăng ký trước cùng giả thuyết trong `src/training/edge_ablation.py`.
- Mỗi nhánh chạy ba seed (42, 43, 44) trên hai protocol, tổng 24 lần chạy.
- Test được báo cho **cả bốn** nhánh. Không thêm bớt nhánh sau khi thấy kết quả.

Mọi nhánh dùng cấu hình C0 của Task 4.3, tức cấu hình L1 của Task 4.2: GGNN, 2 lớp, dim 128, class-weighted cross-entropy, không khởi tạo CodeBERT.

| Nhánh | Cạnh giữ lại | `--edge-types` | Giả thuyết |
| :--- | :--- | :--- | :--- |
| **F0** | AST, CFG, DATA_DEP | `0 1 2` | Đối chứng, huấn luyện lại trong cùng phiên |
| **A1** | AST, DATA_DEP | `0 2` | Nếu luồng điều khiển mang tín hiệu riêng cho CWE thì bỏ CFG làm Macro-F1 giảm |
| **A2** | AST, CFG | `0 1` | Nếu phụ thuộc dữ liệu mang tín hiệu riêng, nhất là cho lỗi bộ nhớ và số học, thì bỏ DATA_DEP làm Macro-F1 giảm |
| **A3** | AST | `0` | Nếu cạnh ngữ nghĩa nói chung có ích thì chỉ giữ AST làm Macro-F1 giảm |

**A3 chính là GGNN-A ở cấu hình L1**, ô còn thiếu khi so Graph A với Graph B ở Task 4.2. Notebook kiểm tra điều này trên dữ liệu thật: với từng mẫu test, so tập cạnh AST của Graph B với tập cạnh của Graph A, rồi báo số mẫu trùng hoàn toàn. Kỳ vọng là 936/936 và 763/763; nếu thấp hơn thì không được gọi A3 là GGNN-A.

**Thiết kế 2 × 2.** Bốn nhánh là bốn ô của bảng có hoặc không CFG × có hoặc không DATA_DEP. Ngoài so từng nhánh với F0, notebook ước lượng thêm:

- tác động chính của CFG: trung bình của (F0 − A1) và (A2 − A3);
- tác động chính của DATA_DEP: trung bình của (F0 − A2) và (A1 − A3);
- tương tác: (F0 − A1) − (A2 − A3).

Tương tác khác 0 nghĩa là hai loại cạnh bổ sung hoặc thay thế nhau.

## 3. Cách kết luận

Mỗi nhánh được so với F0 bằng **ba nguồn bằng chứng**, cùng khung với Task 5.1:

1. **Theo seed.** Quy tắc của đồ án: |Δ Macro-F1 trung bình| vượt độ lệch chuẩn lớn hơn của hai nhánh.
2. **Theo mẫu test.** Bootstrap **ghép cặp**: mỗi lần rút cùng một tập chỉ số mẫu test cho cả hai nhánh và cả ba seed, tính Δ trung bình qua seed. Kết luận cần CI 95% của Δ không chứa 0. Ghép cặp loại bỏ phần nhiễu chung do hai nhánh chấm trên cùng mẫu, nên chặt hơn bootstrap độc lập của 5.1. Cách này dùng được vì mọi nhánh lưu `predictions.csv`.
3. **Theo metric.** Đa số trong weighted-F1, MCC, accuracy, macro recall cùng dấu với Δ Macro-F1.

Kết luận "khác biệt vững" khi cả ba đạt, "khác biệt yếu" khi chỉ seed hoặc bootstrap đạt, "không phân biệt được" khi cả hai đều không đạt.

Ngoài Macro-F1 tổng, notebook báo thêm:

- Δ theo nhóm lớp đầu, giữa, đuôi (cùng ranh giới với 5.1);
- Δ F1 theo họ CWE, để kiểm tra phần "lỗi bộ nhớ và số học" của giả thuyết A2;
- chi phí của từng nhánh: số cạnh trung bình, giây mỗi lần chạy, VRAM đỉnh.

## 4. Kết quả

Chờ chạy notebook trên Kaggle. Các tệp sẽ có trong `results_5_3/` và `figures_5_3/`, gồm:

- `arm_summary.csv`, `effect_vs_f0.csv`, `paired_bootstrap.csv`, `factorial_effects.csv`
- `group_scores.csv`, `family_delta_f1.csv`, `cost.csv`
- `effect_test_macro_f1.png`, `paired_bootstrap.png`, `per_cwe_delta.png`

Sau đó chạy lại notebook 5.1 với `ABLATION_RESULTS` trỏ vào `results_5_3/` để thêm các cặp ablation vào bảng RQ2.

## 5. Giới hạn đã biết trước

- **Chỉ một kiến trúc.** GCN bỏ qua loại cạnh: `edge_type` bị bỏ khi truyền tin. Ablation loại cạnh vì thế chỉ có nghĩa với GGNN.
- **Bỏ cạnh làm đổi cả cấu trúc graph lẫn số bước lan truyền thông tin hiệu dụng.** Với 2 lớp, một node trong A3 chỉ thấy lân cận AST cách 2 bước. Δ đo tổng hiệu ứng của loại cạnh với cấu hình này, không tách được "thông tin ngữ nghĩa" khỏi "kết nối xa hơn".
- **Cấu hình L1 được chọn trên Graph B.** Các nhánh ít cạnh hơn có thể cần cấu hình khác. Đây là lựa chọn có chủ ý để chỉ đổi một yếu tố.
