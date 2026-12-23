# C/W/W+J · 150 ca × 3 seed

Seed 42/43/44, 3 CPU, budget 120s mỗi bản, cùng runner cho từng ca và seed. 6 repo, tối đa 20 job/repo. Ký hiệu J trong rows là W+J. C dùng parity_i1 c3432ad và early-exit 1%. Dữ liệu confirm150 đã được dùng trong lượt thăm dò.

| Bản | Tổng bộ qua 450 lượt | Δ C | CI 95% Δ C | Thắng/hòa/thua | TB giây | Max giây |
|---|---:|---:|---|---|---:|---:|
| C | 8221 | +0 | [0, 0] | 0/450/0 | 69.126 | 103.860 |
| W | 8246 | +25 | [12, 38.025] | 38/399/13 | 69.552 | 103.852 |
| W+J | 8247 | +26 | [14, 39] | 36/404/10 | 70.261 | 103.496 |

W+J so W · Δ +1 bộ, CI [-10, 11], thắng/hòa/thua 14/423/13.

Bootstrap ghép cặp theo ca, giữ cả 3 seed cùng một cụm, 10.000 mẫu seed 0. Đơn vị thống kê là 150 ca. Tổng bộ cộng trên 450 lượt, không phải một bộ 450 đầu vào độc lập.

| Seed | C | W | W+J | Δ W−C | Δ W+J−C | Δ W+J−W |
|---|---:|---:|---:|---:|---:|---:|
| 42 | 2739 | 2752 | 2750 | +13 | +11 | -2 |
| 43 | 2742 | 2746 | 2749 | +4 | +7 | +3 |
| 44 | 2740 | 2748 | 2748 | +8 | +8 | +0 |

| Bản | Hợp lệ | Margin | Crash | Timeout | Bộ sau C2 | Bộ thêm sau C2 | C3 chạy |
|---|---|---|---:|---:|---:|---:|---:|
| C | 450/450 | 450/450 | 0 | 0 | 8209 | 12 | 98 |
| W | 450/450 | 450/450 | 0 | 0 | 8237 | 9 | 103 |
| J | 450/450 | 450/450 | 0 | 0 | 8245 | 2 | 110 |

Cận dưới margin nhỏ nhất 1.004385 mm.

W so C · số ca có tổng Δ 3 seed dương/hòa/âm 31/110/9, thắng ở cả 3 seed 0, thua ở cả 3 seed 0.
J so C · số ca có tổng Δ 3 seed dương/hòa/âm 30/113/7, thắng ở cả 3 seed 0, thua ở cả 3 seed 0.
J so W · số ca có tổng Δ 3 seed dương/hòa/âm 13/126/11, thắng ở cả 3 seed 0, thua ở cả 3 seed 0.

## Diễn giải

W · warm dùng 378/450.
J · warm dùng 378/450.
W+J · 459 dải ngắn hơn được nhận trên 449 ca-seed. Thời gian bước dịch TB 0.291s, max 1.430s.

W và W+J vẫn chạy C1 độc lập. Chênh lệch có thể gồm nhiễu từ Sparrow nhiều luồng và giới hạn thời gian. Phép so W+J−W đo hiệu quả toàn quy trình, chưa cô lập tác động trên cùng một checkpoint C2. Không thay mặc định, không mở locked.

## Nguồn

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49799857288)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49799856549)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49799857913)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49799856554)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49799857388)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49799859154)

SHA-256 rows.jsonl · 2d4853c34553b0311ec6dd5f00743b2bfa8995ceb1f396093a0cf2a5ebea5999

## Kết luận

W tăng tổng ở cả ba seed (+13/+4/+8 bộ), tổng +25 bộ (+0,304%). CI theo ca nằm trên 0 trong mẫu đã đo. W+J tăng +26 bộ so C (+0,316%), nhưng so W chỉ +1 bộ, CI chứa 0. Chưa chứng minh J có lợi thêm khi ghép với W. W+J tốn thêm trung bình 0,710 giây so W.

Sau C2, W+J hơn W 8 bộ, nhưng số bộ lấy thêm ở C3 giảm từ 9 xuống 2 nên cuối chỉ còn +1 bộ. Mốc n+1 thay đổi theo nghiệm sau C2, vì vậy không kết luận riêng C3 bị yếu. Sự chênh lệch C1 giữa hai lượt độc lập cũng góp vào kết quả.

Ưu tiên W để kiểm chứng tiếp. Đây vẫn là confirm150 đã dùng thăm dò, 3 seed liên tiếp và Sparrow nhiều luồng. Kết quả chưa đại diện cho toàn BTC hay dữ liệu chưa xem. Chưa đo checkpoint C2 chung nên lợi ích riêng của phép dịch J còn lẫn nhiễu.

Cả 450 job đã thành công trên sáu repo, 75 job mỗi repo. Các tệp raw khớp rows, mã băm 4 tệp khớp gói đã gửi. Giữ checker, budget 120s, ngưỡng C 1%; không đọc locked, không đổi mặc định.
