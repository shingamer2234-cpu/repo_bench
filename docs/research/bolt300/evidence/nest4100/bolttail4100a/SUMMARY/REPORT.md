# BOLT tail-reserve so với time-guard — đủ 4.100 ca

Đủ 120 artifact, 4.100 ID duy nhất, hash đầu vào khớp baseline. Seed 42; 3 CPU; budget 120 giây; checker giữ nguyên. Chỉ đọc kết quả đã chạy trên Actions, không chạy solver trên máy cá nhân.

## Tổng và từng tập

| Tập | Ca | Hợp lệ | Bộ cũ | Bộ mới | Δ bộ | Phủ cũ | Phủ mới | Δ điểm % | Tăng / hòa / giảm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ALL | 4100 | 4100 | 92490 | 92539 | +49 | 69.96689% | 69.96443% | -0.00247 | 246 / 3630 / 224 |
| BoundStress-1000 | 1000 | 1000 | 37977 | 38034 | +57 | 77.98959% | 78.05415% | +0.06456 | 65 / 899 / 36 |
| Syn-Adv-2000 | 2000 | 2000 | 34862 | 34875 | +13 | 62.04452% | 62.04665% | +0.00213 | 140 / 1732 / 128 |
| Syn-Disk-100 | 100 | 100 | 1971 | 1970 | -1 | 81.44032% | 81.39389% | -0.04643 | 3 / 93 / 4 |
| Syn-Morph-1000 | 1000 | 1000 | 17680 | 17660 | -20 | 76.64160% | 76.56730% | -0.07430 | 38 / 906 / 56 |

Wall trung bình cũ 103.5442s → mới 103.2838s; wall lớn nhất mới 113.6931s. Timeout 0; crash 0; khe cận dưới nhỏ nhất 1.000200 mm.

Tổng ứng viên khi ghép 4.100 ca tail-reserve với 1.000 BTC time-guard đã có (không phải lượt BTC tail-reserve): 5100/5100 hợp lệ, 111775 bộ, phủ 72.52388333%. Đây là tổng ứng viên, chưa cập nhật Docs hoặc repo số liệu.

## Các ca giảm nhiều bộ nhất

| ID | Nhóm | Cũ | Mới | Δ | Phủ cũ | Phủ mới |
|---|---|---:|---:|---:|---:|---:|
| adv_strip_0980 | LNK_LONG_THIN_SWARM_360 | 18 | 15 | -3 | 82.727% | 68.939% |
| morph_0497 | MICRO_FRAGMENTS | 42 | 39 | -3 | 85.918% | 79.781% |
| adv_strip_0811 | LNK_LONG_THIN_SWARM_360 | 19 | 17 | -2 | 82.153% | 73.505% |
| adv_nfp_0405 | DPV_OUTWARD_SIMPLIFY_SERRATION | 16 | 14 | -2 | 64.724% | 56.633% |
| adv_nfp_0661 | DPV_POLYLABEL_THIN_CAVITY_TRAP | 24 | 22 | -2 | 52.153% | 47.807% |
| lt_tron_trong_rap_L_053 | lt_tron_trong_rap_L | 40 | 38 | -2 | 78.347% | 74.429% |
| lt_tron_trong_rap_L_013 | lt_tron_trong_rap_L | 43 | 41 | -2 | 76.361% | 72.809% |
| lt_tron_trong_rap_L_008 | lt_tron_trong_rap_L | 66 | 64 | -2 | 75.555% | 73.265% |
| lt_nhieu_loai_048 | lt_nhieu_loai | 110 | 108 | -2 | 76.598% | 75.206% |
| lt_tron_trong_rap_L_046 | lt_tron_trong_rap_L | 129 | 127 | -2 | 74.291% | 73.139% |
| adv_nfp_0400 | DPV_OUTWARD_SIMPLIFY_SERRATION | 6 | 5 | -1 | 71.148% | 59.290% |
| adv_nfp_0458 | DPV_OUTWARD_SIMPLIFY_SERRATION | 6 | 5 | -1 | 70.486% | 58.738% |
| adv_nfp_0298 | DPV_OUTWARD_SIMPLIFY_SERRATION | 6 | 5 | -1 | 66.718% | 55.598% |
| adv_strip_0398 | LNK_DIRECT_TRIG_HIGH_VERTEX | 6 | 5 | -1 | 65.875% | 54.896% |
| adv_nfp_0312 | DPV_OUTWARD_SIMPLIFY_SERRATION | 7 | 6 | -1 | 72.327% | 61.994% |

## Cách diễn giải

Baseline là lượt boltguard4100a hoàn chỉnh (92.490 bộ). Cùng đúng 4.100 ID/hash, seed 42, CPU, budget, checker, phân shard và thứ tự ca; lượt mới chỉ dùng patch tail-reserve đã qua smoke. Đầu vào có hình tròn cấp solver chính 104s để chừa tail trước mốc 110s; 2B và hạn cuối giữ nguyên. Hai lượt chạy ở hai thời điểm/runner khác nhau, không phải phép đo nhiều seed hoặc A/A thuần. Không lấy best-of giữa hai lượt. Trạng thái bị ngắt của một nhánh con không đồng nghĩa toàn lượt timeout; timeout tính theo verdict cuối và wall.

Không cập nhật Docs, số liệu công bố hoặc solver mặc định. Báo anh Khánh trước mọi thay thế. Dữ liệu chi tiết: rows.jsonl, comparison.csv, groups_comparison.csv, worst30.json.

## Đối chiếu nhánh và các ca cần chú ý

- `lt_nhieu_loai_064`: 144 → 150; tail nhận nghiệm từ 144 lên 150, tốn 2,429 giây; wall cả lượt 109,1407 giây.
- `lt_nhieu_loai_090`: 67 → 71; baseline mới 68, tail nâng lên 71 trong 1,774 giây; wall 104,7021 giây.
- `adv_strip_0980`: 18 → 15 (phủ 82,727% → 68,939%). Ca này vẫn dùng main_budget=120, không áp dụng cắt main 104. Nhánh ô lặp cũ ghi checkpoint 15 rồi 18; mới chỉ ghi 15. Log đã lưu chưa đủ để quy nguyên nhân sâu hơn cho scheduler/runner.
- `morph_0497`: 42 → 39. Nhánh ô lặp cũ đạt 42, mới chỉ 37; main cũng giảm 40 → 39. Tail chạy nhưng không cải thiện. Sụt cả hai nhánh, không phải checker loại nghiệm hay toàn lượt timeout.
- `adv_nfp_0405`: 16 → 14. Main vẫn đạt 14 như cũ, nhánh ô lặp mới bị cắt tại hạn và chỉ giữ 14 thay vì 16. Đây là cắt nhánh con, output cuối hợp lệ.
- `lt_nhieu_loai_048`: 110 → 108. Main mới đã thấp hơn trước tail; tail không nâng được, nhánh ô lặp cùng 103. Việc dành thêm thời gian cuối có đánh đổi thời gian tìm kiếm chính; một lượt khác runner chưa tách riêng được phần đánh đổi với nhiễu.

Phân bố Δ bộ: `{-3: 2, -2: 8, -1: 214, 0: 3630, 1: 229, 2: 13, 4: 2, 6: 1, 16: 1}`. Tổng bộ tăng ở các ca thắng: 285; tổng bộ mất ở các ca thua: 236. Không ghép best-of.

### Theo tuyến cấp thời gian

| Main budget | Số ca | Δ bộ | Tail được nhận ở lượt mới |
|---|---:|---:|---:|
| 104s | 2345 | +43 | 144 |
| 120s | 1755 | +6 | 0 |

### Tất cả family

| Family | Ca | Δ bộ | Δ phủ (điểm %) |
|---|---:|---:|---:|
| ANTI_SOLVER_TRAPS | 125 | -5 | -0.15417 |
| BIMODAL_LARGE_TINY | 20 | +1 | +0.16313 |
| CONCAVE_HOST_GUEST | 125 | -3 | -0.03499 |
| DPV_MANY_TYPES_NFP_EXPLOSION | 250 | -9 | -0.12730 |
| DPV_NON_90_ANGLE_TRAP | 250 | -4 | -0.06510 |
| DPV_OUTWARD_SIMPLIFY_SERRATION | 250 | -2 | -0.09402 |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 250 | +4 | +0.06005 |
| HIGH_VERTEX_CURVED | 125 | -2 | -0.11112 |
| LNK_82PCT_DENSITY_CLIFF | 250 | +11 | +0.08444 |
| LNK_DIRECT_TRIG_HIGH_VERTEX | 250 | +8 | +0.15076 |
| LNK_LONG_THIN_SWARM_360 | 250 | +4 | +0.02110 |
| LNK_MULTI_SCALE_CIRCLES_CONCAVE | 250 | +1 | -0.01286 |
| LONG_THIN_SLIVERS_INTERLOCK | 125 | -2 | -0.08383 |
| MICRO_FRAGMENTS | 125 | -4 | -0.09948 |
| MICRO_SWARM_HIGH_QTY | 20 | -1 | -0.09778 |
| MULTI_SCALE_APOLLONIAN | 20 | -1 | -0.25556 |
| MULTI_SCALE_CIRCLES | 125 | -4 | -0.16307 |
| NEAR_W_GAP_TRAPS | 20 | -1 | -0.28642 |
| OBLIQUE_TILTED_NON_ORTHO | 125 | +0 | +0.05507 |
| UNIFORM_HEX_PACKING | 20 | +1 | +0.24450 |
| WEIRD_STAR_ORGANIC_HYBRID | 125 | +0 | -0.00286 |
| lt_bien_nhieu_dinh | 100 | +18 | +0.27521 |
| lt_chenh_kich_thuoc | 100 | +9 | +0.16689 |
| lt_dinh_thang_hang | 100 | +2 | +0.01564 |
| lt_luoi_tron | 100 | -1 | -0.04566 |
| lt_nhieu_loai | 100 | +25 | +0.15729 |
| lt_rang_long | 100 | +0 | -0.03045 |
| lt_rap_trai_phai | 100 | +4 | +0.08200 |
| lt_tron_khe_1mm | 100 | +0 | +0.00000 |
| lt_tron_trong_rap_L | 100 | +0 | +0.02468 |
| lt_xoay_cheo | 100 | +0 | +0.00000 |

Kết luận: đã khôi phục đúng hai ca mục tiêu, tăng tổng bộ nhưng phủ trung bình toàn tập gần như ngang và giảm nhẹ. Chưa có bằng chứng thắng ổn định trên mọi nhóm; chưa thay mặc định hay cập nhật Docs.
