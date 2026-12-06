# Báo cáo Task 5.2: Phân tích lỗi, nhầm lẫn CWE và nhiễu nhãn

Mã: `src/evaluation/error_analysis.py`, `scripts/sample_label_audit.py`, notebook ghim commit `7f02c3553dc7`.
Notebook: [5_2_error_analysis.ipynb](../../notebooks/5_2_error_analysis.ipynb).
Kết quả: [5_2_results/](5_2_results/).

> **Trạng thái.** Báo cáo này mới chốt **thiết kế** và **bảng kiểm tra nhãn 50 mẫu**. Lần chạy Kaggle đầu tiên dừng ở bước so baseline (xem mục 1); notebook đã được sửa và cần chạy lại. Mục kết quả để trống cho tới khi notebook chạy xong trên Kaggle GPU. Phần kiểm tra nhãn cần người điền bảng. Không có con số nào dưới đây là ước lượng.

## 1. Mô hình được phân tích và lý do

Các task trước chỉ lưu confusion matrix của seed 42, không lưu prediction từng mẫu. Muốn biết mô hình sai ở **mẫu nào** thì phải huấn luyện lại. Notebook làm hai việc:

- **GGNN trên Graph B, cấu hình L1** đã cố định ở Task 4.2, đúng cấu hình C0 của Task 4.3. Huấn luyện lại 3 seed × 2 protocol với `--save-predictions`. Không đổi siêu tham số nào, theo quy ước "5.2 dùng cấu hình đã chốt ở 4.2".
- **Baseline `token_nodes` của 4.1a** chạy lại với `--save-predictions` để làm đối chứng. Một lỗi chỉ đáng quy cho biểu diễn graph khi baseline đọc cùng hàm lại không mắc. Notebook so baseline chạy lại với `baselines_results.csv` đã commit trước khi dùng (`synthesis.baseline_reproduction`). Có hai mức kiểm tra:
  - `majority` và `random` phải trùng tuyệt đối.
  - Hai baseline token fit hồi quy logistic bằng lbfgs, mà kết quả lệch ở chữ số thập phân thứ ba khi đổi loại CPU, nên chỉ cần lệch dưới 0,01. Độ lệch thực tế được ghi vào `baseline_reproduction.csv`.

  Lần chạy đầu trên Kaggle dừng ở bước này. Khi đó notebook còn đòi trùng tuyệt đối, trong khi máy GPU của Kaggle cho baseline token lệch 0,0028 so với máy CPU đã chạy Task 4.1a. Cùng mã, máy CPU của Kaggle trong Task 5.1 cho kết quả trùng tuyệt đối. Cờ `--save-predictions` chỉ ghi lại nhãn dự đoán đã tính, không đổi phép tính.

`predictions.csv` lưu cho mỗi mẫu test: `y_true`, `y_pred`, xác suất của lớp dự đoán, xác suất của lớp đúng, và hạng của lớp đúng. Từ đó tính được calibration và top-k mà confusion matrix không cho.

## 2. Các câu hỏi và cách đo

Mỗi con số được đặt cạnh một mốc để tránh đọc nhầm một tỷ lệ cao là "tốt":

| Mục notebook | Câu hỏi | Cách đo và mốc so sánh |
| :--- | :--- | :--- |
| 4. Tổng quan | Mô hình có tự tin đúng mức không? | ECE với 10 khoảng xác suất đều nhau; top-1, top-3 và top-5 accuracy của GGNN; accuracy đặt cạnh baseline token |
| 5. Lỗi ổn định | Lỗi có lặp lại qua seed không, và có trùng với baseline không? | Số seed đúng trên mỗi mẫu (0 đến 3); bảng chéo GNN với token |
| 6. Kích thước graph | Graph lớn hay graph bị cắt có khó hơn không? | Accuracy theo bin số node, số cạnh và tỷ lệ cạnh DATA_DEP, **kèm số mẫu mỗi bin**; tách riêng graph `is_oversized` |
| 7. Họ CWE | Nhầm lẫn có nằm trong cùng họ lỗ hổng không? | Tỷ lệ lỗi nằm trong cùng họ so với **tỷ lệ kỳ vọng** nếu dự đoán độc lập với nhãn (lift); top cặp nhầm; ma trận theo họ |
| 8. Mất cân bằng | F1 theo CWE phụ thuộc vào gì? | Spearman của F1 theo CWE với số mẫu train, độ tập trung project (tỷ lệ của project lớn nhất), tỷ lệ mẫu bị loại ở Task 3.3 |
| 9. Nhãn yếu | Commit sửa nhiều hàm có làm nhãn nhiễu hơn không? | Accuracy theo số hàm cùng commit |
| 10. Kiểm tra thủ công | Bao nhiêu nhãn thực sự đúng? | 50 mẫu, tỷ lệ kèm CI Wilson 95% |

**Lift trong họ CWE.** Lift bằng 1 nghĩa là lỗi rơi vào cùng họ đúng bằng mức ngẫu nhiên theo phân bố lớp. Lift lớn hơn 1 nghĩa là mô hình học được họ lỗ hổng nhưng chưa tách được CWE trong họ. Kiểm thử đơn vị xác nhận lift đúng bằng 1 khi dự đoán độc lập với nhãn.

**Bảy họ CWE**, gom theo phân loại cha của MITRE CWE-1000 và bảng CWE Top 25. Mỗi CWE thuộc đúng một họ, kiểm thử xác nhận phủ đủ 23 lớp:

| Họ | CWE |
| :--- | :--- |
| bộ đệm | 119, 120, 125, 787 |
| con trỏ và vòng đời bộ nhớ | 415, 416, 476, 401 |
| số học | 189, 190, 369 |
| tài nguyên và từ chối dịch vụ | 399, 400, 770, 835 |
| kiểm tra đầu vào và điều kiện lỗi | 20, 617, 703 |
| quyền và lộ thông tin | 200, 264, 295 |
| đường dẫn tệp | 22, 59 |

Cách gom này là lựa chọn của nhóm. CWE-119 là cha của 120, 125, 787 trong MITRE nên gom chặt; các họ khác gom theo bản chất lỗi.

## 3. Kiểm tra nhãn thủ công 50 mẫu

Bài DiverseVul tự kiểm tra 50 mẫu và báo khoảng 60% nhãn đúng. Nhóm lặp lại cách đó trên **tập test của chính mình** để biết trần thực tế của bài toán.

- **Chọn mẫu.** `select_audit_sample` rút ngẫu nhiên 50 mẫu từ test `project_wise`, seed 42, **trước khi có prediction**, nên không thiên về mẫu mô hình làm sai. Kiểm thử xác nhận bảng đã commit trùng đúng tập mẫu do hàm chọn. Kết quả: 50 mẫu thuộc 16 CWE và 17 project.
- **Tệp cho người kiểm tra.**
  - [label_audit_sheet.csv](5_2_results/label_audit/label_audit_sheet.csv): mỗi dòng một mẫu, kèm CVE, link commit, commit message, số hàm cùng commit. Bốn cột trống cần điền là `verdict`, `cwe_match`, `annotator` và `note`.
  - [label_audit_functions.md](5_2_results/label_audit/label_audit_functions.md): mã nguồn đầy đủ của từng hàm để đọc.
- **Thang `verdict`**, giữ đúng thang của bài DiverseVul để so được:

  | Giá trị | Ý nghĩa |
  | :--- | :--- |
  | `correct` | Hàm thực sự chứa lỗ hổng |
  | `spread` | Lỗ hổng trải trên nhiều hàm, hàm này chỉ là một phần |
  | `consistency` | Hàm chỉ được sửa cho nhất quán với bản vá |
  | `irrelevant` | Thay đổi không liên quan tới lỗ hổng |
  | `unsure` | Không đủ thông tin để kết luận |

- **Cột `cwe_match`**: `yes`, `no`, `unsure`, hoặc `na` khi hàm không có lỗ hổng. Nhóm thêm cột này vì bài toán của nhóm là phân loại CWE, nên một hàm có lỗ hổng nhưng sai CWE vẫn là nhãn nhiễu.
- **Kết quả báo** là tỷ lệ mỗi loại kèm CI Wilson 95%, cùng tỷ lệ "nhãn dùng được", tức `correct` và `cwe_match = yes`. Với n = 50, CI Wilson rộng khoảng ±14 điểm phần trăm, nên chỉ đủ phân biệt "khoảng 60%" với "khoảng 90%". Không đủ để so tinh.
- Notebook ghép bảng đã điền với prediction để xem mô hình có sai nhiều hơn ở mẫu nhãn nhiễu không.

**Quan sát khi tạo bảng, chưa phải kết quả.** Mẫu `row-692` (gdk-pixbuf) có commit message nói về sửa mã xử lý focus nhưng mang nhãn CWE-20. Người kiểm tra nên chú ý loại trường hợp này.

## 4. Kết quả

Chờ chạy notebook trên Kaggle. Các tệp sẽ có trong `results_5_2/` và `figures_5_2/`, gồm:

- `overview.csv`, `calibration.png`, `overlap_gnn_token.csv`
- `accuracy_by_size.csv`, `top_confusion_pairs.csv`, `family_confusion.csv`, `family_matrix.png`
- `per_cwe_factors.csv`, `per_cwe_correlations.csv`, `accuracy_by_commit_size.csv`
- `label_audit_summary.csv`, sau khi bảng 50 mẫu được điền

## 5. Giới hạn đã biết trước

- **Chỉ phân tích một mô hình graph.** GGNN-B L1 là cấu hình đã chốt, không phải mô hình tốt nhất trên test. Task 5.1 cho thấy mọi GNN đều chồng CI với nhau nên lựa chọn này không làm lệch kết luận chung.
- **Tương quan theo CWE chỉ có 23 điểm.** Spearman trên 23 lớp có CI rộng, nên chỉ đọc chiều và độ lớn thô.
- **Bin kích thước** chia theo 5 phân vị nên mỗi bin có khoảng 190 mẫu test `project_wise`. Chênh lệch accuracy giữa hai bin dưới khoảng 0,06 nằm trong dao động lấy mẫu.
- **Kiểm tra nhãn do một người làm** thì không đo được độ đồng thuận giữa người kiểm tra. Nếu có thời gian, hai người nên điền độc lập 10 mẫu chung.
