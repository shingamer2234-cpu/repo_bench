# Dữ liệu cho proposal và nghiên cứu tiếp

[Đọc kết luận](../../docs/reports/M1.md) · [Xem bản thảo](../../docs/PROPOSAL_DRAFT.md) · [Mã và cách chạy](../../experiments/m1/README.md)

Mỗi dòng là một lượt đo. Cùng tệp, nhóm, ca và seed là một phép so ghép cặp. Các tệp CSV giữ chỉ số từ rows gốc, bỏ lệnh máy, log và hình học đầu ra. [Manifest](manifest.json) ghi hash của CSV, hash của rows gốc để đối chiếu khi còn bản lưu, mã đã chạy và liên kết Actions. Các gói tạm trên Actions có thể hết hạn.

| Tệp | Phạm vi | Đối chứng và phương án |
|---|---|---|
| [cw823](cw823.csv) | BTC790 và REF33 đo riêng | C với W |
| [bfast](bfast.csv) | 156 ca và 4 ca khó tách riêng | C3 cũ (C), tối ưu số (B), gradient giải tích (G), nhiều điểm khởi tạo (M), cùng trạng thái C2 |
| [m790](m790.csv) | 790 ca | W, M1, M2 chạy từ đầu |
| [m12](m12.csv) | 790 ca | M1 với C12 dùng nhiều biên ghép |
| [pj](pj.csv) | 160 ca | M1, joint J, tuần hoàn P, kết hợp PJ, sửa biên E |
| [gf](gf.csv) | 160 ca | M1, tìm toàn tấm G, chu kỳ tự do F, phá–sửa L |
| [rust3](rust3.csv) | 160 ca | M1, lấy mẫu S, trọng số H, chia thời gian T |
| [combo](combo.csv) | 160 ca | M1, S, SH, ST, SHT |
| [hp](hp.csv) | 160 ca | M1, SHT riêng cho warm-start k=3 (HY), thêm khối S (PF), cả hai (HP) |

[Danh sách nhóm](groups.json) có 160 ca đã thử, 630 ca còn lại và 33 ca tham chiếu thuộc 790 ca. Không cộng REF33 lần nữa. 630 ca này không phải tập khóa hay tập kiểm định độc lập. Thử nghiệm bfast dùng mã C riêng cho bước nén, khác với đối chứng toàn quy trình C trong cw823.

- `n` đếm bộ hoàn chỉnh. `utilization` là tỷ lệ diện tích phủ từ 0 đến 1. `wall_s` tính bằng giây. `min_gap_lb_mm` là cận dưới khe theo mm.
- `n_after_c2r1` là số bộ sau vòng ghép đầu. `excess_n1_after_c2r1` là tỷ lệ chiều dài vượt tấm cho đích tiếp theo. Trống khi không có số đo.
- `k3_mm` là chiều dài cả khối ba bộ nếu được ghi. `warm3` cho biết có khởi tạo từ khối nhỏ. `sht_calls` đếm lần gọi SHT. `pf_selected` cho biết từng chọn phương án S trong C2, chưa xác nhận từng mảnh của output cuối.
- Tổng cộng qua ba seed để so chênh lệch. Muốn báo số bộ trung bình cho một lần chạy toàn tập, chia tổng cho 3. Tính CI bằng cách lấy mẫu lại theo ca, giữ nguyên ba seed cùng nhau.

Từ gốc repo với NumPy đã cài, chạy `python results/m1/verify.py` để kiểm hash, khóa ghép cặp, tính hợp lệ ghi trong rows, tổng, Δ, CI, độ phủ và thời gian. Lệnh này không chạy solver hay chấm lại hình học. Không dùng tùy chọn Python `-O` vì các kiểm tra dùng assert.
