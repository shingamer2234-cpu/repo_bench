# HYBRID trên 310 ca đa dạng

**Giữ HYBRID làm ứng viên.** So cặp với ULTIMATE Final, tăng 84 bộ (+1,11%) và 0,742 điểm phần trăm độ phủ. Mỗi ca mất thêm trung bình 18,57 giây. 18 ca giảm đúng một bộ. Chưa chạy full hoặc thay mặc định.

| Chỉ số | ULTIMATE Final | HYBRID |
|---|---:|---:|
| Số bộ | 7.553 | 7.637 |
| Phủ trung bình theo ca | 72,826% | 73,568% |
| Wall trung bình | 88,28 s | 106,85 s |
| Wall lớn nhất | 117,11 s | 117,47 s |
| Checker và margin ≥ 1,0001 mm | 310/310 | 310/310 |
| Nghiệm rỗng | 0 | 0 |

61 thắng, 231 hòa, 18 thua. Theo độ phủ trung bình, 18 nhóm tăng, 5 hòa và 8 giảm. Theo tổng bộ, 18 nhóm tăng, 6 hòa và 7 giảm. Trong 274 ca chưa xuất hiện ở lượt 72 ca khó, tăng 54 bộ và 0,618 điểm phần trăm (48/212/14). 36 ca trùng tăng 30 bộ và 1,682 điểm. Bỏ nhóm xoay chéo vẫn tăng 84 bộ. Mốc ULTIMATE đời trước trên cùng 310 ca đạt 7.540 bộ và 72,730%, chỉ dùng tham khảo lịch sử.

## Phần được và mất

Tổng nghiệm nhánh U chạy trong HYBRID là 7.493 bộ, thấp hơn bản độc lập 60 bộ. Nhánh ghép ô của Vinh giúp thêm 144 bộ so với nhánh U nội bộ, được chọn 87 lần. 223 lần còn lại giữ U, kể cả khi hòa. Khi thua, cả 18 ca đều giữ U và tiến trình ghép ô kết thúc bình thường. Có 9 lần dừng nhánh ô theo hạn nội bộ, cả 9 đều hòa hoặc thắng. Chia CPU và dao động thời gian là các nguyên nhân có thể xảy ra, chưa tách riêng bằng thử nghiệm.

Giảm nhiều nhất theo nhóm là LNK_82PCT_DENSITY_CLIFF (−0,655 điểm, −3 bộ). Giảm lớn nhất từng ca là morph_0786 (10 → 9, −6,511 điểm). Tăng nhiều nhất từng ca là adv_nfp_0261 (5 → 7, +18,087 điểm). Nhóm WEIRD_STAR_ORGANIC_HYBRID hòa tổng bộ nhưng giảm phủ vì diện tích bộ khác nhau giữa các ca.

## Kiểm chứng

Giữ nguyên hash toàn bộ runner, checker và hai engine của hv72a. Mỗi ca hai lượt tuần tự trên cùng runner 3 CPU, 120 giây mỗi bản. Seed U 42, engine ghép ô giữ lịch seed của Vinh. Trong từng nhóm 10 ca, mỗi bản chạy trước 5 lần. 120 job trên 6 repo, tất cả hoàn thành. Dùng 310 SHA input của ultmini310v1, mỗi ca có thư mục riêng. 10.000 lần bootstrap lấy lại 31 nhóm có hoàn lại, seed 42, khoảng 95% mô tả cho Δ độ phủ [+0,312; +1,215] điểm và Δ bộ [+35; +144]. Một lần chạy mỗi bản, không đo biến thiên giữa các seed. Tập mini cân bằng nhóm, có chủ đích lấy ca khó, không đại diện theo tỷ lệ gốc của 4.010 ca.

[Biểu đồ và bố cục](report.html) · [Từng ca](paired.csv) · [Nhóm](groups.csv) · [Tóm tắt](summary.csv) · [620 rows](rows.jsonl) · [Kế hoạch](plan.json) · [Hash](hashes.json) · [Khoảng bootstrap](ci.json)

Trong paired.csv, U là Final độc lập, H là HYBRID, old là lượt ULTIMATE trước Final. u_n và tile_n là hai nhánh bên trong H. Các cột pp tính theo điểm phần trăm.

## Nhật ký

Trong nest4100 thêm hvmini_cloud.py, hvmini_batch.py, hvmini_stats.py, hvmini_view.py, thư mục hvmini310a chứa báo cáo, manifest, thông tin run, log, layout và hàng kết quả. Dùng Get-Content, Get-ChildItem, Select-String, Get-Date, git show, gh api, python -B ../pre.py, python -B -c và python -B - để kiểm tra. Gửi một lần bằng python -B -u hvmini_cloud.py --send. Đọc lại bằng python -B hvmini_stats.py và python -B hvmini_view.py. Không sửa solver hay checker, không mở locked.

