# Dựng khối chung từ mảnh ở C1 so với W trên BTC
**Giữ W.** Cần +178 bộ để đạt +2%. A và D thua ở cả ba seed, CI âm. B gần W nhất nhưng CI chứa 0. Không bản nào thắng một ca trên cả ba seed. Đợt trước W đạt 8883 bộ, đợt này 8869, khác ở 48 cặp dù cùng mã và seed. Mọi Δ dùng W chạy cùng job.

A và D đã mất 36 và 58 bộ ngay sau C2. D gỡ 12 bộ sau đó. A dùng tới 47% thời gian C1 cho khối mới. D dành nửa đầu C1 cho khối nhỏ rồi thử hai khởi tạo trong tối đa 35%. B dùng tối đa 4 giây xếp trực tiếp trước nén, loại 269 bố cục dài hơn khối tham chiếu trên 25%. Nếu nghiên cứu tiếp, giữ ngân sách gốc cho k=1,2 rồi thử dựng phần dư vừa đủ n+1 với thời gian còn lại. Đây là giả thuyết chưa đo.

156 ca phân tầng đã dùng trong đợt trước, 4 ca thua lặp tách riêng. Mỗi ca × seed 42, 43, 44 chạy tuần tự bốn bản từ đầu trên cùng runner theo thứ tự luân phiên, 3 CPU, 120 giây mỗi bản. W từ cw823, early-exit 0,01. C2 không thể cố định chung khi thay C1. Không dùng locked. Mẫu phát triển dùng lại, không suy rộng ra toàn BTC790.

CI 95% lấy mẫu lại theo ca, ghép cả ba seed, 10.000 lần với seed 0. CI và Δ tính bằng tổng bộ. T/H/B đếm theo cặp ca × seed. WA là diện tích thừa, giảm là tốt. Độ dao động độc lập khi dựng lại C1 có thể thay đổi n dù nhánh mới không nhận nghiệm.

## strat156 · W 8869 bộ · ngưỡng +2% cần thêm 178 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|8869|+0|+0.000|[0.0, 0.0]|0/468/0|0/0/0|+0.00|69.07/102.41/103.96|468/468|
|A|8828|-41|-0.462|[-57.0, -25.0]|14/399/55|-16/-15/-10|+16.10|68.12/102.37/103.67|468/468|
|B|8860|-9|-0.101|[-20.0, 2.0]|13/433/22|-2/-3/-4|+3.67|69.12/102.21/103.51|468/468|
|D|8823|-46|-0.519|[-65.0, -27.0]|13/397/58|-15/-17/-14|+16.62|65.98/102.55/104.55|468/468|

### Cơ chế trên 468 cặp chính

- A kích hoạt 447, Δ nhóm kích hoạt -41. Δ sau C2 -36 trên 468 cặp. Δ từ sau C2 đến cuối -5.
Nhận 442, Δ nhóm nhận -41. Lý do {'block_admitted': 442, 'no_larger_repeatable_block': 21, 'y_bounds_exceeded': 5}
Trong 442 khối nhận có số đo, 58 ngắn hơn khối chính tốt nhất của W theo chiều dài mỗi bộ. Mức giảm trung vị -1.43%. Chỉ số này chưa tính khả năng ghép biên.
Trên 404 cặp bằng n sau C2 có số đo, tỷ lệ vượt chiều dài của n+1 thấp hơn W ở 107 cặp.
T/H/B khi nhận 14/373/55
T/H/B theo tổng từng ca 9/104/43 · ba ca thấp nhất [('set_000141', -2), ('set_000302', -2), ('set_000655', -2)]

- B kích hoạt 381, Δ nhóm kích hoạt -8. Δ sau C2 -9 trên 468 cặp. Δ từ sau C2 đến cuối +0.
Nhận 48, Δ nhóm nhận -2. Lý do {'post_compress_W_anchor_retained': 64, 'direct_over_25pct_anchor_slack': 269, 'post_compress_direct_admitted': 48, 'no_eligible_progressive_slot': 87}
Trong 48 khối nhận có số đo, 20 ngắn hơn khối chính tốt nhất của W theo chiều dài mỗi bộ. Mức giảm trung vị -0.39%. Chỉ số này chưa tính khả năng ghép biên.
Trên 435 cặp bằng n sau C2 có số đo, tỷ lệ vượt chiều dài của n+1 thấp hơn W ở 177 cặp.
T/H/B khi nhận 1/44/3
T/H/B theo tổng từng ca 12/123/21 · ba ca thấp nhất [('set_000001', -1), ('set_000020', -1), ('set_000062', -1)]

- D kích hoạt 466, Δ nhóm kích hoạt -46. Δ sau C2 -58 trên 468 cặp. Δ từ sau C2 đến cuối +12.
Nhận 431, Δ nhóm nhận -42. Lý do {'block_admitted': 431, 'no_admissible_result': 35, 'no_finite_target': 2}
Trong 431 khối nhận có số đo, 46 ngắn hơn khối chính tốt nhất của W theo chiều dài mỗi bộ. Mức giảm trung vị -1.88%. Chỉ số này chưa tính khả năng ghép biên.
Trên 387 cặp bằng n sau C2 có số đo, tỷ lệ vượt chiều dài của n+1 thấp hơn W ở 77 cặp.
Kết quả từng lần khởi tạo {'OK': 927, 'y_bounds_exceeded': 5}
T/H/B khi nhận 13/364/54
T/H/B theo tổng từng ca 11/101/44 · ba ca thấp nhất [('set_000041', -3), ('set_000902', -3), ('set_000917', -3)]

A thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

B thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

D thắng cả 3 seed ở 0 ca, thua cả 3 ở 3 ca. Δ xấu nhất -2, tốt nhất 1.

Nếu biết trước bản tốt nhất từng cặp, mức tăng quan sát là 28 bộ (0.316%). Đây là phép tính hậu nghiệm, chạy cả bốn vượt budget.

## loss4 · W 315 bộ · ngưỡng +2% cần thêm 7 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|315|+0|+0.000|[0.0, 0.0]|0/12/0|0/0/0|+0.00|73.81/102.54/103.17|12/12|
|A|315|+0|+0.000|[-3.0, 3.0]|1/10/1|0/0/0|-0.02|80.90/103.21/103.78|12/12|
|B|316|+1|+0.317|[-2.0, 4.0]|2/9/1|0/-1/2|-0.15|73.91/102.83/103.02|12/12|
|D|317|+2|+0.635|[0.0, 4.0]|3/8/1|1/-1/2|-0.50|73.98/102.95/103.52|12/12|

|Ca|W 42/43/44|A|B|D|
|---|---|---|---|---|
|set_000081|21/21/20|21/21/20|21/20/20|21/20/21|
|set_000104|31/31/30|30/31/30|31/31/31|31/31/31|
|set_000123|26/27/27|27/27/27|26/27/27|27/27/27|
|set_000543|27/27/27|27/27/27|27/27/28|27/27/27|

## Kiểm tra toàn bộ
1920 dòng, checker đạt 1920 · margin ≥ 1,0001 đạt 1920 · min 1.00421 · crash 0 · timeout 0 · wall >110s 0

## Tái lập
A chạy Sparrow từ mảnh trước các khối nhỏ, tối đa 29 giây và 160 mảnh. B xếp theo tiếp xúc biên ở lượt k lớn. D chọn phần chiều dài còn lại sau các khối 1 và 2 bộ rồi khởi tạo hai lần từ mảnh với seed nội bộ cộng 710 và 807. Các biến thể phân bổ lại thời gian trong C1, nên Δ đo toàn bộ chính sách. Nhận khối chưa chứng minh C2 sử dụng khối đó.

Tệp làm việc tại triage_1216/direct gồm A, B, D (mã, kiểm tra, báo cáo), frozen, runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Các script điều phối nằm ở thư mục cha. Kiểm tra bằng git diff --no-index, git status giới hạn solver và checker, đọc và lọc mã qua PowerShell. Chạy python pre.py, prep_direct.py, mock_direct.py, freeze_direct.py, seal_direct.py, send_direct.py, runs_direct.py, monitor_direct.py, prepare_analysis_direct.py, analyze_direct.py, detail_direct.py và đối chiếu W cũ bằng Python. Chỉ chạy solver từ xa. Mã, kết quả và dữ liệu đầu vào vận chuyển bằng gói mã hóa. Kiểm SHA, ca, seed, thứ tự, run ID trước khi tổng hợp.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49965291425)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49965292278)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49965291180)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49965291831)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49965292235)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49965292105)

## Chi phí dựng khối trực tiếp

- A · chiều dài/bộ của khối mới so với khối chính tốt nhất W, trung vị +1.433%. Trong 58 lượt ngắn hơn W, Δ cuối +14 bộ. Các lượt nhận còn lại Δ -55. Khối tốt nhất trong nhóm k=1,2 của bản thử dài hơn W ở 417/447 lượt có số đo chung, trung vị +0.707%.
- B · chiều dài/bộ của khối mới so với khối chính tốt nhất W, trung vị +0.386%. Trong 20 lượt ngắn hơn W, Δ cuối +1 bộ. Các lượt nhận còn lại Δ -3. Khối tốt nhất trong nhóm k=1,2 của bản thử dài hơn W ở 128/381 lượt có số đo chung, trung vị +0.000%.
- D · chiều dài/bộ của khối mới so với khối chính tốt nhất W, trung vị +1.884%. Trong 46 lượt ngắn hơn W, Δ cuối +6 bộ. Các lượt nhận còn lại Δ -48. Khối tốt nhất trong nhóm k=1,2 của bản thử dài hơn W ở 261/466 lượt có số đo chung, trung vị +0.036%.
- D · mục tiêu nội bộ thấp hơn / bằng / cao hơn kết quả W là 20 / 144 / 302. Khối đạt chiều dài mục tiêu ở 63/431 lượt nhận.
