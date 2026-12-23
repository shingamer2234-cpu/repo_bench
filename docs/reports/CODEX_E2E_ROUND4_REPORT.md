# Vòng 4 — báo cáo cuối, 14/12/2026

Giữ checker, seed 42, 3 CPU, budget cứng 120s, wall ≤110s, margin ≥1,0001mm; 378/378 output chất lượng hợp lệ. Không mở locked, không đổi mặc định.
Vòng 3 dừng sau DEV40: V3 984 / control 992 (−8); không VAL/duyệt lớn V3. Không có Vòng 5.
A/A từ rows cũ: SD_AA=4.1633, q95=1; cổng tổng Δn>8.3267, CI tổng thấp≥-8.3267, thua tối đa≤2.
F2 không đúng theo phép đo đã chốt: 40 output control đều có mép chạm; 0/40 cách cả 4 mép ≥1mm. Không sửa wall-padding.

| DEV40, 1 lượt | Tổng bộ | Δ control | Δ BTC | Thua lớn nhất |
|---|---:|---:|---:|---:|
|control90|992|0|0|0|
|stack đủ|984|-8|-1|5|
|bỏ watchdog|997|+5|+1|1|
|bỏ mép (A/A, mép đã OFF)|983|-9|-1|5|
|bỏ khe 1,01|985|-7|-1|5|
|bỏ tham số|985|-7|-1|5|
|bỏ ghép cặp|985|-7|-1|5|

Leave-one-out loại 4 thành phần có full−LOO≤0; mép bắt buộc OFF từ 4B. Cấu hình VAL: mọi cờ OFF, giữ wrapper atomic/giới hạn tiến trình; không phải thuật toán mới.
DEV không bản nào vượt cổng nhiễu. Bỏ watchdog +5 cho phép đi một VAL theo quy tắc đã đăng ký; không chọn lại hoặc chạy DEV lần 2.
VAL49, 1 lần: 1246→1242 (-4), BTC +0; CI tổng 95% [-18.0, 4.0]; thua tối đa 6; wall max 100.32s. FAIL.
Cổng VAL: tổng, CI, thua tối đa, tăng BTC đều FAIL; hợp lệ/margin và wall PASS. Watchdog OFF, không áp dụng cổng dự phòng 35s.
Holdout100: không chạy vì VAL không qua cổng.
Tham chiếu33: không chạy vì VAL không qua cổng.
BTC790: không chạy vì VAL không qua cổng.

| Smoke tự tạo trên Actions, 20s/input | Kết quả |
|---|---|
|L/W khác chuẩn, W>L|PASS|
|Hình tròn|PASS|
|Không đặt vừa → output rỗng hợp lệ|PASS|
|40 mảnh/bộ, 256 đỉnh lõm, chặn trên 44 bộ; đạt 12 bộ|PASS|
|1–2 CPU; nhánh không AVX2|PASS; native QEMU Nehalem, CPUID AVX/AVX2=0 (Python host)|
|Đọc lại JSON, kiểm hình học/độ chính xác|PASS|
|Atomic sớm; kill launcher ở 115s|PASS (solver 20s rồi launcher ngủ; không phải solver chạy 115s)|

Kết luận: giữ mặc định cũ; các thành phần thử chưa đủ bằng chứng để bật. Không retune hoặc mở Vòng 5; giao anh Khánh quyết định sau báo cáo.
Bằng chứng: [`runs/ROUND4/`](../../_research/IT_Hackathon_2026_NEXT_20261213/runs/ROUND4/) có rows, receipt rejudge, SHA input/code, plan, lệnh và nguồn Actions; chi tiết smoke/giới hạn ở SMOKE_SUMMARY.json.
Lưu ý: F1 trong kế hoạch ghi khe 1,006 VAL +6; rows thực là −6 tổng (BTC +2). A/A ít lượt DEV và cặp có tương quan; không coi là bằng chứng thắng ổn định.
