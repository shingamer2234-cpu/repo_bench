# Ghép S, H và T trong Sparrow · 160 ca BTC × 3 seed
Mỗi job chạy đủ năm bản độc lập trên cùng runner, xoay thứ tự. Mẫu phát triển dùng lại từ bfast, seed 42/43/44, không suy rộng ra toàn BTC790. CI 95% cho tổng chênh lệch bằng bootstrap 10.000 lượt theo ca, giữ ba seed cùng nhau, chưa điều chỉnh đa so sánh. 3 CPU và 120 giây mỗi lượt. Checker cũ, M ngưỡng 1%, không mở locked hoặc đổi mặc định.

[Build trên Actions](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50039513415) từ JeroenGar/sparrow 6186a79, Cargo.lock và bản vá từ be1ceda, rustc 1.100.1, x86_64-unknown-linux-musl, release only_final_svg. Bản build đối chứng ở đợt rust3 khớp SHA-256 với M1 f7cfebb1668366abbaf4b2650261445e07d7ca65adefe37a899375e9101688d7. Mỗi lượt kiểm hash binary riêng và cùng mã M1.py. Cả năm bản dùng C3 M ngưỡng 1%.

S lấy mẫu theo cạnh và khe, H điều chỉnh trọng số phạt, T chuyển thời gian từ thăm dò sang nén theo tiến độ. SH (`SH.diff`), ST (`ST.diff`) và SHT (`SHT.diff`) ghép nguyên các thay đổi tương ứng của đợt rust3. M1 và S chạy lại cùng job. Giữ lịch chọn kích thước khối của M1 để tránh trộn ảnh hưởng của thay đổi lịch với ảnh hưởng của binary. k=3 là khối ba bộ, độc lập với số CPU.

|Bản|Tổng|Δ M1|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|
|---|---:|---:|---:|---|---|---|---|---:|
|M1|9239|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|63.50/91.13/103.94|+0.00|
|S|9240|+1|+0.011%|[-20.0, 22.0]|50/382/48|-1/1/1|62.27/74.85/104.46|-1.31|
|SH|9239|+0|+0.000%|[-21.0, 21.0]|57/366/57|-3/2/1|63.22/89.53/104.33|-0.71|
|ST|9237|-2|-0.022%|[-21.0, 17.0]|50/379/51|0/-1/-1|62.58/80.73/103.88|+0.25|
|SHT|9242|+3|+0.032%|[-18.0, 24.0]|54/375/51|0/4/-1|63.17/86.84/104.13|-2.81|

Mốc +2% cần thêm 185 bộ.

|Bản|C2 vòng đầu|Dư dưới 0,5%|M gọi|M nhận|Thắng/hòa/thua theo ca|Thắng/thua cả 3 seed|Min/max Δ|
|---|---:|---:|---:|---:|---|---|---|
|M1|9176|51|101|63|0/160/0|0/0|0/0|
|S|9183|45|81|57|29/104/27|1/0|-2/1|
|SH|9191|40|86|48|26/105/29|2/0|-1/1|
|ST|9182|48|87|55|26/107/27|1/0|-2/1|
|SHT|9191|37|89|51|30/101/29|2/0|-1/1|

Đếm số lượt dư dưới 0,5% theo mục tiêu n+1 riêng của từng bản. Khi số bộ C2 thay đổi, đích n+1 cũng đổi.

## Giá trị tăng thêm so với S chạy cùng job

|Bản|Δ so S|CI Δ|T/H/B|Δ giây TB|
|---|---:|---|---|---:|
|SH|-1|[-21.0, 20.0]|40/398/42|+0.96|
|ST|-3|[-13.0, 7.0]|11/454/15|+0.31|
|SHT|+2|[-17.0, 21.0]|42/397/41|+0.90|

Tương tác H và T trên nền S theo tổng số bộ (SHT − SH − ST + S) bằng +6, CI [-8.0, 20.0].

## Khối k=3 trên cùng nhóm

Có 392 cặp ca × seed thuộc 131 ca mà cả năm bản đều có khối k=3 hợp lệ. Chiều dài mỗi bộ là chiều dài khối chia 3. Δ âm là ngắn hơn. Số bộ cuối có thể đến từ cách ghép dùng các kích thước khối khác, nên không thể gán toàn bộ thay đổi cho k=3.

|Bản|Độ dài TB mỗi bộ mm|Δ % so M1|CI Δ %|Δ % so S|CI Δ % so S|Δ bộ tại C2 so M1|Δ bộ cuối so M1|CI Δ bộ cuối|
|---|---:|---:|---|---:|---|---:|---:|---|
|M1|336.201|+0.000|[+0.000, +0.000]|+0.217|[+0.070, +0.365]|+0|+0|[0.0, 0.0]|
|S|335.464|-0.196|[-0.344, -0.048]|+0.000|[+0.000, +0.000]|+12|+9|[-10.0, 28.0]|
|SH|335.563|-0.137|[-0.292, +0.017]|+0.065|[-0.061, +0.193]|+21|+8|[-11.0, 27.0]|
|ST|335.450|-0.186|[-0.333, -0.041]|+0.010|[-0.024, +0.044]|+8|+5|[-13.0, 23.0]|
|SHT|335.457|-0.168|[-0.321, -0.016]|+0.034|[-0.085, +0.155]|+21|+11|[-9.0, 31.0]|

### Tách đường dựng khối k=3

Chỉ lấy các cặp có cùng trạng thái warm_used ở cả năm bản, với một sự kiện r1_A thành công cho mỗi bản. Cột mật độ đếm lượt k=3 có chiều dài mỗi bộ nhỏ nhất trong danh sách khối. Đây không phải số lượt C2 thực sự dùng k=3.

|Nhóm|Cặp|Bản|Δ chiều dài k=3 TB so M1 %|CI %|k=3 mật độ tốt nhất|Δ bộ cuối so M1|
|---|---:|---|---:|---|---:|---:|
|Có khởi tạo|149|M1|+0.000|[+0.000, +0.000]|119|+0|
|Có khởi tạo|149|S|-0.162|[-0.396, +0.062]|121|+3|
|Có khởi tạo|149|SH|-0.168|[-0.378, +0.045]|120|+4|
|Có khởi tạo|149|ST|-0.146|[-0.368, +0.066]|117|+3|
|Có khởi tạo|149|SHT|-0.226|[-0.428, -0.027]|127|+7|
|Không ghi nhận warm|242|M1|+0.000|[+0.000, +0.000]|39|+0|
|Không ghi nhận warm|242|S|-0.211|[-0.403, -0.016]|37|+5|
|Không ghi nhận warm|242|SH|-0.126|[-0.339, +0.087]|47|+3|
|Không ghi nhận warm|242|ST|-0.202|[-0.394, -0.006]|44|+1|
|Không ghi nhận warm|242|SHT|-0.131|[-0.345, +0.081]|37|+3|

## Chiều dài mỗi bộ trong khối C1

So cặp trên các lượt cả hai bản có khối cùng k. Tốt nhất dùng giá trị nhỏ nhất của chiều dài chia k trong danh sách khối mỗi lượt. Δ âm là ngắn hơn, chưa tính khả năng ghép biên.

|Bản|k|Số cặp|Δ TB %|CI TB %|Δ trung vị %|Ngắn/bằng/dài|
|---|---|---:|---:|---|---:|---|
|S|Tốt nhất|480|-0.040|[-0.165, +0.086]|-0.086|252/0/228|
|S|1|480|-0.220|[-0.389, -0.055]|-0.071|260/2/218|
|S|2|477|-0.075|[-0.218, +0.064]|-0.158|254/0/223|
|S|3|392|-0.196|[-0.344, -0.048]|-0.172|217/0/175|
|S|4|243|-0.045|[-0.239, +0.154]|-0.117|131/0/112|
|SH|Tốt nhất|480|-0.079|[-0.199, +0.038]|-0.061|251/0/229|
|SH|1|480|-0.260|[-0.413, -0.111]|-0.090|268/1/211|
|SH|2|477|-0.103|[-0.245, +0.039]|-0.044|245/0/232|
|SH|3|393|-0.138|[-0.292, +0.016]|-0.160|212/1/180|
|SH|4|243|-0.113|[-0.309, +0.074]|-0.103|132/0/111|
|ST|Tốt nhất|480|-0.038|[-0.159, +0.081]|-0.043|246/0/234|
|ST|1|479|-0.191|[-0.362, -0.023]|-0.028|252/1/226|
|ST|2|477|-0.076|[-0.220, +0.063]|-0.117|253/0/224|
|ST|3|393|-0.194|[-0.340, -0.050]|-0.094|216/1/176|
|ST|4|243|-0.035|[-0.232, +0.164]|-0.051|127/0/116|
|SHT|Tốt nhất|480|-0.087|[-0.205, +0.028]|-0.144|259/1/220|
|SHT|1|480|-0.247|[-0.402, -0.093]|-0.084|266/4/210|
|SHT|2|477|-0.107|[-0.249, +0.037]|-0.068|245/0/232|
|SHT|3|393|-0.168|[-0.320, -0.016]|-0.179|216/0/177|
|SHT|4|243|-0.091|[-0.280, +0.095]|-0.227|140/1/102|

Checker 2400/2400, margin 2400/2400, min 1.009337 mm. Crash 0, timeout 0, trên 110s 0, lỗi nội bộ ghi nhận 0.

## Kết luận

Giữ M1. Sáu workflow đều thành công, 80 job mỗi tài khoản, tối đa 20 chạy đồng thời. Cả năm binary đều được kiểm hash. Mỗi bản chạy ở từng vị trí đúng 96 lần. Mốc +2% cần 185 bộ, SHT tăng 3 bộ, thiếu 182. CI 95% của chênh lệch số bộ đều chứa 0 khi so từng tổ hợp với M1 hoặc S.

SHT hơn 15 bộ sau C2. C3 nhận 51 so với 63 của M1, nên còn +3. Trong nhóm chung k=3, SHT hơn 11 bộ, CI [−9, +31]. S riêng giảm chiều dài mỗi bộ trung bình theo cặp 0,196%, SHT giảm 0,168%. Không có bằng chứng H hoặc T giúp S rút ngắn thêm khối k=3. Trên 149 cặp cùng dùng khởi tạo từ khối nhỏ hơn, SHT giảm 0,226% và tăng 7 bộ. Đây là phân tích nhóm sau thử nghiệm, không kết luận nhân quả. Một cặp trong nhóm chung có đường khởi tạo khác nhau nên không vào hai nhóm con.

|Bản|Δ bộ ngoài nhóm chung k=3 (88 cặp)|CI Δ|
|---|---:|---|
|S|-8|[-16.0, -1.0]|
|SH|-8|[-16.0, -1.0]|
|ST|-7|[-14.0, -1.0]|
|SHT|-8|[-16.0, -1.0]|

Rows không ghi khối nào được C2 dùng ở từng vị trí và không ghi số lần T thật sự chuyển sớm. Không thể dùng điều kiện quan sát khối k=3 ở cả năm bản như một quy tắc chọn engine trước khi chạy.

## Tái lập

Đọc bằng PowerShell, rg, git status giới hạn solver và checker. Ba bản sao loại .git và target từ rust3/sp, kiểm từng tệp theo các diff gốc. Dùng python pre.py, build_combo.py 1217 SH ST SHT, prep_combo.py, mock_combo.py (25/25 giả lập), seal_combo.py, send_combo.py, runs_combo.py, monitor_combo.py, analyze_combo.py, diag_combo.py. Thư mục combo gồm SH, ST, SHT, ba diff, build1217.yml và JSON, build, frozen, runner.py, engines.json, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Dùng lại rust3/base, build.template, build/B và build/S. Gói mã, binary và kết quả mã hóa qua confirm150/transport.git và Actions.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50039955411)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50039956641)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50039955820)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50039966753)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50039962632)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50039955353)
