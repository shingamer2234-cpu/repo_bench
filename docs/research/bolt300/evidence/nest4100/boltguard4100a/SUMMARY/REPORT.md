# BOLT time-guard — đối chiếu đủ 4.100 ca

Đủ 120 artifact, 4.100 ID duy nhất, hash đầu vào khớp baseline. Seed 42; 3 CPU; budget 120 giây; checker giữ nguyên. Chỉ đọc kết quả đã chạy trên Actions, không chạy solver trên máy cá nhân.

## Tổng và từng tập

| Tập | Ca | Hợp lệ | Bộ cũ | Bộ mới | Δ bộ | Phủ cũ | Phủ mới | Δ điểm % | Tăng / hòa / giảm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ALL | 4100 | 4100 | 92550 | 92490 | -60 | 70.01895% | 69.96689% | -0.05205 | 207 / 3629 / 264 |
| BoundStress-1000 | 1000 | 1000 | 37978 | 37977 | -1 | 77.98375% | 77.98959% | +0.00584 | 57 / 890 / 53 |
| Syn-Adv-2000 | 2000 | 2000 | 34920 | 34862 | -58 | 62.13966% | 62.04452% | -0.09514 | 99 / 1744 / 157 |
| Syn-Disk-100 | 100 | 100 | 1969 | 1971 | +2 | 81.28284% | 81.44032% | +0.15748 | 5 / 92 / 3 |
| Syn-Morph-1000 | 1000 | 1000 | 17683 | 17680 | -3 | 76.68634% | 76.64160% | -0.04473 | 46 / 903 / 51 |

Wall trung bình cũ 108.2098s → mới 103.5442s; wall lớn nhất mới 113.4434s. Timeout 0; crash 0; khe cận dưới nhỏ nhất 1.000200 mm.

Ghép với 1.000 BTC time-guard đã có: 5100/5100 hợp lệ, 111726 bộ, phủ 72.52586714%. Đây là tổng ứng viên, chưa cập nhật Docs hoặc repo số liệu.

## Các ca giảm nhiều bộ nhất

| ID | Nhóm | Cũ | Mới | Δ | Phủ cũ | Phủ mới |
|---|---|---:|---:|---:|---:|---:|
| lt_nhieu_loai_064 | lt_nhieu_loai | 150 | 144 | -6 | 82.478% | 79.179% |
| lt_nhieu_loai_090 | lt_nhieu_loai | 71 | 67 | -4 | 82.394% | 77.752% |
| lt_tron_trong_rap_L_023 | lt_tron_trong_rap_L | 98 | 95 | -3 | 78.103% | 75.712% |
| adv_strip_0485 | LNK_DIRECT_TRIG_HIGH_VERTEX | 14 | 12 | -2 | 68.059% | 58.336% |
| adv_strip_0379 | LNK_DIRECT_TRIG_HIGH_VERTEX | 15 | 13 | -2 | 65.238% | 56.540% |
| adv_strip_0898 | LNK_LONG_THIN_SWARM_360 | 39 | 37 | -2 | 85.184% | 80.816% |
| morph_0340 | CONCAVE_HOST_GUEST | 39 | 37 | -2 | 79.252% | 75.188% |
| lt_chenh_kich_thuoc_047 | lt_chenh_kich_thuoc | 30 | 28 | -2 | 57.420% | 53.592% |
| lt_bien_nhieu_dinh_045 | lt_bien_nhieu_dinh | 55 | 53 | -2 | 77.125% | 74.320% |
| lt_tron_trong_rap_L_064 | lt_tron_trong_rap_L | 61 | 59 | -2 | 71.416% | 69.075% |
| lt_nhieu_loai_038 | lt_nhieu_loai | 74 | 72 | -2 | 82.677% | 80.442% |
| lt_tron_trong_rap_L_073 | lt_tron_trong_rap_L | 203 | 201 | -2 | 79.117% | 78.338% |
| morph_0105 | HIGH_VERTEX_CURVED | 7 | 6 | -1 | 85.006% | 72.862% |
| adv_nfp_0346 | DPV_OUTWARD_SIMPLIFY_SERRATION | 6 | 5 | -1 | 72.322% | 60.268% |
| adv_nfp_0332 | DPV_OUTWARD_SIMPLIFY_SERRATION | 6 | 5 | -1 | 67.824% | 56.520% |

## Cách diễn giải

Baseline là 4.010 ca V1 lịch sử cùng 90 ca time-guard từ đợt bù. Lượt mới dùng time-guard thống nhất trên cả 4.100 ca; vì vậy chênh lệch gồm tác động lịch dừng và biến thiên giữa các lần chạy. Đây không phải nhiều seed hay phép đo A/A thuần trên toàn tập. Không lấy best-of giữa hai lượt. Trạng thái bị ngắt của một nhánh con không đồng nghĩa toàn lượt timeout; timeout tính theo verdict cuối và wall.

Chưa cập nhật Docs hoặc số liệu đang công bố. Báo anh Khánh trước khi thay thế. Dữ liệu chi tiết: rows.jsonl, comparison.csv, groups_comparison.csv, worst30.json.
