# Tối ưu khối lặp trên checkpoint của W

156 ca chính, 4 ca chẩn đoán riêng. Ba seed 42/43/44. Mỗi cặp ca và seed tạo một checkpoint W sau C2. Tất cả nhánh dùng lại cùng bố cục, số bộ, seed C3 và thời gian còn lại. P tìm bước lặp khi giữ khối cứng. PF thêm tối ưu mảnh dùng chung giữa các bản sao. PFE thêm tối ưu biên. Đo theo chuỗi tích lũy, không cộng các mức tăng so W.

## Quyết định

Giữ W. Chưa đạt +2%, chưa mở rộng sang lượt BTC790. PFE tăng 8 bộ (+0,090%) trong khi cần 178 bộ. CI 95% [-1, 16] chứa 0, seed 42 giảm 1, seed 43 tăng 8, seed 44 tăng 1. WA giảm 2,58 m² cộng trên 468 lượt. Thời gian TB 77,30 giây vượt mốc 75 của kế hoạch. Tổng Δ từng bước P −3, F +7, E +4 bao gồm cả biến động C3.

Dải ngắn hơn W ở 463/468 lượt nhưng mức rút trung vị 3,22 mm, tối đa 40,48 mm. Độ dư trung vị ban đầu 144,74 mm, sau tối ưu 139,58 mm. Tổng +8 đến từ 94 lượt dư ≤1%. 374 lượt còn lại không tăng bộ nào. F cải thiện chiều dài nhiều nhất, E đưa thêm 8 dải qua biên 6.000 mm so với PF. Bản đầy đủ xếp vừa trực tiếp 18 lượt và không lấy thêm bộ từ C3. Hướng này có thể dùng cho một số ca sát mép. Nếu chỉ ghép kết quả PFE khi dư ≤1% và W ở nhóm còn lại, TB ước 66,62 giây, cùng +8 bộ. Đây là phân tích hậu nghiệm chưa kiểm chứng độc lập.

Trong bốn ca cũ, PFE thua W 1 bộ tại set_000104 seed 44. Dải dư 13,63 mm, rút 6,30 mm, C3 không tìm được nghiệm trong thời gian còn lại. P và PF hòa W trên cả 12 cặp.

Muốn tiến gần +2% cần thay đổi cách hình thành khối ngay khi còn tự do sắp xếp, hoặc thay đổi đồng thời nhóm mảnh bị kẹt. Thử nghiệm này bắt đầu từ các khối W đã nén chặt. P chỉ tìm trong các cấu trúc khối đó, F giữ số mảnh mỗi chu kỳ, E chủ yếu xử lý biên. Kết quả giới hạn kết luận ở ba triển khai đã đo.

## Mẫu chính

| Bản | Tổng | Δ W | Thắng/hòa/thua | CI 95% Δ | Δ WA m² | TB s | P95 s | Max s |
|---|---:|---:|---|---|---:|---:|---:|---:|
| W | 8873 | +0 | 0/468/0 | [0, 0] | +0.000 | 67.77 | 100.99 | 101.34 |
| P | 8870 | -3 | 2/461/5 | [-8, 2] | +0.965 | 68.34 | 101.08 | 101.80 |
| PF | 8877 | +4 | 9/454/5 | [-3, 11] | -0.820 | 77.43 | 101.00 | 101.69 |
| PFE | 8881 | +8 | 13/450/5 | [-1, 16] | -2.580 | 77.30 | 100.92 | 101.37 |

| Bản | Δ bước trước | Dải ngắn hơn bước trước | Rút TB so W (mm) | Vừa trực tiếp | Chạy C3 | Tăng sau C2 | Δ theo seed so W |
|---|---:|---:|---:|---:|---:|---:|---|
| W | +0 | 0 | 0.000 | 0 | 94 | 10 | +0/+0/+0 |
| P | -3 | 447 | 0.553 | 1 | 93 | 7 | -4/+2/-1 |
| PF | +7 | 369 | 4.421 | 10 | 93 | 14 | -1/+6/-1 |
| PFE | +4 | 69 | 4.643 | 18 | 85 | 18 | -1/+8/+1 |

Cần thêm 178 bộ ròng để đạt 2%. PFE đạt +0.090%. Mức quy đổi thô trên 786 ca ngoài nhóm chẩn đoán × 3 seed là +40.3 bộ. Đây là phép ngoại suy từ mẫu.

- Dư (0, 1]% · 94 lượt, Δ PFE +8, rút TB 5.91 mm.
- Dư (1, 2]% · 95 lượt, Δ PFE +0, rút TB 4.66 mm.
- Dư (2, 3]% · 95 lượt, Δ PFE +0, rút TB 4.50 mm.
- Dư (3, 5]% · 97 lượt, Δ PFE +0, rút TB 3.90 mm.
- Dư (5, ∞]% · 87 lượt, Δ PFE +0, rút TB 4.24 mm.

## Bốn ca thua cũ

| Bản | Tổng | Δ W | Thắng/hòa/thua | CI 95% Δ | Δ WA m² | TB s | P95 s | Max s |
|---|---:|---:|---|---|---:|---:|---:|---:|
| W | 317 | +0 | 0/12/0 | — | +0.000 | 73.40 | 101.66 | 101.68 |
| P | 317 | +0 | 0/12/0 | — | +0.000 | 73.89 | 101.61 | 101.64 |
| PF | 317 | +0 | 0/12/0 | — | +0.000 | 78.72 | 101.15 | 101.51 |
| PFE | 316 | -1 | 0/11/1 | — | +0.240 | 76.71 | 100.48 | 100.54 |

| Bản | Δ bước trước | Dải ngắn hơn bước trước | Rút TB so W (mm) | Vừa trực tiếp | Chạy C3 | Tăng sau C2 | Δ theo seed so W |
|---|---:|---:|---:|---:|---:|---:|---|
| W | +0 | 0 | 0.000 | 0 | 4 | 3 | +0/+0/+0 |
| P | +0 | 12 | 0.380 | 0 | 4 | 3 | +0/+0/+0 |
| PF | +0 | 12 | 6.567 | 1 | 3 | 3 | +0/+0/+0 |
| PFE | -1 | 3 | 6.886 | 2 | 2 | 2 | +0/+0/-1 |

| Ca | Seed | C2 | W | P | PF | PFE | Rút mm |
|---|---|---|---|---|---|---|---|
| set_000081 | 42 | 21 | 21 | 21 | 21 | 21 | 11.49 |
| set_000081 | 43 | 21 | 21 | 21 | 21 | 21 | 1.88 |
| set_000081 | 44 | 20 | 20 | 20 | 20 | 20 | 14.31 |
| set_000104 | 42 | 31 | 31 | 31 | 31 | 31 | 4.32 |
| set_000104 | 43 | 31 | 32 | 32 | 32 | 32 | 3.04 |
| set_000104 | 44 | 30 | 31 | 31 | 31 | 30 | 6.30 |
| set_000123 | 42 | 26 | 26 | 26 | 26 | 26 | 5.37 |
| set_000123 | 43 | 27 | 27 | 27 | 27 | 27 | 3.53 |
| set_000123 | 44 | 26 | 26 | 26 | 26 | 26 | 5.05 |
| set_000543 | 42 | 27 | 27 | 27 | 27 | 27 | 9.56 |
| set_000543 | 43 | 27 | 27 | 27 | 27 | 27 | 5.73 |
| set_000543 | 44 | 27 | 28 | 28 | 28 | 28 | 12.05 |

## Kiểm tra

- P · TB 0.811s, có phương án qua kiểm tra tấm mở rộng 480, lỗi 0.
- F · TB 11.315s, có phương án qua kiểm tra tấm mở rộng 382, lỗi 0.
- E · TB 0.891s, có phương án qua kiểm tra tấm mở rộng 77, lỗi 0.

Hợp lệ 1920/1920. Checker 1920, margin 1920, cận nhỏ nhất 1.002205 mm, quá giờ 0.

Chọn hệ thống 156/786 ID sau khi sắp theo độ dư, nhóm n, k và phần dư ở W seed 42 cũ, offset ngẫu nhiên seed 1216. CI bootstrap ghép cặp theo ID, 10.000 lần seed 0. Đây là pilot phát lại cùng checkpoint, tối đa n+1, chưa phải lượt end-to-end độc lập. Thời gian tính phần chung cộng chi phí từng bước đã dùng và C3 nhánh đó. C3 có thể dao động theo lịch luồng.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49850485236)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49850481943)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49850480944)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49850483672)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49850481644)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49850481881)

## Tái lập

- P (`P/report.md`), F (`F/report.md`), E (`E/report.md`) mô tả triển khai riêng. Mã đã đo trong frozen, mã băm trong hashes.json. Bảng ghép (`pairs.csv`) và rows (`rows.jsonl`).
- Các bước chuẩn bị trong triage_1216 gồm python start_jump.py, python -u dispatch.py trong jump, python prep_jump.py, python mock_jump.py (16 kiểm tra giả), python stage_jump.py và python seal_jump.py. Hai mô-đun Rust được biên dịch trên Linux. Đã kiểm tra mã và trạng thái bằng Get-Content, Get-ChildItem, Get-Date, Get-Command, rg, python -c, python pre.py, git status theo solver và checker.
- Đã chạy python -u send_jump.py, runs_jump.py và monitor_jump.py. Sáu repo nhận workflow và gói mã hóa trên bench/jump-1216. Mỗi tài khoản 80 job, tối đa 20 đồng thời. cases.json, plan.json, runs.json và workflow theo tài khoản ghi lịch. Tệp raw có thêm job_index và cohort. checkpoints chứa 480 tệp mã hóa. python check_jump.py kiểm tra giải mã và đối chiếu SHA trên 4 tệp mẫu. python -X utf8 analyze_jump.py tạo bảng, đối chiếu trạng thái các nhánh và SHA mã đã gửi. Kết luận được thêm sau phân tích.
- C1/C2 chạy một lần mỗi cặp, giữ nghiệm W sau C2 làm dự phòng. Giới hạn tìm kiếm 103 giây, budget tổng 120 giây từng bản. P/F/E có hạn mức lần lượt 3/16/14 giây trong thời gian còn lại, chia sẻ kết quả bước trước và trừ cả thời gian đã dùng. Dải tốt nhất đi vào C3 với ngưỡng gốc 1%. W là nhánh phát lại hậu C2, không phải chạy lại solver nguyên bản. Không dùng input locked hoặc thay mặc định.
