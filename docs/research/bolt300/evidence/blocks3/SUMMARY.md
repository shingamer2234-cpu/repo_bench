# Thử nghiệm dựng và ghép khối C1/C2

150 ca confirm150 đã xem trước đó. C, K, W và J chạy đủ quy trình trên cùng runner cho từng ca, seed 42, 3 CPU, 120 giây mỗi bản. Mỗi bản đứng ở mỗi vị trí 37 hoặc 38 lần. C dùng parity_i1 ở c3432ad với ngưỡng thoát sớm 1%. Cấu hình này khác mặc định. Cả bốn bản giữ nguyên ngưỡng thoát sớm và cách nén C3.

## Kết luận

Ưu tiên W. Khởi tạo khối lớn nhất từ các khối nhỏ rồi nén trong cùng thời gian C1 đem lại +11 bộ (+0,40%). Hai ca hụt một bộ là set_000642 và set_000662. Có 4 ca nén vượt biên y và 1 ca dài hơn, W giữ khối trước nén. K thay tỷ lệ thời gian giữa các cỡ khối, chưa thấy lợi thế rõ.

J dịch trái từng mảnh để thu ngắn dải. Có 4 ca thắng cuối. Ở set_000474, dải 19 bộ giảm từ 6002,3671 xuống 5999,0746 mm và vừa tấm ở C2. Ba ca thắng còn lại (set_000558, set_000686, set_000572) lấy nghiệm cuối từ C3. Tổng chênh sau C2 và cuối đều +4 nhưng các ca đóng góp thay đổi. 3/4 ca J thắng cũng là ca W thắng. Chưa đo W kết hợp J.

Kiểm định dấu hai phía trên từng ca có chênh lệch, bỏ hòa, giả thuyết xác suất thắng bằng 1/2.
- K · 5 ca khác biệt, p = 1.0000.
- W · 15 ca khác biệt, p = 0.0074.
- J · 4 ca khác biệt, p = 0.1250.

J qua cổng bootstrap nhưng dựa trên 4 ca khác biệt. Kiểm định dấu chưa đủ bằng chứng cho J ở mức 5%. Nên xác nhận W qua nhiều seed trước khi cân nhắc đổi mặc định.

| Bản | Tổng bộ | Δ so với C | CI 95% | Thắng/hòa/thua | Hợp lệ | TB (s) | Max (s) | Δ giây | Qua cổng |
|---|---:|---:|---|---|---:|---:|---:|---:|---|
| C | 2741 | +0 | [0, 0] | 0/150/0 | 150/150 | 68.40 | 103.59 | +0.00 | — |
| K | 2742 | +1 | [-3, 6] | 3/145/2 | 150/150 | 68.11 | 103.51 | -0.29 | Không |
| W | 2752 | +11 | [4, 19] | 13/135/2 | 150/150 | 68.67 | 103.14 | +0.27 | Có |
| J | 2745 | +4 | [1, 8] | 4/146/0 | 150/150 | 67.86 | 103.10 | -0.54 | Có |

Checker 600/600, margin ≥1,0001 mm 600/600, crash 0, timeout 0. Ghi nhận 3 worker ở 600/600 lượt.
Cổng sàng lọc yêu cầu tăng tổng bộ, CI 95% có cận dưới ≥0, 100% hợp lệ, không crash/timeout, TB ≤75 giây và max ≤110 giây. Bootstrap ghép cặp theo ID, 10.000 lần seed 0. CI chưa hiệu chỉnh nhiều so sánh. Cận dưới bằng 0 vẫn chưa chứng minh thắng ổn định.

## Tách theo pha

| Bản | Bộ sau C2 vòng 1 | Δ C2 | CI 95% Δ C2 | Bộ thêm sau C2 | Ca có C3 | Độ dư n+1 TB | Phủ TB |
|---|---:|---:|---|---:|---:|---:|---:|
| C | 2737 | +0 | [0, 0] | 4 | 30 | 2.927% (150 ca) | 80.997% |
| K | 2739 | +2 | [-3, 7] | 3 | 29 | 2.979% (150 ca) | 80.996% |
| W | 2749 | +12 | [5, 20] | 3 | 31 | 2.926% (150 ca) | 81.252% |
| J | 2741 | +4 | [1, 8] | 4 | 28 | 3.068% (150 ca) | 81.104% |

Sau C2 có thể thay đổi mục tiêu n+1 nên chỉ so trực tiếp độ dư trên nhóm có cùng số bộ sau C2. Chênh lệch dương nghĩa là dư nhiều hơn.
- K · 144 ca, Δ TB -0.005 điểm %, qua ngưỡng từ trên xuống ≤1% 5 ca, chiều ngược lại 4 ca.
- W · 134 ca, Δ TB -0.295 điểm %, qua ngưỡng từ trên xuống ≤1% 15 ca, chiều ngược lại 6 ca.
- J · 146 ca, Δ TB -0.031 điểm %, qua ngưỡng từ trên xuống ≤1% 3 ca, chiều ngược lại 1 ca.

## Ca đổi kết quả cuối

| Ca | Mảnh/bộ | C | K | W | J |
|---|---:|---:|---:|---:|---:|
| set_000442 | 19 | 36 | 36 | 37 | 36 |
| set_000464 | 22 | 20 | 20 | 21 | 20 |
| set_000474 | 20 | 18 | 19 | 19 | 19 |
| set_000482 | 21 | 28 | 28 | 29 | 28 |
| set_000558 | 15 | 21 | 21 | 22 | 22 |
| set_000570 | 33 | 9 | 8 | 9 | 9 |
| set_000572 | 19 | 24 | 25 | 25 | 25 |
| set_000614 | 22 | 21 | 21 | 22 | 21 |
| set_000624 | 15 | 28 | 28 | 29 | 28 |
| set_000642 | 25 | 17 | 17 | 16 | 17 |
| set_000662 | 24 | 31 | 31 | 30 | 31 |
| set_000686 | 25 | 17 | 17 | 17 | 18 |
| set_000688 | 28 | 28 | 28 | 29 | 28 |
| set_000692 | 18 | 13 | 14 | 14 | 13 |
| set_000696 | 15 | 24 | 24 | 25 | 24 |
| set_000702 | 31 | 18 | 17 | 18 | 18 |
| set_000736 | 22 | 24 | 24 | 25 | 24 |
| set_000740 | 22 | 26 | 26 | 27 | 26 |

## Nguồn

Dùng gói 1969a37c159f25561dfa3f42391b9d51beaa437a và các mô-đun thử đã mã hóa. hashes.json ghi SHA-256 của từng bản. plan.json chứa thứ tự chạy. Mỗi job chỉ giải nén một ca. Giữ nguyên checker và tệp solver mặc định.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49791104063)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49791104176)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49791103792)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49791104237)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49791103894)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49791103425)
- Gemini K (`K/report.md`) · e4b9981f-13e7-4cee-9b9c-10397620797b
- Gemini W (`W/report.md`) · b99984eb-e5a9-4683-aac7-d79233d73df4
- Gemini J (`J/report.md`) · 8cd9f29f-6c5c-405d-a8d8-9c4669a5d108

SHA-256 rows.jsonl · ff9262b529fc11a56cee60ce0a35535738ccdad63fb6e622ffd236ecf3902c2c

## Kiểm tra mức dao động

- C hiện tại so với C ở x20 · +0 bộ (3/144/3).
- C hiện tại so với C ở next3 · -3 bộ (3/141/6).
Đây là so sánh giữa các lượt trên máy khác nhau. Không gộp dữ liệu cũ vào CI ghép cặp.

## Theo nhóm

- K equal · 58 ca, sau C2 +1 bộ, cuối +0 bộ (0/58/0), Δ +0.00s.
- K high_npk_or_low_ub · 43 ca, sau C2 -1 bộ, cuối -2 bộ (0/41/2), Δ -1.01s.
- K low_npk · 49 ca, sau C2 +2 bộ, cuối +3 bộ (3/46/0), Δ -0.01s.
- K · chiều dài mỗi bộ tốt nhất trong khối C1 chênh trung bình -0.017% so với C trên 150 ca. Số âm là ngắn hơn.
- W · chiều dài mỗi bộ tốt nhất trong khối C1 chênh trung bình -0.344% so với C trên 150 ca. Số âm là ngắn hơn.
- J · chiều dài mỗi bộ tốt nhất trong khối C1 chênh trung bình +0.013% so với C trên 150 ca. Số âm là ngắn hơn.

Các nhóm trên chỉ phục vụ chẩn đoán. K và W thay cách dựng khối, J giữ cách dựng C1 nhưng mỗi lượt vẫn tự chạy C1. Không thể quy toàn bộ chênh lệch cuối cho riêng phép ghép.

## W · Khởi tạo khối lớn từ khối nhỏ

Thử ghép 126/150 ca, dùng được 126 ca. Số ca nén ngắn hơn khối vừa ghép là 121. Mốc này là trước nén của W, chưa so với C.
{'not_eligible': 24, 'compress_improved': 121, 'compress_failed:y_bounds_exceeded': 4, 'compress_regressed': 1}
- W dùng khối ghép · 126 ca, sau C2 +12 bộ, cuối +11 bộ (13/111/2), Δ +0.33s.
So cùng k của C trên 125 ca, chiều dài khối W chênh TB -1.327%, trung vị -1.294%. Khối W ngắn/bằng/dài hơn 105/0/20.

## J · Dịch mảnh tại đường ghép

Thử trên 150/150 ca. Có 154 lần nhận dải ngắn hơn. Thời gian thêm đo trong hàm dịch TB 0.278s, tối đa 0.761s.
{'adopted': 154, 'no_extent_reduction': 2}
Trong các lần nhận dải, tiết kiệm trung vị 2.454 mm, tối đa 21.147 mm so với chính dải trước khi dịch.
- J đã nhận dải · 148 ca, sau C2 +4 bộ, cuối +4 bộ (4/144/0), Δ -0.54s.
- J chưa nhận dải · 2 ca, sau C2 +0 bộ, cuối +0 bộ (0/2/0), Δ -0.41s.

## Tác động riêng của bước dịch J

Trên 148 dải n+1 được nhận và có độ dư sau C2, trung vị độ dư trước dịch là 2.828%, sau dịch 2.796%. Tái dựng độ dư trước từ tỉ lệ chiều dài cùng dải, làm tròn 4 chữ số thập phân theo mm.
Có 2 ca từ trên 1% xuống ≤1% nhờ dịch. Trong đó 2 ca chạy C3 và 0 ca tăng bộ sau C2. Tổng Δ cuối so với C trong nhóm này +0.
Các ca vượt ngưỡng · set_000772, set_000718
Bản J được đo nằm ở frozen/J.py. Bản Gemini hoàn tất sau khi đóng gói có thêm một lần kiểm tra thời gian trước khi chấm dải. Các số liệu ở đây chỉ áp dụng cho mã đã đóng gói. K và W trùng bản hoàn tất.

Các bản chạy độc lập từ C1. So sánh cùng seed vẫn có nhiễu vì Sparrow dùng nhiều luồng và có giới hạn thời gian. Mẫu này từng dùng để chọn hướng tối ưu nên kết quả chỉ có ý nghĩa thăm dò.

## W · Đối chiếu các ca thay đổi

- Đủ điều kiện · 126 ca, Δ +11, thắng/hòa/thua 13/111/2.
- Không thử ghép · 24 ca, Δ +0, thắng/hòa/thua 0/24/0.

| Ca đổi n sau C2 hoặc cuối | C sau C2 → cuối | W sau C2 → cuối | k | Chiều dài C → W (mm) |
|---|---|---|---|---|
| set_000412 | 20 → 21 | 21 → 21 | 4 | 1142.7 → 1132.77 |
| set_000442 | 36 → 36 | 37 → 37 | 4 | 666.84 → 641.3 |
| set_000452 | 19 → 20 | 20 → 20 | 4 | 1199.61 → 1195.27 |
| set_000464 | 20 → 20 | 21 → 21 | 4 | 1157.84 → 1139.32 |
| set_000474 | 18 → 18 | 18 → 19 | 4 | 1262.31 → 1265.61 |
| set_000482 | 28 → 28 | 29 → 29 | 4 | 832.39 → 825.96 |
| set_000558 | 21 → 21 | 21 → 22 | 4 | 1101.75 → 1093.87 |
| set_000572 | 24 → 24 | 25 → 25 | 4 | 975.5 → 947.83 |
| set_000614 | 21 → 21 | 22 → 22 | 4 | 1109.05 → 1087.5 |
| set_000624 | 28 → 28 | 29 → 29 | 4 | 843.2 → 819.25 |
| set_000642 | 17 → 17 | 16 → 16 | 3 | 1050.89 → 1069.01 |
| set_000662 | 31 → 31 | 30 → 30 | 4 | 769.31 → 774.89 |
| set_000688 | 28 → 28 | 29 → 29 | 3 | 622.85 → 619.24 |
| set_000690 | 13 → 14 | 14 → 14 | 3 | 1293.14 → 1277.32 |
| set_000692 | 13 → 13 | 14 → 14 | 4 | 1726.43 → 1707.85 |
| set_000696 | 24 → 24 | 25 → 25 | 4 | 995.17 → 946.76 |
| set_000736 | 24 → 24 | 25 → 25 | 4 | 983.38 → 956.42 |
| set_000740 | 26 → 26 | 27 → 27 | 4 | 894.88 → 881.95 |

Khoảng cách nhỏ nhất theo cận dưới của checker và margin audit trên tất cả lượt là 1.004407 mm.
Nhật ký (`LOG.md`) · Bảng ghép (`pairs.csv`) · Dữ liệu (`rows.jsonl`)
