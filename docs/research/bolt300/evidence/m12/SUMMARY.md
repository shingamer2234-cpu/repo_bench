# C12 so với M1 · BTC790
Hai lần chạy độc lập trên cùng runner cho từng ca và seed, đảo thứ tự cân bằng. Seed 42, 43, 44. 3 CPU và 120 giây mỗi lượt. M1 được chạy lại từ mã đã đóng băng. Giữ nguyên checker và M ngưỡng 1%. Không dùng locked. Không đổi mặc định. CI 95% bootstrap theo ca (10.000 mẫu, giữ ba seed cùng nhau).

|Nhóm|M1|C12|Δ|%|CI Δ|Thắng/hòa/thua|Δ seed 42/43/44|
|---|---:|---:|---:|---:|---|---|---|
|BTC790|44711|44733|+22|+0.049%|[-3.00, 48.00]|85/2222/63|7/5/10|
|Ngoài bfast|35472|35487|+15|+0.042%|[-8.00, 38.00]|67/1771/52|5/4/6|
|bfast|9239|9246|+7|+0.076%|[-4.00, 18.00]|18/451/11|2/1/4|
|REF33|2076|2079|+3|+0.145%|[-2.00, 9.00]|4/94/1|-1/2/2|

REF33 nằm trong BTC790. Các nhóm con chỉ để mô tả.

|Bản|Tổng C2 vòng 1|Dư dưới 0,5%|M nhận dưới 0,5%|M nhận tổng|TB/p95/max s|Trên 110s|Hợp lệ|
|---|---:|---:|---:|---:|---|---:|---:|
|M1|44445|219|175|266|63.40/90.29/104.41|0|2370|
|C12|44460|222|191|273|63.20/88.73/104.97|0|2370|

Mục tiêu +2% cần thêm 895 bộ. Δ thời gian TB -0.20s. Δ vải thừa -8.39 m², CI [-18.77, 1.85]. Thắng/hòa/thua theo tổng từng ca 69/670/51. Thắng cả ba seed ở 0 ca, thua cả ba ở 1 ca. Δ từng cặp từ -1 đến 1.

Dư tính trên n+1 sau C2 vòng đầu, từ 0 đến dưới 0,5%. Δ số lượt gần đích +3, CI [-24.00, 31.00]. Khi C2 cùng số bộ (2236 cặp), 65 cặp vào vùng này và 41 cặp rời vùng, Δ bộ cuối +19. C2 có thể khác bố cục giữa các lượt. Δ bộ tại C2 +15, sau đó +7.

Checker 4740/4740, margin 4740/4740. Min 1.013688 mm. Crash 0, timeout 0, thiếu C2 0, lỗi ghi nhận 0.

## Kết luận và chẩn đoán

Giữ M1 làm đối chứng. C12 tăng 22 bộ nhưng CI chứa 0, thiếu 873 bộ so với mục tiêu. M1 chạy lại đạt 44.711 bộ, hơn kết quả cũ 1 bộ. Không lấy đối chứng từ đợt cũ.

C1 giữ tối đa hai phương án cho mỗi kích thước khối. C2 thử hai hướng xoay và giữ tám cách ghép theo biên tích lũy cho mỗi số bộ. Phần mới xét tối đa 200 bộ, giữ nguyên đường ghép gốc. Xem thiết kế (`dev/NOTES.md`). Cả sáu workflow đều thành công.

- Theo python diag_m12.py, 1.963 lượt có thêm phương án khối, 265 lượt chọn ít nhất một phương án thay thế. Chi phí tìm thêm trung bình 0,235 giây. Không có lượt chạm giới hạn trong vòng mở rộng.
- Log chỉ lưu lần thay thế cuối. Trong 177 lượt đối chiếu được dải n+1 cùng số bộ ngay trong C12, trung vị rút ngắn 1,44 mm, tứ phân vị 0,31 và 4,56 mm. Chỉ một lượt vượt từ ≥0,5% xuống dưới 0,5%. Giữa hai tiến trình độc lập, 101 lượt vào vùng và 98 lượt rời vùng. Chênh lệch này còn chịu tác động của bố cục C1 khác nhau và đích n+1 thay đổi.
- set_000205 thua cả ba seed 20 so với 21. C2 hai bên cùng đạt 20. M1 dư 0,484% / 0,886% / 0,709%, nén thành công cả ba. C12 dư 1,507% / 1,094% / 1,273%, đều vượt cổng 1%. C12 không chọn phương án ghép mới ở ba lượt này. Chưa thể quy nguyên nhân cho cách chọn biên.


## Tái lập

Đọc và đối chiếu mã bằng PowerShell, git status giới hạn solver và checker. Các lệnh chính dùng python pre.py, prep_m12.py freeze, mock_m12.py, seal_m12.py, send_m12.py, runs_m12.py, monitor_m12.py, analyze_m12.py. Tệp trong m12 gồm dev, frozen, runner.py, cases.json, groups.json, hashes.json, plan.json, runs.json, sáu YAML, raw, rows.jsonl, pairs.csv và SUMMARY.md. Gói mã và kết quả mã hóa qua confirm150/transport.git.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49996227436)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49996226700)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49996226937)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49996227462)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49996225552)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49996225794)
