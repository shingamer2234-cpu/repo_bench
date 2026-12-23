# Tìm nghiệm n+1 trên 160 ca BTC × 3 seed
Mỗi job chạy đủ bốn bản độc lập trên cùng runner, xoay thứ tự. Mẫu phát triển dùng lại từ bfast, seed 42/43/44, không suy rộng ra toàn BTC790. CI 95% cho tổng chênh lệch bằng bootstrap 10.000 lượt theo ca, giữ ba seed cùng nhau, chưa điều chỉnh đa so sánh. 3 CPU và 120 giây mỗi lượt. Checker cũ, M ngưỡng 1%, không mở locked hoặc đổi mặc định.
G tìm nghiệm toàn tấm, F tối ưu chu kỳ tự do, L phá và sửa một vùng lớn. Ba bản dùng lại nguyên M1, chỉ gọi thêm nhánh mới khi dải n+1 vượt chiều dài tấm trên 1% và còn thời gian. Giữ nguyên kiểm tra kết quả, chỉ ghi đè khi tăng số bộ. C1 và C2 chạy lại độc lập nên có nhiễu. Mỗi lượt có thể thêm tối đa một bộ từ nhánh mới.

|Bản|Tổng|Δ M1|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|
|---|---:|---:|---:|---|---|---|---|---:|
|M1|9246|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|63.41/90.82/103.18|+0.00|
|G|9241|-5|-0.054%|[-17.0, 7.0]|15/445/20|-4/-2/1|97.52/103.33/104.34|+2.04|
|F|9238|-8|-0.087%|[-19.0, 3.0]|13/446/21|-4/-4/0|77.91/100.03/103.69|+3.15|
|L|9236|-10|-0.108%|[-22.0, 1.0]|11/448/21|-7/-1/-2|97.48/103.48/104.44|+3.24|

Mốc +2% cần thêm 185 bộ.

|Bản|Sau C2|M1 thêm|Gọi mới|Có ứng viên|Nhận thêm|Thời gian nhánh TB|Thắng/thua cả 3 seed|
|---|---:|---:|---:|---:|---:|---:|---|
|M1|9181|65|0|0|0|0.00|0/0|
|G|9183|50|379|7|7|42.12|0/0|
|F|9177|61|375|13|0|18.17|0/0|
|L|9181|55|381|0|0|42.54|0/0|

|Dải dư|G nhận/gọi|F nhận/gọi|L nhận/gọi|
|---|---:|---:|---:|
|1–1.5%|7/58|0/52|0/47|
|1.5–2%|0/47|0/46|0/59|
|2–3%|0/86|0/91|0/87|
|3–5%|0/103|0/101|0/99|
|>5%|0/85|0/85|0/89|

Checker 1920/1920, margin 1920/1920, min 1.019861 mm. Crash 0, timeout 0, trên 110s 0, lỗi nội bộ ghi nhận 0.

## Kết luận

Giữ M1. Sáu workflow đều thành công, 80 job mỗi tài khoản, tối đa 20 đồng thời. Không hướng nào đạt +2%. Các CI đều chứa 0. M1 chạy lại đạt 9.246, lệch 7 bộ so với M1 ở lượt PJ trước, nên chỉ dùng đối chứng cùng job.

- G dùng ba cách khởi tạo, di chuyển và xoay toàn bộ mảnh, thay đổi chiều dài đích dần và làm xáo trộn các vùng kẹt. Sau C2 vòng đầu đã hơn M1 2 bộ, bước nén M ở vùng ≤1% thêm ít hơn 15 bộ, còn nhánh mới ở vùng >1% trực tiếp thêm 7 bộ. Vòng dựng khối thứ hai ở set_000538 seed 42 thêm 1 bộ (6 lên 7). Tổng chênh lệch +2 − 15 + 7 + 1 = −5. Các thành phần này thuộc các tiến trình độc lập. Không thể quy phần giảm ở vùng ≤1% cho G vì G chỉ được gọi ở vùng >1%.
- Bảy lượt thêm được bộ nằm trong sáu ca. Thắng M1 ở set_000062, set_000102, set_000583, set_000642 cùng seed 44. Hòa ở set_000123 seed 42 và set_000447 seed 43, 44. Gọi G trên vùng (1%, 1,5%] đạt 7/58, vượt 1,5% đạt 0/321. Nếu bỏ các lượt vượt 1,5%, tổng thời gian nhánh ghi trong log giảm tương đương 28,45 giây trên mỗi lượt G tính cả mẫu. Đây là ước lượng hậu nghiệm, chưa chạy xác nhận. Kể cả giải được cả 58 lượt ở vùng này, mỗi lượt một bộ vẫn chưa đủ 185 bộ.
- F dùng chu kỳ một hoặc hai bộ, tối ưu vị trí và góc từng mảnh với các ảnh lặp. Cả 13 ứng viên hữu hạn vẫn vượt chiều dài khoảng 1,3–3,3%. L thử 10.034 lần phá và sửa, không có nghiệm mới qua bước kiểm tra nội bộ. Các nghiệm cũ được giữ nguyên khi đề xuất thất bại.


## Kiểm chứng và tệp

Đọc, so sánh bằng PowerShell, rg, git status giới hạn solver và checker. Các lệnh chính dùng python pre.py, prep_gf.py, mock_gf.py (16/16 giả lập), seal_gf.py, send_gf.py, runs_gf.py, monitor_gf.py, analyze_gf.py, diag_gf.py. Thư mục gf gồm dev/gf_{global,free,lns}.py, frozen (mã tích hợp), runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Vận chuyển qua confirm150/transport.git, gói mã và kết quả mã hóa.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50019368630)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50019374008)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50019368998)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50019369301)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50019370181)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50019369222)
