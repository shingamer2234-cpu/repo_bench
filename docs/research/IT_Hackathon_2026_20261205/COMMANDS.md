# Nhật ký nghiên cứu ngày 05/12/2026

Mọi file tạo ra thuộc _research/IT_Hackathon_2026_20261205. Không sửa mã nguồn dự án có sẵn, không sửa simulator/reward/baseline, không huấn luyện, không đăng ký hoặc nộp bài và không liên hệ BTC.

## Các thao tác nguồn trực tuyến

- Liệt kê thư mục Drive được người dùng cung cấp bằng Google Drive fetch: ba file, không thấy thư mục con.
- Đọc nội dung ba file; lấy file DOC gốc khi công cụ không trích được văn bản.
- Tải hai DOCX gốc ở chế độ không trả base64 để kiểm tra bảng và ảnh nhúng.
- Tìm web theo tên cuộc thi và đơn vị tổ chức, thuật toán, mã nguồn mở, công cụ ngành may; mở các nguồn được gắn trong báo cáo.
- Tải trang demo và tài nguyên JavaScript được liên kết trong HTML. Chỉ đọc tài nguyên công khai; không dò quét hoặc thử API không công bố.
- Không đọc tài liệu riêng tư nào ngoài thư mục được yêu cầu.

## Các lệnh shell đã chạy

Các URL tải tạm có quyền truy cập đã được lược khỏi nhật ký. Những mục ghi python -c mô tả chính xác khối mã đã chạy; các kiểm tra cần tái hiện được lưu thành script riêng.

1. Get-Content hai SKILL.md của Google Drive và deep-research.
2. Get-Content lại riêng SKILL.md Google Drive do đầu ra lệnh đầu quá dài.
3. Get-Command python,soffice,libreoffice,antiword -ErrorAction SilentlyContinue; Get-ChildItem -LiteralPath . -Filter AGENTS.md; Test-Path đường dẫn WINWORD.EXE. Phiên đầu trả session, lần đọc tiếp báo không còn process; không dùng kết quả này để kết luận phần mềm vắng mặt.
4. Invoke-WebRequest -Uri <URL tải DOC tạm> -OutFile _research/IT_Hackathon_2026_20261205/sources/01_registration.doc; python -c kiểm tra importlib.util.find_spec cho docx, olefile, requests, shapely.
5. Test-Path WINWORD.EXE; Get-Command soffice,antiword; git clone --depth 1 https://github.com/miqua2308/ITHackathon.git _research/IT_Hackathon_2026_20261205/sources/ITHackathon.
6. PowerShell tạo Word.Application với Visible=false, DisplayAlerts=0; mở 01_registration.doc read-only; ghi Content.Text thành 01_registration.txt; đóng document không lưu và Quit Word trong finally.
7. git -C _research/IT_Hackathon_2026_20261205/sources/ITHackathon rev-parse HEAD; Get-Content README.md; rg --files trong kho tải về với -g '!*.json'.
8. Get-Content set_000000.json -TotalCount 55; python -c dùng requests.get trang demo, timeout=30, lưu demo_index.html và in phần đầu.
9. Get-Content SKILL.md competitive-gap-research.
10. python _research/IT_Hackathon_2026_20261205/audit_dataset.py.
11. python -c dùng requests.get URL JavaScript quan sát từ HTML, timeout=30; lưu demo_bundle.js.
12. python -c đọc demo_bundle.js và tìm ngữ cảnh checker, leaderboard, api/, https://, download, wasm, 120, python, github, register. Phiên đầu gặp UnicodeEncodeError ở đầu ra console, không làm thay đổi dữ liệu.
13. Chạy lại tìm ngữ cảnh bundle sau sys.stdout.reconfigure(encoding='utf-8').
14. python -c in phần đầu bundle, các đường dẫn tài nguyên và phần cuối.
15. python -c lấy ngữ cảnh 1e-6, 1e-7, 1e-9, 1e-4, Math.atan2, set_id, placements, function Bt, MAX_PLACED_PIECES và danh sách tên hàm.
16. python -c trích các hàm Xn, Yn, Hn, nt, Kn, is, rs, Jt, dt, os để đọc luồng kiểm tra và nhập.
17. python -c trích re, gt, Wt, Se, kt và kiểm tra đường dẫn node.
18. python -c trích sn, qt, Xt; tính percentile của cận diện tích nhân số mảnh.
19. node _research/IT_Hackathon_2026_20261205/check_demo_import.cjs.
20. Get-Content SKILL.md write-page; python -c tính phần trăm đa giác lõm, tổng giải và kiểm tra số byte DOC đã tải.
21. Get-Content page-content.md và writing_quality.md để định dạng báo cáo. Đích lưu được giữ trong thư mục nghiên cứu theo phạm vi workspace; không tạo Page hoặc ghi lên Drive.
22. Get-Content 03_rules.txt qua Select-Object -Skip 130 -First 65.
23. Hai lệnh Invoke-WebRequest cho URL tải DOCX tạm, ghi 02_problem.docx và 03_rules.docx.
24. python -c dùng zipfile và python-docx đếm media/tables; hai file không có word/media; 02 có một bảng, 03 có bảy bảng.
25. python -c đọc bảng 0–3 của 03_rules.docx để đối chiếu lịch, điểm, giải.
26. Lệnh kiểm tra cuối và sinh manifest dưới đây.

Các lần ghi file văn bản dùng apply_patch: hai bản trích xuất txt, hai script kiểm tra, báo cáo và nhật ký. Không sửa dữ liệu gốc trong kho tải về.

## Xác minh đã thực hiện

- 1.000 file JSON được đọc; 11.593 loại đa giác được kiểm tra; không có lỗi trong các điều kiện được script nêu.
- Các tên file đủ, SHA-256 nội dung đều khác nhau, kích thước tấm vải nhất quán.
- Đường nhập demo: bốn góc vuông được nhận, góc 37 độ bị từ chối khi chỉ truyền đỉnh chuẩn.
- Không chạy bài chấm chính thức, không đánh giá chất lượng bố trí hoặc tốc độ solver.
- Không có kết quả trước/sau thuật toán; mọi số tối ưu trong báo cáo là cận diện tích, chưa phải nghiệm.
