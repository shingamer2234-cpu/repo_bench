# ULTIMATE · kiểm tra trước lượt lớn

Chỉ đo smoke 12 và mini 310, hai mẫu không trùng ID. Chưa chạy full. G2 là kết quả lịch sử, cùng SHA đầu vào, seed 42, 3 CPU, 120 giây, khác lượt máy. Điểm là trung bình độ phủ từng ca. Chênh lệch tính theo điểm phần trăm.

Smoke chọn 12 ca từ MIN31. Mini mỗi nhóm có 10 ca. Với 19 nhóm còn lại, lấy thêm ca MIN rồi chia phần còn lại thành 9 khoảng theo thứ hạng độ phủ G2 và lấy ngẫu nhiên một ca mỗi khoảng. Với 12 nhóm đã smoke, chia thành 10 khoảng sau khi loại ca smoke. Seed lấy mẫu 4218. Mẫu thiên về ca khó, không ngoại suy trực tiếp cho 4.010 ca.

| Mẫu | Ca | G2 → U | Δ bộ | Thắng / hòa / thua | Phủ G2 → U | Δ điểm % | Giây TB G2 → U |
|---|---:|---:|---:|---:|---:|---:|---:|
| Smoke | 12 | 224 → 249 | +25 | 11 / 1 / 0 | 44.036 → 58.854 | +14.818 | 62.84 → 65.37 |
| Smoke vs G2 đo lại MIN31 | 12 | 232 → 249 | +17 | 9 / 2 / 1 | 47.234 → 58.854 | +11.619 | 58.64 → 65.37 |
| Mini | 310 | 7243 → 7540 | +297 | 77 / 216 / 17 | 69.148 → 72.730 | +3.582 | 64.80 → 80.53 |
| Mini G2 rỗng | 5 | 0 → 10 | +10 | 5 / 0 / 0 | 0.000 → 92.327 | +92.327 | 0.34 → 0.67 |
| Mini G2 đã có nghiệm | 305 | 7243 → 7530 | +287 | 72 / 216 / 17 | 70.281 → 72.408 | +2.127 | 65.86 → 81.84 |
| Mini bỏ MIN31 và G2 rỗng | 286 | 6905 → 7166 | +261 | 65 / 204 / 17 | 70.516 → 72.592 | +2.076 | 66.01 → 81.82 |
| Mini bỏ nhóm xoay chéo | 300 | 7194 → 7322 | +128 | 67 / 216 / 17 | 71.053 → 72.120 | +1.066 | 65.99 → 82.23 |
| Mini bỏ xoay chéo và MIN31 | 281 | 6856 → 6958 | +102 | 60 / 204 / 17 | 71.345 → 72.287 | +0.942 | 66.16 → 82.23 |
| MIN31 vs G2 đo lại | 31 | 569 → 613 | +44 | 15 / 15 / 1 | 59.209 → 65.467 | +6.258 | 63.66 → 75.64 |

## Chẩn đoán

ultsm12v1 · 12 hợp lệ, 101.879 giây tối đa, 0 nghiệm rỗng. World2 vào 2 ca, rút ngắn 2, vừa tấm 0. Nhánh ghép khác loại tăng bộ ở 1 ca.

Bảng ca (`ultsm12v1/paired.csv`) · Nhóm (`ultsm12v1/groups.csv`) · Log (`ultsm12v1/rows.jsonl`)

ultmini310v1 · 310 hợp lệ, 117.086 giây tối đa, 0 nghiệm rỗng. World2 vào 53 ca, rút ngắn 22, vừa tấm 2. Nhánh ghép khác loại tăng bộ ở 9 ca.

Bảng ca (`ultmini310v1/paired.csv`) · Nhóm (`ultmini310v1/groups.csv`) · Log (`ultmini310v1/rows.jsonl`)

Trên lt_tron_trong_rap_L_098, nhánh ghép dải đảo trục dùng tiếp xúc hình tròn tăng từ 110 lên 126 bộ. Ở lt_tron_trong_rap_L_009, C2 dừng ở 110 so với G2 cũ 117. Nhánh dải thử 13 lựa chọn và 42 tiếp xúc, ghép khác loại thử 13 lần, đều không vượt được 110. Phần hụt xuất hiện trước bước ghép bổ sung. Chưa thể tách dao động thời gian khỏi thay đổi thuật toán.

## Các ca cần xem

| ID | G2 gốc | G2 MIN31 | U | Phủ U | Nguồn |
|---|---:|---:|---:|---:|---|
| lt_chenh_kich_thuoc_068 | 19 | 19 | 24 | 17.19% | geo53_C |
| adv_nfp_0668 | 14 | 17 | 15 | 29.33% | c2_blocks |
| adv_strip_0435 | 5 | 6 | 6 | 44.11% | c2_blocks |
| adv_strip_0123 | 16 | 16 | 17 | 39.45% | multi |
| lt_dinh_thang_hang_086 | 82 | 82 | 88 | 97.29% | hetero |
| lt_bien_nhieu_dinh_030 | 46 | 46 | 47 | 76.18% | multi |
| morph_0344 | 15 | 15 | 16 | 58.98% | multi |
| lt_xoay_cheo_002 | 0 | 0 | 2 | 92.57% | geo53_C |
| disk_0033 | 6 | 6 | 6 | 70.07% | c2_blocks |
| adv_nfp_0477 | 4 | 7 | 8 | 58.39% | c2_blocks |
| lt_tron_khe_1mm_096 | 2 | 2 | 3 | 67.09% | disk_contact |
| lt_tron_trong_rap_L_086 | 15 | 16 | 17 | 55.60% | strips_C |
| lt_tron_trong_rap_L_009 | 117 | — | 110 | 71.90% | c2_blocks |
| lt_tron_trong_rap_L_095 | 205 | — | 203 | 74.36% | c2_blocks |
| morph_0767 | 7 | — | 6 | 62.52% | c2_blocks |
| morph_0819 | 13 | — | 12 | 60.19% | c2_blocks |
| lt_rap_trai_phai_080 | 26 | — | 25 | 84.82% | c2_blocks |
| morph_0267 | 38 | — | 37 | 78.80% | c2_blocks |
| morph_0641 | 13 | — | 12 | 68.08% | c2_blocks |
| lt_bien_nhieu_dinh_061 | 63 | — | 62 | 76.51% | c2_blocks |
| adv_strip_0049 | 27 | — | 26 | 47.44% | multi |
| lt_rap_trai_phai_012 | 26 | — | 25 | 79.27% | c2_blocks |
| lt_xoay_cheo_036 | 0 | — | 2 | 92.50% | geo53_C |
| lt_xoay_cheo_056 | 0 | — | 2 | 92.33% | geo53_C |
| lt_xoay_cheo_018 | 0 | — | 2 | 94.93% | geo53_C |
| lt_xoay_cheo_068 | 0 | — | 2 | 93.73% | geo53_C |
| lt_xoay_cheo_086 | 0 | — | 2 | 88.13% | geo53_C |

Hình xếp smoke (`ultsm12v1/layouts.html`) · Hình xếp mini chọn lọc (`ultmini310v1/layouts.html`)

## Phạm vi và tái lập

Sparrow Rust (`../rust3/U.diff`) thay đổi explore, compress, separator, worker, mod và thêm windows, merge. Chia chuyển động theo tâm mảnh, thay biên mỗi lượt, tính lại va chạm toàn cục, giữ worker tốt nhất nếu ghép kém. Có lượt sửa toàn cục xen kẽ. Chỉ bật cho tiến trình nhiều worker có mục tiêu hoặc chỉ nén. Tích hợp G2, GEO53 C, PACE4, ghép khác loại và lưới dự phòng một loại tứ giác. Chưa tách lợi ích riêng của Rust, chưa triển khai lại toàn bộ C1 hay C2. Wall là tổng thời gian tiến trình solver theo runner, không gồm chấm giữa các bước.

Các tệp mới nằm tại triage_1216. Dùng Get-Content, Get-ChildItem, Select-String, rg, Get-Date, python -c để kiểm tra mã và log. Từ thư mục đó chạy python -B pre.py, python -B ultimate_rust.py, python -B -u build_rust3.py ult181 U. Sản phẩm build ở rust3/U, U.diff, buildult181.json, buildult181.yml và build/U. Trong nest4100 dùng ult_cloud.py, edgefit.py, ult_report.py, ult_view.py và ult_notes.py. Lệnh python -B -u ult_cloud.py smoke --send, python -B ult_cloud.py mini (kiểm tra kế hoạch), python -B -u ult_cloud.py mini --send. Hai thư mục kết quả trên chứa bản đóng băng, kế hoạch, mã job và artifact. Đọc lại bằng python -B ult_report.py <thư_mục>, python -B ult_view.py <thư_mục> và python -B ult_notes.py. Không gửi lại workflow.

Binary SHA-256 `339b44b682baa574d7f6171751b2235faf725fd534c4779737eeb4f74fe07b77`. Checker SHA-256 `532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b`.
