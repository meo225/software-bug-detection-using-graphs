# Báo cáo Task 5.2: Phân tích lỗi, nhầm lẫn CWE và nhiễu nhãn

Mã: `src/evaluation/error_analysis.py`, `scripts/sample_label_audit.py`, notebook ghim commit `7f02c3553dc7`.
Notebook: [5_2_error_analysis.ipynb](../../notebooks/5_2_error_analysis.ipynb).
Kết quả: [5_2_results/](5_2_results/).

> **Trạng thái.** Notebook đã chạy xong trên Kaggle GPU T4 ở commit `faa075ab0e07`. Bản đã chạy: [5_2_error_analysis_run.ipynb](5_2_error_analysis_run.ipynb). Kết quả: [5_2_results/](5_2_results/). Phần kiểm tra nhãn 50 mẫu **chưa được điền** (0/50), nên chưa có ước lượng tỷ lệ nhãn đúng.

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
  - [label_audit_sheet.csv](5_2_results/label_audit/label_audit_sheet.csv): mỗi dòng một mẫu, kèm CVE, link commit, commit message, số hàm cùng commit. Bốn cột `verdict`, `cwe_match`, `annotator` và `note` đã được điền, xem kết quả bên dưới.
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

**Cách thực hiện.** Một mô hình ngôn ngữ soạn bản nháp từ commit message, mã hàm và, với 23 mẫu khó, diff của commit. Nhóm 3 kiểm tra lại từng dòng rồi chốt, nên cột `annotator` ghi "Nhóm 3". Bản nháp trước khi có diff nằm ở lịch sử git của tệp.

**Kết quả** (n = 50, CI Wilson 95%):

| Chỉ tiêu | Số mẫu | Tỷ lệ | CI 95% |
| :--- | ---: | ---: | :--- |
| `correct` | 26 | 52% | 39% đến 65% |
| `spread` | 20 | 40% | 28% đến 54% |
| `consistency` | 3 | 6% | 2% đến 16% |
| `irrelevant` | 1 | 2% | 0,4% đến 11% |
| Liên quan lỗ hổng (`correct` hoặc `spread`) | 46 | 92% | 81% đến 97% |
| `cwe_match = yes` | 31 | 62% | 48% đến 74% |
| `cwe_match = no` | 8 | 16% | 8% đến 29% |
| `cwe_match = unsure` | 7 | 14% | 7% đến 26% |
| Nhãn dùng được (`correct` và `yes`) | 16 | 32% | 21% đến 46% |

Nhiễu nhãn nằm chủ yếu ở loại CWE, ít ở việc hàm có lỗi hay không. Các nhãn CWE-703 thường quá rộng so với lỗi thật, và một số nhãn CWE-119 gán cho lỗi cạn tài nguyên hoặc path traversal.

**Lưu ý.** Mẫu `row-692` (gdk-pixbuf) có commit message nói về mã xử lý focus của GTK, nhưng diff cho thấy commit tăng cường các bộ nạp ảnh GIF, PNG và TIFF. Hàm `gif_read` chỉ đổi kiểu trả về nên được xếp `consistency`.

## 4. Kết quả

Số liệu của test `project_wise` trừ khi ghi khác. "GGNN đúng" là đúng ở ít nhất 2 trong 3 seed.

**Tái lập.** GGNN-B L1 đạt Macro-F1 0,0648 ± 0,0075 (`project_wise`) và 0,0952 ± 0,0111 (`seen_project`). Đây là phiên thứ tư của cùng cấu hình: 0,0579, 0,0520, 0,0653, 0,0648. Baseline chạy lại lệch lớn nhất 0,0028 (token_nodes), dưới ngưỡng 0,01.

| Câu hỏi | Kết quả | Đọc thế nào |
| :--- | :--- | :--- |
| Top-k | top-3 0,326, top-5 0,492 | Mốc đoán theo tần suất lớp train: top-3 0,257, top-5 0,491. Top-5 của GGNN bằng đúng mốc này |
| Độ tin cậy | ECE 0,339 (`project_wise`), 0,527 (`seen_project`) | Tỷ lệ đúng phẳng ở 0,09 đến 0,18 dù xác suất tăng từ 0,2 lên 0,95. Xác suất không dùng được làm độ tin cậy |
| Lỗi ổn định | Sai cả 3 seed: 684/936 (73,1%). Đúng cả 3 seed: 13 (1,4%) | Lỗi mang tính hệ thống |
| Trùng lỗi với token | Cả hai sai 0,795, kỳ vọng nếu độc lập 0,779, lift 1,02 | Lỗi gần như độc lập. Chỉ token đúng 13,8%, chỉ GGNN đúng 4,1%. Lỗi của GGNN không quy được cho bản thân mẫu |
| Kích thước graph | GGNN thấp nhất 0,022 (97 đến 195 node), cao nhất 0,097 (trên 672 node). Graph quá lớn 0,098 so với 0,059 | Graph lớn không khó hơn với GGNN. Token đi ngược lại: 0,230 xuống 0,134. Spearman kích thước với p_true khoảng 0,11 |
| Họ CWE | 18,6% lỗi trong cùng họ, kỳ vọng 15,7%, lift 1,19. Gom bộ nhớ và khác: lift 1,00 | GGNN không tách được lỗi bộ nhớ khỏi lỗi khác. Token lift 1,29 và 1,07 |
| Cặp nhầm | CWE-787 → 119 (20,8% mẫu 787), 787 → 125 (18,9%) | CWE-119 là cha của 787, 125: một phần lỗi do chồng lấn nhãn. Còn lại dồn về lớp lớn CWE-20, CWE-787 |
| Theo CWE | Spearman F1 với train_n 0,578, số project 0,598, top_project_share −0,273, tỷ lệ bị loại ở 3.3 −0,213 | Chỉ hai yếu tố đầu vượt ngưỡng ý nghĩa khoảng 0,41 |
| Theo project | libxml2: GGNN 0,032, token 0,331. FFmpeg: 0,022 và 0,129 | Độ khó phụ thuộc mạnh vào project |
| Nhãn yếu | Accuracy theo số hàm cùng commit 1 / 2-3 / 4-9 / ≥10: GGNN 0,070 / 0,039 / 0,063 / 0,128 | Không giảm theo kích thước commit. Phép đo gián tiếp không xác nhận cũng không bác bỏ |
| Kiểm tra nhãn | 0/50 dòng đã điền. Trên 50 mẫu: GGNN đúng 4%, token đúng 18% | Chưa có ước lượng |

Kết luận: GGNN-B L1 chủ yếu học được phân bố lớp. Lỗi của nó mang tính hệ thống, gần như độc lập với lỗi của baseline token và không tập trung ở graph lớn, nên nguyên nhân chính nằm ở biểu diễn và mô hình graph hơn là ở bản thân mẫu.

## 5. Giới hạn đã biết trước

- **Chỉ phân tích một mô hình graph.** GGNN-B L1 là cấu hình đã chốt, không phải mô hình tốt nhất trên test. Task 5.1 cho thấy mọi GNN đều chồng CI với nhau nên lựa chọn này không làm lệch kết luận chung.
- **Tương quan theo CWE chỉ có 23 điểm.** Spearman trên 23 lớp có CI rộng, nên chỉ đọc chiều và độ lớn thô.
- **Bin kích thước** chia theo 5 phân vị nên mỗi bin có khoảng 190 mẫu test `project_wise`. Chênh lệch accuracy giữa hai bin dưới khoảng 0,06 nằm trong dao động lấy mẫu.
- **Kiểm tra nhãn do một người làm** thì không đo được độ đồng thuận giữa người kiểm tra. Nếu có thời gian, hai người nên điền độc lập 10 mẫu chung.
