# Ba nhóm phủ thấp · HYBRID, G2, Minh và Vinh

HYBRID đã cải thiện cả ba nhóm so với lượt G2 full, nhưng chưa giải quyết triệt để cấu trúc lõm. Có bằng chứng bỏ lỡ ít nhất một bộ ở adv_strip_0123. Với những ca khác, cận trên hiện tính chưa đủ chặt để kết luận đã gần tối ưu hay còn tăng được rất nhiều.

## Phạm vi và đối chiếu

Chỉ đọc input được cho phép và output đã lưu. Không chạy solver hoặc benchmark mới. Đọc hình học của toàn bộ 591 ca trong ba nhóm, chọn 9 ca để vẽ. Mỗi nhóm chọn hai ca có phủ thấp nhất của lượt HYBRID full và thêm ca có kết quả Minh/Vinh để đối chiếu. Riêng nhóm ngưỡng mật độ, ca min đã có cả hai đối chiếu nên thêm ca thấp thứ ba.
G2 lấy từ lượt full 4.010 ca, HYBRID lấy từ lượt full 5.010 ca. Ghép đúng ID, hash, seed 42 và budget 120 giây. Minh từ min31v1 và Vinh từ hv72a là những phiên bản lịch sử đã lưu. Chưa xác nhận đại diện phiên bản mới nhất của họ. Kết quả ở các thời điểm và runner khác nhau, chưa là phép thử so cặp cùng máy.

## So với G2 trên full

Trên 4.010 ca bổ sung, G2 đạt 85,286 bộ, HYBRID đạt 89,316 bộ, tăng 4,030. Phủ trung bình 66.2426% → 69.8289%, tức +3.5863 điểm. Thắng/hòa/thua 1554/2252/204. Không có G2 full BTC tương ứng được xác minh nên không ghép BTC vào phép so này.
Một phần lớn chênh lệch full đến từ nhóm xoay chéo. Loại nhóm này còn +1,8134 điểm trên 3.919 ca. Không quy toàn bộ mức tăng full cho riêng việc chạy hai nhánh.

| Nhóm | Ca | G2 phủ TB | HYBRID phủ TB | Δ điểm | Δ bộ | Thắng/hòa/thua |
|---|---:|---:|---:|---:|---:|---|
| lt_chenh_kich_thuoc | 91 | 42.359% | 42.890% | +0.531 | +25 | 19/68/4 |
| DPV_POLYLABEL_THIN_CAVITY_TRAP | 250 | 41.974% | 44.070% | +2.095 | +200 | 150/93/7 |
| LNK_82PCT_DENSITY_CLIFF | 250 | 45.305% | 45.557% | +0.252 | +32 | 67/145/38 |

## Cận trên được tính thế nào?

Gọi A là diện tích vật liệu của một bộ, cộng diện tích từng loại nhân số lượng. Cận diện tích là floor(LW/A). Cận này bỏ qua hình dạng nên thường rất lỏng cho khung rỗng và sao nhiều cánh.
Để tính khe 1 mm, nở mỗi mảnh ra 0,5 mm theo mọi hướng. Nếu khoảng cách gốc ít nhất 1 mm, phần trong của các hình đã nở không giao nhau. Các hình đã nở nằm trong tấm mở rộng 0,5 mm ở mỗi mép, diện tích (L+1)(W+1). Nếu B là tổng diện tích nở của một bộ thì n ≤ floor((L+1)(W+1)/B).
Đĩa tròn dùng bán kính r+0,5. Đa giác dùng round buffer 64 đoạn mỗi góc phần tư của GEOS. Đường tròn bị xấp xỉ từ phía trong nên diện tích tính được là cận dưới của diện tích nở, làm cận số bộ bảo thủ hơn. Đây là cận số học bằng số thực, có đệm khi làm tròn; không phải chứng chỉ tối ưu bằng số học khoảng.
Không lấy diện tích hộp bao hoặc vỏ lồi làm diện tích bắt buộc của một mảnh. Hai mảnh lõm có thể lồng vỏ lồi vào nhau mà không va chạm. Vỏ lồi chỉ được dùng mô tả vì sao sơ đồ nhìn kín nhưng vật liệu thực ít.

| Ca | G2 | HYBRID | Minh cũ | Vinh cũ | Cận diện tích | Cận tính khe |
|---|---:|---:|---:|---:|---:|---:|
| lt_chenh_kich_thuoc_080 | 21 | 21 | — | — | 131 | 123 |
| lt_chenh_kich_thuoc_060 | 16 | 17 | — | — | 101 | 96 |
| lt_chenh_kich_thuoc_068 | 19 | 24 | 21 | 24 | 139 | 132 |
| adv_nfp_0682 | 11 | 12 | — | — | 39 | 37 |
| adv_nfp_0594 | 17 | 17 | — | — | 53 | 50 |
| adv_nfp_0668 | 14 | 17 | 15 | 16 | 51 | 49 |
| adv_strip_0123 | 16 | 16 | 17 | 16 | 43 | 41 |
| adv_strip_0236 | 20 | 20 | — | — | 51 | 49 |
| adv_strip_0175 | 20 | 20 | — | — | 51 | 49 |

Dấu — nghĩa là chưa tìm thấy output trùng ID trong các lượt đối chiếu đã kiểm tra. Mọi output đưa lên hình đều được chấm lại bằng checker giữ nguyên. Cận trên lớn không chứng minh có thể xếp tới con số đó.

## 1. Chênh lệch kích thước

Ca lt_chenh_kich_thuoc_080 gồm một khung chữ U 726 × 783 mm, thành dày 30 mm, và 12 tam giác dài 219 mm nhưng chỉ cao 1,001 mm. Khung chiếm 98,1% diện tích vật liệu của một bộ; các tam giác chỉ chiếm 1,9%. Đổ đầy hình vẽ bằng các tam giác ít giúp tăng phủ vì số lượng tam giác mỗi bộ cố định và tổng diện tích của chúng rất nhỏ.
HYBRID và G2 đều đạt 21 bộ, phủ 15,93%. HYBRID sử dụng 5.704,6 mm chiều dài; hợp các vỏ lồi đã phủ 90,3% tấm. Vì vậy phần trắng chủ yếu nằm trong những khung U lớn và các khe giữa chúng. Dư cuối chỉ 295,4 mm. Dịch sơ đồ sát đầu tấm thêm một chút không tự giải quyết được yêu cầu đặt thêm khung lớn.
Đây là cấu trúc hình học khó, không đơn thuần là nhiều mảnh nhỏ chưa được lấp. Tuy nhiên chưa có cận chặt cho khả năng lồng nhiều khung U với nhau. Cận tính khe vẫn tới 123 bộ, nên không thể chứng minh 21 là gần tối ưu.
Ở ca 068, HYBRID 24 bộ > G2 full 19 và Minh cũ 21, bằng Vinh cũ 24. Vinh xếp 24 bộ trong khoảng dài 5.538,0 mm, HYBRID trải tới 5.999,0 mm. Cùng số bộ nhưng Vinh có bố cục gọn hơn. Điều này gợi ý xem lại chu kỳ ghép khung; chưa chứng minh 25 bộ sẽ vừa.
Lượt full cho thấy nhóm này chỉ tăng 25 bộ trên 91 ca, phủ tăng 0,531 điểm. Ca 080 hòa G2 ở 21 bộ; ca 060 tăng từ 16 lên 17. Ưu tiên nghiên cứu ghép đối hướng nhiều khung thành chu kỳ ngắn, sau đó mới đặt các tam giác. Đây là hướng đề xuất, chưa thử trong báo cáo này.

## 2. Hốc lõm hẹp

Các chi tiết lớn là khung hở, vòng cung và hình gấp có phần rỗng rộng. Ở adv_nfp_0682, vật liệu chỉ chiếm 28,5% tổng diện tích vỏ lồi của các mảnh trong một bộ. HYBRID có 12 bộ, phủ 30,53%, nhưng hợp vỏ lồi của sơ đồ phủ 82,0% tấm và chỉ dư cuối 245,7 mm. Khoảng trống nằm trong hốc, không tập trung thành một hình chữ nhật lớn ở cuối.
Ở adv_nfp_0594, nhánh ghép khối có 16 bộ. Log cho biết dải thử tăng thêm bộ dài 6.066,30 mm, nén còn 6.047,59 mm, vẫn vượt tấm. Nhánh ô lặp tìm được 17 bộ và được chọn. Đây là bằng chứng một cách khởi tạo/ghép có thể bế tắc dù cách khác xếp được cùng số mảnh; chưa phải lỗi checker hay bằng chứng 17 bộ là tối ưu.
Ca đối chiếu 0668 đạt HYBRID 17, G2 full 14, Minh cũ 15 và Vinh cũ 16. Một lượt G2 khác trong min31v1 từng đạt 17, nên không được nhầm G2 full 14 với mức tốt nhất G2 từng có. Bảng full dùng đúng một lượt đã đóng băng.
Trên 250 ca, nhánh ô lặp được chọn 195 lần; nhóm tăng 200 bộ so với G2 full, phủ +2,095 điểm, chỉ 7 ca thua. HYBRID cải thiện rõ ở nhóm này so với G2 lịch sử. Cận tính khe ở các ca khảo sát còn 37–50 bộ nên chưa đo được chính xác phần mất do heuristic.
Hướng có cơ sở là xét khả năng ghép mảnh khác loại vào hốc ngay khi dựng mẫu và đối chiếu vài mẫu khởi tạo, thay vì chỉ đẩy dải gần kín ở cuối. Số liệu hiện tại chưa đủ để hứa một mức tăng cụ thể.

## 3. Nhóm ngưỡng mật độ

Các ca thấp gồm sao nhiều cánh, dấu cộng xoay và vòng cung. Ở adv_strip_0123, vật liệu chỉ chiếm 32,1% tổng diện tích vỏ lồi của một bộ. HYBRID đạt 16 bộ, phủ 37,13%, còn 14,6 mm ở cuối. Hợp vỏ lồi phủ khoảng 90,0% tấm. Khoảng trắng ở giữa các cánh sao và trong vòng cung là thành phần chính.
Minh cũ đạt 17 bộ, phủ 39,45%, đồng thời dư cuối 43,6 mm. Vì xếp được nhiều hơn mà vẫn dùng ít chiều dài hơn, chênh lệch không thể giải thích chỉ bằng đoạn cuối tấm. Bố cục tương đối, hướng xoay và mức lồng cánh giữa các mảnh có vai trò. Output này chứng minh bản hiện tại bỏ lỡ ít nhất 1 bộ, tương đương 2,321 điểm phủ ở ca này.
Log nhánh ghép khối ở 0123 có độ dư thử n+1 khoảng 6,227%, lớn hơn ngưỡng 4%, early_exit_triggered=true và c3_ran=false. Dữ liệu chứng minh nhánh đó không đi vào lượt C3 chính. Không thể suy ra mở ngưỡng sẽ lấy lại bộ thứ 17 trong 120 giây. Bố cục Minh khác ngay từ đầu, không phải nghiệm nén của dải mình đang giữ.
Ca 0236 và 0175 đều đạt 20 bộ, gần như dùng hết chiều dài 6.000 mm. Chưa tìm thấy output Minh/Vinh tương ứng trong các lượt đã kiểm tra. Không kết luận đối thủ luôn tốt hơn trên nhóm này.
So G2 full, nhóm chỉ tăng 32 bộ trên 250 ca, phủ +0,252 điểm, nhưng vẫn thua 38 ca. Đây là nhóm có tiến bộ yếu nhất trong ba nhóm. Ưu tiên chẩn đoán cách chọn mẫu/góc tiếp xúc và các ca thua lặp lại; không chỉ tăng thời gian nén sau ghép.

## Cần phân biệt điều đã biết và điều chưa biết

Đã biết các hình trong ba nhóm có nhiều vùng lõm lớn và mức phủ vật liệu thấp so với kích thước bao. Các output khảo sát đã trải gần hết chiều dài. Một số đối chiếu cho thấy vẫn tăng được bộ hoặc thu gọn cùng số bộ.
Chưa biết tối ưu thật của các ca min. Trên toàn bộ 591 ca, không ca nào chạm cận tính khe; cận trung bình còn khoảng 94,8–96,8% phủ trong khi kết quả thấp hơn nhiều. Khoảng giữa hai con số chưa thể chia thành bao nhiêu do hình học bắt buộc và bao nhiêu do thuật toán.
Tên LNK_82PCT_DENSITY_CLIFF là nhãn bộ sinh. Chưa tìm được chứng chỉ bố cục đảm bảo phủ 82% trong các tài liệu nguồn đã kiểm tra; không coi 82% là cận dưới khả thi.
Kết luận thận trọng là dữ liệu khó về cấu trúc, đồng thời thuật toán vẫn có ca bỏ lỡ nghiệm đã biết. Tránh gọi mọi khoảng trắng là lỗi, cũng tránh coi các ca phủ thấp đã hết đường cải thiện.

## Tệp kèm theo

LOW3_LAYOUTS.pdf có 9 trang bố cục, mỗi trang cùng tỉ lệ giữa các solver. SHAPE_TYPES.pdf phóng riêng hình gốc. G2_FULL.pdf so 31 family của toàn bộ 4.010 ca. bounds.csv, layouts.csv và diagnostics.json giữ số đo và đường dẫn output. family_geometry_591.csv có cận trên và chỉ báo hình học của đủ 591 ca. G2_VS_HYBRID_31_FAMILIES.csv giữ bảng full.

Đọc log không đồng nghĩa benchmark mới. Script low3_diagnose.py chấm lại 24 output có sẵn bằng checker nguyên hash, đo hình học và trích metadata. low3_family_geometry.py tính cận trên của 591 input; không chạy solver. low3_figures.py và low3_compare_g2.py chỉ vẽ dữ liệu. low3_report.py tạo báo cáo. Không sửa solver, checker, mặc định hay proposal.
