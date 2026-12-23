# Minh v16 so cặp với fd8f502

33 ca tham chiếu × 3 lặp, 3 CPU, giới hạn cứng 120 s. Mình seed 42/43/44, minh giữ seed mặc định. Đảo thứ tự theo case_idx % 2. Thắng/hòa/thua theo số bộ là từ phía mình.

| Lặp | Mình | Minh v16 | Thắng / hòa / thua |
|---|---:|---:|---|
|1|688|699|0 / 22 / 11|
|2|690|698|1 / 23 / 9|
|3|693|699|0 / 27 / 6|

Trung bình tổng bộ mỗi lặp 690.33 / 698.67. Theo TB ba lặp từng ca, mình thắng/hòa/thua 1/17/15.
Mốc cũ được giao trong spec là minh eceb083 = 700 và mình khoảng 688. Đây là mốc lịch sử khác thời điểm, không phải đo lại cùng runner.

| Bản | Wall p50 / p99 / max (s) | Hợp lệ | Crash | Quá giờ |
|---|---|---:|---:|---:|
|own|98.822 / 102.721 / 102.874|99/99|0|0|
|minh|87.883 / 114.493 / 114.840|99/99|0|0|

Trong 72 cặp hòa số bộ và chạy thành công, mình nhanh hơn 21, minh nhanh hơn 51. TB wall mình − minh +7.644 s. Số dương nghĩa minh nhanh hơn.
Theo trung bình ba lặp, 17 ca hòa số bộ. Mình nhanh hơn 3, minh nhanh hơn 14. TB chênh wall mình − minh +9.433 s. Quantile p99 nội suy tuyến tính trên 99 lượt mỗi bản, chưa thể coi là bảo đảm thời gian đuôi.

Clone minh tại runtime, xác nhận hash đầy đủ trong rows, build nguyên script README, không sửa code. Checker gốc tại fd8f502. Thời gian tính khởi động tiến trình, bỏ thời gian build và chấm. Rows (`rows.jsonl`), runs (`runs.json`). Chỉ lưu số liệu, output và code đối thủ nằm trong runner tạm.

| Ca | Mình TB bộ | Minh TB bộ | Mình TB wall | Minh TB wall |
|---|---:|---:|---:|---:|
|set_000000|30.667|31.000|98.568|93.256|
|set_000025|14.000|14.000|97.265|74.455|
|set_000050|19.000|19.000|98.924|103.784|
|set_000075|28.000|28.000|98.991|114.435|
|set_000100|17.000|17.000|100.011|93.393|
|set_000125|23.000|24.000|99.636|82.006|
|set_000200|20.000|20.000|98.581|89.963|
|set_000225|9.000|9.000|98.005|74.763|
|set_000250|36.000|36.000|100.184|92.980|
|set_000275|13.667|14.000|99.194|74.948|
|set_000325|19.000|20.000|101.254|88.060|
|set_000350|9.667|10.000|99.053|97.349|
|set_000375|26.000|27.000|101.896|93.490|
|set_000400|31.333|31.333|100.614|108.572|
|set_000425|23.000|23.000|97.239|82.186|
|set_000450|28.333|29.000|99.753|97.083|
|set_000475|32.000|32.333|100.395|103.443|
|set_000500|10.000|10.000|98.911|88.681|
|set_000525|13.000|13.000|98.353|74.534|
|set_000575|30.000|30.000|100.482|96.419|
|set_000600|32.000|32.333|101.104|105.008|
|set_000650|16.000|16.000|98.943|79.260|
|set_000675|25.667|26.000|101.888|77.826|
|set_000700|28.000|28.333|100.202|112.189|
|set_000725|32.667|33.000|100.407|102.986|
|set_000750|9.000|9.000|97.173|74.502|
|set_000775|17.000|17.667|99.850|85.362|
|set_000800|14.000|14.000|98.032|85.714|
|set_000825|12.000|13.000|101.220|78.936|
|set_000850|14.000|14.000|98.071|86.766|
|set_000875|16.000|16.000|97.867|96.883|
|set_000925|18.000|17.667|97.643|88.900|
|set_000950|23.333|24.000|101.709|86.713|
