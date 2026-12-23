# BOLT: Block Optimization and Layout Tightening for Complete-Set Garment Nesting

**Ghi chú kỹ thuật cho nhóm · 18/12/2026** · [Thuyết minh theo mẫu S1](proposal/BOLT.pdf) · [Nguồn LaTeX và Word](proposal/README.md)

Mốc nghiên cứu [G2](reports/G2.md) cho phép dịch mảnh qua đường ghép khi dải dư trên 1% đến 6%. Trên MULTI17 DEV, G2 tăng 72 bộ so với F4 qua ba seed, độ phủ tăng từ 79,43% lên 79,55%, tốn thêm 5,92 giây/lượt. Đây là phép đo trên dữ liệu phát triển. Các mục dưới ghi lại quá trình hình thành phương pháp, gồm cả cấu hình cũ.

Bản này giữ lập luận và số liệu lịch sử đến G2. Nội dung B5.2 mới nhất xem [PDF từ Docs chính](proposal/B5_2.pdf), số liệu HYBRID V1 xem [results/hybrid](../results/hybrid/README.md).

## Kết quả chính

Trên 1.000 ca của ban tổ chức, phiên bản xếp theo khối đã đặt được **18.812 bộ hoàn chỉnh**, tăng 197 bộ so với bộ giải cũ khi cùng chạy trên một máy cho từng ca. Độ phủ trung bình tăng từ 80,36% lên 81,17%. Cả 1.000 phương án đều hợp lệ. Thời gian lớn nhất là 103,87 giây.

Trong một thử nghiệm tiếp theo trên 200 ca phát triển, điều kiện thoát sớm 1% giảm thời gian trung bình từ 99,86 xuống **68,16 giây**. Đây là phép đo riêng. Kết quả 1.000 ca ở trên thuộc phiên bản trước khi bổ sung điều kiện thoát sớm.

Trong phép so trước G2, trên 790 ca phát triển chạy với ba seed, **M1 nâng độ phủ trung bình từ 81,37% lên 81,80%** so với W và giảm thời gian trung bình từ 68,53 xuống 63,37 giây. Đây là phép đo riêng trên dữ liệu phát triển. Đội chưa chạy M1 trên tập khóa.

## 1. Từ diện tích vải thừa đến mục tiêu n + 1

Mỗi ca yêu cầu đặt nhiều bộ rập hoàn chỉnh nhất lên tấm vải 6.000 × 1.500 mm trong 120 giây. Mảnh được xoay tự do, không được lật và phải cách nhau ít nhất 1 mm. Nếu một bộ có diện tích S, sau khi đặt n bộ thì diện tích vải thừa bằng L × W − n × S. Hai cách xếp cùng số bộ có cùng lượng vải thừa. Khi đó, thời gian chạy quyết định lợi thế.

Đội tận dụng tính lặp lại của các bộ rập. Trước tiên, bộ giải tìm các cụm nhỏ có thể ghép nhiều lần. Sau khi đã có nghiệm n bộ, nó kiểm tra xem dải chứa n + 1 bộ còn dài hơn tấm vải bao nhiêu. Mức dư này giúp quyết định nên nén tiếp hay dành thời gian tìm cụm tốt hơn.

Ví dụ, nếu dải chứa thêm một bộ dài 6.045 mm thì chỉ cần thu ngắn 45 mm, tương đương 0,75% chiều dài tấm. Bộ giải sẽ thử nén. Nếu dải dài 6.090 mm, mức dư là 1,5%. Bản mặc định vẫn thử nén, còn cấu hình thoát sớm 1% giữ nghiệm đã kiểm tra và kết thúc.

## 2. Cách tạo và cải thiện nghiệm của bản mặc định

1. **Giữ một nghiệm hợp lệ từ sớm.** Bộ giải xếp theo kệ, kiểm tra hình học và ghi kết quả bằng cách thay tệp nguyên tử. Khi tìm được phương án tốt hơn, bộ giải chỉ thay nghiệm đã lưu sau khi kiểm tra lại.
2. **Tạo khối bằng Sparrow (C1).** Với bộ rập thông thường, đội thử các khối từ một đến bốn bộ, có xét giới hạn số mảnh và cận trên diện tích. Mỗi lần dựng khối dùng tối đa ba luồng trong cấu hình đo. Đệm biên giúp các mảnh tận dụng mép vải. Với bộ nhỏ và cận trên lớn, đội chọn khối theo mục tiêu 32, 64, 96 và 160 mảnh.
3. **Ghép theo đường biên (C2).** Mỗi khối được biểu diễn bằng biên trái và phải theo lát ngang 0,25 mm. Bộ giải thử cả hướng gốc và hướng xoay 180°, rồi dùng quy hoạch động để chọn thứ tự ghép. Hai khối có thể lồng phần lồi vào phần lõm, giảm chiều dài so với cách ghép theo hình chữ nhật bao ngoài.
4. **Thử thêm một bộ (C3).** Khi dải mục tiêu dư tối đa 2%, Sparrow bắt đầu từ cách xếp đã ghép và chỉ chạy pha nén. Đội đặt khe mục tiêu 1,005 mm, sau đó thử dịch chuyển nhỏ để sửa các sai lệch sát ngưỡng. Nếu mức dư lớn hơn 2%, bản mặc định có thể quay lại dựng khối lần hai.
5. **Kiểm tra và kết thúc.** Với ngân sách 120 giây, đội đặt mốc kết thúc C1 ở giây 60, kết thúc tìm kiếm ở giây 103 và hoàn thiện ở giây 107. Bộ kiểm tra độc lập xác nhận hình dạng, số lượng, phép biến đổi, biên và khoảng cách. Đội dùng thêm ngưỡng kiểm tra khe 1,0001 mm để hạn chế rủi ro làm tròn.

Nếu không tạo được khối, bộ giải có thể thử lại với hình bao an toàn rồi chuyển sang nhánh dự phòng PackingSolver. Các trường hợp mảnh không vừa tấm, tấm có chiều rộng lớn hơn chiều dài và máy ít lõi được xử lý riêng.

## 3. Bằng chứng thực nghiệm

Các phép đo ghép cặp chạy từng cấu hình trên cùng runner cho mỗi ca, dùng 3 CPU, seed 42 và giới hạn 120 giây, trừ thử nghiệm số lõi và các lượt lặp được ghi riêng. Khoảng tin cậy 95% dùng 10.000 lần lấy mẫu lại theo ca. Đội chỉ dùng kết quả tổng hợp đã công bố của 210 ca khóa, không chạy lại tập này.

| Phép đo | Đối chứng | Cấu hình thử | Chênh lệch |
|---|---:|---:|---:|
| 1.000 ca BTC, bản xếp khối với lịch 103/107 giây | 18.615 | 18.812 | +197 bộ, CI từ +166 đến +228 |
| 100 ca Thành, thử nghiệm ROBUST1 | 1.639 | 1.674 | +35 bộ |
| Ca nhiều mảnh nhỏ `serialization_precision` | 2.343 | 3.428 | +1.085 bộ |

Đây là ba phép thử khác nhau với các mốc đối chứng riêng. Không cộng các mức tăng. Trên 11 tình huống biên, ROBUST1 trả về phương án hợp lệ ở cả hai cấu hình 1 CPU và 3 CPU.

### Kiểm tra lại trên phiên bản mặc định

Sau khi thay binary và bổ sung xử lý bộ nhỏ, đội kiểm tra lại 790 ca BTC không khóa và 100 ca Thành. Mọi lượt đều hợp lệ. Bản hiện tại `be1ceda` giảm 16 bộ trên BTC790 và 13 bộ trên Thành100 so với `fd8f502`. Vì vậy, đội giữ riêng số liệu từng phiên bản.

| Tập | Trước thay đổi | Hiện tại | Hiện tại + thoát 1% | Thời gian TB hiện tại → thoát 1% |
|---|---:|---:|---:|---:|
| BTC790 | 14.798 | 14.782 | 14.782 | 99,66 → 67,64 giây |
| Thành100 | 1.680 | 1.667 | 1.668 | 97,94 → 67,56 giây |

Trên BTC790, cấu hình thoát sớm tăng số bộ ở 12 ca và giảm ở 12 ca. Tổng không đổi vẫn đi kèm rủi ro ở từng ca.

### Chọn thời điểm kết thúc tìm kiếm

Đội đo ba cấu hình trên 200 ca phát triển thuộc BTC790. Các ca này đã xuất hiện trong đợt kiểm tra trên, nên không phải một tập xác nhận độc lập.

| Cấu hình | Tổng bộ | Thời gian TB | p99 | Hợp lệ |
|---|---:|---:|---:|---:|
| A · C1 60 giây, không thoát sớm | 3.743 | 99,86 giây | 103,46 giây | 200/200 |
| C · C1 60 giây, thoát ở 1% | 3.749 | 68,16 giây | 103,46 giây | 200/200 |
| D · C1 72 giây, thoát ở 1% | 3.752 | 78,64 giây | 102,75 giây | 200/200 |

C giảm 31,70 giây mỗi ca so với A. Khoảng tin cậy cho chênh lệch tổng số bộ là từ 0 đến +12. D đạt tổng cao nhất, nhưng mất thêm 10,48 giây mỗi ca so với C. Chênh lệch D − C là +3 bộ với khoảng tin cậy từ −3 đến +9. Đội ưu tiên kiểm chứng thêm C trước khi đổi mặc định.

Đội cũng mô phỏng việc dừng khi tốc độ nén trong sáu giây gần nhất không đủ để thu hết chiều dài dư. Với C, quy tắc này đề xuất dừng 17 lần trong 40 ca chạy nén. Không ca nào trong 17 ca đó đạt thêm bộ sau mốc đề xuất. Mức tiết kiệm ước tính chỉ 0,33 giây trên mỗi ca phát triển. Đội chưa bật cơ chế này.

### Khởi tạo từ khối nhỏ và nén từ nhiều điểm xuất phát

Thay vì luôn dựng khối lớn từ đầu, đội ghép các khối nhỏ đã hợp lệ thành một phương án đủ số bộ rồi cho Sparrow nén tiếp. Nếu bước nén không cải thiện chiều dài, đội giữ phương án đã ghép. Cách khởi tạo này (W) tăng 108 bộ so với cấu hình C trong lượt [đo ghép cặp trên BTC790](../results/m1/cw823.csv) qua ba seed.

Với dải n+1 dư không quá 1%, M1 cho phép mọi mảnh dịch chuyển và xoay. Đội dùng Rust tính diện tích giao nhau và gradient theo vị trí, góc xoay. Ba điểm khởi đầu được thử song song bằng L-BFGS-B. Đội kiểm tra lại trên hình gốc và chỉ thay nghiệm đã lưu khi xếp thêm được bộ hoàn chỉnh.

| Bản nghiên cứu | Tổng bộ qua 2.370 lượt | Độ phủ trung bình | Giây trung bình |
|---|---:|---:|---:|
| W · nén bằng Sparrow | 44.488 | 81,37% | 68,53 |
| M1 · ngưỡng 1% | 44.710 | 81,80% | 63,37 |
| M2 · ngưỡng 2% | 44.727 | 81,83% | 69,53 |

Mỗi ca và seed chạy cả ba bản trên cùng máy. M1 tăng 222 bộ so với W, khoảng tin cậy 95% từ +189 đến +256 khi lấy mẫu lại theo ca. Tương đương trung bình thêm 74 bộ trên 790 ca cho mỗi seed. M2 hơn M1 17 bộ, khoảng tin cậy từ −7 đến +41, và tốn thêm 6,16 giây mỗi lượt. Đội chọn M1 làm mốc nghiên cứu. Các lượt đo W riêng có kết quả khác nhau nên không cộng mức tăng giữa hai thí nghiệm. [Bảng số và giới hạn](reports/M1.md) · [Dữ liệu ghép cặp](../results/m1/m790.csv).

## 4. Hạn chế và hướng cải thiện

Trong đợt so sánh trước M1 trên 33 ca tham chiếu chạy ba lần, bản `fd8f502` đạt trung bình 690,33 bộ, còn Minh v16 đạt 698,67 bộ. Xét trung bình từng ca, đội thắng 1, hòa 17 và thua 15. Trong 15 ca thua, chỉ 4 ca thua cả ba lần. Đội sẽ tập trung cải thiện cách dựng và ghép khối trên nhóm khó lặp lại, đồng thời kiểm tra trên tập rộng để tránh tối ưu riêng từng ca.

Thử thay Sparrow musl bằng bản glibc 2.17 cho chênh lệch trung bình +3 bộ trên Thành100 và −1 bộ trên 30 ca BTC. Cả hai khoảng tin cậy đều chứa 0. Đội chưa xem việc thay binary là một cải tiến chắc chắn.

## 5. Phần đội phát triển và nguồn sử dụng

Đội phát triển cách chuyển đổi hình học, dựng và ghép khối, điều phối thời gian, sửa khe, kiểm tra độc lập và hệ thống đo ghép cặp. Các thành phần nguồn mở gồm Sparrow (MIT), jagua-rs (MPL-2.0) và PackingSolver (MIT). Chi tiết phiên bản và giấy phép nằm trong [THIRD_PARTY.md](../THIRD_PARTY.md).

### Tài liệu kiểm chứng

- [1.000 ca BTC](../results/i1_btc/BTC_FIX_SUMMARY.md), [ROBUST1](../results/robust1/SUMMARY.md) và [bộ nhỏ](../results/smallkit/SUMMARY.md).
- [So sánh binary](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/8c7ce0cd9d7f39a0b90ada63ceeb9e742605020a/results/sparrow_p/SUMMARY.md) và [so sánh Minh v16](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/8159f5ff49c2451aa68011f5a3267fcec83ea719/results/minh_v16/SUMMARY.md).
- [Thử nghiệm thời gian và FE-PACE](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/77a62cc873d41debd73690a4b812c97ecbda171d/results/fe_pace/SUMMARY.md).
