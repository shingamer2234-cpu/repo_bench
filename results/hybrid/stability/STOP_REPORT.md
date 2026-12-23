# Báo cáo dừng thử nghiệm · 19/12/2026

**Giữ HYBRID V1 làm mốc đánh giá.** Đây là bản đã đo đủ 5.010 ca. Các bản sau chỉ đo trên tập con. Không thay solver mặc định. Điểm phủ là trung bình theo ca, không suy ra điểm thi ẩn. Các tập có ID trùng nhau nên không cộng số bộ giữa các đợt.

## HYBRID V1 · seed 42, 3 CPU, 120 giây

| Tập | Ca | Hợp lệ | Bộ | Phủ TB | Giây TB |
| --- | --- | --- | --- | --- | --- |
| ALL | 5010 | 5009 | 108533 | 72.45043 | 109.2674 |
| BTC1000 | 1000 | 999 | 19217 | 82.96294 | 112.2997 |
| BoundStress-1000 | 910 | 910 | 34744 | 77.9338 | 99.3767 |
| Syn-Adv-2000 | 2000 | 2000 | 34920 | 62.13966 | 111.6537 |
| Syn-Disk-100 | 100 | 100 | 1969 | 81.28284 | 110.3772 |
| Syn-Morph-1000 | 1000 | 1000 | 17683 | 76.68634 | 110.3523 |

Đủ 4.010 ca Thành–Vinh, 89.316 bộ, 69,829%. G2 lịch sử 85.286 bộ, 66,243%. HYBRID hơn 4.030 bộ, thắng/hòa/thua 1.554/2.252/204. Khác thời điểm chạy. BTC set_000125 có 23 bộ đạt hình học nhưng 120,8574 giây nên chấm 0. Không loại ca này khỏi trung bình.

## Các lần đối chiếu chính

| Thử nghiệm | Mẫu | Δ bộ | Δ điểm % | Thắng/hòa/thua |
| --- | --- | --- | --- | --- |
| HYBRID so với ULTIMATE Final | 310 | +84 | +0,742 | 61/231/18 |
| HYBRID so với Vinh team | 72 khó | +112 | +7,200 | 20/48/4 |
| V2 so với HYBRID | 72 khó | −57 | −0,849 | 9/51/12 |
| V2 so với HYBRID | 310 | +10 | +0,192 | 25/267/18 |
| Khởi tạo tiếp xúc so với HYBRID | 36 × 3 | −15 | −0,250 | 10/78/20 |
| Rust R1 so với HYBRID | 260 × 3 ca thua | +112 | +0,473 | 187/499/94 |
| Rust R1 so với HYBRID | 64 × 3 bảo vệ | −27 | −0,418 | 8/157/27 |

Vinh team có 66/72 hợp lệ theo runner của đội. V2 có 71/72. LOSS260 gồm 219 ca có đối chứng trùng SHA và 41 ca chỉ thua theo bảng Vinh công khai. QUICK24 nằm trong LOSS260. R1 có 972/972 đầu ra hợp lệ, nhưng 9 lượt tụt ít nhất hai bộ so với HYBRID, trong đó 8 lượt HYBRID lấy nghiệm tốt hơn từ nhánh ô. Khung U 040 và 090 đạt 24 cả ba seed, còn disk_0088 tụt 33 xuống 30 cả ba. Kết quả mô phỏng bộ chọn +53 bộ trên 324 ca dùng thiết kế không tính là benchmark độc lập.

## Bộ chọn đóng băng · đã hủy

Đã hủy 6/6 workflow và 120/120 job theo yêu cầu. Thu đủ 120 gói từng phần. Có 249/480 cặp đã ghi đủ hai đầu ra, 498 lượt, 83/160 ID có dữ liệu, 83 ID đủ cả ba seed. 231 cặp chưa đủ, không chấm 0 và không chạy bù. Mỗi job chạy tuần tự bốn cặp, chỉ lưu sau khi xong cả cặp. Việc dừng có thể thiên về ca chạy nhanh. Không kết luận thắng từ mẫu này.

| Phần đã lưu | Cặp | H → A | Δ bộ | Δ điểm % | Thắng/hòa/thua | Thua ≥2 hoặc lỗi |
| --- | --- | --- | --- | --- | --- | --- |
| ALL | 249 | 6342 → 6339 | -3 | -0.0681 | 5/236/8 | 0 |
| NestBench | 198 | 5368 → 5366 | -2 | -0.056 | 4/188/6 | 0 |
| BTC | 51 | 974 → 973 | -1 | -0.1151 | 1/48/2 | 0 |
| route_H | 165 | 4637 → 4639 | 2 | -0.0058 | 3/161/1 | 0 |
| route_R | 84 | 1705 → 1700 | -5 | -0.1904 | 2/75/7 | 0 |

route_H là hai lần chạy HYBRID độc lập. route_R là nhánh Rust so với HYBRID. H là đối chứng, A là bộ chọn. Mẫu chọn theo hash sau khi đóng băng, không chọn theo điểm. Có 36 BTC dev/val và 4 ca mỗi nhóm trong 31 họ Thành–Vinh ở kế hoạch. Các ca từng có điểm full lịch sử. Chỉ dùng ca đủ ba seed trong cases.csv. Các mức sàn trong summary.csv tính trên các seed sẵn có.

### Từng cặp hụt ≥2 hoặc lỗi

Không ghi nhận trong các cặp hoàn tất.

## HYBRID V1 theo 32 nhóm

| Họ | Ca | TB % | P10 % | Min % | ID min |
| --- | --- | --- | --- | --- | --- |
| lt_chenh_kich_thuoc | 91 | 42.89 | 26.277 | 15.931 | lt_chenh_kich_thuoc_080 |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 250 | 44.07 | 36.14 | 30.526 | adv_nfp_0682 |
| LNK_82PCT_DENSITY_CLIFF | 250 | 45.557 | 41.054 | 37.13 | adv_strip_0123 |
| DPV_OUTWARD_SIMPLIFY_SERRATION | 250 | 61.741 | 56.526 | 52.403 | adv_nfp_0309 |
| lt_tron_khe_1mm | 91 | 61.982 | 50.827 | 46.589 | lt_tron_khe_1mm_001 |
| DPV_MANY_TYPES_NFP_EXPLOSION | 250 | 62.366 | 58.733 | 55.585 | adv_nfp_0849 |
| LNK_DIRECT_TRIG_HIGH_VERTEX | 250 | 64.999 | 57.914 | 45.336 | adv_strip_0462 |
| WEIRD_STAR_ORGANIC_HYBRID | 125 | 68.551 | 62.525 | 56.311 | morph_0763 |
| LNK_MULTI_SCALE_CIRCLES_CONCAVE | 250 | 69.037 | 63.819 | 57.543 | adv_strip_0562 |
| lt_tron_trong_rap_L | 91 | 70.885 | 56.878 | 52.07 | lt_tron_trong_rap_L_018 |
| DPV_NON_90_ANGLE_TRAP | 250 | 71.275 | 59.415 | 51.932 | adv_nfp_0174 |
| CONCAVE_HOST_GUEST | 125 | 71.734 | 62.945 | 55.295 | morph_0344 |
| LONG_THIN_SLIVERS_INTERLOCK | 125 | 76.335 | 71.237 | 67.128 | morph_0712 |
| UNIFORM_HEX_PACKING | 20 | 76.35 | 71.887 | 69.51 | disk_0011 |
| ANTI_SOLVER_TRAPS | 125 | 76.972 | 70.885 | 62.943 | morph_0945 |
| HIGH_VERTEX_CURVED | 125 | 77.102 | 70.285 | 66.095 | morph_0081 |
| OBLIQUE_TILTED_NON_ORTHO | 125 | 77.551 | 71.88 | 66.453 | morph_0508 |
| lt_bien_nhieu_dinh | 91 | 77.916 | 75.701 | 72.87 | lt_bien_nhieu_dinh_043 |
| LNK_LONG_THIN_SWARM_360 | 250 | 78.071 | 69.787 | 60.545 | adv_strip_0923 |
| lt_luoi_tron | 91 | 78.547 | 72.177 | 67.106 | lt_luoi_tron_009 |
| BIMODAL_LARGE_TINY | 20 | 78.681 | 74.236 | 70.196 | disk_0035 |
| MULTI_SCALE_CIRCLES | 125 | 79.454 | 75.749 | 68.207 | morph_0210 |
| BTC | 1000 | 82.963 | 79.318 | 0.0 | set_000125 |
| lt_nhieu_loai | 91 | 83.355 | 81.046 | 79.606 | lt_nhieu_loai_050 |
| MICRO_SWARM_HIGH_QTY | 20 | 83.359 | 80.975 | 80.199 | disk_0080 |
| NEAR_W_GAP_TRAPS | 20 | 83.998 | 78.813 | 75.185 | disk_0078 |
| MULTI_SCALE_APOLLONIAN | 20 | 84.025 | 81.746 | 78.743 | disk_0041 |
| MICRO_FRAGMENTS | 125 | 85.79 | 81.854 | 77.172 | morph_0399 |
| lt_rap_trai_phai | 91 | 87.738 | 84.811 | 80.686 | lt_rap_trai_phai_069 |
| lt_rang_long | 91 | 88.354 | 83.353 | 77.518 | lt_rang_long_032 |
| lt_xoay_cheo | 91 | 91.234 | 85.771 | 82.74 | lt_xoay_cheo_013 |
| lt_dinh_thang_hang | 91 | 96.438 | 95.232 | 93.993 | lt_dinh_thang_hang_064 |

## Phạm vi và hồ sơ

Thư mục gốc là nest4100. Tệp ZIP nội bộ gồm bảng tổng hợp, rows đã lưu, danh sách thiếu và trạng thái dừng. Không kèm input, binary, khóa hoặc mã đối thủ. Dùng dữ liệu cũ của full, không mở input locked. Không đổi checker và không khởi động lại bất kỳ job nào. Các lệnh chính gồm gh api cancel và kiểm trạng thái theo SHA, Get-CimInstance và Stop-Process cho đúng tiến trình theo dõi, python -B với sample.py, launch.py --send, monitor.py, stop_status.py, recover.py, partial.py, archive.py. Mã và báo cáo mới ở stability/holdout, dữ liệu gốc của đợt dừng ở adaptive160a.
