# MULTI17 DEV · Bốn vòng so với M1

**Chọn F4 làm ứng viên thử nghiệm. Giữ nguyên mặc định.** Trong 2.640 cặp, F4 đạt 199.724 bộ so với 196.481 của M1, tăng 3.243 bộ (+1,651%). Độ phủ trung bình từ 78,991% lên 79,432% (+0,441 điểm phần trăm). Đây là kết quả MULTI17 DEV, chưa xác nhận trên dữ liệu độc lập hay BTC.

## Kết quả theo vòng

Mỗi dòng so với M1 chạy cùng runner, ca và seed trong chính vòng đó. Khoảng 95% lấy mẫu lại 10.000 lần theo family, gộp cả ba seed. Các vòng dùng lại DEV để chọn hướng, nên khoảng này chỉ mô tả độ ổn định trên mẫu đã dùng. Không suy ra chênh lệch trực tiếp giữa các ứng viên ở hai vòng khác nhau.

| Bản | M1 | Ứng viên | Δ bộ | Δ % [95%] | Rập may | Stress khó | Lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|
| P |196451|196448|−3|−0,002 [−0,058; +0,044]|+5|−6|6|
| N |196451|196465|+14|+0,007 [−0,006; +0,022]|+6|−4|0|
| H |196451|196497|+46|+0,023 [−0,018; +0,057]|+6|+8|1|
| RTM |196476|197776|+1300|+0,662 [+0,478; +0,863]|−1|+67|0|
| DEEP |196445|199475|+3030|+1,542 [+1,339; +1,758]|+7|+109|0|
| F4 |196481|199724|+3243|+1,651 [+1,442; +1,870]|+1|+108|0|

- P chọn các dải chứa một phần bộ bằng tối ưu nguyên. N tìm vị trí tiếp xúc của mảnh qua vùng cấm chồng lấn. H kết hợp chúng, nén cụm rồi thả mảnh. H rút ngắn 1.492/1.862 dải đã thử, trung vị chỉ 0,358 mm trên các lượt vào nhánh. Chỉ 71 lượt vừa ngay. Sáu crash và một timeout tính 0 dù có checkpoint hợp lệ, chi tiết ở errors.csv.
- RTM chuyển từ cố thêm một bộ sang tối đa số bộ theo hàng chữ nhật, mẫu so le cho ít loại mảnh lõm và tối ưu đường ghép khối cho phần còn lại. Từ đây phần tìm kiếm mới chạy trong tiến trình con có giới hạn thời gian.
- DEEP thử chia tấm thành bốn lưới, dịch hàng tích lũy và ghép mẫu hỗn hợp. Nhánh tìm hốc bằng FFT rồi kiểm hình gốc cho đuôi rập không tạo thêm bộ trực tiếp trên nhóm rập.
- F4 chọn theo hình học. R dùng hai trục, phối hợp lưới và lấp dải thừa. M thử thêm cặp mảnh lõm đan nhau. D thử hàng tròn lệch pha với một hoặc hai bán kính. O giữ đường đi của M1. Khe dựng lưới mới lần lượt 1,008 / 1,0055 / 1,00075 mm ở R / DEEP / F4, không đổi ngưỡng chấm. F4 thay đổi cả cấu trúc và khe, chưa tách riêng tác dụng mỗi yếu tố.

## F4 có tăng đều không?

| Seed | M1 | F4 | Δ | Thắng / hòa / thua |
|---|---:|---:|---:|---:|
|42|65506|66583|+1077|123 / 736 / 21|
|43|65490|66573|+1083|128 / 730 / 22|
|44|65485|66568|+1083|123 / 739 / 18|
|Tổng|196481|199724|+3243|374 / 2205 / 61|

97 ca thắng cả ba seed, 667 ca hòa cả ba, 4 ca thua ít nhất hai seed và không ca nào thua cả ba. Tệ nhất −3 bộ ở max_vertices_025 seed 44. Thời gian trung bình 58,459 → 59,849 giây. F4 lâu nhất 102,996 giây, khe nhỏ nhất ghi nhận 1,000162 mm. Toàn bộ 5.280 lượt vòng này hợp lệ.

| Nhóm | Ca × 3 seed | Δ bộ | Δ số bộ | Δ phủ (điểm %) | Thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| Rập may |1440|+1|+0,007%|+0,009|30 / 1380 / 30|
| Stress |720|+1788|+1,592%|+1,015|245 / 452 / 23|
| Trong đó stress khó |288|+108|+1,949%|+0,721|74 / 196 / 18|
| Edge |240|+1452|+2,203%|+1,716|93 / 143 / 4|
| ESICUP |240|+2|+0,064%|+0,033|6 / 230 / 4|

**Rập may** có 480 ca thuộc 164 family. FittedGenes gốc hòa tổng 10.053 bộ. Hai nhóm gc, gr lần lượt hòa và +1. Theo seed rập là −4, +3, +2. CI 95% [−0,083%; +0,094%]. Không có nghiệm vừa trực tiếp từ nhánh mới ở nhóm này. Biến động nhỏ phù hợp với nhiễu thời gian. Cần cải thiện cách tạo khối ban đầu cho nhiều loại mảnh trước khi kỳ vọng tăng trên rập.

**Stress khó** gồm 24 ca mỗi loại complex, concave, few, mixed. Δ từng loại +108, +3, 0, −3. CI tổng [+1,138%; +2,811%]. Toàn bộ mức tăng ròng bằng phần tăng của complex. Riêng concave vẫn chỉ phủ trung bình 41,62%. Chưa có cải tiến đồng đều cho mọi hình khó.

## Vì sao dừng dưới +2%?

- Nhóm 120 ca chữ nhật đóng góp 2.992/3.243 bộ tăng (92,3%). Trong đó many +1311, precision +1338, thin +331. Các nhóm còn lại cộng +251 trên nền 33.295 bộ (+0,754%). Các nhánh M, D, O lần lượt +224, +33, −6. O chạy đường M1 nên chênh lệch nhỏ vẫn có thể xuất hiện khi chạy lại.
- Cần thêm 687 bộ để đạt 200.411. Nới mỗi chữ nhật ra 0,5 mm theo mọi hướng làm các miền nới không chồng nội thất khi khe ≥1 mm. Diện tích nới là ab+a+b+π/4, tấm nới tương tự. Lấy phần nguyên tỉ số diện tích tấm trên diện tích một bộ cho từng ca rồi cộng cả ba seed được trần 166.614 bộ ở nhóm chữ nhật. F4 đã đạt 166.178, còn tối đa 436, kể cả giả định tận dụng hết phần trống. Ít nhất 251 bộ nữa phải đến từ hình khác.
- Từ DEEP sang F4, mức hơn M1 chỉ tăng thêm khoảng 0,11 điểm phần trăm. Chưa có hướng cùng loại cho thấy đủ dư địa để vượt đích. Dừng quét DEV và giữ F4 làm ứng viên. Cần kiểm chứng độc lập trước khi đưa vào mặc định.

## Tái kiểm tra

880 ca DEV, 492 family, seed 42/43/44. 26.400 rows được chấm qua 4 vòng. Cùng checker 532d81a2…, M1 b0f790b6…, ngưỡng C3 1%, 3 CPU, 120 giây mỗi lượt, margin ≥1,0001. Đảo thứ tự trong cặp. Mỗi vòng có 6 repo geo-sweeps, tối đa 20 job đồng thời mỗi tài khoản. Một shard RTM lỗi upload được chạy bù toàn cặp cùng seed, không đếm trùng. Không đọc VAL hoặc locked. Không thay đổi solver mặc định.

Xem OPERATIONS.md, stability.csv, routes.csv, errors.csv, ceiling.csv và từng thư mục report/ gồm rows.jsonl, pairs.csv, summary.csv, ci95.csv, changed.csv, diagnostics.csv, runs.csv. Mã đúng từng vòng ở frozen/.
