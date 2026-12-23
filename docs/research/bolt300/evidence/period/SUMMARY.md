# Xếp tuần hoàn, tối ưu toàn tấm và phối hợp mẫu so với W trên BTC
**Giữ W.** Không bản nào đạt +2% và cả ba CI 95% đều chứa 0. Đã xác nhận cả sáu workflow thành công. Ba nhánh chỉ dùng thời gian sau khi W dừng sớm do vượt 1%. Cùng ca, seed và máy nhưng C1 chạy lại nên bố cục đầu vào không cố định.

|Bản|Tổng sau C2|Thêm từ C3 gốc|Thêm do nhánh mới|Tổng cuối|
|---|---:|---:|---:|---:|
|W|8864|4|0|8868|
|A|8863|15|0|8878|
|B|8872|4|1|8877|
|D|8862|4|0|8866|

- A tối ưu bước lặp và dịch tối đa 16 mảnh biên của mỗi mẫu W, giữ góc và ruột khối. Cho phép mảnh vượt ô, kiểm tra ảnh lân cận, xếp trọn các bộ còn dư và ưu tiên điểm cắt có chiều dài hữu hạn nhỏ. Kết quả giới hạn ở cách khởi tạo này. Chưa đo dựng chu kỳ tự do từ đầu.
- B dùng L-BFGS đồng thời dịch và xoay mảnh, cập nhật tiếp xúc trên cả tấm. Ở set_000338 seed 44, C2 có 23 bộ và phương án 24 bộ vượt 1,2487%. Sau 326 lần đánh giá, 270/312 mảnh thay đổi góc. Chiều dài tính trên hình đã nới khe giảm từ 6075,48 còn 5999,97 mm. Checker nhận 24 bộ, margin 1,05 mm, wall 102,654 giây. W cùng seed có 23 bộ. Ở seed 42 và 43, B hòa W với 24 và 23 bộ. Đây là bằng chứng cơ chế chạy được, chưa chứng minh lợi ích ổn định.
- D dùng LP để định giá mẫu, tìm kiếm có giới hạn, giải số nguyên trên tập cột đã sinh và ghép theo biên. Không bảo đảm tối ưu toàn bài.

Nếu thử tiếp, ưu tiên đo B trên cùng trạng thái C2 đã lưu với C3 gốc ở các ca sát ngưỡng, sau khi giảm chi phí mỗi lần đánh giá. Không có căn cứ kỳ vọng +2% từ riêng cách này.

156 ca phân tầng đã dùng trong đợt trước, 4 ca thua lặp tách riêng. Mỗi ca × seed 42, 43, 44 chạy tuần tự bốn bản từ đầu trên cùng runner theo thứ tự luân phiên, 3 CPU, 120 giây mỗi bản. W từ cw823, early-exit 0,01. Giữ nguyên mã và lịch cấp thời gian C1, chạy lại từ đầu từng bản nên kết quả C2 có thể khác. Không dùng locked. Mẫu phát triển dùng lại, không suy rộng ra toàn BTC790.

CI 95% lấy mẫu lại theo ca, ghép cả ba seed, 10.000 lần với seed 0. CI và Δ tính bằng tổng bộ. T/H/B đếm theo cặp ca × seed. WA là diện tích thừa, giảm là tốt. Độ dao động độc lập khi dựng lại C1 có thể thay đổi n dù nhánh mới không nhận nghiệm.

## strat156 · W 8868 bộ · ngưỡng +2% cần thêm 178 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|8868|+0|+0.000|[0.0, 0.0]|0/468/0|0/0/0|+0.00|68.39/102.34/104.50|468/468|
|A|8878|+10|+0.113|[0.0, 20.0]|21/436/11|0/5/5|-4.00|81.94/102.44/104.53|468/468|
|B|8877|+9|+0.101|[-1.0, 20.0]|21/435/12|-1/3/7|-2.60|102.72/103.75/105.15|468/468|
|D|8866|-2|-0.023|[-10.0, 6.0]|11/444/13|-3/-2/3|+0.53|69.18/102.36/104.64|468/468|

### Cơ chế trên 468 cặp chính

- A kích hoạt 373, Δ nhóm kích hoạt +11. Δ sau C2 -1 trên 468 cặp. Δ từ sau C2 đến cuối +11.
Nhận 0, Δ nhóm nhận +0. Lý do {'W_exit_not_triggered': 95, 'no_fitting_finite_pattern': 373}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +0.
T/H/B khi nhận 0/0/0

  - Vượt 1–2% · 100 lượt thử · nhận 0.

  - Vượt 2–3% · 86 lượt thử · nhận 0.

  - Vượt 3–5% · 102 lượt thử · nhận 0.

  - Vượt 5–100% · 85 lượt thử · nhận 0.
T/H/B theo tổng từng ca 18/130/8 · ba ca thấp nhất [('set_000062', -1), ('set_000070', -1), ('set_000381', -1)]

- B kích hoạt 378, Δ nhóm kích hoạt +20. Δ sau C2 +8 trên 468 cặp. Δ từ sau C2 đến cuối +1.
Nhận 1, Δ nhóm nhận +1. Lý do {'checker_rejected': 377, 'not_eligible': 90, 'adopted': 1}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +1.
T/H/B khi nhận 1/0/0

  - Vượt 1–2% · 91 lượt thử · nhận 1.

  - Vượt 2–3% · 99 lượt thử · nhận 0.

  - Vượt 3–5% · 101 lượt thử · nhận 0.

  - Vượt 5–100% · 87 lượt thử · nhận 0.
T/H/B theo tổng từng ca 13/136/7 · ba ca thấp nhất [('set_000070', -1), ('set_000124', -1), ('set_000196', -1)]

- D kích hoạt 369, Δ nhóm kích hoạt +8. Δ sau C2 -2 trên 468 cặp. Δ từ sau C2 đến cuối +0.
Nhận 0, Δ nhóm nhận +0. Lý do {'not_eligible': 99, 'finite_n1_excess_over_1pct': 369}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +0.
T/H/B khi nhận 0/0/0

  - Vượt 1–2% · 98 lượt thử · nhận 0.

  - Vượt 2–3% · 85 lượt thử · nhận 0.

  - Vượt 3–5% · 103 lượt thử · nhận 0.

  - Vượt 5–100% · 83 lượt thử · nhận 0.
T/H/B theo tổng từng ca 8/138/10 · ba ca thấp nhất [('set_000001', -1), ('set_000062', -1), ('set_000124', -1)]

A thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

B thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

D thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

Nếu biết trước bản tốt nhất từng cặp, mức tăng quan sát là 36 bộ (0.406%). Đây là phép tính hậu nghiệm, chạy cả bốn vượt budget.

## loss4 · W 316 bộ · ngưỡng +2% cần thêm 7 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|316|+0|+0.000|[0.0, 0.0]|0/12/0|0/0/0|+0.00|73.89/102.04/102.13|12/12|
|A|314|-2|-0.633|[-4.0, 0.0]|0/10/2|0/0/-2|+0.49|83.04/102.08/102.21|12/12|
|B|317|+1|+0.316|[0.0, 3.0]|1/11/0|0/1/0|-0.24|102.54/103.15/103.23|12/12|
|D|314|-2|-0.633|[-4.0, 0.0]|0/10/2|0/-1/-1|+0.60|81.16/102.30/102.36|12/12|

|Ca|W 42/43/44|A|B|D|
|---|---|---|---|---|
|set_000081|21/21/20|21/21/20|21/21/20|21/20/20|
|set_000104|30/31/31|30/31/30|30/32/31|30/31/31|
|set_000123|26/27/27|26/27/27|26/27/27|26/27/27|
|set_000543|27/27/28|27/27/27|27/27/28|27/27/27|

## Kiểm tra toàn bộ
1920 dòng, checker đạt 1920 · margin ≥ 1,0001 đạt 1920 · min 1.004393 · crash 0 · timeout 0 · wall >110s 0

## Tái lập

Tệp làm việc tại triage_1216/period gồm A, B, D (mã, kiểm tra, báo cáo), frozen, runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Các script điều phối nằm ở thư mục cha. Kiểm tra bằng git diff --no-index, git status giới hạn solver và checker, đọc và lọc mã qua PowerShell. Chạy python pre.py, prep_period.py, mock_period.py, freeze_period.py, seal_period.py, send_period.py, runs_period.py, monitor_period.py, analyze_period.py, audit_period.py, metrics_period.py, gap_period.py (activation.csv và motifs.csv). Trước đóng băng đã chạy finite_period.py, test_period.py, pytest test_helper.py và kiểm tra B tổng hợp. check_period.py nạp tạm bốn module gap từ đúng commit của workflow, kiểm hash và xác nhận cả 4 kiểm tra A đạt sau lỗi thiếu gap_b trên máy. Chỉ chạy solver từ xa. Mã, kết quả và dữ liệu đầu vào vận chuyển bằng gói mã hóa. Kiểm SHA, ca, seed, thứ tự, run ID trước khi tổng hợp.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49975534776)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49975534890)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49975534472)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49975533262)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49975534651)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49975534925)

## Đối chiếu theo từng lần chạy

W có 374 lượt dừng sớm. Mục tiêu +2% cần thêm 178 bộ. Nếu mỗi lượt chỉ thêm một bộ và không mất bộ, cần thành công 47.6% số lượt dừng sớm. So với W đợt ghép biên (8874 bộ), số bộ thay đổi ở 52/468 cặp dù cùng mã và seed.

- A · 0/373 lượt kích hoạt được nhận. Có 0 lượt được nhận trong nhóm chẩn đoán. Số lượt vượt 110 giây trên toàn mẫu 0.

- B · 1/378 lượt kích hoạt được nhận. Có 0 lượt được nhận trong nhóm chẩn đoán. Số lượt vượt 110 giây trên toàn mẫu 0.
  - Ca có nghiệm mới set_000338 (44)

- D · 0/369 lượt kích hoạt được nhận. Có 0 lượt được nhận trong nhóm chẩn đoán. Số lượt vượt 110 giây trên toàn mẫu 0.

## Từ chu kỳ đến số bộ trên tấm

- A · 373 lượt kích hoạt, 0 lỗi được ghi, 0 lần nhận n+1.
  - 1235 chu kỳ thử, 1234 chu kỳ ngắn hơn, 484 có bề rộng hình học lớn hơn bước lặp. Mức rút ngắn trung vị 0.0796%. 118 lần chạm giới hạn tối ưu riêng cho chu kỳ.
  - Nếu ngoại suy chiều dài theo số bộ từ chu kỳ tốt nhất, 0 lượt có ước tính n+1 vừa tấm. Phép tính này bỏ qua chi phí hai đầu và phần dư.
  - 373 lượt có chiều dài hữu hạn, 231 lượt ngắn hơn bố cục n+1 từ C2. Trung vị phần vượt tấm trước và sau là 180.6442 và 178.5706 mm. Trung vị tiết kiệm theo cặp 0.8544 mm. Tốt nhất còn vượt 54.784 mm.

- B · 378 lượt kích hoạt, 0 lỗi được ghi, 1 lần nhận n+1.
  - Trung vị 134.5 lần đánh giá và 396.5 mảnh thay đổi góc. 378 lượt hết thời gian riêng của nhánh. Trung vị hàm phạt tốt nhất 5926.874.

- D · 369 lượt kích hoạt, 0 lỗi được ghi, 0 lần nhận n+1.
  - Trung vị 16 mẫu và 1 vòng định giá. Có 103 lượt thêm cột có chi phí giảm âm. Bài toán nguyên báo tối ưu trong tập cột tại 369 lượt.
  - 369 lượt có chiều dài hữu hạn, 43 lượt ngắn hơn bố cục n+1 từ C2. Trung vị phần vượt tấm trước và sau là 182.2759 và 182.3325 mm. Trung vị tiết kiệm theo cặp -0.032 mm. Tốt nhất còn vượt 61.112 mm.

## Phân tích bước lặp của A

Trong 373 lượt có chu kỳ, chọn bước lặp ngắn nhất trên mỗi bộ sau tối ưu, cho phép cả số lần lặp không nguyên để ước tính. Bỏ qua hai đầu tấm, trung vị cần giảm 2.869% so với bước ban đầu của mẫu đó. Thực tế giảm 0.046%. Trung vị chiều dài ngoại suy còn vượt 172.12 mm. Đây là phép chẩn đoán, không phải cận chứng minh bất khả thi.

|k|Số mẫu|Vượt ranh giới|Giảm bước trung vị|Giảm bước p90|Được chọn theo ngoại suy|
|---|---:|---:|---:|---:|---:|
|1|373|204|0.205%|0.871%|38|
|2|373|121|0.073%|0.284%|56|
|3|306|102|0.051%|0.201%|128|
|4|183|57|0.041%|0.187%|151|
