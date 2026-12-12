# Báo cáo đồ án IE105, nhóm 3

Mã LaTeX của báo cáo cuối kỳ, dựng từ template đồ án của UIT (`docs/UIT_DACN_Template.zip`).

## Biên dịch

Cần TeX Live hoặc MiKTeX có gói `vntex` và `biber`. Trên Overleaf, nén cả thư mục này rồi tải lên, chọn compiler pdfLaTeX.

```
pdflatex main
biber main
pdflatex main
pdflatex main
```

## Cấu trúc

```
main.tex                 thông tin bìa, thứ tự chương
project.cls              lớp tài liệu của template
ref.bib                  tài liệu tham khảo
chapters/front/          lời cảm ơn, từ viết tắt
chapters/main/           tóm tắt, mở đầu, chương 1 đến 5, kết luận, phụ lục
graphics/data/           hình về dữ liệu
graphics/results/        hình kết quả, chép từ reports/experiments và reports/graph
```

Chỗ chờ kết quả Task 5.2 dùng lệnh `\cho`, in chữ đỏ. Tìm `\cho` để điền số khi 5.2 chạy xong.
