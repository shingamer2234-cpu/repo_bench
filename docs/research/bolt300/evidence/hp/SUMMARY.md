# Hybrid k=3 và portfolio C1 so với M1 · BTC160 × 3 seed
Mỗi job chạy đủ bốn bản độc lập trên cùng runner, xoay thứ tự. Mẫu phát triển dùng lại từ bfast, seed 42/43/44, không suy rộng ra toàn BTC790. CI 95% cho tổng chênh lệch bằng bootstrap 10.000 lượt theo ca, giữ ba seed cùng nhau, chưa điều chỉnh đa so sánh. 3 CPU và 120 giây mỗi lượt. Checker cũ, M ngưỡng 1%, không mở locked hoặc đổi mặc định.

Các bản thử dùng lại binary đã đóng băng của M1, S và SHT. Kiểm SHA-256 trên máy chạy, đối chiếu hash Python của từng lượt. HY chỉ dùng SHT để nén khối warm-start 3 bộ. PF giữ khối M1 và thử thêm khối từ S. HP kết hợp hai thay đổi. C3 vẫn dùng M ngưỡng 1%. Mỗi tiến trình dựng lại C1 và C2, nên có thể khác nhau cả ở những lượt không kích hoạt thay đổi. T không có thời gian thăm dò để chuyển sang nén khi chỉ chạy pha nén.

|Bản|Tổng|Δ M1|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|
|---|---:|---:|---:|---|---|---|---|---:|
|M1|9243|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|63.22/86.03/103.96|+0.00|
|HY|9234|-9|-0.097%|[-21.0, 3.0]|11/449/20|-2/-5/-2|63.82/95.94/103.89|+2.54|
|PF|9237|-6|-0.065%|[-18.0, 6.0]|17/440/23|1/-5/-2|70.97/96.46/103.74|+2.73|
|HP|9242|-1|-0.011%|[-13.0, 10.0]|20/439/21|-2/1/0|70.73/94.73/103.83|+0.93|

Mốc +2% cần thêm 185 bộ.

|Bản|C2 vòng đầu|Dư dưới 0,5%|M gọi|M nhận|Thắng/hòa/thua theo ca|Thắng/thua cả 3 seed|Min/max Δ|
|---|---:|---:|---:|---:|---|---|---|
|M1|9175|51|102|68|0/160/0|0/0|0/0|
|HY|9174|51|105|60|10/132/18|0/0|-1/1|
|PF|9171|57|105|66|12/130/18|0/0|-1/1|
|HP|9182|52|96|59|16/128/16|0/0|-1/1|

Đếm số lượt dư dưới 0,5% theo mục tiêu n+1 riêng của từng bản. Khi số bộ C2 thay đổi, đích n+1 cũng đổi.

## Kiểm tra định tuyến và portfolio

SHT chỉ nhận lệnh nén khối warm k=3. PF và HP giữ lịch dựng khối gốc, thêm một lần S từ đầu tối đa 8 giây, seed cộng 7919, ưu tiên k=3. Nếu thiếu ngân sách hoặc không có k phù hợp thì bỏ qua. Mỗi lần ghép thử tối đa bốn lựa chọn thay khối trong khoảng 2 giây, giữ kết quả gốc nếu hòa. Số lượt chọn S tính theo phương án ghép có khối S được chọn, một lượt có thể xét nhiều đích. Số lượt chuyển từ dư thành vừa tính tại C2 với cùng đích, chưa chắc hơn đối chứng ở đầu ra.

|Bản|SHT gọi|S chạy|S k=3|Khối S hợp lệ|Lượt C2 chọn phương án S|Lượt dư thành vừa với S|
|---|---:|---:|---:|---:|---:|---:|
|M1|0|0|0|0|0|0|
|HY|150|0|0|0|0|0|
|PF|0|480|393|478|35|0|
|HP|150|480|393|477|26|0|

## So sánh trực tiếp

|So sánh|Δ bộ|CI 95%|T/H/B|Δ giây TB|
|---|---:|---|---|---:|
|HP so HY|+8|[-5.0, 21.0]|24/440/16|+6.91|
|HP so PF|+5|[-6.0, 17.0]|20/445/15|-0.24|

Tương tác hai thay đổi (HP − HY − PF + M1) bằng +14 bộ, CI [-2.0, 31.0].

## Khối k=3 warm-start

Cùng nhóm 150 cặp ca × seed, 50 ca có khối k=3 khởi tạo từ khối nhỏ hơn ở cả bốn bản. Độ dài là số đo ở C1, chưa kết luận C2 dùng khối này. CI lấy mẫu lại theo ca.

|Bản|Δ chiều dài k=3 TB %|CI %|Δ C2|Δ cuối|CI Δ cuối|Δ ngoài nhóm|
|---|---:|---|---:|---:|---|---:|
|M1|+0.000|[+0.000, +0.000]|+0|+0|[0.0, 0.0]|+0|
|HY|-0.034|[-0.135, +0.064]|+6|+0|[-7.0, 7.0]|-9|
|PF|+0.027|[-0.059, +0.115]|+0|-2|[-7.0, 3.0]|-4|
|HP|+0.009|[-0.084, +0.102]|+4|-4|[-11.0, 3.0]|+3|

## Chiều dài mỗi bộ trong khối C1

So cặp trên các lượt cả hai bản có khối cùng k. Tốt nhất dùng giá trị nhỏ nhất của chiều dài chia k trong danh sách khối mỗi lượt. Δ âm là ngắn hơn, chưa tính khả năng ghép biên.

|Bản|k|Số cặp|Δ TB %|CI TB %|Δ trung vị %|Ngắn/bằng/dài|
|---|---|---:|---:|---|---:|---|
|HY|Tốt nhất|480|-0.011|[-0.059, +0.036]|+0.000|236/22/222|
|HY|1|480|+0.002|[-0.009, +0.015]|+0.000|181/125/174|
|HY|2|479|-0.002|[-0.027, +0.024]|+0.000|196/89/194|
|HY|3|393|-0.022|[-0.064, +0.018]|+0.000|161/76/156|
|HY|4|243|-0.003|[-0.081, +0.077]|-0.013|129/1/113|
|PF|Tốt nhất|480|+0.008|[-0.035, +0.052]|+0.000|225/23/232|
|PF|1|480|+0.001|[-0.013, +0.017]|+0.000|196/130/154|
|PF|2|478|-0.004|[-0.026, +0.021]|+0.000|208/90/180|
|PF|3|393|+0.009|[-0.027, +0.046]|+0.000|151/70/172|
|PF|4|243|-0.022|[-0.092, +0.051]|-0.010|125/1/117|
|HP|Tốt nhất|480|-0.035|[-0.075, +0.007]|-0.001|241/24/215|
|HP|1|480|-0.014|[-0.038, +0.006]|+0.000|174/136/170|
|HP|2|478|+0.006|[-0.017, +0.030]|+0.000|192/92/194|
|HP|3|393|+0.012|[-0.026, +0.050]|+0.000|154/67/172|
|HP|4|243|-0.055|[-0.114, +0.004]|-0.024|131/1/111|

Checker 1920/1920, margin 1920/1920, min 1.020255 mm. Crash 0, timeout 0, trên 110s 0, lỗi nội bộ ghi nhận 0.

## Kết luận

Giữ M1. Đủ 480 job, 80 job mỗi repo và tối đa 20 đồng thời. Mỗi bản ở từng vị trí chạy đúng 120 lần. Mục tiêu +2% cần thêm 185 bộ, HP là bản thử cao nhất nhưng kém M1 một bộ và chậm hơn trung bình 7,51 giây. Mọi khoảng tin cậy của Δ bộ so M1 đều chứa 0.

- HY và HP đều thực sự gọi SHT 150 lần, đúng k=3, chỉ nén, đều thoát mã 0. Trong 150 cặp này HY hơn 6 bộ sau C2 và hòa sau C3. Chênh lệch −9 bộ của HY nằm ngoài các lượt kích hoạt, nơi M1 và HY chạy lại độc lập cùng logic. Không thể quy −9 bộ đó cho SHT.
- PF loại 2 khối S và HP loại 3 khối S vượt biên theo chiều rộng. Trong 480 lượt mỗi bản có 393 lượt thử S với k=3. Đếm một lần mỗi cặp có phương án S được chọn cho đích cụ thể với số đo trước và sau, PF có 25 lượt và HP có 20. Trung vị mức rút ngắn lớn nhất mỗi lượt lần lượt là 11,07 và 22,37 mm. Mỗi bản có 3 lượt chuyển từ vượt 1% xuống ≤1% và không lượt nào chuyển từ vượt tấm thành vừa tấm trực tiếp với cùng đích. Các số này đo lựa chọn phương án ghép, không truy vết từng mảnh ở đầu ra.
- HP hơn 7 bộ ở C2 vòng đầu. M thêm 59 so với 68 của M1, còn vòng dựng khối thứ hai ở set_000538 seed 42 tăng từ 6 lên 7 bộ. Tổng Δ = 7 − 9 + 1 = −1. Chưa có bằng chứng portfolio làm giảm hiệu quả nén do thời gian, vì dải đầu vào cũng thay đổi.


## Tái lập

Đọc và đối chiếu mã bằng PowerShell, rg, Python AST, git status giới hạn solver và checker. Các lệnh chính dùng python pre.py, prep_hp.py freeze, mock_hp.py (16/16 giả lập), seal_hp.py, send_hp.py, runs_hp.py, monitor_hp.py, analyze_hp.py. Thư mục hp gồm dev/HY.py, dev/PF.py, dev/HP.py, frozen, runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Dùng lại combo/frozen và danh sách ca của gf. Gói mã và kết quả mã hóa qua confirm150/transport.git và Actions.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50045446629)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50045447518)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50045447079)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50045447226)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50045448452)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50045446900)
