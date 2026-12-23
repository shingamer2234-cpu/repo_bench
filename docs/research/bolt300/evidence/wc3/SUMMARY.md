# C3 trên nền W

Chạy 3 seed 42, 43, 44. Mỗi ca và seed dùng chung runner 3 CPU, xoay thứ tự 4 bản, budget 120 giây mỗi bản. W là bản đã chạy BTC790. Bốn ca chọn theo lỗi cũ báo riêng.

## confirm150

| Bản | Bộ | Δ W | Thắng/hòa/thua | CI 95% | Δ C2 | Sau C2 thêm | Lượt chạy C3 | TB s | Max s | Hợp lệ |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| W | 8246 | +0 | 0/450/0 | [0, 0] | +0 | 2 | 99 | 69.19 | 103.37 | 450 |
| T | 8254 | +8 | 13/432/5 | [0, 17] | +7 | 3 | 89 | 68.26 | 103.42 | 450 |
| M | 8248 | +2 | 11/430/9 | [-8, 13] | +3 | 1 | 88 | 68.28 | 103.58 | 450 |
| R | 8259 | +13 | 18/427/5 | [4, 22] | +8 | 7 | 106 | 69.84 | 103.80 | 450 |

| Seed | W | T | M | R |
|---|---:|---:|---:|---:|
| 42 | 2750 | 2755 | 2751 | 2752 |
| 43 | 2749 | 2749 | 2748 | 2753 |
| 44 | 2747 | 2750 | 2749 | 2754 |

## Bốn ca chẩn đoán

| Bản | Bộ | Δ W | Thắng/hòa/thua | CI 95% | Δ C2 | Sau C2 thêm | Lượt chạy C3 | TB s | Max s | Hợp lệ |
|---|---:|---:|---|---|---:|---:|---:|---:|---:|---:|
| W | 314 | +0 | 0/12/0 | — | +0 | 0 | 2 | 67.18 | 101.93 | 12 |
| T | 314 | +0 | 0/12/0 | — | +0 | 0 | 4 | 74.03 | 102.81 | 12 |
| M | 313 | -1 | 0/11/1 | — | -1 | 0 | 4 | 74.37 | 102.55 | 12 |
| R | 315 | +1 | 1/11/0 | — | +0 | 1 | 6 | 81.21 | 101.97 | 12 |

| Seed | W | T | M | R |
|---|---:|---:|---:|---:|
| 42 | 104 | 104 | 104 | 104 |
| 43 | 106 | 106 | 106 | 106 |
| 44 | 104 | 104 | 103 | 105 |

## Đối chiếu bốn ca

Mỗi ô ghi số bộ sau C2 → cuối. Hai cột cũ từ BTC790.

| Ca | Seed | C cũ | W cũ | W | T | M | R |
|---|---:|---|---|---|---|---|---|
| set_000081 | 42 | 21→21 | 21→21 | 21→21 | 21→21 | 21→21 | 21→21 |
| set_000081 | 43 | 21→21 | 20→20 | 21→21 | 21→21 | 21→21 | 21→21 |
| set_000081 | 44 | 21→21 | 20→20 | 20→20 | 20→20 | 20→20 | 20→20 |
| set_000104 | 42 | 31→31 | 30→30 | 30→30 | 30→30 | 30→30 | 30→30 |
| set_000104 | 43 | 31→31 | 31→31 | 31→31 | 31→31 | 31→31 | 31→31 |
| set_000104 | 44 | 31→31 | 30→30 | 30→30 | 30→30 | 30→30 | 31→31 |
| set_000123 | 42 | 27→27 | 26→26 | 26→26 | 26→26 | 26→26 | 26→26 |
| set_000123 | 43 | 27→27 | 27→27 | 27→27 | 27→27 | 27→27 | 27→27 |
| set_000123 | 44 | 27→27 | 26→26 | 26→26 | 26→26 | 26→26 | 26→26 |
| set_000543 | 42 | 28→28 | 27→27 | 27→27 | 27→27 | 27→27 | 27→27 |
| set_000543 | 43 | 27→28 | 27→27 | 27→27 | 27→27 | 27→27 | 27→27 |
| set_000543 | 44 | 28→28 | 28→28 | 28→28 | 28→28 | 27→27 | 27→28 |

## Kiểm tra

Bootstrap theo ID giữ 3 seed cùng cụm, 10.000 lượt seed 0. Các bản tự chạy C1/C2 nên chênh lệch cuối gồm cả dao động trước C3. Đánh giá tác động toàn quy trình. confirm150 đã dùng thăm dò, 4 ca được chọn theo kết quả cũ.
Checker 1848, margin 1848, crash 0, timeout 0, cận dưới nhỏ nhất 1.004462 mm.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49836984193)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49836982913)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49836983477)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49836983772)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49836983482)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49836983708)

confirm150 · T kích hoạt 89 lượt, thêm 3 bộ sau C2 trong các lượt này.

confirm150 · M kích hoạt 88 lượt, thêm 1 bộ sau C2 trong các lượt này.

confirm150 · R kích hoạt 15 lượt, thêm 0 bộ sau C2 trong các lượt này.

loss4 · T kích hoạt 4 lượt, thêm 0 bộ sau C2 trong các lượt này.

loss4 · M kích hoạt 4 lượt, thêm 0 bộ sau C2 trong các lượt này.

loss4 · R kích hoạt 3 lượt, thêm 0 bộ sau C2 trong các lượt này.
## Kết luận

Giữ W làm baseline nghiên cứu. R tăng 13 bộ trên confirm150, gồm 8 bộ có từ sau C2 và chênh thêm 5 bộ từ các lần C3 trong ngưỡng cũ. Cả 15 lượt mở ngưỡng 1–1,5% trên confirm150 và 3 lượt trên bốn ca chẩn đoán đều không thêm bộ, thời gian toàn lượt trung bình 102,02 giây ở 18 lượt này. CI của tổng chênh lệch không chứng minh hiệu quả riêng của điều kiện mở rộng. Các bản độc lập từ C1 nên khác biệt có thể đến từ nhiễu.

T truyền đích đã cộng phần đệm. combined.patch tại c3432ad chỉ đọc SPARROW_TARGET_WIDTH trong exploration_phase trong khi T đặt -e 0. Chưa có bằng chứng tác động vào pha nén của binary. M xoay dải 180 độ, chỉ dùng nếu hợp lệ, không dài hơn. M không cho thấy lợi thế ổn định.

## Bốn ca thua cũ

- set_000081 thiếu 1 bộ hai lần. Seed 43 tự hồi khi chạy lại W, seed 44 vẫn thiếu ở cả bốn bản. Lượt cũ lần lượt dư 0,13% và 1,38%.
- set_000104 thiếu ngay sau C2 ở seed 42 và 44. R lấy lại seed 44 từ C2 trước khi chạy C3. Seed 42 vẫn thiếu ở cả bốn bản.
- set_000123 trước đây chạy C3 cả hai seed thua, dư khoảng 0,92–0,93%, không thu được bộ thứ 27. Hai seed đó đều dừng ở 26 trên mọi bản mới.
- set_000543 W dư 2,07% và 2,50% nên không chạy C3 ở hai seed thua cũ. Seed 43 C cũ từ 27 lên 28 nhờ dư chỉ 0,70%. R mới chỉ nén thành công ở seed 44 vốn W đã đạt 28. Nên kiểm tra khối và cách ghép ở C1/C2 trước, đặc biệt các dải vượt 2%.

## Nhật ký

Dùng start_wc3.py và wc3/dispatch.py gọi ba phiên Gemini. Mỗi thư mục T, M, R chứa task.md, loss.json, bản mã tham chiếu, candidate.py, candidate.diff và report.md. Kiểm tra bằng git diff --no-index, git show, rg, Get-Content, Get-ChildItem, Get-Date, python -c và git status theo phạm vi solver/checker. Chạy python prep_wc3.py, mock_wc3.py (16/16), freeze_wc3.py, seal_wc3.py, send_wc3.py, runs_wc3.py, monitor_wc3.py và analyze_wc3.py. Đối chiếu mã băm, ID, seed, thứ tự, runner, repo. Sáu nhánh bench/wc3-1216 chỉ chứa workflow và mã hóa next.enc. Kết quả trong wc3 gồm frozen, runner.py, cases.json, plan.json, hashes.json, runs.json, workflow, raw, rows.jsonl, pairs.csv và SUMMARY.md. Đã bổ sung kết luận dựa trên rows sau khi sinh bảng. Không mở locked hoặc thay mặc định.
