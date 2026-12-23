# C sửa timeout và ghép mảnh khác loại · 18/12/2026

Giữ C sửa timeout làm ứng viên nghiên cứu. Chưa đổi mặc định. 11 lượt tăng trên 306 cặp, 295 hòa, không thua. Tổng 7.657 → 7.677 bộ (+0,261%), độ phủ trung bình tăng 0,139 điểm phần trăm. Đây là hai tập chẩn đoán, không ngoại suy cho 4.100 ca.

| Tập | Bộ C → C sửa | Thắng / hòa / thua | Độ phủ trung bình | Δ điểm % [CI 95%] | Wall TB (s) |
|---|---:|---:|---:|---:|---:|
| DEV40 | 2.408 → 2.422 | 5 / 115 / 0 | 62,72979 → 62,96511% | +0,23533 [0, 0,59542] | 67,513 → 69,399 |
| GUARD62 | 5.249 → 5.255 | 6 / 180 / 0 | 74,25697 → 74,33397% | +0,07699 [0, 0,17966] | 68,976 → 72,106 |

Bootstrap 10.000 lần theo ca, giữ chung ba seed (RNG 53042). Hai khoảng đều chứa 0. Chênh lệch tính trước khi làm tròn. Mỗi cặp dùng cùng nghiệm C trên cùng runner 3 CPU, tính cả thời gian C trong 120 s. C sửa thử xếp tiếp hoặc dựng lại, chỉ ghi nếu tăng và qua kiểm tra. Do dùng chung nghiệm, hòa nhiều là dự kiến. Đây là phép đo phần bổ sung so với C hiện tại, không tách riêng tác động của việc sửa lỗi so với bản từng timeout.

## Các ca tăng

| Ca | Δ seed 42 / 43 / 44 | Tổng |
|---|---:|---:|
| DEV lt_dinh_thang_hang_086 | 4 / 4 / 4 | 12 |
| DEV adv_nfp_0309 | 1 / 0 / 1 | 2 |
| GUARD lt_dinh_thang_hang_095 | 1 / 1 / 1 | 3 |
| GUARD lt_rang_long_085 | 0 / 1 / 1 | 2 |
| GUARD adv_strip_0379 | 1 / 0 / 0 | 1 |

17/20 bộ tăng ở các lượt không sinh cụm khác loại. Còn 3 bộ ở lượt có cụm nhưng log không xác nhận cụm được dùng. Hai ca đỉnh thẳng hàng chiếm 75% mức tăng.

## Thử ghép tiếp trên DEV40

mixed_rows tạo cụm theo tiếp xúc biên, xét hàng ngang/dọc và tối ưu số hàng nguyên theo nhu cầu từng loại. Phát lại đúng SHA của 120 nghiệm C sửa và trừ thời gian đã dùng. Runner mới chỉ chạy bước cuối. 114 lượt có hàng ứng viên, 90 có cụm ghép, 6 bỏ qua do điều kiện kích thước ở lt_luoi_tron_067 và lt_xoay_cheo_002. Không lỗi, không ứng viên bị checker bác, 120/120 hòa, thêm trung bình 1,621 s, tối đa cộng dồn 109,2421 s. Không đưa bước này sang GUARD62. Một hạn chế là mỗi hàng lặp cùng một cụm và bỏ dư cuối hàng. Nên thử lấp đoạn dư bằng loại khác trước khi tăng số cụm.

## Kiểm chứng và tệp

- geo-sweeps 6 tài khoản, 20 job/tài khoản mỗi đợt. DEV và GUARD chạy tuần tự trong từng repo. 102 SHA input riêng biệt. 612/612 kết quả chính và 120/120 phát lại qua checker gốc và margin ≥ 1,0001 mm. C sửa thấp nhất 1,0002 mm, lâu nhất 105,3164 s. Không đọc locked.
- Lệnh chính từ nest4100 dùng python -B với ../pre.py, het_cloud.py, het_resume.py, het_eval.py DEV40 GUARD62, het_replay.py --send, het_final.py và het_pack.py. Đọc trạng thái qua gh api, kiểm SHA, đối chiếu JSONL và CSV bằng Python, Get-Content, Get-ChildItem và Select-String.
- Mã thử mới ở wt_g2_team/experiments/scoutabc/mixed_rows.py. Bản hetero_safe.py giữ SHA aedbb1eddb60f06fafd23c6950a8d608b07be645604099ef2bdeb9692ab6613d. Sáu script het_*.py điều phối, kiểm và đóng gói. Log het_send.log, het_collect.log, hetmix.log. Thư mục hetfixv1, hetd1, hetg1, hetmixv1 và hai bản đóng băng hetd1_freeze, hetg1_freeze giữ dữ liệu chạy.
- HET_FIX chứa báo cáo, JSONL, bảng cặp, ca, tổng hợp và liên kết Actions theo từng tập. HET_FIX_private.zip kèm mã thí nghiệm và manifest, cần workspace gốc để chạy lại. Không thay đổi solver hoặc checker.
