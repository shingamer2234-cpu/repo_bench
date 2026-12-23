# BOLT – kiểm tra thời gian trên 1.000 ca BTC

Cùng 1.000 mã ca và SHA-256 đầu vào, seed 42, 3 lõi, 120 giây mỗi ca. Mỗi bản chạy một lượt ở hai thời điểm khác nhau. Bản mới dùng `--variant time-guard` tại commit 5d2ffc3. Bộ kiểm tra và ngưỡng khe nội bộ 1,0001 mm giữ nguyên.

| Phiên bản | Hợp lệ đúng hạn | Tổng bộ | Phủ TB (%) | Giây TB | Giây tối đa |
|---|---:|---:|---:|---:|---:|
| V1 gốc | 999 | 19217 | 82.96294 | 112.3 | 120.8574 |
| V1 điều chỉnh thời gian | 1000 | 19236 | 83.01766 | 107.91 | 112.2329 |

So với lượt cũ, 25 ca tăng, 946 ca giữ nguyên và 29 ca giảm. Tổng thay đổi +19 bộ. Riêng 999 ca ngoài set_000125 thay đổi -5 bộ.

Ca set_000125 từng xếp 23 bộ trong 120,8574 giây nên bị tính 0 bộ. Lượt thử riêng đạt 23 bộ trong 110,7449 giây. Trong lượt đủ 1.000 ca, ca này đạt 24 bộ trong 103.8374 giây. Lượt thử riêng không tính vào tổng.

Nhánh ô lặp dừng ở giây 108, nhánh ghép khối ở giây 110. Chương trình chờ nhánh ô tới giây 110,5 và dùng lại kết quả kiểm tra nếu tệp trùng từng byte với bản đã kiểm. Thời gian tính theo trình chạy V1, bao gồm chọn và kiểm tra ứng viên. Bước chấm độc lập sau khi xuất kết quả được tính riêng.

Lượt xác nhận này chỉ đánh giá BTC. Giữ riêng kết quả 5.010 ca của bản gốc. Một lượt đạt đủ 1.000 ca không bảo đảm mọi lần chạy đều đúng hạn.

## Nguồn kết quả

- [KenGieth](https://github.com/KenGieth/geo-sweeps/actions/runs/50511656694)
- [lenamkhanh070820072-cloud](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/50511656312)
- [lenamkhanhh](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/50511655822)
- [thegayaic-cpu](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/50511656712)
- [user07080403-lab](https://github.com/user07080403-lab/geo-sweeps/actions/runs/50511656274)
- [wibulord2k7](https://github.com/wibulord2k7/geo-sweeps/actions/runs/50511656578)
