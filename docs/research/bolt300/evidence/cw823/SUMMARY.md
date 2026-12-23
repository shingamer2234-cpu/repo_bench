# W so với C trên BTC790 và REF33

Cùng runner và 3 CPU cho từng cặp, giới hạn 120 giây mỗi bản, seed 42/43/44. Giữ nguyên C và W của multiwj, ngưỡng thoát sớm 1%. 33 ca tham chiếu thuộc BTC790 và được chạy lại riêng. Không cộng hai bảng.

## BTC790

| Seed | C | W | Δ bộ | Thắng/hòa/thua | C giây TB | W giây TB |
|---|---:|---:|---:|---|---:|---:|
| 42 | 14782 | 14828 | +46 | 62/712/16 | 68.28 | 68.31 |
| 43 | 14793 | 14832 | +39 | 59/712/19 | 68.62 | 68.36 |
| 44 | 14803 | 14826 | +23 | 49/715/26 | 68.46 | 67.79 |
| Tổng | 44378 | 44486 | +108 | 170/2139/61 | 68.45 | 68.15 |

Δ +0.243%, CI 95% tổng Δ [77.0, 140.0]. Tổng 3 seed theo ca tăng/hòa/giảm 135/608/47. Δ từng lượt từ -2 tới +1.
Sau C2 chênh +179 bộ. Phần sau C2 thêm 104 bộ cho C và 33 cho W. C3 chạy 479/464 lượt tương ứng.
W chênh TB -0.300s, trên các ca hòa +1.194s. Max C/W 104.461/104.271s. W dùng khối ghép ở 1982 lượt.

## REF33 độc lập

| Seed | C | W | Δ bộ | Thắng/hòa/thua | C giây TB | W giây TB |
|---|---:|---:|---:|---|---:|---:|
| 42 | 687 | 688 | +1 | 3/28/2 | 73.09 | 69.27 |
| 43 | 688 | 690 | +2 | 2/31/0 | 71.35 | 67.47 |
| 44 | 684 | 686 | +2 | 2/31/0 | 72.81 | 71.52 |
| Tổng | 2059 | 2064 | +5 | 7/90/2 | 72.42 | 69.42 |

Δ +0.243%, CI 95% tổng Δ [0.0, 10.0]. Tổng 3 seed theo ca tăng/hòa/giảm 6/26/1. Δ từng lượt từ -1 tới +1.
Sau C2 chênh +13 bộ. Phần sau C2 thêm 10 bộ cho C và 2 cho W. C3 chạy 29/22 lượt tương ứng.
W chênh TB -2.997s, trên các ca hòa -0.520s. Max C/W 103.374/103.334s. W dùng khối ghép ở 93 lượt.

## BTC ngoài confirm150

| Seed | C | W | Δ bộ | Thắng/hòa/thua | C giây TB | W giây TB |
|---|---:|---:|---:|---|---:|---:|
| 42 | 12038 | 12074 | +36 | 50/576/14 | 68.54 | 68.32 |
| 43 | 12050 | 12084 | +34 | 50/575/15 | 68.68 | 68.18 |
| 44 | 12061 | 12077 | +16 | 39/578/23 | 68.32 | 67.56 |
| Tổng | 36149 | 36235 | +86 | 139/1729/52 | 68.51 | 68.02 |

Δ +0.238%, CI 95% tổng Δ [57.0, 115.0]. Tổng 3 seed theo ca tăng/hòa/giảm 110/490/40. Δ từng lượt từ -2 tới +1.
Sau C2 chênh +149 bộ. Phần sau C2 thêm 94 bộ cho C và 31 cho W. C3 chạy 390/369 lượt tương ứng.
W chênh TB -0.490s, trên các ca hòa +0.958s. Max C/W 104.461/104.178s. W dùng khối ghép ở 1604 lượt.

## Cùng 33 ID trong lượt BTC

| Seed | C | W | Δ bộ | Thắng/hòa/thua | C giây TB | W giây TB |
|---|---:|---:|---:|---|---:|---:|
| 42 | 686 | 690 | +4 | 5/27/1 | 72.75 | 70.28 |
| 43 | 687 | 690 | +3 | 3/30/0 | 67.74 | 63.91 |
| 44 | 687 | 690 | +3 | 4/28/1 | 74.04 | 65.10 |
| Tổng | 2060 | 2070 | +10 | 12/85/2 | 71.51 | 66.43 |

Δ +0.485%, CI 95% tổng Δ [2.0, 18.0]. Tổng 3 seed theo ca tăng/hòa/giảm 9/22/2. Δ từng lượt từ -1 tới +1.
Sau C2 chênh +16 bộ. Phần sau C2 thêm 7 bộ cho C và 1 cho W. C3 chạy 27/15 lượt tương ứng.
W chênh TB -5.082s, trên các ca hòa -1.011s. Max C/W 103.337/103.152s. W dùng khối ghép ở 93 lượt.

## Kiểm tra và giới hạn

4.938/4.938 hợp lệ, không crash hoặc quá giờ. Cận dưới margin nhỏ nhất 1.003975 mm. CI bootstrap ghép cặp theo ID, giữ 3 seed cùng cụm, 10.000 lần seed 0. Các nhóm có giao nhau. BTC ngoài confirm150 có thể đã dùng trong các thử nghiệm trước. Mỗi bản chạy C1 độc lập nên vẫn có dao động theo máy và luồng.

- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49821620722)
- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/49821617105)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49821620919)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49821619560)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49821617656)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49821617922)

SHA-256 rows.jsonl · 2ed9a91410b99dc38a173e20bab3a1ef5e79c88f23f579652f694f5dc57aeed0

btc790 · W thua từ 2 seed ở 4 ca, thua cả 3 ở 0 ca. Thắng từ 2 seed ở 25 ca. Các ca thua lặp lại gồm set_000081, set_000104, set_000123, set_000543.

Tổng Δ ở nhóm có dùng khối ghép +111 bộ, nhóm còn lại -3 bộ. Lý do chọn khối cuối ở W theo log {'compress_improved': 1955, 'not_eligible': 387, 'compress_regressed': 12, 'compress_failed:y_bounds_exceeded': 15, 'cold_fallback:compose_none': 1}.

ref33 · W thua từ 2 seed ở 0 ca, thua cả 3 ở 0 ca. Thắng từ 2 seed ở 1 ca. Các ca thua lặp lại gồm không có.

Tổng Δ ở nhóm có dùng khối ghép +5 bộ, nhóm còn lại +0 bộ. Lý do chọn khối cuối ở W theo log {'compress_improved': 91, 'not_eligible': 6, 'compress_failed:y_bounds_exceeded': 2}.
## Kết luận

Ưu tiên W trên BTC790. W tăng 108 bộ (+0,243%) trên ba seed và nhanh hơn trung bình 0,30 giây. Trong đó 86 bộ đến từ 640 ca ngoài confirm150. Ngay sau C2 đã hơn 179 bộ, các bước tiếp theo giúp C lấy lại 71 bộ tương đối. Trên REF33 riêng, cả ba seed tăng nhưng CI chứa 0. Lượt BTC trên cùng 33 ID được thêm 10 bộ, cho thấy biên độ dao động khi chạy lại.

## Nhật ký

Trong triage_1216, đã kiểm tra metadata bằng git show, git ls-tree, rg, Get-Content, Select-String, python -c và python pre.py. Chạy python prep_cw.py, seal_cw.py, send_cw.py, runs_cw.py, monitor_cw.py và analyze_cw.py. Kiểm tra git status cho solver và checker. Thư mục cw823 chứa runner, frozen, cases, plan, hashes, runs, workflow theo tài khoản, raw, rows, pairs và báo cáo. 6 commit lên nhánh bench/cw823-1216 chỉ chứa workflow và gói mã hóa. Kết quả tải từ 480 job được kiểm tra theo ID, thứ tự, seed, repo, run và mã băm, thêm cohort và job_index vào từng dòng. Mỗi tài khoản phụ trách một seed, mỗi seed chạy trên hai tài khoản. So sánh C và W trong từng cặp cùng máy. Chênh lệch giữa seed có thể gồm chênh lệch giữa các máy.
