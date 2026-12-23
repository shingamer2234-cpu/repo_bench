# BTC790 · Xác nhận E2E W, M1 và M2

Mỗi cặp ca và seed chạy đủ ba tiến trình độc lập, luân phiên cả sáu thứ tự trên cùng runner. Không chia sẻ nghiệm C2. Seed 42, 43, 44. 3 CPU, 120 giây mỗi tiến trình. Checker và margin 1,0001 như cũ. Không dùng locked. M thay C3 khi chiều dài dải n+1 vượt tấm tối đa 1% (M1) hoặc 2% (M2), dùng cùng mã, thư viện Rust và seed nội bộ +500 của thử nghiệm bfast. W dùng C3 gốc ngưỡng 1%. Cả ba dùng lại mã C1–C2, vì thời gian thực có dao động nên số bộ tại C2 có thể khác nhau.

Đơn vị tổng là bộ cộng qua 3 seed. T/H/B tính theo từng cặp ca × seed, CI 95% bootstrap 10.000 lần theo ca, giữ ba seed cùng nhau. Nhóm 630 ca nằm ngoài mẫu 160 ca của bfast nhưng có thể đã có trong các đợt khác. REF33 trùng BTC790, không cộng hai lần.

## BTC790 · 2370 cặp

|Bản|Tổng|Δ so W|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|Hợp lệ|
|---|---:|---:|---:|---|---|---|---|---:|---:|
|W|44488|+0|+0.000%|[0.0, 0.0]|0/2370/0|0/0/0|68.53/102.40/105.67|+0.00|2370/2370|
|M1|44710|+222|+0.499%|[189.0, 256.0]|243/2106/21|82/75/65|63.37/92.36/104.54|-92.88|2370/2370|
|M2|44727|+239|+0.537%|[205.0, 274.0]|263/2083/24|91/73/75|69.53/102.93/105.25|-98.99|2370/2370|

M2 so M1 · Δ +17 · CI [-7.0, 41.0] · T/H/B 84/2219/67 · Δ wall TB +6.16 s.

Mốc +2% cần thêm 890 bộ.

## Ngoài bfast · 630 · 1890 cặp

|Bản|Tổng|Δ so W|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|Hợp lệ|
|---|---:|---:|---:|---|---|---|---|---:|---:|
|W|35305|+0|+0.000%|[0.0, 0.0]|0/1890/0|0/0/0|68.28/102.37/104.77|+0.00|1890/1890|
|M1|35473|+168|+0.476%|[139.0, 198.0]|185/1688/17|61/56/51|63.39/93.62/104.54|-72.06|1890/1890|
|M2|35492|+187|+0.530%|[157.0, 217.0]|204/1669/17|68/59/60|69.39/102.87/105.25|-79.18|1890/1890|

M2 so M1 · Δ +19 · CI [-2.0, 39.0] · T/H/B 69/1771/50 · Δ wall TB +6.00 s.

## Đã dùng trong bfast · 160 · 480 cặp

|Bản|Tổng|Δ so W|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|Hợp lệ|
|---|---:|---:|---:|---|---|---|---|---:|---:|
|W|9183|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|69.52/102.47/105.67|+0.00|480/480|
|M1|9237|+54|+0.588%|[38.0, 71.0]|58/418/4|21/19/14|63.29/88.42/103.91|-20.83|480/480|
|M2|9235|+52|+0.566%|[36.0, 69.0]|59/414/7|23/14/15|70.10/103.20/105.00|-19.81|480/480|

M2 so M1 · Δ -2 · CI [-14.0, 10.0] · T/H/B 15/448/17 · Δ wall TB +6.81 s.

## REF33 · 99 cặp

|Bản|Tổng|Δ so W|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|Hợp lệ|
|---|---:|---:|---:|---|---|---|---|---:|---:|
|W|2068|+0|+0.000%|[0.0, 0.0]|0/99/0|0/0/0|70.08/102.38/103.22|+0.00|99/99|
|M1|2081|+13|+0.629%|[5.0, 22.0]|14/84/1|6/3/4|63.01/89.74/103.96|-4.86|99/99|
|M2|2078|+10|+0.484%|[4.0, 17.0]|12/85/2|6/0/4|69.35/102.71/103.96|-3.71|99/99|

M2 so M1 · Δ -3 · CI [-8.0, 1.0] · T/H/B 1/94/4 · Δ wall TB +6.33 s.

## Phân rã chênh lệch

|Bản|Tổng C2|Lượt gọi|Tăng sau C2|Gọi khi vượt 1–2%|Nhận khi vượt 1–2%|Vượt 110s|Lỗi nội bộ|
|---|---:|---:|---:|---:|---:|---:|---:|
|W|44440|485|+48|0|0|0|0|
|M1|44447|454|+263|0|0|0|0|
|M2|44442|927|+285|467|25|0|0|

|Mức vượt chiều dài n+1|W tăng / lượt|M1 tăng / lượt|M2 tăng / lượt|
|---|---:|---:|---:|
|0–0.5%|41/235|185/218|182/217|
|0.5–1%|7/250|78/236|77/243|
|1–1.5%|0/208|0/223|19/245|
|1.5–2%|0/252|0/241|6/222|
|2–100%|0/1425|0/1452|0/1442|

- M1 so W · Δ C2 +7, Δ tăng sau C2 +215. T/H/B theo tổng ba seed 196/578/16. Thắng cả ba ở 5 ca, thua cả ba ở 0 ca. Δ nhỏ nhất -1, lớn nhất 1. Δ vải thừa -92.88 m², CI [-109.5, -77.8] m².

- M2 so W · Δ C2 +2, Δ tăng sau C2 +237. T/H/B theo tổng ba seed 206/568/16. Thắng cả ba ở 5 ca, thua cả ba ở 0 ca. Δ nhỏ nhất -1, lớn nhất 1. Δ vải thừa -98.99 m², CI [-115.9, -83.4] m².

- M2 so M1 · Δ C2 -5, Δ tăng sau C2 +22. T/H/B theo tổng ba seed 66/673/51. Thắng cả ba ở 1 ca, thua cả ba ở 0 ca. Δ nhỏ nhất -1, lớn nhất 1. Δ vải thừa -6.11 m², CI [-16.0, 3.6] m².

## Kiểm tra

7110 dòng. Checker đạt 7110, margin đạt 7110, min 1.004533 mm, crash 0, timeout 0. Trạng thái {'OK': 7110}.

## Kết luận

- Đề xuất dùng M1 làm mốc thử nghiệm tiếp theo. So với W, M1 tăng 222 bộ và giảm trung bình 5,16 giây. M2 có tổng cao nhất, tăng 239 bộ, còn thiếu 651 bộ để đạt +2%. Cả hai tăng ở từng seed và trên 630 ca ngoài mẫu bfast.
- M2 hơn M1 17 bộ nhưng CI 95% từ −7 đến +41 chứa 0. Chênh lệch theo seed là +9, −2, +10. M2 tốn thêm trung bình 6,16 giây. Nhóm dư trên 1% đến 2% chỉ thành công 25/467 lượt (5,35%), so với 259/460 ở mức tối đa 1%. Đây là thống kê theo dải của M2, không phải phép so với cùng nghiệm C2.
- Cột tổng C2 đo sau vòng đầu. M2 tăng 285 bộ sau mốc này, trong đó 284 bộ từ M và 1 bộ từ dựng khối vòng hai trên set_000833 seed 42 (8 lên 9, không có excess, không gọi M, không nằm trong bảng mức vượt). M1 tăng 263 bộ từ M, W tăng 48 bộ từ C3.
- C2 vòng đầu khác W ở 123 cặp M1 và 138 cặp M2. Khi cùng số bộ C2, M1 hơn W tổng 190 bộ và M2 hơn 200 bộ. Cùng số bộ vẫn có thể khác bố cục. Sáu workflow đều thành công, mỗi workflow 79 job, tối đa 20 đồng thời.


## Tái lập

Dữ liệu theo danh sách btc790 trong cw823/rows.jsonl. Dùng frozen/W.py, analytic.py, multi.py, libfast.so từ bfast, hash trong hashes.json. Hai bản M dùng cùng logic, khác ngưỡng CLI. Kiểm tra 18 lượt giả lập, đối chiếu mã checker và giới hạn thời gian, hash, seed, thứ tự, máy chạy và tính đủ của từng bộ ba. Mã và kết quả chuyển bằng gói mã hóa. Các lệnh chính gồm python pre.py, prep_m790.py, mock_m790.py, seal_m790.py, send_m790.py, runs_m790.py, monitor_m790.py, analyze_m790.py. Tệp sinh trong m790 gồm frozen, runner.py, cases.json, groups.json, plan.json, hashes.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Đọc mã bằng PowerShell, kiểm tra git status giới hạn solver và checker. Không đổi mặc định.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49984778946)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49984776286)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49984775691)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49984776142)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49984776179)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49984774910)
