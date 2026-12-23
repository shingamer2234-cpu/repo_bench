# Nhật ký nghiên cứu SOTA ngày 06/12/2026

## Phạm vi

Chỉ đọc nguồn và tạo tài liệu nghiên cứu trong _research/IT_Hackathon_2026_SOTA_20261206. Không sửa nguồn của dự án, không chạy thuật toán xếp rập, không train model, không tải checkpoint, không nộp bài hay gửi tin cho người khác.

## Nguồn và cách kiểm tra

- Rà từ khóa irregular nesting, strip packing, knapsack, bin packing, marker making, continuous rotation, NFP, separation/compaction, complete sets/kits/bundles, RL/DL/Transformer/diffusion, CG:SHOP, Kaggle Santa, ROADEF và AHC.
- Tìm cùng IT Hackathon 2026 và ecosystem nghiên cứu ESICUP; không thấy lời giải cùng cuộc thi đủ xác minh.
- Đọc các nguồn chính thức/tác giả được liên kết trong SOTA_RESEARCH.md.
- Đối chiếu CG:SHOP 2024 với tổng kết của ban tổ chức.
- Đọc notebook và ba file core của tác giả Santa hạng nhất; đọc full README tác giả hạng nhì.
- Đọc PDF GFPack++, trích bảng và render trang 6 để kiểm tra trực quan.
- Ghi metadata/HEAD public repos qua GitHub API; không chạy code tải về.
- Thu thập 39 URL trích dẫn riêng biệt trong báo cáo; đây không phải tuyên bố mọi paper liên quan đã được bao phủ.

## Các lệnh shell đã chạy

Các đoạn python -c dưới đây là thao tác đọc/trích cục bộ hoặc tải nguồn công khai. Những phần cần tái hiện dài được lưu thành script.

1. Get-Content SKILL.md deep-research và competitive-gap-research.
2. Get-ChildItem thư mục nghiên cứu ngày 05/12; Get-Content dataset_audit.json để tái sử dụng thống kê đã tính.
3. Get-Content SKILL.md pdf -TotalCount 100.
4. python _research/IT_Hackathon_2026_SOTA_20261206/collect_sources.py.
5. Get-Content santa_winner_notebook.txt -TotalCount 150; rg từ khóa GPU/gradient/train/mutation/relax/cuda/torch/population; rg các đoạn cuối rl_paper.txt về hardware/baseline.
6. rg các đoạn gfpack_paper.txt về phương pháp và dataset; Get-Content rl_paper.txt đoạn phụ lục phần cứng; rg esicup_datasets.txt.
7. python -c đọc local text, tìm Experimental Analysis trong GFPack++, lấy hyperlink GitHub trong rl_vision.html và link datasets trong ESICUP HTML.
8. python _research/IT_Hackathon_2026_SOTA_20261206/inspect_versions.py.
9. python -c trích đoạn time-sensitivity/real-world benchmark từ sparrow, đường dẫn core trong cây Santa, thí nghiệm GFPack++ và limitations của vision RL.
10. Get-Content santa_winner_paths.json; python -c tải trang CVF chính thức và lấy liên kết pdf/supp. Đường supplement đúng là ZIP, không phải PDF.
11. python -c requests.get bài RKO Wiley để tìm link code (HTTP403); requests.head supplement ZIP (HTTP200, Content-Length171436303). Không tải ZIP.
12. python -c dùng PyMuPDF render trang6 GFPack++ thành tmp/pdfs/gfpack_page6.png.
13. python _research/IT_Hackathon_2026_SOTA_20261206/collect_additional.py.
14. rg rko_paper.txt các đoạn method/hardware/code; Get-Content santa_second.txt; python -c trích phần setup/GLS từ sparrow và link RKO.
15. Get-Content rko_paper.txt phần methodology và santa_second.txt phần cuối; python -c trích phần benchmark vision RL.
16. Lệnh xác minh cuối: kiểm tra các nguồn thành công; xác nhận con số trong báo cáo; xuất bảng CSV từ EVIDENCE.json; lập danh sách file và SHA-256.

Các lần ghi apply_patch: ba script thu thập/metadata, SOTA_RESEARCH.md, EVIDENCE.json và COMMANDS.md. Các script chỉ phục vụ nghiên cứu, nằm tách khỏi source dự án.

## Lỗi truy cập và giới hạn

- Thử PDF supplement GFPack++ trả404; giải quyết bằng link ZIP được quan sát từ trang CVF, ghi nhận171MB và không tải.
- OR-Datasets thử nhầm tổ chức trả404; tìm lại và tải thành công Oscar-Oliveira/OR-Datasets.
- Một số trang ScienceDirect/DOI không mở được toàn văn; chỉ dùng abstract/highlights mà nguồn tìm kiếm trả, đã ghi giới hạn theo từng phương pháp.
- Kaggle mở trực tiếp một số writeup/leaderboard không có dòng đọc được; dùng nội dung tác giả đã lập chỉ mục cùng repository chính chủ. Không tự nhận đã đọc đầy đủ leaderboard hiện tại.
- Một đường con ESICUP chưa được xác nhận không đọc được; dùng kho ESICUP/datasets ở root và bộ dữ liệu được sparrow dẫn.
- Không kết luận về một lời giải hạng ba Santa từ các kết quả nhầm Santa2024 hoặc nội dung khác.

## Kết quả xác minh

Các số trong báo cáo là số do nguồn công bố hoặc thống kê dữ liệu đã làm trước. Không có kết quả solver tự chạy, không có điểm trước/sau, không có chứng minh SOTA trên IT Hackathon. Kiểm tra cuối chỉ xác minh tính đầy đủ của tài liệu và bằng chứng đã lưu.
