# R1 và HYBRID V1 · thử nghiệm ổn định

[Cách dựng R1](../README.md) · [Từng ID](cases.csv) · [Từng cặp](pairs.csv) · [Log chấm](rows.jsonl) · [Theo nhóm](summary.csv)

H là HYBRID gốc chạy lại. R là bản Rust và điều phối mới. Từng cặp chạy cùng máy và 3 CPU, 120 giây mỗi bên, đổi thứ tự. Chỉ dùng đầu vào phát triển đã chọn trước. Kết quả không đại diện phân phối BTC ẩn. Quick24 nằm trong LOSS260, không cộng lặp.

## Kết quả

| Nhóm | ID | H → R | Δ bộ | Thắng/hòa/thua | Δ điểm % [95%] | Hụt ≥2 ở seed tệ nhất H → R | Hụt TB 10% tệ nhất H → R |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ALL | 324 | 23798 → 23883 | 85 | 195/656/121 | +0.297 [+0.129, +0.460] | 15 → 12 | 11.00% → 10.60% |
| LOSS | 260 | 19671 → 19783 | 112 | 187/499/94 | +0.473 [+0.300, +0.654] | 15 → 10 | 11.63% → 10.90% |
| matched | 219 | 16944 → 17059 | 115 | 169/415/73 | +0.582 [+0.389, +0.777] | 15 → 10 | 12.01% → 10.97% |
| guard | 64 | 4127 → 4100 | -27 | 8/157/27 | -0.418 [-0.801, -0.089] | 0 → 2 | 6.64% → 9.24% |
| public_only | 41 | 2727 → 2724 | -3 | 18/84/21 | -0.110 [-0.569, +0.374] | 0 → 0 | 9.30% → 9.86% |

ALL gộp hai tập có mục đích khác nhau. LOSS chỉ gồm ca thất bại lịch sử. matched có đối chứng trùng mã băm vượt H cũ, public_only chỉ thua Vinh theo bảng công khai. guard là các ca giữ phong độ với mốc H lịch sử. So thắng/hòa/thua theo cặp H và R đo mới. Mốc lịch sử chỉ dùng để đo độ hụt, không phải cận tối ưu.

Với mỗi ID lấy số bộ thấp nhất trong 3 seed của từng bản. Độ hụt là phần dương của (mốc − mức sàn)/mốc. Lấy trung bình 10% ID hụt nhiều nhất của từng bản, làm tròn lên theo số ID. CI độ phủ lấy mẫu lại 5.000 lần theo ID, giữ ba seed chung một cụm. Chỉ diễn giải trên mẫu phát triển này.

H có 972/972 hợp lệ, 0 quá giờ, wall trung bình 111.65 s, tối đa 119.80 s. Cận dưới khe nhỏ nhất ghi nhận 1.000200 mm. Trạng thái nội bộ cuối của chuỗi chính (gồm cả bước lấp dư) {'OK': 972}.

R có 972/972 hợp lệ, 0 quá giờ, wall trung bình 107.94 s, tối đa 113.79 s. Cận dưới khe nhỏ nhất ghi nhận 1.000200 mm. Trạng thái nội bộ cuối của chuỗi chính (gồm cả bước lấp dư) {'TIMEOUT': 161, 'OK': 811}.

## Kiểm tra độ nhạy

| Nhóm | ID | H → R | Δ bộ | Thắng/hòa/thua | Δ điểm % [95%] | Hụt ≥2 ở seed tệ nhất H → R | Hụt TB 10% tệ nhất H → R |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Quick24 | 24 | 2988 → 3015 | 27 | 24/39/9 | +0.956 [+0.088, +1.912] | 11 → 8 | 20.83% → 16.43% |
| Không tính Quick24 | 300 | 20810 → 20868 | 58 | 171/617/112 | +0.244 [+0.082, +0.407] | 4 → 4 | 9.64% → 9.98% |
| Bỏ nhóm U | 318 | 23452 → 23522 | 70 | 190/646/118 | +0.283 [+0.114, +0.447] | 13 → 11 | 10.41% → 10.65% |
| CPU chính tăng | 165 | 11242 → 11327 | 85 | 143/279/73 | +0.505 [+0.207, +0.803] | 10 → 6 | 11.27% → 10.45% |
| CPU chính giữ | 159 | 12556 → 12556 | 0 | 52/377/48 | +0.081 [-0.058, +0.219] | 5 → 6 | 10.67% → 10.76% |
| HR | 324 | 11780 → 11827 | 47 | 105/322/59 | +0.273 [+0.048, +0.501] | 11 → 10 | 10.57% → 10.10% |
| RH | 324 | 12018 → 12056 | 38 | 90/334/62 | +0.327 [+0.118, +0.545] | 9 → 6 | 10.35% → 9.65% |
| 42 | 324 | 7918 → 7955 | 37 | 73/215/36 | +0.372 [+0.115, +0.623] | 7 → 8 | 10.18% → 9.55% |
| 43 | 324 | 7946 → 7975 | 29 | 67/213/44 | +0.311 [+0.056, +0.560] | 9 → 5 | 10.16% → 9.25% |
| 44 | 324 | 7934 → 7953 | 19 | 55/228/41 | +0.208 [-0.033, +0.448] | 9 → 8 | 10.48% → 9.95% |

Các lát cắt chồng nhau. CPU được chọn theo hình, không dùng chênh lệch này để kết luận nhân quả. Các dòng riêng seed chỉ dùng một lượt mỗi ID.

## Từng lượt tụt từ hai bộ

| ID | Seed | H | R | Δ | H chính | H ô | R chính | R ô | CPU chính |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lt_tron_trong_rap_L_095 | 44 | 213 | 209 | -4 | 207 | 213 | 207 | 209 | 2 → 2 |
| adv_strip_0837 | 43 | 28 | 24 | -4 | 24 | 28 | 24 | 0 | 1 → 2 |
| morph_0399 | 42 | 42 | 38 | -4 | 37 | 42 | 38 | 29 | 1 → 2 |
| disk_0088 | 42 | 33 | 30 | -3 | 30 | 33 | 30 | 0 | 1 → 2 |
| disk_0088 | 43 | 33 | 30 | -3 | 30 | 33 | 30 | 0 | 1 → 2 |
| disk_0088 | 44 | 33 | 30 | -3 | 30 | 33 | 30 | 0 | 1 → 2 |
| lt_chenh_kich_thuoc_031 | 42 | 22 | 20 | -2 | 20 | 22 | 20 | 0 | 1 → 1 |
| lt_chenh_kich_thuoc_031 | 43 | 22 | 20 | -2 | 22 | 22 | 20 | 0 | 1 → 1 |
| morph_0698 | 44 | 30 | 28 | -2 | 28 | 30 | 28 | 26 | 2 → 2 |

Ô ghi 0 có thể vì nhánh ô chưa ghi ứng viên vượt mốc đang biết, không đồng nghĩa đầu ra cuối bị rỗng.

## Mức sàn giảm

| ID | Tập | Mốc cũ | H 42/43/44 | R 42/43/44 | Δ mức sàn | Δ tổng |
| --- | --- | --- | --- | --- | --- | --- |
| lt_tron_trong_rap_L_095 | matched | 210 | 214/214/213 | 214/214/209 | -4 | -4 |
| disk_0088 | guard | 33 | 33/33/33 | 30/30/30 | -3 | -9 |
| lt_chenh_kich_thuoc_031 | guard | 22 | 22/22/22 | 20/20/22 | -2 | -4 |
| lt_bien_nhieu_dinh_022 | matched | 63 | 62/62/62 | 62/61/62 | -1 | -1 |
| adv_strip_0132 | matched | 22 | 23/22/22 | 22/21/22 | -1 | -2 |
| adv_nfp_0855 | guard | 14 | 14/14/14 | 13/13/13 | -1 | -3 |
| adv_nfp_0803 | guard | 17 | 17/17/17 | 16/16/17 | -1 | -2 |
| adv_strip_0557 | matched | 15 | 15/15/15 | 14/15/15 | -1 | -1 |
| set_000470 | public_only | 9 | 9/9/9 | 9/9/8 | -1 | -1 |
| lt_nhieu_loai_087 | guard | 45 | 45/45/45 | 44/44/44 | -1 | -3 |
| lt_rang_long_054 | guard | 21 | 21/21/21 | 20/21/20 | -1 | -2 |
| morph_0048 | guard | 8 | 8/8/8 | 7/8/8 | -1 | -1 |
| morph_0432 | matched | 23 | 23/23/23 | 22/24/23 | -1 | 0 |
| adv_nfp_0014 | matched | 24 | 24/24/24 | 24/24/23 | -1 | -1 |
| set_000226 | public_only | 31 | 31/31/31 | 30/31/30 | -1 | -2 |
| adv_nfp_0586 | matched | 14 | 14/14/14 | 13/14/14 | -1 | -1 |
| set_000611 | public_only | 21 | 21/21/21 | 20/21/20 | -1 | -2 |
| adv_strip_0945 | matched | 33 | 32/32/32 | 31/31/31 | -1 | -3 |
| adv_nfp_0875 | matched | 14 | 14/14/14 | 14/14/13 | -1 | -1 |
| adv_strip_0620 | matched | 14 | 14/14/14 | 14/14/13 | -1 | -1 |

## Mức sàn tăng

| ID | Tập | Mốc cũ | H 42/43/44 | R 42/43/44 | Δ mức sàn | Δ tổng |
| --- | --- | --- | --- | --- | --- | --- |
| lt_chenh_kich_thuoc_040 | matched | 24 | 19/19/19 | 24/24/24 | 5 | 15 |
| lt_chenh_kich_thuoc_090 | matched | 24 | 24/20/24 | 24/24/24 | 4 | 4 |
| adv_nfp_0112 | matched | 26 | 26/24/26 | 26/26/26 | 2 | 2 |
| adv_strip_0818 | matched | 24 | 25/23/22 | 24/24/25 | 2 | 3 |
| adv_strip_0906 | matched | 42 | 41/41/40 | 41/42/42 | 1 | 3 |
| lt_bien_nhieu_dinh_082 | matched | 65 | 63/64/64 | 64/64/64 | 1 | 1 |
| lt_bien_nhieu_dinh_039 | matched | 77 | 76/76/76 | 78/77/77 | 1 | 4 |
| adv_strip_0562 | matched | 11 | 11/10/10 | 11/11/11 | 1 | 2 |
| set_000825 | matched | 13 | 12/12/12 | 13/13/13 | 1 | 3 |
| morph_0667 | matched | 18 | 18/17/18 | 18/18/18 | 1 | 1 |
| adv_strip_0139 | matched | 22 | 21/22/22 | 22/22/22 | 1 | 1 |
| lt_bien_nhieu_dinh_099 | guard | 38 | 38/38/37 | 38/38/38 | 1 | 1 |
| adv_strip_0033 | matched | 23 | 22/23/23 | 23/23/23 | 1 | 1 |
| adv_strip_0865 | matched | 36 | 35/35/36 | 36/36/36 | 1 | 2 |
| adv_nfp_0099 | matched | 19 | 18/18/18 | 19/19/19 | 1 | 3 |
| adv_nfp_0807 | matched | 19 | 18/19/18 | 19/19/19 | 1 | 2 |
| disk_0048 | matched | 26 | 25/26/26 | 26/26/26 | 1 | 1 |
| set_000587 | public_only | 27 | 26/26/26 | 27/27/27 | 1 | 3 |
| morph_0399 | matched | 38 | 42/38/37 | 38/41/41 | 1 | 3 |
| adv_nfp_0984 | matched | 19 | 18/19/18 | 19/19/19 | 1 | 2 |
| adv_strip_0877 | matched | 23 | 22/22/23 | 24/23/23 | 1 | 3 |
| adv_strip_0911 | matched | 42 | 41/40/41 | 41/41/41 | 1 | 1 |
| adv_nfp_0942 | matched | 16 | 15/15/16 | 16/16/16 | 1 | 2 |
| adv_strip_0661 | matched | 16 | 15/16/15 | 16/16/16 | 1 | 2 |
| adv_strip_0993 | matched | 23 | 22/22/22 | 23/23/23 | 1 | 3 |
| morph_0274 | matched | 28 | 27/28/28 | 28/28/28 | 1 | 1 |
| adv_strip_0972 | matched | 45 | 44/45/44 | 45/45/45 | 1 | 2 |
| adv_strip_0970 | matched | 29 | 28/28/28 | 29/29/29 | 1 | 3 |
| adv_strip_0624 | guard | 24 | 23/23/24 | 24/24/24 | 1 | 2 |
| morph_0943 | matched | 17 | 16/16/17 | 17/17/17 | 1 | 2 |
| morph_0928 | matched | 20 | 19/19/20 | 20/20/20 | 1 | 2 |
| adv_strip_0278 | matched | 13 | 12/12/12 | 13/13/13 | 1 | 3 |
| lt_bien_nhieu_dinh_084 | matched | 54 | 54/54/53 | 54/54/54 | 1 | 1 |
| adv_strip_0878 | matched | 32 | 33/31/33 | 33/32/32 | 1 | 0 |
| lt_bien_nhieu_dinh_024 | matched | 56 | 55/56/55 | 56/57/56 | 1 | 3 |
| adv_strip_0889 | matched | 32 | 31/31/32 | 32/32/32 | 1 | 2 |
| morph_0163 | matched | 21 | 20/20/20 | 21/21/21 | 1 | 3 |
| morph_0375 | matched | 32 | 31/32/32 | 32/32/32 | 1 | 1 |
| set_000452 | public_only | 21 | 20/20/20 | 21/21/21 | 1 | 3 |
| morph_0383 | matched | 32 | 31/31/31 | 32/32/32 | 1 | 3 |
| adv_strip_0504 | matched | 25 | 24/25/25 | 25/25/25 | 1 | 1 |
| adv_strip_0975 | matched | 33 | 32/33/32 | 33/33/33 | 1 | 2 |
| adv_strip_0923 | matched | 18 | 17/18/18 | 18/19/20 | 1 | 4 |
| adv_strip_0947 | matched | 25 | 24/24/25 | 25/25/25 | 1 | 2 |
| adv_nfp_0077 | matched | 34 | 33/34/33 | 34/34/34 | 1 | 2 |

## Theo họ hình

| Nhóm | ID | H → R | Δ bộ | Thắng/hòa/thua | Δ điểm % [95%] | Hụt ≥2 ở seed tệ nhất H → R | Hụt TB 10% tệ nhất H → R |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MICRO_SWARM_HIGH_QTY | 3 | 333 → 325 | -8 | 1/5/3 | -2.410 [-7.787, +0.557] | 0 → 1 | 2.04% → 9.09% |
| lt_rang_long | 3 | 222 → 220 | -2 | 0/7/2 | -0.931 [-2.792, +0.000] | 0 → 0 | 3.57% → 4.76% |
| CONCAVE_HOST_GUEST | 7 | 548 → 545 | -3 | 1/16/4 | -0.377 [-1.008, +0.253] | 0 → 0 | 6.25% → 6.25% |
| lt_dinh_thang_hang | 2 | 311 → 310 | -1 | 0/5/1 | -0.331 [-0.663, +0.000] | 0 → 0 | 0.00% → 0.00% |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 9 | 455 → 453 | -2 | 1/23/3 | -0.220 [-0.533, +0.104] | 0 → 0 | 7.69% → 7.69% |
| lt_tron_trong_rap_L | 3 | 804 → 800 | -4 | 1/6/2 | -0.163 [-0.488, +0.000] | 0 → 0 | 0.00% → 0.48% |
| lt_nhieu_loai | 5 | 584 → 583 | -1 | 3/8/4 | -0.078 [-1.149, +0.944] | 0 → 0 | 2.94% → 2.94% |
| LNK_82PCT_DENSITY_CLIFF | 42 | 2863 → 2859 | -4 | 14/94/18 | -0.053 [-0.195, +0.080] | 1 → 1 | 5.97% → 5.97% |
| lt_rap_trai_phai | 7 | 608 → 608 | 0 | 2/17/2 | -0.010 [-0.389, +0.358] | 1 → 1 | 4.00% → 4.00% |
| lt_luoi_tron | 2 | 39 → 39 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| OBLIQUE_TILTED_NON_ORTHO | 3 | 96 → 96 | 0 | 0/9/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 10.00% → 10.00% |
| DPV_OUTWARD_SIMPLIFY_SERRATION | 2 | 48 → 48 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| lt_tron_khe_1mm | 2 | 15 → 15 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| lt_xoay_cheo | 1 | 144 → 144 | 0 | 0/3/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| NEAR_W_GAP_TRAPS | 2 | 192 → 192 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| UNIFORM_HEX_PACKING | 2 | 108 → 108 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| BIMODAL_LARGE_TINY | 2 | 45 → 45 | 0 | 0/6/0 | +0.000 [+0.000, +0.000] | 0 → 0 | 0.00% → 0.00% |
| BTC | 47 | 3169 → 3169 | 0 | 21/99/21 | +0.047 [-0.431, +0.576] | 0 → 0 | 9.30% → 9.86% |
| HIGH_VERTEX_CURVED | 4 | 85 → 85 | 0 | 1/10/1 | +0.070 [-2.667, +2.878] | 0 → 0 | 14.29% → 14.29% |
| WEIRD_STAR_ORGANIC_HYBRID | 13 | 447 → 448 | 1 | 3/34/2 | +0.114 [-0.367, +0.681] | 0 → 0 | 14.29% → 14.29% |
| lt_bien_nhieu_dinh | 28 | 4696 → 4706 | 10 | 19/54/11 | +0.141 [-0.048, +0.342] | 3 → 3 | 2.78% → 2.79% |
| LONG_THIN_SLIVERS_INTERLOCK | 4 | 193 → 194 | 1 | 2/9/1 | +0.353 [+0.000, +1.060] | 0 → 0 | 5.56% → 3.45% |
| MULTI_SCALE_APOLLONIAN | 3 | 167 → 168 | 1 | 1/8/0 | +0.370 [+0.000, +1.111] | 0 → 0 | 3.85% → 0.00% |
| ANTI_SOLVER_TRAPS | 8 | 448 → 450 | 2 | 4/18/2 | +0.434 [-0.617, +1.552] | 0 → 0 | 5.88% → 5.88% |
| MICRO_FRAGMENTS | 13 | 1068 → 1076 | 8 | 12/21/6 | +0.466 [-0.141, +1.098] | 1 → 1 | 7.13% → 7.13% |
| LNK_MULTI_SCALE_CIRCLES_CONCAVE | 14 | 638 → 643 | 5 | 9/29/4 | +0.479 [-0.307, +1.334] | 0 → 0 | 8.71% → 7.74% |
| LNK_DIRECT_TRIG_HIGH_VERTEX | 11 | 406 → 409 | 3 | 5/26/2 | +0.502 [-0.257, +1.575] | 1 → 1 | 18.06% → 18.06% |
| DPV_MANY_TYPES_NFP_EXPLOSION | 31 | 1490 → 1510 | 20 | 34/45/14 | +0.810 [+0.162, +1.376] | 0 → 0 | 7.30% → 7.42% |
| DPV_NON_90_ANGLE_TRAP | 14 | 816 → 825 | 9 | 11/28/3 | +0.837 [+0.179, +1.552] | 1 → 0 | 8.71% → 8.71% |
| lt_chenh_kich_thuoc | 6 | 346 → 361 | 15 | 5/10/3 | +1.041 [-1.558, +3.888] | 2 → 1 | 20.83% → 9.09% |
| LNK_LONG_THIN_SWARM_360 | 27 | 2252 → 2282 | 30 | 40/29/12 | +1.112 [+0.356, +1.787] | 5 → 3 | 7.96% → 7.21% |
| MULTI_SCALE_CIRCLES | 4 | 162 → 167 | 5 | 5/7/0 | +2.359 [+0.000, +4.718] | 0 → 0 | 11.11% → 11.11% |

## Kết luận dùng cho team

R1 cải thiện trên LOSS260, nhưng chưa nên thay HYBRID mặc định. Mức sàn tăng ở 43 ID và giảm ở 13 ID trong LOSS260. Trên Guard64 chỉ 2 ID tăng, 7 ID giảm. Trong 9 cặp tụt ít nhất hai bộ so với H, 8 cặp có H ô tốt hơn H chính. Với disk_0088, H và R đều có 30 ở nhánh chính, H ô đạt 33 cả ba lượt, R không ghi được ô tốt hơn. CPU chính tăng từ 1 lên 2, thời gian và luật chia sẻ mốc cũng thay đổi. Chưa tách riêng nguyên nhân. Trạng thái TIMEOUT nội bộ của R cho biết bước cuối trong chuỗi chính chạm hạn, không phải 161 lần đầu ra cuối bị quá 120 s.

### Mô phỏng sau khi xem dữ liệu

[Quy tắc chọn](../selector.py) dùng R cho cặp tam giác và đa giác tám đỉnh. Các bộ chỉ có đĩa hoặc tối đa tám mảnh còn lại dùng H. Trong phần còn lại, từ 15 loại hoặc có biên ít nhất 80 đỉnh thì dùng R, các ca khác dùng H. Không đọc điểm hay ID để ra quyết định. 141 ID dùng R và 183 ID dùng H. [Danh sách](replay_choices.csv) · [Bảng mô phỏng](replay.csv)

Lấy lại kết quả đã đo của đúng một nhánh được chọn trước theo hình. So với H, dự kiến +53 bộ (LOSS +63, GUARD −10), 91/826/55, không có cặp hụt quá một bộ so với H. Vẫn có 13 ID hụt từ hai bộ ở seed thấp nhất so với mốc lịch sử. Tại 183 ID dùng H, hai vế dùng chính cùng hàng kết quả nên hòa theo định nghĩa. Quy tắc được thiết kế sau khi xem lỗi, gồm cả Guard. Đây không phải lượt đo độc lập hay bảo đảm trên đầu vào mới. Muốn đánh giá tiếp cần đóng băng quy tắc và dùng mẫu phát triển khác chưa dùng chọn quy tắc.

### Kiểm tra

Đã chạy engine.py stab01 R, toy.py, launch.py quick --send, low3pilot/watch.py stable01quick, launch.py rest --send, monitor.py stable01rest, report.py --quick, report.py và replay.py bằng python -B. Các lệnh đọc gồm Get-Content, Get-ChildItem, Get-FileHash, rg, gh api, gh run view, git status giới hạn solver/checker, kiểm kê JSON/CSV bằng Python. Kết quả trong QUICK, RESULTS, stable01quick và stable01rest. Các runner và bản mã hóa trên geo-sweeps tách khỏi repo chính. Không thay solver hoặc checker của repo chính.
