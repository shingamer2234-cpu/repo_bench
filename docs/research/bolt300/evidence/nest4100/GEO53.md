# GEO53 • Ba hướng hình học cho G2

Đợt 1, 120 ca (`geo53_report/GEO53.pdf`) · Đợt 2, 76 ca có đĩa (`geo53_disks/GEO53.pdf`)

## Kết luận kỹ thuật

- Đợt 1, C tăng 295 bộ trên 360 cặp, thêm 3,127 điểm phần trăm độ phủ trung bình. CI 95% [0,861, 6,055]. Trong đó 234 bộ đến từ bốn ca xoay chéo. Khi bỏ nhóm đó, còn +61 bộ và +0,424 điểm [0,108, 0,831]. Trên 86 ca ngoài MIN và ngoài nhóm xoay chéo, chỉ +0,152 điểm [−0,074, 0,437].
- C cải thiện trực tiếp 304 bộ trên nghiệm của chính nó. Sự khác biệt so với +295 đến từ chạy G2 độc lập có dao động. C thua G2 ở 21/360 cặp, dù từng nhánh chỉ nhận nghiệm mới khi tăng bộ so với nghiệm trong cùng tiến trình.
- A dựng dải riêng theo loại, thử góc theo cạnh và giải quy hoạch động đủ số lượng. B dùng các sự kiện tiếp xúc, xếp cặp ngược chiều, lấp dải dư và lấy mẫu biên cấm theo độ lệch. Đây là phép xấp xỉ theo lát cắt, không dựng đầy đủ mọi đa giác NFP. B dùng chung bộ chọn dải với A trên ca tổng quát. C chạy A, B và thử dịch chuỗi tiếp xúc trên dải n+1. Trong 81 lượt đợt đầu và 29 lượt bổ sung có log chain_moves, chưa có lượt nào tăng trực tiếp nhờ dịch chuỗi. Ưu tiên giữ A và B, kiểm riêng chi phí nén chuỗi trước khi dùng.
- Đợt đầu bỏ qua bước mới nếu có đĩa. Do đó chạy bổ sung toàn bộ 76 ca có đĩa, dùng đa giác ngoại tiếp 32 cạnh khi dựng dải, thêm tiếp xúc đĩa chính xác cho ca thuần đĩa ở B/C. Chấm trên đĩa gốc. B và C bằng số bộ ở cả 228 cặp, +55 bộ, +0,740 điểm [0,112, 1,589]. Trong đó 48 bộ đến từ MIN. B nhanh hơn C 1,378 giây/lượt trung bình.
- Mốc lịch sử Minh ở lt_rang_long_068 là 50, B và C đạt 53 cả ba seed. Không chạy lại Minh hoặc Vinh. Mẫu thiên về ca khó, không kết luận thắng toàn bộ dữ liệu.

## Ghép theo hình dạng để tham khảo

Mỗi đầu vào chỉ xuất hiện ở một đợt trong bảng này. Dùng 44 ca thuần đa giác đợt 1 và 76 ca có đĩa đợt 2. Không cộng mức tăng của hai đợt. Đây là phân tích sau thí nghiệm với hai giao thức khác nhau, chưa phải lượt xác nhận một bản solver tích hợp duy nhất.

| Mẫu | Ca | Bản | Bộ qua 3 seed | Phủ (%) | Δ điểm % | CI 95% Δ | Giây TB |
|---|---:|---|---:|---:|---:|---|---:|
|Toàn mẫu|120|G2|7447|66.409|+0.000|[+0.000, +0.000]|64.92|
|Toàn mẫu|120|A|7720|69.583|+3.174|[+0.883, +6.138]|65.58|
|Toàn mẫu|120|B|7785|69.905|+3.496|[+1.155, +6.455]|65.73|
|Toàn mẫu|120|C|7797|69.936|+3.527|[+1.183, +6.473]|68.55|
|Bỏ nhóm xoay chéo|116|G2|7387|68.329|+0.000|[+0.000, +0.000]|66.15|
|Bỏ nhóm xoay chéo|116|A|7426|68.802|+0.473|[+0.058, +1.026]|66.84|
|Bỏ nhóm xoay chéo|116|B|7491|69.134|+0.806|[+0.293, +1.432]|66.99|
|Bỏ nhóm xoay chéo|116|C|7503|69.167|+0.838|[+0.320, +1.471]|69.90|
|Ngoài MIN và xoay chéo|86|G2|5667|70.726|+0.000|[+0.000, +0.000]|66.68|
|Ngoài MIN và xoay chéo|86|A|5679|70.783|+0.057|[-0.054, +0.208]|67.29|
|Ngoài MIN và xoay chéo|86|B|5681|70.815|+0.090|[-0.056, +0.266]|67.57|
|Ngoài MIN và xoay chéo|86|C|5687|70.839|+0.113|[-0.043, +0.298]|70.80|

## Cách đọc và tái kiểm

- Đầu vào lấy từ danh sách đã duyệt 4.010 ca, không lấy locked. Mỗi nhóm chọn ca có độ phủ G2 gốc thấp nhất, hòa thì lấy mã đầu tiên. Chọn thêm 2–3 ca còn lại mỗi nhóm với RNG 53001. Đây là mẫu phân tầng theo nhóm, không đại diện theo tần suất. Các khoảng tin cậy dùng bootstrap 10.000 lần theo ID ca, giữ chung 3 seed. Không điều chỉnh chọn mẫu hay tương quan theo họ.
- Mỗi đợt chạy 6 repo geo-sweeps × 20 job. Gói gửi lên được mã hóa. 3 CPU, seed 42/43/44, 120 giây/bản. Đợt đầu, mỗi ca chạy độc lập đủ bốn tiến trình mỗi seed, thay thứ tự. Đợt sau dùng một tiền tố G2 mỗi ca và seed, lưu thêm dải n+1 nếu có, các nhánh khởi động riêng từ cùng đầu ra. Mỗi nhánh cộng thời gian tiền tố vào giới hạn 120 giây. Đợt sau không tính là 912 lần chạy G2 độc lập.
- Checker SHA-256 532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b. Khe kiểm độc lập ≥1,0001 mm. Đợt 1 có 1.440/1.440 kết quả hợp lệ, đợt 2 có 912/912, không timeout solver. Không đổi solver mặc định. Mã A/B/C trong experiments/geo53 ở worktree wt_g2_team, bản chạy và hash trong hai thư mục freeze. Dùng cùng manifest G2 của repo. Các tệp trong ZIP phục vụ kiểm toán, cần kho nguồn, dữ liệu cho phép và cấu hình Actions sẵn có để thực thi.
- Mỗi thư mục kết quả gồm actions.csv (liên kết job), cases.csv (số bộ từng seed), summary.csv (CI, thời gian và tách nhóm), matched.csv (cặp chi tiết), rows.jsonl (log nhánh), GEO53.pdf (sơ đồ từng ca tăng trực tiếp).
- Lệnh chính trong nest4100 dùng python -B với geo53_send.py --send, watch_nb.py geo53v1, geo53_circle.py --send, watch_nb.py geo53disk1. Chỉ dùng --send khi chủ ý chạy mới với tag khác. geo53_fetch.py tải lại gói chậm. Đối soát và lập báo cáo bằng geo53_eval.py, geo53_checkdisks.py, geo53_pdf.py, geo53_diskpdf.py, geo53_release.py. Kiểm tra cục bộ gồm cú pháp, hình tổng hợp, ca răng lồng, xoay chéo và đĩa sát khổ. Không chạy benchmark trên máy cá nhân.
