# E2E Vòng 2 — giữ mặc định cũ

Theo CODEX_E2E cập nhật 14/12: R1 → R2 → R3 → duyệt lớn. Giữ checker, margin ≥ 1,0001 mm, 3 CPU, hard 120s, seed 42.
Chạy trên Actions, không chạy solver trên laptop. Các hướng chưa qua cổng đều tắt; baseline đối thủ chỉ chạy dạng hộp đen.

| Việc | Kết quả DEV so với control cùng máy | Quyết định |
|---|---|---|
|R1|cut55: +2 bộ, BTC +1; fallback dưới 35s; thua mặc định quá 1 bộ<br>cut65: +2 bộ, BTC +1; fallback dưới 35s; thua mặc định quá 1 bộ|Tắt|
|R2|gap102: +0 bộ, BTC -1; BTC chưa tăng<br>gap101: +3 bộ, BTC +1; qua DEV<br>gap1006: +2 bộ, BTC +1; qua DEV|Tắt|
|R3|periodic90: -2 bộ, BTC -2; tổng bộ giảm; BTC chưa tăng<br>periodic82: -3 bộ, BTC -3; tổng bộ giảm; BTC chưa tăng|Tắt|

R1 thua mặc định 5 bộ ở một ca; một fallback muộn chỉ còn 9,8s. Cờ log cũ chỉ bao phủ bỏ cold trước khối đầu tiên; đã kiểm lại budget thật, giữ nguyên rows và quyết định loại.
R2 VAL: **1239/1245 bộ**, BTC +2, ca thua nhiều nhất 3 bộ; CI WA chứa 0 nên tắt 1.006, không thử lại 1.01 trên VAL. Hai cấu hình R3 tạo dải hợp lệ ở 12/40 và 30/40 ca, nhưng không được chọn ở đầu ra ca nào.

Duyệt lớn là **lần dùng thứ hai** của cùng 100/33/790 ca. Mặc định cũ dùng cache đúng tập con trên máy khác; minh:3 chạy lại cùng máy.
Bản duyệt lớn vẫn là control90 có fallback, cả R1–R3 tắt. Biến động tổng so với vòng 1 không được tính là cải tiến thuật toán.

| Tập | Mình | Đối chứng | Chênh lệch | Cổng |
|---|---:|---:|---:|---|
|Holdout 100|1861|1850|+11|Không qua|
|Tham chiếu 33|684|700|-16|Không qua|
|BTC 790|14737|14627|+110|Qua|

Holdout: CI 95% của chênh WA trung bình là **[-77542; 148] mm²**; ca thua nhiều nhất 1 bộ. Bootstrap 10.000 lần theo ca. Có 9 ca trùng DEV/VAL; phân tích loại 9 ca chỉ là số bổ sung, không thay cổng đủ 100 ca.
**Duyệt lớn không qua. 300 ca locked chưa mở; không có số mới cho đủ 1.000 BTC/40 tham chiếu.** Không đổi mặc định, không nộp bài hoặc đưa tuyên bố vào proposal.
Kiểm tra: 18 test đơn vị qua; 1.461/1.461 đầu ra của mình hợp lệ và đạt margin trên tất cả lượt thử. Cả 39 workflow đã kết thúc. Một lỗi máy trước bước mở input được phục hồi riêng, giữ nguyên các kết quả đã xong.

Mặc định vẫn là `FINAL_20261213/solve.py` (SHA256 ac920007767b04b9a5fc86fa9b71553d0950001b030dfd376bb451143ede8a0d).
Nguồn: controller tự viết trên Sparrow MIT 6186a79, jagua-rs MPL-2.0; không chép code/patch/bảng tham số minhkoytech hoặc ChiThanh-07.

Chi tiết: [R1](../research/IT_Hackathon_2026_NEXT_20261213/R1.md),[R2](../research/IT_Hackathon_2026_NEXT_20261213/R2.md),[R3](../research/IT_Hackathon_2026_NEXT_20261213/R3.md).
Rows/hash/receipts/run URLs/lịch sử quyết định: `_research/IT_Hackathon_2026_NEXT_20261213/runs/ROUND2/`. Runtime tái lập: `NEXT/e2e_engine/`,cấu hình `e2e26/round2/SELECTED.json`.
