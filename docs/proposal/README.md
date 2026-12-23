**Bản cập nhật 5.100 ca:** [PDF Docs chính](ITHackathon_5100.pdf), 111.786 bộ, phủ 72,57%. B3 đã bổ sung BTC1000: PackingSolver gốc + lớp thử số bộ đạt 17.842 bộ/77,17%; G2 đạt 18.952 bộ/81,79%, cả hai hợp lệ đúng hạn 1.000/1.000. Các số BOLT/EDA giữ nguyên. Đã đồng bộ hình, caption, câu dẫn và rà PDF 48 trang. [Rows và cách đo](../../results/ps_g2_btc1000/README.md) · [Hình vector hiện tại](figures/README.md). Các bản trích trước đó bên dưới được giữ để truy vết.

# BOLT · Thuyết minh vòng loại

Bản PDF hiện hành đã nhận lượt rà câu chữ cuối: phân biệt PS tích hợp với engine upstream và mốc ghép khối 18.812 bộ với G2 18.952 bộ; sửa ngắt trang phần kết quả và tăng cỡ nhãn phụ ở sáu hình. PDF 48 trang được tải trực tiếp từ Docs, giữ nguyên EDA và toàn bộ số liệu. [Chi tiết kiểm tra](../reports/FINAL_WORDING_PDF_SYNC.md).

[Đọc bản dàn trang](BOLT.pdf) · [Nguồn XeLaTeX](BOLT.tex) · [Nội dung Word cho mẫu S1](BOLT.docx) · [Mẫu gốc](https://docs.google.com/document/d/1MsSBKgikpohKFWonOSFVT1WQr196bjm5/edit)

[Bản trích B5.2 lịch sử](B5_2.pdf) giữ pipeline và kết quả HYBRID V1 ở mốc 5.010 ca; bản hiện hành là PDF 5.100 ca ở đầu trang. Đây là 25 trang trích từ trang 6–30, giữ phần đầu trang B5 theo bản gốc. [Docs chính](https://docs.google.com/document/d/1SlCEXWrLN_4wvJboAZExR6BKYkx-PgC5nmmBeCqXxaQ/edit) là nguồn cộng tác hiện hành.

BOLT.pdf là bản S1 lịch sử ở mốc G2, gồm 19 trang kể cả bìa. Xem kết quả ở trang 4, quy trình ở trang 6–9, khảo sát dữ liệu ở trang 10–13, đối chứng MULTI17 ở trang 14 và [kết quả NestBench](../../results/g2/nest4100/README.md) ở trang 15–18. Bản Word chỉ có nội dung A2 và phần B để chuyển vào mẫu BTC, có phần diễn giải dài hơn và không đồng bộ tự động với LaTeX. Mục A3 chuyển thẳng sang A5 theo mẫu gốc. Tên nhóm, danh sách thành viên, ngày và chữ ký còn trống.

## Sửa bản LaTeX

Đặt BOLT.tex, iu.png, fit.pdf, hcmus.pdf và cả thư mục [eda/](eda/) cạnh nhau. Logo Đại học Quốc tế lấy từ mẫu S1. Logo FIT và HCMUS trích từ báo cáo EDA của Thành. Số trang trong mục lục tính từ trang sau bìa. Trên Overleaf chọn XeLaTeX và tệp chính `BOLT.tex`. Trên máy riêng chạy hai lượt để cập nhật mục lục PDF.

```sh
xelatex -halt-on-error BOLT.tex
xelatex -halt-on-error BOLT.tex
```

Bản PDF dùng TeX Gyre Termes trong bộ tex-gyre, lề hai bên 28 mm. Biên dịch hai lượt để hiện đúng khung bìa và liên kết mục lục. Sửa `\Team`, `\Leader`, `\Members` ở đầu tệp và phần A3, A5 trên bản riêng. Đừng đưa thông tin cá nhân hay chữ ký lên Git.

## Trước khi nộp

- Đối chiếu [thể lệ](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view) và yêu cầu trên biểu mẫu. Đây là bản soạn theo S1. Nếu BTC yêu cầu điền đúng tệp Word, chuyển nội dung đã duyệt vào mẫu.
- Điều 9 quy định về phần phát triển trong giờ chung kết, kho mới và điều kiện công khai trước khai mạc, khai báo mã đội viết sẵn. Repo nghiên cứu này vẫn riêng tư. Cần xác nhận với BTC phần kế thừa vòng loại trước khi tái sử dụng mã.
- Điều 10 yêu cầu khai báo công cụ AI theo mẫu BTC. Đội cần đối chiếu lịch sử thực tế, gồm Codex (mã, kiểm thử, phân tích và soạn thảo), Gemini và Claude theo phần việc đã dùng. Kiểm tra giấy phép [thành phần bên thứ ba](../../THIRD_PARTY.md) và dữ liệu.
- Bảng 1 lấy từ [BTC1000](../../results/i1_btc/BTC_FIX_SUMMARY.md), [M1](../reports/M1.md), [G2](../reports/G2.md). Bảng 4 tóm lược Bảng 2.1 trong EDA_TEST của Thành. Hai tập phục vụ hai câu hỏi khác nhau.

Bố cục dùng một cột, chữ có chân, đầu trang và đường kẻ mảnh như báo cáo EDA. Tham khảo [booktabs](https://ctan.org/pkg/booktabs) cho bảng và [Rougier và cộng sự](https://doi.org/10.1371/journal.pcbi.1003833) cho cách trình bày hình. Hình 2–4 là minh họa. Sáu hình 8–13 lấy từ EDA_TEST.pdf của Thành (trang PDF 6–8), giữ nguyên chú thích trong biểu đồ. Bảng khảo sát dựa trên báo cáo, chưa chạy lại kiểm toán trên 5.100 JSON. Hình 1 dùng chiều dài đo trong [dữ liệu ghép cặp](../../results/g2/cg3_pairs.csv).
