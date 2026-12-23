# BOLT · 5.100 ca

**5.100/5.100 hợp lệ và đúng hạn; 111.786 bộ; phủ trung bình 72,568%.**

BTC: 19.236 bộ, 83,018%. BoundStress đủ 1.000 ca: 37.978 bộ, 77,984%.
Trên 4.100 ca bổ sung, G2 đạt 88.264 bộ và BOLT đạt 92.550 bộ: +4.286 bộ, +3,740 điểm phần trăm; thắng/hòa/thua 1.600/2.286/214.

90 ca BoundStress giữ riêng trước đây đã chạy bổ sung cùng G2: mỗi cặp cùng runner, seed 42, 3 CPU, 120 giây mỗi solver, checker gốc. Đảo thứ tự 45/45. G2 2.978 bộ, BOLT 3.234 bộ; cả hai 90/90 hợp lệ. Các rows lịch sử được giữ nguyên, không chọn kết quả tốt nhất qua nhiều lần chạy.

[Rows 5.100](rows.jsonl) · [180 rows so cặp mới](paired90.jsonl) · [So G2 4.100 ca](historical_G2.csv) · [JSON tổng hợp](summary.json) · [Báo cáo nguồn](REPORT.md) · [Hình](figures/).

BTC và 90 ca mới dùng BOLT time-guard; 4.010 ca bổ sung cũ dùng V1. So G2 trên toàn bộ tập kết hợp dữ liệu lịch sử với 90 cặp mới; chỉ 90 cặp mới được đo cùng runner. Chi tiết nguồn giữ trong báo cáo. Không đổi solver mặc định.

Kiểm tra tổng hợp, không chạy solver: `python results/hybrid/full5100/verify.py`.
