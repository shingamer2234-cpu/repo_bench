# Nén n+1 từ cùng trạng thái C2

**M tốt nhất trong lượt nén n+1.** M hơn C3 63 bộ (+0,710%, CI 95% +47 đến +81), thắng 64, hòa 403, thua 1. G hơn 57. Multi-start thêm 6 bộ so G trên 6 ca khác nhau, CI +2 đến +11. Chưa đạt +2%, còn thiếu 115 bộ. Cả sáu workflow thành công, 480 hash trạng thái và 480 hash dải, mỗi nhóm bốn lượt trùng khớp. Không thay mặc định.

Ưu tiên thử M thay C3 ở nhóm vượt ≤1%, mở tới 2% nếu còn thời gian. Ước tính ngưỡng 1% đạt 8.934 bộ, giữ 70/71 lần tăng, còn 2% đạt 8.935. Chỉ gọi M sau khi W bỏ qua thì chỉ thêm 1 bộ. Cần xác nhận bằng chạy toàn quy trình trên mẫu khác. Trên mẫu này kể cả cứu hết 110 lượt ≤1% thì tối đa chỉ +102 bộ so W, chưa đủ +178. Muốn đạt mục tiêu phải thay đổi bố cục đầu vào hoặc tăng mạnh khả năng cứu nhóm >1%.

Ca thua duy nhất của M và G so C là set_000266 seed 44. Dải 18 bộ ban đầu dài 6011,131 mm trên tấm 6000 mm. C nén được 18, M giữ 17 sau khi cả ba điểm khởi tạo đều không khả thi. M hoàn tất ở 70,38 giây nên có thể nghiên cứu dùng thời gian còn lại để khởi động lại. Chưa thử phương án này.

156 ca phân tầng và 4 ca thua cũ tách riêng, mỗi ca 3 seed 42/43/44. Dùng lại mẫu phát triển, không mở locked. Mỗi job chỉ chạy W qua C2 một lần, gồm cả ghép dải n+1. Bốn tiến trình tuần tự dùng cùng bản chụp bất biến, luân phiên thứ tự trên cùng runner 3 CPU. Kiểm hash trạng thái, dải, seed và budget. Thời gian quy đổi mỗi bản cộng phần chung một lần. Mốc 103 giây cho tìm kiếm, 107 giây hoàn tất, 120 giây giới hạn cứng. Khi thất bại, giữ nghiệm C2. Chỉ đo một lần tăng n+1, không đo n+2.

C dùng hàm C3 gốc Sparrow. Để so thuật nén ở mọi mức vượt chiều dài, vẫn gọi C trên 2% bằng cách nới điều kiện gọi trong runner thử nghiệm. C2% là kết quả khi áp lại ngưỡng gốc 2%, W là ngưỡng dừng 1%. Hai dòng này tính từ cùng kết quả C và nghiệm C2, không chạy lại. W+G và W+M giữ C ở ≤1% và dùng bản mới ở phần còn lại. Các chính sách ghép được tính hậu nghiệm, không cộng kết quả nhiều bộ nén trên một ca.

B là bản Python cũ dùng sai phân số. G dùng lõi Rust, gradient giải tích, L-BFGS-B và một điểm xuất phát không nhiễu. M chạy điểm đó và hai điểm nhiễu đồng thời. Seed C3 bằng seed ca +500, dùng cho B và để sinh hai seed nhiễu của M. G và điểm đầu M dùng 0 làm cờ không nhiễu. G/M có thay đổi đệm hình học, phạt biên và điều kiện hội tụ. Tốc độ tính theo số lần đánh giá hàm mục tiêu và gradient mỗi giây, không phải phép đo tách riêng Rust. M cộng số lần của ba luồng.

## Mẫu chính · 468 cặp · C2 8864 bộ · +2% so W cần thêm 178 bộ

|Bản|Tổng|Thêm từ C2|Δ W|% W|CI 95% Δ W|T/H/B so W|Δ seed 42/43/44|
|---|---:|---:|---:|---:|---|---|---|
|W|8872|8|+0|+0.000%|[0, 0]|0/468/0|0/0/0|
|C2%|8872|8|+0|+0.000%|[0, 0]|0/468/0|0/0/0|
|C|8872|8|+0|+0.000%|[0, 0]|0/468/0|0/0/0|
|B|8878|14|+6|+0.068%|[-2, 15]|10/454/4|3/1/2|
|G|8929|65|+57|+0.642%|[41, 74]|58/409/1|22/17/18|
|M|8935|71|+63|+0.710%|[47, 81]|64/403/1|25/18/20|
|W+G|8873|9|+1|+0.011%|[0, 3]|1/467/0|0/1/0|
|W+M|8873|9|+1|+0.011%|[0, 3]|1/467/0|0/1/0|

CI bootstrap ghép cặp 10.000 lần theo ca, giữ cả ba seed cùng nhau. T/H/B đếm trên từng cặp ca × seed.

- G so B · Δ +51 · CI [36, 68] · T/H/B 52/415/1.

- M so B · Δ +57 · CI [41, 75] · T/H/B 58/409/1.

- M so G · Δ +6 · CI [2, 11] · T/H/B 6/462/0.

- G so C · Δ +57 · CI [41, 74] · T/H/B 58/409/1.

- M so C · Δ +63 · CI [47, 81] · T/H/B 64/403/1.

- M so C2% · Δ +63 · CI [47, 81] · T/H/B 64/403/1.

- G so C2% · Δ +57 · CI [41, 74] · T/H/B 58/409/1.

|Mức vượt của n+1|Lượt|C|B|G|M|
|---|---:|---:|---:|---:|---:|
|0–0.5%|58|8|14|46|51|
|0.5–1%|52|0|0|18|19|
|1–1.5%|41|0|0|0|0|
|1.5–2%|45|0|0|1|1|
|2–3%|92|0|0|0|0|
|3–5%|93|0|0|0|0|
|5–100%|87|0|0|0|0|

|Bản|TB/p95/max giây|Đánh giá trung vị|Đánh giá/s trung vị|Hợp lệ|
|---|---|---:|---:|---:|
|C|100.77/101.22/101.78|—|—|468/468|
|B|101.53/101.82/101.97|153.0|3.66|468/468|
|G|75.25/93.96/101.94|1160.5|77.92|468/468|
|M|85.51/101.61/101.82|3413.0|125.60|468/468|

- G · trung vị tỷ số đánh giá/s theo từng cặp so B 21.71×.

- M · trung vị tỷ số đánh giá/s theo từng cặp so B 35.79×.

Điểm được chọn trong M (0 là không nhiễu) {1: 25, 2: 35, 0: 11}

Nếu biết trước lời giải tốt nhất trong bốn bản, tăng 65 bộ so W (+0.733%). Đây là trần hậu nghiệm trên các kết quả đã đo.

## Bốn ca chẩn đoán · 12 cặp · C2 314 bộ · +2% so W cần thêm 7 bộ

|Bản|Tổng|Thêm từ C2|Δ W|% W|CI 95% Δ W|T/H/B so W|Δ seed 42/43/44|
|---|---:|---:|---:|---:|---|---|---|
|W|316|2|+0|+0.000%|[0, 0]|0/12/0|0/0/0|
|C2%|316|2|+0|+0.000%|[0, 0]|0/12/0|0/0/0|
|C|316|2|+0|+0.000%|[0, 0]|0/12/0|0/0/0|
|B|314|0|-2|-0.633%|[-4, 0]|0/10/2|0/-1/-1|
|G|319|5|+3|+0.949%|[0, 6]|3/9/0|1/0/2|
|M|319|5|+3|+0.949%|[0, 6]|3/9/0|1/0/2|
|W+G|317|3|+1|+0.316%|[0, 3]|1/11/0|0/0/1|
|W+M|317|3|+1|+0.316%|[0, 3]|1/11/0|0/0/1|

- set_000081 · W 21/21/20 · C 21/21/20 · B 21/21/20 · G 21/21/21 · M 21/21/21

- set_000104 · W 31/31/31 · C 31/31/31 · B 31/31/30 · G 31/31/31 · M 31/31/31

- set_000123 · W 26/27/26 · C 26/27/26 · B 26/26/26 · G 27/27/27 · M 27/27/27

- set_000543 · W 27/27/28 · C 27/27/28 · B 27/27/28 · G 27/27/28 · M 27/27/28

## Kiểm tra

1920 lượt, 1920 hợp lệ, 1920 qua margin, min 1.004665, 0 lỗi nội bộ, 0 lượt quá 110s. Trạng thái {'OK': 1920}.

## Nguồn và tái lập

[Build và kiểm thử](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49979819427). Bản chạy nằm trong frozen và runner.py. R, G, M chứa bản làm việc (Rust được lọc thêm các cạnh xa và dùng so sánh bình phương trong stage_bfast.py trước khi build, ưu tiên kernel.rs trong frozen để tái lập), buildsrc chứa mã đã đóng gói cho Linux, build chứa log. Thông tin chạy nằm ở cases.json, hashes.json, plan.json, runs.json, sáu workflow, raw, rows.jsonl và pairs.csv. Đọc mã bằng PowerShell, đối chiếu git status giới hạn solver/checker. Các lệnh chính tại triage_1216 gồm python pre.py, prep_bfast.py, stage_bfast.py, build_bfast.py v1, seal_bfast.py, send_bfast.py, runs_bfast.py, monitor_bfast.py, analyze_bfast.py và extra_bfast.py. Chạy kiểm thử Rust, unittest gradient và multi-start, kiểm tra tích hợp qua buildsrc/build.sh. Không thay đổi mặc định hay checker.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49979975486)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49979976932)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49979974255)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49979975419)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49979974799)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49979975624)

## Có nên chạy nhiều điểm xuất phát?

T/H/B theo tổng ba seed của một ca. C là C3 được gọi cả ngoài ngưỡng 2%.

- G so C · 42/114/0 ca, thắng cả ba seed ở 2 ca và thua cả ba ở 0 ca.

- M so C · 46/110/0 ca, thắng cả ba seed ở 2 ca và thua cả ba ở 0 ca.

- M so G · 6/150/0 ca, thắng cả ba seed ở 0 ca và thua cả ba ở 0 ca.

G thua C ở set_000266 seed 44.

G · mức vượt lớn nhất cứu được 1.700%.

M thua C ở set_000266 seed 44.

M · mức vượt lớn nhất cứu được 1.700%.

### Ước tính theo ngưỡng gọi từ cùng rows

Thời gian ước tính gồm phần chung và thời gian nhánh nếu được gọi. Khi bỏ qua, dùng thời gian phần chung, chưa đo riêng chi phí xuất file cuối. Các ngưỡng này để chẩn đoán, chưa xác nhận độc lập.

|Ngưỡng|Số lượt gọi|C thêm|G thêm|M thêm|TB G (s)|TB M (s)|
|---|---:|---:|---:|---:|---:|---:|
|0.5%|58|8|46|51|60.12|60.41|
|1%|110|8|64|70|62.01|63.15|
|1.5%|151|8|64|70|63.83|66.00|
|2%|196|8|65|71|65.63|68.96|
|2.5%|236|8|65|71|67.29|71.67|
|3%|288|8|65|71|69.17|74.88|
|4%|345|8|65|71|71.21|78.41|
|5%|381|8|65|71|72.48|80.58|
|100%|468|8|65|71|75.25|85.51|

Các lượt M cứu được mà G bỏ lỡ

- set_000020 seed 42 · 35 → 36 · vượt 0.631% · điểm 2.

- set_000211 seed 44 · 14 → 15 · vượt 0.168% · điểm 1.

- set_000219 seed 42 · 18 → 19 · vượt 0.384% · điểm 2.

- set_000259 seed 42 · 15 → 16 · vượt 0.325% · điểm 1.

- set_000840 seed 44 · 25 → 26 · vượt 0.089% · điểm 1.

- set_000899 seed 43 · 14 → 15 · vượt 0.308% · điểm 1.

Kiểm tra lại set_000338, ca B từng thắng ở lượt cũ. Đây là C2 vừa tạo, không khẳng định trùng bố cục của đợt trước.

- Seed 42 · C2 23, C/B/G/M 23/24/24/24.

- Seed 43 · C2 23, C/B/G/M 23/23/24/24.

- Seed 44 · C2 23, C/B/G/M 23/24/24/24.
