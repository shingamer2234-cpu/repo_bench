# G2 trên NestBench · seed 42

**85.286 bộ, 66,24% độ phủ trung bình, 4.010/4.010 hợp lệ.** Không có ca quá giờ, lỗi tiến trình hoặc lỗi khe. 46 sơ đồ trống vẫn được tính vào mẫu. Trung vị độ phủ 68,88%, tổng diện tích thừa 12.183,05 m². Giây trung bình 66,77, tối đa 108,092. Cận dưới khe nhỏ nhất 1,001694 mm.

## Phạm vi và thiết lập

- [NestBench-4100 của Thành](https://github.com/ChiThanh-07/IT-Hackathon-2026/tree/9384dd4ef7229348bc03238a4c182673d4de7677/NestBench-4100) bao gồm 1.000 ca biên từ Vinh. Đối chiếu tên và Git blob ID trước khi lấy đầu vào. Loại trước 90 tệp trùng test_locked, 9 trong mỗi nhóm biên. Không tính chúng là 0 hay suy ra kết quả cho 4.100 ca.
- [G2](../../../experiments/g2/README.md) tại b6b1573, kiểm SHA-256 của 45 tệp trong [manifest](../../../experiments/g2/manifest.json). Dùng bản đã lắp sẵn, solver/solve.py trong gói G2 với --seed 42 --budget 120 --early-exit-excess 0.01. Từng ca chạy tiến trình riêng trên Ubuntu 24.04, Python 3.12, 3 CPU, giới hạn cứng 120 giây. [Checker gốc](../../../checker/checker.py) và kiểm khe 1,0001 mm sau khi kết thúc.
- [6 lượt Actions](runs.csv), 80 job mỗi repo, tối đa 20 đồng thời mỗi repo. 480 lô gồm 8–9 ca. Đo G2 một lần mỗi ca, không có đối chứng cùng lượt. Không kết luận hơn phiên bản khác hoặc dự báo điểm thi.
- [Dữ liệu từng ca](rows.jsonl) · [Thống kê](summary.csv) · [Tên nhóm](groups.csv) · [Chẩn đoán góc xoay](angles.csv). Chạy `python -B results/g2/nest4100/analyze.py` để đối chiếu và lập lại bảng từ các dòng đã lưu, không chạy solver. WA theo mm² trong từng dòng, tổng đổi sang m². Tính trung bình theo ca. P10 và P95 lấy thứ hạng làm tròn lên. Không cộng các dòng tổng với nhóm con.

| Nhóm | Ca | Hợp lệ | Bộ | Phủ TB | Phủ P10 | 0 bộ | Dưới 50% | Giây TB | Giây P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Syn-Morph-1000 | 1000 | 1000 | 17.222 | 74,81% | 65,59% | 0 | 0 | 66,21 | 86,61 |
| Syn-Adv-2000 | 2000 | 2000 | 34.143 | 60,66% | 42,66% | 0 | 472 | 69,52 | 85,00 |
| Syn-Disk-100 | 100 | 100 | 1.951 | 80,50% | 74,36% | 0 | 0 | 61,03 | 67,69 |
| BoundStress-1000 | 910 | 910 | 31.970 | 67,53% | 28,47% | 46 | 187 | 61,97 | 97,60 |
| ALL | 4010 | 4010 | 85.286 | 66,24% | 44,03% | 46 | 659 | 66,77 | 87,99 |

## Syn-Morph-1000

Không ca nào dưới 50%. Nhóm mảnh vụn đạt 84,79%, cao hơn nhóm hình sao và biên tự do 16,33 điểm phần trăm.

| Nhóm | Ca | Hợp lệ | Bộ | Phủ TB | Phủ P10 | 0 bộ | Dưới 50% | Giây TB | Giây P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hình sao và biên tự do | 125 | 125 | 1.441 | 68,46% | 62,65% | 0 | 0 | 63,50 | 80,91 |
| Mảnh lồng trong hốc lõm | 125 | 125 | 3.122 | 69,16% | 60,66% | 0 | 0 | 67,48 | 90,36 |
| Thanh mảnh đan xen | 125 | 125 | 1.444 | 72,36% | 65,84% | 0 | 0 | 68,39 | 77,05 |
| Mảnh nghiêng, cạnh xiên | 125 | 125 | 1.895 | 74,22% | 68,13% | 0 | 0 | 71,16 | 77,14 |
| Bẫy khi chọn vị trí | 125 | 125 | 2.728 | 74,32% | 67,28% | 0 | 0 | 68,46 | 102,86 |
| Biên cong nhiều đỉnh | 125 | 125 | 991 | 76,26% | 69,63% | 0 | 0 | 64,67 | 77,41 |
| Hình tròn nhiều kích thước | 125 | 125 | 1.649 | 78,87% | 74,88% | 0 | 0 | 60,24 | 62,87 |
| Mảnh vụn rất nhỏ | 125 | 125 | 3.952 | 84,79% | 80,81% | 0 | 0 | 65,82 | 90,45 |

## Syn-Adv-2000

Hốc hẹp và ngưỡng 82% có 450/472 ca phủ dưới 50% của tập này. 399/500 lượt của hai nhóm bật cờ dừng sớm. Chưa có đối chứng tắt điều kiện dừng nên chưa quy được tổn thất cho cơ chế đó.

| Nhóm | Ca | Hợp lệ | Bộ | Phủ TB | Phủ P10 | 0 bộ | Dưới 50% | Giây TB | Giây P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hốc hẹp | 250 | 250 | 3.979 | 41,97% | 34,57% | 0 | 223 | 62,26 | 76,77 |
| Ngưỡng độ phủ 82% | 250 | 250 | 5.657 | 45,30% | 40,70% | 0 | 227 | 61,58 | 76,87 |
| Đường biên răng cưa | 250 | 250 | 2.027 | 58,01% | 52,67% | 0 | 8 | 84,44 | 85,72 |
| Nhiều loại chi tiết | 250 | 250 | 4.184 | 62,46% | 58,90% | 0 | 0 | 64,24 | 78,14 |
| Đa giác rất nhiều đỉnh | 250 | 250 | 2.495 | 63,40% | 54,73% | 0 | 13 | 81,53 | 98,79 |
| Đĩa tròn và đa giác lõm | 250 | 250 | 3.849 | 68,34% | 63,18% | 0 | 0 | 61,35 | 75,09 |
| Góc xoay khác bội của 90° | 250 | 250 | 4.922 | 69,81% | 59,15% | 0 | 1 | 72,66 | 77,05 |
| Nhiều thanh mảnh xoay tự do | 250 | 250 | 7.030 | 76,01% | 66,37% | 0 | 0 | 68,08 | 98,39 |

## Syn-Disk-100

Tất cả các ca đều đạt ít nhất 50%. Năm nhóm chỉ có 20 mẫu mỗi nhóm. Đĩa đều đạt 75,45%, thấp hơn đĩa lồng nhiều cấp 8,74 điểm.

| Nhóm | Ca | Hợp lệ | Bộ | Phủ TB | Phủ P10 | 0 bộ | Dưới 50% | Giây TB | Giây P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Đĩa đều, lưới lục giác | 20 | 20 | 276 | 75,45% | 70,32% | 0 | 0 | 59,14 | 60,29 |
| Đĩa lớn và đĩa nhỏ | 20 | 20 | 227 | 76,69% | 70,20% | 0 | 0 | 61,36 | 60,52 |
| Nhiều đĩa nhỏ | 20 | 20 | 794 | 82,88% | 80,46% | 0 | 0 | 64,94 | 77,76 |
| Đĩa gần bằng khổ vải | 20 | 20 | 303 | 83,27% | 77,93% | 0 | 0 | 59,46 | 60,32 |
| Đĩa lồng nhiều cấp | 20 | 20 | 351 | 84,19% | 81,46% | 0 | 0 | 60,26 | 63,95 |

## BoundStress-1000

46/91 ca xoay chéo cho 0 bộ. Trong nhóm chênh kích thước có 65/91 ca dưới 50%. Nhóm đỉnh thẳng hàng đạt 94,14%. Độ khó giữa các nhóm rất khác nhau.

| Nhóm | Ca | Hợp lệ | Bộ | Phủ TB | Phủ P10 | 0 bộ | Dưới 50% | Giây TB | Giây P95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Xoay chéo | 91 | 91 | 446 | 11,30% | 0,00% | 46 | 91 | 29,27 | 58,26 |
| Chênh lệch kích thước | 91 | 91 | 1.702 | 42,36% | 25,79% | 0 | 65 | 67,36 | 86,68 |
| Đĩa tròn cách nhau 1 mm | 91 | 91 | 253 | 55,75% | 46,59% | 0 | 28 | 31,35 | 58,70 |
| Hình tròn trong rập chữ L | 91 | 91 | 5.182 | 65,03% | 53,49% | 0 | 3 | 62,37 | 97,15 |
| Lưới hình tròn | 91 | 91 | 1.238 | 77,81% | 70,69% | 0 | 0 | 59,72 | 61,58 |
| Đường biên nhiều đỉnh | 91 | 91 | 4.833 | 78,15% | 76,53% | 0 | 0 | 78,59 | 105,77 |
| Nhiều loại mảnh | 91 | 91 | 4.040 | 81,23% | 78,78% | 0 | 0 | 74,16 | 104,82 |
| Răng lồng nhau | 91 | 91 | 2.522 | 83,93% | 77,46% | 0 | 0 | 73,61 | 77,47 |
| Rập trái và phải | 91 | 91 | 3.232 | 85,58% | 81,32% | 0 | 0 | 70,93 | 76,96 |
| Đỉnh thẳng hàng | 91 | 91 | 8.522 | 94,14% | 92,09% | 0 | 0 | 72,29 | 99,49 |

## Vì sao xoay chéo cho 0 bộ?

Tất cả 46 ca đều ghi `unplaceable_fast_exit`. Hàm `piece_fits_sheet` trong [G2.py](../../../experiments/g2/G2.py) xét góc nguyên 0–179°. Với 91 đầu vào xoay chéo, mỗi ca có một hình chữ nhật, một bản mỗi bộ. Lấy hướng cạnh đầu bằng atan2, xoay các đỉnh theo góc đối rồi tính hai khoảng max − min. Cả 91 khung bao đều nằm trong 6.000 × 1.500 mm. Đúng 46 ca không có góc nguyên vừa khổ. Đây là kiểm tra hình học độc lập, chưa chấm nghiệm sửa.

Ví dụ lt_xoay_cheo_026 cần khổ 1.510,587 mm ở góc nguyên tốt nhất, nhưng góc −2,210897° cho khung xấp xỉ 2.879 × 1.500 mm. Nếu mỗi ca 0 bộ đặt được đúng một bộ và các ca khác giữ nguyên, cộng diện tích 46 bộ rồi chia cho 4.010 × 9 m² cho mức tăng giả định 0,535 điểm phần trăm. Điểm công bố vẫn là 66,24%.
