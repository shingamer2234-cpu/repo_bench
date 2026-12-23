# Ghép hàng khác loại và lồng biên

Baseline C sửa timeout. DEV40 2.422 → 2.422, GUARD62 5.255 → 5.261. 6 thắng, 300 hòa, 0 thua. Tăng 0,04464 điểm phần trăm độ phủ trung bình. CI 95% [0, 0,12541] bootstrap 10.000 lần theo ca, giữ chung 3 seed. Chưa đủ bằng chứng tăng rộng.

- lt_rang_long_085 tăng 23 → 24 (+3,687 điểm) cả ba seed, dùng 1 hàng hỗn hợp và 3 cặp hàng lồng biên.
- lt_dinh_thang_hang_095 tăng 111 → 112 (+0,866 điểm) cả ba seed, dùng 9 hàng hỗn hợp, 2 hàng đơn.
- Không có nghiệm thắng dùng mẫu được gắn nhãn lấp đuôi. Đây là kết quả phối hợp, chưa cô lập đóng góp từng thành phần. 297 lượt có gọi tối ưu nguyên. 9 lượt của lt_xoay_cheo_002, 077, 085 giữ nguyên nghiệm mà không gọi tối ưu nguyên.
- MIN31.csv so trung vị ba seed 42/43/44 với một lượt Minh lịch sử cùng SHA input, khác đợt chạy. Kiểm tra 31/31 bản Minh hợp lệ và qua margin. Mình thắng 9, hòa 9, thua 13, trong đó 7 ca thua cả ba seed. Không suy rộng cho 4.100 ca. Cột gap dương là Minh dẫn theo điểm phần trăm. Tất cả 31 thuộc DEV40, nhánh mới không đổi thứ hạng.

## Cách đo và kiểm tra

6 repo geo-sweeps, 20 job mỗi repo, 120/120 thành công. 306 nghiệm C đã lưu được đối chiếu SHA, chạy thêm trên runner 3 CPU mới với ngân sách còn lại sau khi trừ thời gian C. Không chạy lại từ đầu. Chỉ nhận nghiệm tăng qua checker và margin. 306/306 hợp lệ, margin nhỏ nhất 1,0002 mm, thêm trung bình 1,939 s, tối đa cộng dồn 112,8464 s. Không đọc locked hay sửa mặc định.

Mã mới wt_g2_team/experiments/scoutabc/weave.py. Từ nest4100 chạy python -B với ../pre.py, weave_cloud.py --send, weave_min.py, weave_eval.py và weave_stats.py. Kiểm cú pháp bằng ast.parse, kiểm log và trạng thái bằng Get-Content, Get-ChildItem, Select-String, gh api và đối chiếu SHA/CSV bằng Python. Tệp weave.log và weavev1/ lưu trạng thái, mã đóng băng, kế hoạch và kết quả tải lại. WEAVE/ chứa báo cáo, MIN31.csv, actions.csv, rows.jsonl, pairs.csv và summary.csv. WEAVE_private.zip chứa kết quả và mã thử, cần workspace gốc để chạy lại.
