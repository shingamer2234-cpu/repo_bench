# W và ba thay đổi độc lập trên BTC
156 ca phân tầng đã dùng trong đợt trước, 4 ca thua lặp tách riêng. Mỗi ca × seed 42, 43, 44 chạy tuần tự bốn bản từ đầu trên cùng runner theo thứ tự luân phiên, 3 CPU, 120 giây mỗi bản. W từ cw823, early-exit 0,01. C2 không thể cố định chung khi thay C1. Không dùng locked. Mẫu phát triển dùng lại, không suy rộng ra toàn BTC790.

CI 95% lấy mẫu lại theo ca, ghép cả ba seed, 10.000 lần với seed 0. CI và Δ tính bằng tổng bộ. T/H/B đếm theo cặp ca × seed. WA là diện tích thừa, giảm là tốt. Độ dao động độc lập khi dựng lại C1 có thể thay đổi n dù nhánh mới không nhận nghiệm.

## strat156 · W 8883 bộ · ngưỡng +2% cần thêm 178 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|8883|+0|+0.000|[0.0, 0.0]|0/468/0|0/0/0|+0.00|68.20/102.45/103.65|468/468|
|A|8870|-13|-0.146|[-23.0, -3.0]|7/441/20|-5/-2/-6|+4.43|68.14/102.27/104.20|468/468|
|B|8872|-11|-0.124|[-23.0, 1.0]|12/433/23|-5/-3/-3|+4.61|73.94/102.35/103.71|468/468|
|D|8883|+0|+0.000|[-19.0, 19.0]|48/373/47|-2/0/2|+1.69|69.80/102.55/104.00|468/468|

### Cơ chế trên 468 cặp chính

- A kích hoạt 350, Δ nhóm kích hoạt -9. Δ sau C2 -7 trên 468 cặp. Δ từ sau C2 đến cuối -6.
Nhận 182, Δ nhóm nhận -5. Lý do {'y_bounds_exceeded': 108, 'finite_target_improved': 182, 'finite_target_no_gain': 60, 'no_bounded_joint_size': 31, 'progressive_slot_not_eligible': 87}
T/H/B theo tổng từng ca 6/132/18 · ba ca thấp nhất [('set_000124', -2), ('set_000218', -1), ('set_000259', -1)]

- B kích hoạt 113, Δ nhóm kích hoạt +0. Δ sau C2 -3 trên 468 cặp. Δ từ sau C2 đến cuối -8.
Nhận 0, Δ nhóm nhận +0. Lý do {'no_target_or_time': 106, 'piece_count_guard': 248, 'no_complete_reinsertion': 113, 'too_many_boundary_pieces': 1}
T/H/B theo tổng từng ca 10/128/18 · ba ca thấp nhất [('set_000124', -2), ('set_000336', -2), ('set_000816', -2)]

- D kích hoạt 468, Δ nhóm kích hoạt +0. Δ sau C2 +0 trên 468 cặp. Δ từ sau C2 đến cuối +0.
Lần gọi C1 / xác nhận / fallback 1170 1170 0
T/H/B theo tổng từng ca 27/103/26 · ba ca thấp nhất [('set_000124', -3), ('set_000066', -2), ('set_000153', -2)]

A trên 182 lượt nhận khối có đủ chiều dài trước và sau, mức rút ngắn trung vị 0.130%, p90 0.487%. C2 đạt mục tiêu đã đặt ở 9/182 lượt nhận khối. Trong 173 lượt mục tiêu vẫn bằng n+1 sau C2 có số đo, phần vượt chiều dài tấm trung vị là 2.196%. Hai tỷ lệ dùng mẫu và mẫu số khác nhau.
T/H/B cuối so W ở nhóm đạt mục tiêu 2/7/0

- A finite_target_improved · 182 cặp · Δ -5 · T/H/B 3/171/8

- A finite_target_no_gain · 60 cặp · Δ -2 · T/H/B 1/56/3

- A no_bounded_joint_size · 31 cặp · Δ -2 · T/H/B 0/29/2

- A progressive_slot_not_eligible · 87 cặp · Δ -2 · T/H/B 1/83/3

- A y_bounds_exceeded · 108 cặp · Δ -2 · T/H/B 2/102/4
B tổng số lần thử 190 · hoàn thành 0

A thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

B thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

D thắng cả 3 seed ở 1 ca, thua cả 3 ở 0 ca. Δ xấu nhất -2, tốt nhất 1.

Nếu biết trước bản tốt nhất từng cặp, mức tăng quan sát là 54 bộ (0.608%). Đây là phép tính hậu nghiệm, chạy cả bốn vượt budget.

## loss4 · W 316 bộ · ngưỡng +2% cần thêm 7 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|316|+0|+0.000|[0.0, 0.0]|0/12/0|0/0/0|+0.00|66.85/102.03/102.33|12/12|
|A|317|+1|+0.316|[0.0, 3.0]|1/11/0|1/0/0|-0.26|73.31/102.05/102.21|12/12|
|B|315|-1|-0.316|[-3.0, 0.0]|0/11/1|0/0/-1|+0.26|77.64/102.48/102.57|12/12|
|D|317|+1|+0.316|[-4.0, 6.0]|3/7/2|1/-1/1|-0.38|70.51/101.89/102.23|12/12|

|Ca|W 42/43/44|A|B|D|
|---|---|---|---|---|
|set_000081|21/21/20|21/21/20|21/21/20|21/21/21|
|set_000104|31/31/31|31/31/31|31/31/31|31/30/31|
|set_000123|26/27/26|27/27/26|26/27/26|27/27/27|
|set_000543|27/27/28|27/27/28|27/27/27|27/27/27|

## Kiểm tra toàn bộ
1920 dòng, checker đạt 1920 · margin ≥ 1,0001 đạt 1920 · min 1.004467 · crash 0 · timeout 0 · wall >110s 0

## Kết luận

Giữ W. Trên mẫu chính cần thêm 178 bộ. A kém ở cả ba seed, CI âm. D hòa tổng nhưng chậm hơn. B không tìm được nghiệm mới, Δ âm nằm ngoài nhóm kích hoạt, CI chứa 0. Không quy toàn bộ chênh lệch cho cơ chế B. Bốn ca thua cũ chỉ dùng chẩn đoán.

A dành tối đa 7 giây ở lượt cuối cho khối chung, vẫn xuất phát từ các khối W ghép lại. Việc này giảm thời gian nén khối gốc. Chưa đo riêng chi phí cơ hội đó. Nếu tiếp tục, ưu tiên dựng trực tiếp từ mảnh ở C1 với nhiều bố cục ban đầu khác nhau và kiểm tra giới hạn chiều rộng trước khi cấp thời gian nén. Đo tỷ lệ đạt n+1. Chưa có bằng chứng hướng này đạt 2%.


## Tái lập
A ghép nhiều khối rồi nén chung trong lượt C1 cuối. B tháo và xếp lại vùng 6–32 mảnh sau C2. D thay ưu tiên va chạm và thứ tự thử trục trong Sparrow C1, [build](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49858277445).

Tệp làm việc tại triage_1216/sol3 gồm A, B, D (mã, kiểm tra, báo cáo), frozen, build, runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Các script điều phối nằm ở thư mục cha. Kiểm tra bằng git show, git diff --no-index, git status giới hạn solver và checker, đọc và lọc mã qua PowerShell. Chạy python pre.py, prep_sol3.py, mock_sol3.py, build_sol3.py v1, sao chép bản thử vào frozen, seal_sol3.py, send_sol3.py, runs_sol3.py, monitor_sol3.py, analyze_sol3.py. Chỉ chạy solver từ xa. Mã và dữ liệu đầu vào vận chuyển bằng gói mã hóa. Kiểm SHA, ca, seed, thứ tự, run ID trước khi tổng hợp.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49858718157)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49858715980)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49858715855)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49858716414)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49858715739)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49858713934)
