# Thử nghiệm C1 trên 160 ca BTC × 3 seed
Mỗi job chạy đủ năm bản độc lập trên cùng runner, xoay thứ tự. Mẫu phát triển dùng lại từ bfast, seed 42/43/44, không suy rộng ra toàn BTC790. CI 95% cho tổng chênh lệch bằng bootstrap 10.000 lượt theo ca, giữ ba seed cùng nhau, chưa điều chỉnh đa so sánh. 3 CPU và 120 giây mỗi lượt. Checker cũ, M ngưỡng 1%, không mở locked hoặc đổi mặc định.

J nén chung nhiều bộ từ bố cục C1 bằng Sparrow tối đa 6 giây. P tối ưu bước lặp bằng SLSQP, dịch các mảnh trong một chu kỳ rồi cắt thành khối hữu hạn. PJ chạy J trước và ưu tiên khối J cho P khi có. E di chuyển mảnh biên vào khe, tính thêm mức cản trở khi lặp. Các bản giữ khối gốc và thử ghép thêm khối mới cho n+1. Thời gian lấy từ cùng ngân sách, nên C3 có thể còn ít thời gian hơn. Không cố định kết quả C1 giữa các bản.

|Bản|Tổng|Δ M1|%|CI Δ|T/H/B|Δ 42/43/44|TB/p95/max s|Δ vải thừa m²|
|---|---:|---:|---:|---|---|---|---|---:|
|M1|9239|+0|+0.000%|[0.0, 0.0]|0/480/0|0/0/0|63.32/93.18/104.34|+0.00|
|J|9246|+7|+0.076%|[-3.0, 17.0]|20/447/13|-1/5/3|66.59/91.24/103.50|-3.26|
|P|9246|+7|+0.076%|[-3.0, 18.0]|19/449/12|-2/9/0|64.05/89.02/103.89|-2.78|
|PJ|9245|+6|+0.065%|[-3.0, 15.0]|16/454/10|-4/9/1|67.89/94.93/103.45|-2.92|
|E|9239|+0|+0.000%|[-10.0, 10.0]|14/452/14|-3/6/-3|65.63/99.00/103.31|-0.47|

Mốc +2% cần thêm 185 bộ.

PJ so J · Δ -1 bộ, CI [-11.0, 9.0], T/H/B 15/449/16.

PJ so P · Δ -1 bộ, CI [-11.0, 9.0], T/H/B 12/455/13.

|Bản|Khối mới hợp lệ (lượt)|Rút ngắn dải|Từ vượt tấm thành vừa|Dư dưới 0,5%|Tổng C2|M nhận|Thắng/thua cả 3 seed|
|---|---:|---:|---:|---:|---:|---:|---|
|M1|0|0|0|49|9177|62|0/0|
|J|342|63|6|50|9183|63|0/0|
|P|427|328|1|47|9182|64|0/0|
|PJ|463|363|8|48|9188|57|0/0|
|E|480|384|2|52|9174|65|0/0|

PJ đưa khối joint vào tối ưu chu kỳ ở 343/480 lượt. P trả về ít nhất một khối được xác thực ở 428 lượt PJ. Thống kê rút ngắn so với dải gốc ngay trong cùng tiến trình. Đích n+1 thay đổi khi C2 đã tăng số bộ.

Checker 2400/2400, margin 2400/2400, min 1.000106 mm. Crash 0, timeout 0, trên 110s 0, lỗi nội bộ ghi nhận 0.

## Kết luận

Giữ M1. Không hướng nào đạt +2%. Khoảng tin cậy của mọi chênh lệch đều chứa 0 và không có ca nào thắng M1 cả ba seed. Sáu workflow đều thành công, 80 job mỗi tài khoản, tối đa 20 đồng thời.

- Bản kết hợp PJ hơn M1 11 bộ tại C2, sau đó M thêm 57 bộ so với 62 của M1, còn +6. Đích n+1 và thời gian còn lại khác nhau, chưa thể quy mức giảm cho riêng thời gian. PJ chậm hơn trung bình 4,57 giây.
- Theo python diag_pj.py, 363 lượt PJ có ít nhất một dải ngắn hơn. Trong 374 lần rút ngắn có số đo đối chiếu (một lượt có thể xét nhiều đích), trung vị giảm 0,51 mm trong khi trung vị chiều dài vượt tấm ban đầu là 151,85 mm. Chỉ 8 lượt đổi từ vượt sang vừa, cả 8 được nhận ở C2. Bốn lượt chọn trực tiếp khối joint và bốn lượt chọn khối do bước periodic trả về. Log không lưu đầy đủ phả hệ từng khối để kết luận cả bốn khối periodic này đều sinh từ khối joint.
- PJ bỏ qua joint ở 87 lượt do giới hạn 96 mảnh và yêu cầu ít nhất ba bộ, 28 lần nén bị loại, 22 lần không cải thiện mật độ. Periodic thử tối đa ba mẫu, cho dịch toàn bộ nếu ≤12 mảnh, nếu lớn hơn chỉ dịch một số mảnh biên và bên trong. Kết quả chỉ áp dụng cho cách khởi tạo và ngân sách đã thử.
- Khe nhỏ nhất thuộc PJ, chỉ cao hơn ngưỡng 1,0001 mm khoảng 0,000006 mm. Tất cả qua kiểm tra hiện tại. Không dùng kết quả này để khẳng định độ an toàn trên checker khác.


## Kiểm chứng và tệp

Đọc, so sánh bằng PowerShell, rg, git status giới hạn solver và checker. Các lệnh chính dùng python pre.py, prep_pj.py, mock_pj.py (25/25 giả lập), seal_pj.py, send_pj.py, runs_pj.py, monitor_pj.py, analyze_pj.py. Thư mục pj gồm dev/pj_{period,joint,edge}.py, frozen (bản chạy đã tích hợp, ưu tiên khối joint và chấp nhận cả bố cục ngang chiều dài khi tối ưu chung), runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Vận chuyển qua confirm150/transport.git, gói mã và kết quả mã hóa.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50010298009)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50010296694)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50010297932)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50010297847)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50010296726)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50010299069)
