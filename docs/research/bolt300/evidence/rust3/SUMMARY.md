# Ba thay đổi Rust Sparrow trên M1 · 160 ca BTC × 3 seed
Mỗi job chạy đủ bốn bản độc lập trên cùng runner, xoay thứ tự. Mẫu phát triển dùng lại từ bfast, seed 42/43/44, không suy rộng ra toàn BTC790. CI 95% cho tổng chênh lệch bằng bootstrap 10.000 lượt theo ca, giữ ba seed cùng nhau, chưa điều chỉnh đa so sánh. 3 CPU và 120 giây mỗi lượt. Checker cũ, M ngưỡng 1%, không mở locked hoặc đổi mặc định.

[Build trên Actions](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50027418149) từ JeroenGar/sparrow 6186a79, Cargo.lock và bản vá từ be1ceda, rustc 1.100.1, x86_64-unknown-linux-musl, release only_final_svg. Build lại đối chứng khớp SHA-256 với M1 f7cfebb1668366abbaf4b2650261445e07d7ca65adefe37a899375e9101688d7. Mỗi lượt kiểm hash binary riêng và cùng mã M1.py. Cả bốn bản dùng C3 M ngưỡng 1%.

- S (`S.diff`) thay một nửa mẫu ngẫu nhiên toàn tấm bằng đề xuất tiếp xúc hộp bao và khe giữa hai vật cản.
- H (`H.diff`) điều chỉnh tăng trọng số phạt theo căn bậc hai của mức va chạm đã chia trọng số hiện tại và chuẩn hóa. Giữ nguyên phép kiểm va chạm.
- T (`T.diff`) cho phép chuyển sớm sau 35% thời gian thăm dò khi không tiến triển trong ít nhất 15% ngân sách thăm dò và ít nhất 1 giây. Chuyển thời gian còn lại sang nén. Rows không ghi số lần thực sự chuyển sớm.

|Bản|Tổng|Δ M1|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|
|---|---:|---:|---:|---|---|---|---|---:|
|M1|9247|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|63.00/87.52/104.64|+0.00|
|S|9248|+1|+0.011%|[-16.0, 19.0]|53/375/52|-2/0/3|62.57/80.41/103.97|+0.72|
|H|9244|-3|-0.032%|[-22.0, 16.0]|46/385/49|0/-3/0|62.80/84.36/104.41|+1.97|
|T|9245|-2|-0.022%|[-14.0, 10.0]|17/444/19|3/-2/-3|63.57/89.74/103.97|+2.07|

Mốc +2% cần thêm 185 bộ.

|Bản|C2 vòng đầu|Dư dưới 0,5%|M gọi|M nhận|Thắng/hòa/thua theo ca|Thắng/thua cả 3 seed|Min/max Δ|
|---|---:|---:|---:|---:|---|---|---|
|M1|9177|54|103|70|0/160/0|0/0|0/0|
|S|9188|47|92|60|24/111/25|0/0|-1/1|
|H|9172|57|106|72|26/107/27|0/1|-1/1|
|T|9167|63|117|78|13/130/17|0/0|-1/1|

Đếm số lượt dư dưới 0,5% theo mục tiêu n+1 riêng của từng bản. Khi số bộ C2 thay đổi, đích n+1 cũng đổi.

## Chiều dài mỗi bộ trong khối C1

So cặp trên các lượt cả hai bản có khối cùng k. Tốt nhất dùng giá trị nhỏ nhất của chiều dài chia k trong danh sách khối mỗi lượt. Δ âm là ngắn hơn, chưa tính khả năng ghép biên.

|Bản|k|Số cặp|Δ TB %|CI TB %|Δ trung vị %|Ngắn/bằng/dài|
|---|---|---:|---:|---|---:|---|
|S|Tốt nhất|480|-0.043|[-0.161, +0.076]|-0.071|252/0/228|
|S|1|479|-0.134|[-0.297, +0.026]|-0.022|248/4/227|
|S|2|475|-0.050|[-0.187, +0.086]|-0.137|245/0/230|
|S|3|388|-0.217|[-0.356, -0.076]|-0.294|220/0/168|
|S|4|243|-0.087|[-0.258, +0.080]|-0.247|144/0/99|
|H|Tốt nhất|480|+0.087|[-0.013, +0.189]|+0.033|229/1/250|
|H|1|480|+0.052|[-0.081, +0.185]|-0.002|240/5/235|
|H|2|478|+0.048|[-0.074, +0.168]|+0.022|233/2/243|
|H|3|391|-0.049|[-0.157, +0.061]|-0.053|201/0/190|
|H|4|243|+0.109|[-0.054, +0.275]|+0.062|116/0/127|
|T|Tốt nhất|480|-0.003|[-0.041, +0.035]|+0.000|228/20/232|
|T|1|480|+0.060|[+0.028, +0.094]|+0.000|146/126/208|
|T|2|477|-0.010|[-0.030, +0.009]|+0.000|202/88/187|
|T|3|390|+0.034|[+0.000, +0.068]|+0.000|150/59/181|
|T|4|243|-0.061|[-0.128, +0.005]|-0.034|129/1/113|

Checker 1920/1920, margin 1920/1920, min 1.005729 mm. Crash 0, timeout 0, trên 110s 0, lỗi nội bộ ghi nhận 0.

## Kết luận

Giữ M1. Tất cả khoảng tin cậy của chênh lệch số bộ đều chứa 0. S cao nhất với +1 bộ, còn thiếu 184 bộ. Cả sáu workflow thành công, 80 job mỗi tài khoản và tối đa 20 chạy đồng thời. Mỗi bản đứng ở từng vị trí chạy đúng 120 lần. Một lượt tải artifact gặp HTTP 404 tạm thời và đã tải lại đủ, không chạy lại solver.

- S hơn 11 bộ sau C2. M được gọi ít hơn 11 lượt và thêm ít hơn 10 bộ. Tỷ lệ nhận là 60/92 so với 70/103 của M1. Khối k=3 ngắn hơn trung bình 0,217% trên 388 cặp có cùng k, song khối tốt nhất chỉ ngắn hơn 0,043% và CI chứa 0. Kết quả theo k mang tính thăm dò.
- H thua cả ba seed ở set_000255, ngay từ C2 đạt 22 bộ so với 23 của M1. T kém 10 bộ sau C2, M thêm nhiều hơn 8 bộ, cuối cùng kém 2 bộ. Nhiều lượt gần ngưỡng n+1 vẫn có thể đi cùng tổng thấp hơn.
- Nếu biết trước kết quả và chọn bản cao nhất trong bốn bản cho mỗi cặp ca và seed thì được thêm 79 bộ (+0,854%). Nếu chọn đúng một bản cho từng ca chung ba seed thì thêm 52 bộ. Đây chỉ là giới hạn chọn trong kết quả đã đo, không phải thuật toán chạy được trong 120 giây hay giới hạn của Sparrow. Muốn đạt +2% cần tạo thêm nghiệm tốt hơn tập bốn bản này.


## Tái lập

Đọc mã bằng git show, git ls-tree, PowerShell và rg. Clone upstream, checkout 6186a79 trong rust3/sp, áp dụng bản vá và tạo ba bản sao riêng S, H, T. Các lệnh chính dùng python pre.py, build_rust3.py 1217 BSHT, prep_rust3.py, mock_rust3.py (16/16 giả lập), seal_rust3.py, send_rust3.py, runs_rust3.py, monitor_rust3.py, analyze_rust3.py. Kiểm tra git status giới hạn solver và checker. Tệp sinh trong rust3 gồm base, sp, S, H, T, ba diff, build.template, build1217.yml và JSON, build, frozen, runner.py, engines.json, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Gói mã, binary và kết quả được mã hóa qua confirm150/transport.git và Actions.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50027881508)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50027881033)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50027880746)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50027881465)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50027887067)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50027882578)
