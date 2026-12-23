# ULTIMATE · lượt sửa cuối trên 60 ca khó

Giữ bản mới làm ứng viên. 60/60 hợp lệ, qua margin 1,0001 mm. Wall tối đa 117,0713 giây. Chưa chạy full hoặc thay mặc định.

| Tập | So với | Cũ → mới | Thắng / hòa / thua |
|---|---|---:|---:|
| MIN31 | ULTIMATE | 613 → 617 | 5 / 25 / 1 |
| 17 ca từng thua G2 | ULTIMATE | 658 → 673 | 13 / 3 / 1 |
| MIN31 | Minh | 607 → 617 | 12 / 8 / 11 |
| 12 BTC chọn vì Vinh vượt cả ba seed M2 | VinhTg | 317 → 304 | 0 / 1 / 11 |
| Cùng 12 BTC | VinhDP | 300 → 304 | 5 / 5 / 2 |

48 ca NestBench tăng từ 65,851% lên 67,532%. Trung bình 81,53 → 86,40 giây. 17 ca từng thua G2 vẫn dưới G2 (682 bộ). Mẫu chọn theo thất bại dễ tự cải thiện khi chạy lại do dao động. Các mốc cũ khác lượt máy. Không dùng bảng để xếp hạng tổng thể.

Sau checkpoint C2, dùng phần thời gian còn lại thử song song khối chia hết n+1, phần dư của khối đặc nhất và khối khoảng 56 mảnh. Giữ khối ngắn hơn cùng k, ghép lại bằng C2 và kiểm tra. Với hình nhiều đỉnh và thiếu khối có đường dự phòng dùng đa giác bao. Sau đó cắt các dải con đủ định mức và dùng quy hoạch động ghép dải. Bước dựng thêm cải thiện checkpoint ở 10/60 ca, cắt ghép chưa tăng ca nào. Không gán toàn bộ chênh lệch cho bước mới. adv_strip_0435 đã đạt 7 trước khi thử bổ sung, vẫn dưới Minh 8. lt_tron_trong_rap_L_009 tăng từ 110 lên 113 sau dựng thêm và 114 cuối lượt, G2 cũ 117.

Chi tiết (`lastu60v1/compare.csv`) · Kế hoạch (`lastu60v1/plan.json`) · VinhDP (`lastu60v1/dpv12.json`). Cột old trên BTC là M2 seed 42, trên NestBench là ULTIMATE. Minh lấy từ min31v1 cùng SHA input. Hai ca Minh 0 bộ hợp lệ. VinhTg từ bảng BTC (`../ULTIMATE/BTC790.csv`). VinhDP suy từ số mảnh chia định mức từng đề của [full1000 ngày 8/12](https://github.com/dpvinh30092005/ithackathon2026-fabric-nesting/blob/f8c0f3acc7dccc37c90961e1c9e0ac6dad0ad0b3/docs/proposal/img/fig06_min_gap.csv). Hai mốc Vinh ghép theo ID, không có hash để đảm bảo trùng byte và chưa chấm lại bằng checker đội.

Tệp mới trong nest4100 gồm lastgap.py, last_c2.py, last_cloud.py, last_report.py, LAST_U.md và lastu60v1/ chứa bản đóng băng, thông tin run, log, layout, CSV và nguồn điểm. Dùng Get-Content, Get-ChildItem, Select-String, rg, Get-Date, Select-Object, gh api và python -B - / -c để đọc metadata, mã và kết quả. Chạy python -B lastgap.py, python -B -u last_cloud.py --send một lần, python -B last_report.py để tổng hợp. 6 repo × 10 job, seed 42, 3 CPU, 120 giây, checker cũ. Không mở locked. Không sửa solver mặc định.
