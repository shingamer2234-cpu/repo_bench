# C3 thích ứng 4% so với C sửa timeout

Giữ làm ứng viên. Tăng 24 bộ (+0,313%) trên 306 cặp, nhưng riêng 4 ca đối chiếu Minh giảm 1 bộ so với baseline mới chạy lại. Không thay mặc định.

| Tập | C → 4% | Thắng / hòa / thua | Độ phủ trung bình | Δ điểm % [CI 95%] | Thêm giây |
|---|---:|---:|---:|---:|---:|
| DEV40 | 2.417 → 2.422 | 10 / 105 / 5 | 62,753 → 62,909% | 0,155 [−0,093, 0,416] | 8,27 |
| GUARD62 | 5.243 → 5.262 | 20 / 164 / 2 | 74,144 → 74,403% | 0,259 [0,093, 0,455] | 6,81 |
| Chung | 7.660 → 7.684 | 30 / 269 / 7 | 69,677 → 69,896% | 0,218 [0,078, 0,375] | 7,38 |

- Seed 42/43/44 tăng 8/4/12 bộ. Gộp seed theo ca có 20 tăng, 78 hòa, 4 giảm. Thua tối đa một bộ/lượt. Bootstrap theo ca, giữ ba seed chung, 10.000 mẫu, RNG 53042. CI ghi cho độ phủ. DEV chưa rõ, GUARD và tổng dương. Hai tập đã được dùng nhiều lần, không suy rộng cho toàn bộ đề.
- Cùng runner 3 CPU trong mỗi cặp, hai lượt độc lập chạy từ đầu 120 s/lượt, 153 cặp chạy C trước và 153 đảo lại. Tổng chênh lệch tương ứng +17 và +7. Baseline trước đó 7.677 bộ, 61/306 lượt đổi số bộ khi chạy lại. Trong 265 cặp có cùng số bộ C2 ghi nhận, chênh cuối +16. 38 cặp khác số C2 đóng góp +8, 3 cặp thiếu số C2 cả hai bên. Cùng số bộ không đảm bảo cùng bố cục.
- 612/612 qua checker và margin, min 1,0002 mm. Wall trung bình 71,23 → 78,61 s, tối đa 111,52 → 118,25 s. Số lượt vượt 110 s tăng từ 2 lên 24, không quá 120 s.
- C dùng ngưỡng CLI 1% và cổng nội bộ 2%. Bản thử mở cả hai lên 4%. C3 giữ 3 khởi tạo và L-BFGS-B. Theo dõi điểm phạt tốt nhất từng khởi tạo mỗi 2 s. Dừng riêng khi ít nhất 80 đánh giá và hai cửa sổ liên tiếp dài tối thiểu 6 s cùng giảm dưới 1%, điểm phạt > 1e−6 và còn hơn 0,5 s. Đây là quy tắc thử nghiệm, không phải tốc độ mm/s.
- C nhận 53/77 lần gọi C3. Bản thử nhận 72/194. Theo độ dư ≤1%, (1,2]%, (2,3]%, (3,4]% lần lượt 51/78, 13/43, 5/47, 3/26. Tổng 21/116 trong phần mở rộng, đây là số lần tăng so với trạng thái nội bộ. 83/582 khởi tạo bị dừng do tốc độ, 35 lượt có ít nhất một khởi tạo bị dừng và 18 lượt dừng cả ba. Hai thay đổi thử chung nên chưa tách được tác động riêng của dừng thích ứng.

## Bốn ca so với Minh 6a6ccc1

Mốc Minh từ MIN31 lịch sử, cùng input, khác đợt. Hai cột đầu ghi thứ tự seed 42/43/44.

| ID | C | 4% | Minh | Phân tích |
|---|---|---|---:|---|
| adv_nfp_0004 | 14/14/14 | 14/14/14 | 15 | Dư 2,74–3,65%. Cả 9 khởi tạo chạm giới hạn vòng lặp, chưa hết vi phạm. Thử khối 3 bộ dưới 1.200 mm. |
| adv_strip_0435 | 6/6/7 | 6/6/8 | 8 | Seed 44 nén 7 → 8 từ dư 3,78% trong 11,12 s. C cùng seed dư 4,32%. Seed 42 thiếu mục tiêu, 43 dư 4,41%. |
| morph_0344 | 16/15/15 | 15/15/15 | 16 | C seed 42 đạt 16 ngay ở C2. Bản thử khởi đầu 15 và nén thất bại dù chỉ dư 0,98%. Seed 44 nén 14 → 15. |
| morph_0786 | 10/9/9 | 9/9/9 | 10 | C seed 42 nén từ dư 0,66%. Bản thử dư 1,32/3,16/2,89%, cả 9 khởi tạo chạm giới hạn vòng lặp. |

Không có khởi tạo nào của bốn ca bị cắt vì tốc độ. Nên đóng băng cả bố cục n+1 và thời gian còn lại để so 1%, 4% không dừng và 4% thích ứng. Ưu tiên thử khởi tạo khác hoặc nén từng vùng cho hai ca chạm giới hạn.

## Tệp và kiểm tra

- pace_make.py, pace_cloud.py dựng gói mã hóa chạy 6 repo geo-sweeps × 20 job. pace4v1/ lưu manifest, compare.py, pace_kernel.py, hetero_safe.py, kế hoạch, tệp từng job và dữ liệu tải về. pace.log lưu tiến trình. Không sửa solver/checker gốc, không mở locked.
- Lệnh chính từ nest4100 dùng python -B với ../pre.py, pace_cloud.py, pace_cloud.py --send, pace_test.py (7/7), pace_eval.py, pace_diag.py, pace_focus.py và pace_extra.py. Kiểm mã, log và trạng thái bằng rg, Get-Content, Get-ChildItem, Select-String, Get-Date, gh api, Python đối chiếu SHA và CSV. Kiểm zip bằng zipfile.testzip.
- PACE4/ gồm REPORT.md, actions.csv, rows.jsonl, pairs.csv, summary.csv, trace.csv, workers.csv, bands.csv, changes.csv và four.csv. PACE4_private.zip chỉ chứa mã thử, cấu hình và dữ liệu tổng hợp. Cần workspace gốc để chạy lại.
