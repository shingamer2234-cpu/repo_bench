# Đọc lại kết quả MULTI17 DEV

[Phân tích và quyết định](../../docs/reports/G2.md) · [Mã G2](../../experiments/g2/)

Tại gốc repo chạy `python -B results/g2/verify.py` với Python 3.12, không bật `-O`. Lệnh kiểm hash G2, world2 và checker, ghép lại từng ca với seed, so tổng bộ, thắng/hòa/thua, độ phủ và điều kiện hợp lệ đã lưu. Không chạy solver hoặc chấm lại hình học từ tọa độ.

| Lượt | Dữ liệu rút gọn | Tổng và khoảng tin cậy | Nguồn chạy |
|---|---|---|---|
| cg3, chỉ giữ F4 và G2 | [5.280 dòng](cg3_pairs.csv) | [Nhóm](cg3_summary.csv) · [CI](cg3_ci95.csv) | [Actions](cg3_runs.csv) |
| abc2, G2 và A/B/C | [10.560 dòng](abc2_pairs.csv) | [Nhóm](abc2_summary.csv) · [CI](abc2_ci95.csv) | [Actions](abc2_runs.csv) |
| Cùng trạng thái sau ghép | [564 dòng](shared_replay.csv) | [Diễn giải](../../docs/EXPERIMENTS.md) | [Actions](shared_runs.csv) |

- Khóa trong mỗi lượt là `case_id, seed, variant`. Ghép theo hai cột đầu. Không ghép G2 giữa hai lượt. cg3 dùng lượt thay thế cho lô q474 vì lỗi tải kết quả, chỉ giữ một kết quả cho mỗi khóa.
- `n` tính theo bộ, `WA` theo mm², `wall_s` theo giây. Mỗi tấm MULTI17 có diện tích 9.000.000 mm². Tỷ lệ phủ (%) bằng 100 × (1 − WA / 9.000.000). `min_gap_lb_mm` là cận dưới khoảng cách, có thể trống nếu không có cặp mảnh.
- `family` gom các trường hợp cùng nguồn để lấy mẫu lại. `pct` là thay đổi tương đối tổng bộ theo %. `pp` là hiệu độ phủ trung bình theo điểm phần trăm. Nhóm `hard_stress` nằm trong `stress`. Các dòng theo seed, nguồn và nhóm con có giao nhau.
- [Hash phiên bản](hashes.json) · [Chi phí và vải thừa](details.csv) · [Điều kiện vào nhánh](admissions.csv) · [Ảnh hưởng theo nhóm](impact.csv). Mã và bảng đủ để kiểm lại tổng. Tọa độ, dữ liệu chuyển đổi và log thô không kèm theo.

## Nguồn hình học

320 ca [FittedGenes](https://github.com/fittedgenes/GarmentCode-Nesting/tree/985b4e10198064539f79c832c7b5f0db266e6ae4/nesting-assets), 160 ca [GarmentCodeData v2](https://doi.org/10.3929/ethz-b-000690432), 80 ca chuyển từ [ESICUP](https://github.com/ESICUP/datasets/tree/154a8f006a8e72f65d734f2d1e36777f678f31f8/2d_irregular), 240 ca thử thách và 80 ca biên. Kết quả phản ánh cách chuyển về khổ, góc xoay và định mức của bài thi. Không so trực tiếp với điểm gốc của các bộ dữ liệu.
