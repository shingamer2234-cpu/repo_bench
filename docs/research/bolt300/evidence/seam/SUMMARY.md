# Tối ưu phần dư và ghép biên sau C2 so với W trên BTC
**Giữ W.** Mục tiêu +2% cần 178 bộ. Cả ba khoảng tin cậy đều chứa 0. A có +9 ngay sau C2, cuối cùng còn +6. Cả 818 lần kích hoạt trên mẫu chính và 22 lần ở nhóm chẩn đoán đều giữ nguyên số bộ sau C2. W cũ cùng mã và seed đạt 8.869, khác W mới ở 51/468 cặp. Không gán chênh lệch giữa hai lượt chạy độc lập cho nhánh chưa nhận nghiệm nào.

Giữ nguyên lịch cấp thời gian k=1,2 và toàn bộ C1. Chỉ thử khi W dừng sớm vì n+1 vượt chiều dài tấm. A đổi hướng khối, dịch ngang và thử nhiều mức dịch dọc (1–5%). B nén riêng phần đuôi với tối đa 192 mảnh, giữ phần đầu cố định và tách bằng khe ngang (1–6%). D giữ góc xoay, giải quy hoạch tuyến tính theo các mặt phẳng tách mảnh (1–5%), giới hạn dịch từng vòng ±90 mm theo x và ±30 mm theo y, tối đa 1.200 mảnh. Cả ba không cải thiện ở 250 lần thử trong nhóm 1–2%. Dữ liệu này chưa đánh giá việc thay C3 ở nhóm ≤1%.

156 ca phân tầng đã dùng trong đợt trước, 4 ca thua lặp tách riêng. Mỗi ca × seed 42, 43, 44 chạy tuần tự bốn bản từ đầu trên cùng runner theo thứ tự luân phiên, 3 CPU, 120 giây mỗi bản. W từ cw823, early-exit 0,01. Giữ nguyên mã và lịch cấp thời gian C1, chạy lại từ đầu từng bản nên kết quả C2 có thể khác. Không dùng locked. Mẫu phát triển dùng lại, không suy rộng ra toàn BTC790.

CI 95% lấy mẫu lại theo ca, ghép cả ba seed, 10.000 lần với seed 0. CI và Δ tính bằng tổng bộ. T/H/B đếm theo cặp ca × seed. WA là diện tích thừa, giảm là tốt. Độ dao động độc lập khi dựng lại C1 có thể thay đổi n dù nhánh mới không nhận nghiệm.

## strat156 · W 8874 bộ · ngưỡng +2% cần thêm 178 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|8874|+0|+0.000|[0.0, 0.0]|0/468/0|0/0/0|+0.00|68.82/102.33/105.93|468/468|
|A|8880|+6|+0.068|[-5.0, 17.0]|23/428/17|1/3/2|-1.55|74.67/102.55/105.62|468/468|
|B|8874|+0|+0.000|[-11.0, 11.0]|16/436/16|1/-3/2|-0.62|83.44/102.30/105.70|468/468|
|D|8869|-5|-0.056|[-16.0, 6.0]|15/433/20|2/-8/1|+2.16|70.53/102.40/104.03|468/468|

### Cơ chế trên 468 cặp chính

- A kích hoạt 288, Δ nhóm kích hoạt +11. Δ sau C2 +9 trên 468 cặp. Δ từ sau C2 đến cuối -3.
Nhận 0, Δ nhóm nhận +0. Lý do {'W_early_exit_exact_block_slide': 288, 'W_path_preserved': 93, 'no_plausible_1_to_5_percent_target': 87}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +0.
T/H/B khi nhận 0/0/0

  - Vượt 1–2% · 100 lượt thử · nhận 0.

  - Vượt 2–3% · 84 lượt thử · nhận 0.

  - Vượt 3–5% · 104 lượt thử · nhận 0.
T/H/B theo tổng từng ca 15/130/11 · ba ca thấp nhất [('set_000077', -1), ('set_000124', -1), ('set_000147', -1)]

- B kích hoạt 256, Δ nhóm kích hoạt +8. Δ sau C2 +5 trên 468 cặp. Δ từ sau C2 đến cuối -5.
Nhận 0, Δ nhóm nhận +0. Lý do {'not_early_exit': 104, 'no_valid_improvement': 256, 'no_bounded_suffix': 59, 'outside_excess_window': 49}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +0.
T/H/B khi nhận 0/0/0

  - Vượt 1–2% · 63 lượt thử · nhận 0.

  - Vượt 2–3% · 67 lượt thử · nhận 0.

  - Vượt 3–5% · 89 lượt thử · nhận 0.

  - Vượt 5–100% · 37 lượt thử · nhận 0.
T/H/B theo tổng từng ca 14/129/13 · ba ca thấp nhất [('set_000917', -2), ('set_000001', -1), ('set_000020', -1)]

- D kích hoạt 274, Δ nhóm kích hoạt +10. Δ sau C2 +2 trên 468 cặp. Δ từ sau C2 đến cuối -7.
Nhận 0, Δ nhóm nhận +0. Lý do {'not_w_early_exit': 107, 'no_valid_improvement': 274, 'excess_outside_1_5_percent': 87}
Số bộ tự tăng từ trạng thái C2 trên các lượt kích hoạt +0.
T/H/B khi nhận 0/0/0

  - Vượt 1–2% · 87 lượt thử · nhận 0.

  - Vượt 2–3% · 88 lượt thử · nhận 0.

  - Vượt 3–5% · 99 lượt thử · nhận 0.
T/H/B theo tổng từng ca 11/128/17 · ba ca thấp nhất [('set_000001', -1), ('set_000034', -1), ('set_000041', -1)]

A thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

B thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

D thắng cả 3 seed ở 0 ca, thua cả 3 ở 0 ca. Δ xấu nhất -1, tốt nhất 1.

Nếu biết trước bản tốt nhất từng cặp, mức tăng quan sát là 32 bộ (0.361%). Đây là phép tính hậu nghiệm, chạy cả bốn vượt budget.

## loss4 · W 316 bộ · ngưỡng +2% cần thêm 7 bộ

|Bản|Tổng|Δ|%|CI Δ|T/H/B|Δ 42/43/44|Δ WA m²|Wall TB/p95/max (s)|Hợp lệ|
|---|---:|---:|---:|---|---|---|---:|---|---:|
|W|316|+0|+0.000|[0.0, 0.0]|0/12/0|0/0/0|+0.00|74.23/102.60/102.67|12/12|
|A|315|-1|-0.316|[-3.0, 0.0]|0/11/1|0/-1/0|+0.26|81.08/102.31/102.74|12/12|
|B|316|+0|+0.000|[0.0, 0.0]|0/12/0|0/0/0|+0.00|92.88/102.64/102.66|12/12|
|D|317|+1|+0.316|[0.0, 3.0]|1/11/0|0/0/1|-0.26|78.68/102.81/103.24|12/12|

|Ca|W 42/43/44|A|B|D|
|---|---|---|---|---|
|set_000081|21/21/20|21/21/20|21/21/20|21/21/20|
|set_000104|31/31/31|31/31/31|31/31/31|31/31/31|
|set_000123|26/27/27|26/26/27|26/27/27|26/27/27|
|set_000543|27/27/27|27/27/27|27/27/27|27/27/28|

## Kiểm tra toàn bộ
1920 dòng, checker đạt 1920 · margin ≥ 1,0001 đạt 1920 · min 1.004252 · crash 0 · timeout 0 · wall >110s 0

## Tái lập

Tệp làm việc tại triage_1216/seam gồm A, B, D (mã, kiểm tra, báo cáo), frozen, runner.py, cases.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Các script điều phối nằm ở thư mục cha. Kiểm tra bằng git diff --no-index, git status giới hạn solver và checker, đọc và lọc mã qua PowerShell. Chạy python pre.py, prep_seam.py, mock_seam.py, freeze_seam.py, seal_seam.py, send_seam.py, runs_seam.py, monitor_seam.py, analyze_seam.py, geometry_seam.py (geometry.csv), lp_seam.py trước khi đóng băng D và python -B seam/{A,B,D}/test_synthetic.py (6+6+3 đạt). Chỉ chạy solver từ xa. Mã, kết quả và dữ liệu đầu vào vận chuyển bằng gói mã hóa. Kiểm SHA, ca, seed, thứ tự, run ID trước khi tổng hợp.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49970640824)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49970640380)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49970640424)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49970640885)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49970641100)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49970641905)

## Đo riêng đóng góp sau C2
Đo trên 468 cặp chính. Lấy L từ tổng vị trí cắt và chiều rộng đích trong log B, ghép theo ID, chỉ tính mm khi có L. Có L cho 115 ca.

- A · 288 lượt kích hoạt, 0 nghiệm tăng n. Chi tiết {'completed': 288}. Tổng vị trí thử 1136996.
  - 229 lượt đo được, 184 rút ngắn. Trung vị phần vượt trước 169.87 mm, sau 169.41 mm. Trung vị tiết kiệm theo cặp 0.20 mm, tương ứng 0.12% phần cần bù. Tốt nhất còn vượt 60.65 mm.

- B · 256 lượt kích hoạt, 0 nghiệm tăng n. Chi tiết {'local_strip_too_long': 390}. Tổng cửa sổ 390.
  - 256 lượt đo được, 28 rút ngắn. Trung vị phần vượt trước 178.74 mm, sau 253.51 mm. Trung vị tiết kiệm theo cặp -70.09 mm, tương ứng -36.55% phần cần bù. Tốt nhất còn vượt 57.29 mm.

- D · 274 lượt kích hoạt, 0 nghiệm tăng n. Chi tiết {'local_minimum': 274}. Tổng vòng LP 880.
  - 221 lượt đo được, 199 rút ngắn. Trung vị phần vượt trước 160.63 mm, sau 160.40 mm. Trung vị tiết kiệm theo cặp 0.17 mm, tương ứng 0.12% phần cần bù. Tốt nhất còn vượt 60.31 mm.
  - Trung vị 511 cặp mảnh giữ nguyên vị trí tương đối vì không tìm thấy mặt phẳng tách đủ khe.

## Kiểm tra ngoài benchmark

GitHub API ngày 17/12/2026, kiểm tra metadata, branches, commits, tags, releases, PR mở và xác nhận lại HEAD. [Minh v16](https://github.com/minhkoytech/it-hackathon-2026-nesting/commit/11bf166ac719012026cbd162fc4e8cfce48d9886) vẫn là HEAD công khai. Không chạy lại Minh.
