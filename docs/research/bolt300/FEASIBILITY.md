# 88–89% trên BTC có khả thi trong 300 giây?

**Đánh giá sau khi đo hình học 1.000 output** · Không có bằng chứng rằng tăng thời gian nén hay tối ưu mối nối đủ để đạt 88%. Cũng chưa có cận hình học bác bỏ 88%. Muốn kiểm tra mục tiêu này, cần thử tạo ra nhiều bố cục trên 90% bằng cách thay đổi thành phần từng ô, ghép theo hình và tối ưu các ô cùng lúc. Đây là giả thuyết nghiên cứu, chưa có kết quả chạy.

[Biểu đồ PDF](BTC_FRONTIER.pdf) · [Dữ liệu theo ca](GEOMETRY.csv) · [Đối chiếu nghiên cứu vòng trước](RESEARCH.md)

![Phân tích hình học](BTC_FRONTIER.png)

## 1. Kiểm tra mốc điểm bằng số bộ nguyên

Gọi wᵢ là phần trăm diện tích một bộ trên tấm thứ i. Với giới hạn phủ t%, tối đa có floor(t/wᵢ) bộ. Vì thế ngay cả khi mỗi tấm đều đạt số bộ tốt nhất dưới ngưỡng, trung bình vẫn thấp hơn t.

| Nếu mọi ca đều phủ tối đa | Trung bình tối đa từ số bộ nguyên | Số ca phải vượt ngưỡng để đạt 88% | Để đạt 89% |
|---|---:|---:|---:|
|88%|85,419%|166|240|
|89%|86,502%|99|175|
|90%|87,417%|37|113|
|91%|88,460%|0|37|
|92%|89,459%|0|0|

Phép tính cho từng ngưỡng bắt đầu từ số bộ tối đa dưới ngưỡng trên mọi tấm. Sau đó cho phép từng ca nhảy lên số bộ tối đa theo diện tích 100%, ưu tiên ca tăng nhiều điểm nhất. Đếm tới khi đủ điểm. Đây là mức tối thiểu cực kỳ thuận lợi do bỏ qua cả khe và hình dạng. 0 nghĩa là bất đẳng thức không bắt buộc có ca vượt ngưỡng. Không khẳng định có thể xếp được. Tỉ số 90/w và 100/w gần số nguyên nhất vẫn cách 0,000185. Phép tính dựa trên diện tích đa giác xuất ra trùng utilization từng dòng trong sai số 0,000001 theo tỉ lệ.

V1 hiện chỉ có hai ca trên 90%. Nếu mọi ca thêm đúng một bộ thì đạt 88,7546%. Vượt 89% đòi hỏi ít nhất một số ca tăng nhiều bộ. Nếu giả sử các ca chỉ tăng một bộ hoặc giữ nguyên, 88% cần ít nhất 736 ca tăng khi lựa ca có lợi nhất. Điều này cho thấy vì sao chỉ đánh vào một nhóm nhỏ các ca tệ nhất khó đạt đích.

### Nếu những ca tốt nhất chỉ đạt 92–95% thì sao?

Thay giới hạn 100% trong phép tính trên bằng một mức giả định thấp hơn. Cột cuối dùng một phép tính độc lập. Cho mỗi ca thêm tối đa một bộ trong giới hạn rồi ưu tiên những ca có thể tăng thêm nhiều điểm nhất. Hai nhóm ca có thể trùng nhau, không cộng số lượng.

| Trần giả định từng ca | Tối thiểu vượt 90% để đạt TB 88% | Tối thiểu vượt 90% để đạt TB 89% | Tối thiểu tăng ≥2 bộ để đạt TB 89% |
|---|---:|---:|---:|
|92%|76|306|187|
|93%|68|253|103|
|94%|65|221|55|
|95%|61|196|36|
|100%|37|113|16|

Ở trần 92%, nếu mỗi ca chỉ tăng tối đa một bộ, trung bình cao nhất là 88,0499%. Như vậy dù đặt mục tiêu 88%, thuật toán vẫn nên tìm cách tăng hai bộ ở các ca thuận lợi để bù cho ca khó. Những trần này là giả định để kiểm tra độ nhạy. Chưa có phép đo chứng minh mức trần thực tế.

## 2. Đo phần vải trống, không suy từ hình chụp

Tổng diện tích đa giác chia diện tích tấm là 83,6138%. Xét dải từ tọa độ x nhỏ nhất tới x lớn nhất của mọi mảnh, lấy toàn bộ chiều rộng 1.500 mm. Hai đầu trắng ngoài dải chiếm 1,5938% diện tích tấm. Phần trống trong dải chiếm 14,7924%, bao gồm mép trên dưới, hốc giữa mảnh và khe bắt buộc. Tức 90,27% phần bỏ trống nằm trong dải. Không thể coi toàn bộ là phần lấy lại được.

- Chỉ **3/1.000** bố cục có đủ diện tích của một bộ ở hai đầu cộng lại. Ngay cả cho phép gộp hai đầu và lấp kín tuyệt đối, nếu mọi bộ thêm chỉ dùng phần này thì trung bình tối đa 83,6331%.
- Nếu chỉ thay phần chiếm chỗ trong 25% cuối và giữ nguyên phần đầu thì 416 ca thiếu diện tích cho thêm một bộ. Trung vị mật độ cần trong phần cuối là 98,31%. Với 50% cuối, còn 48 ca thiếu diện tích và trung vị 91,93%. Diện tích trống bằng diện tích đoạn trừ phần đa giác cắt vào đoạn, có tính cả mảnh bắc qua ranh giới. Trên toàn tập nếu chỉ sửa 25% cuối và coi phần đó lấp kín được 100% thì trần 86,107%. Với 33% cuối là 87,361%. Các cận này không áp dụng cho cách dịch cả phần trước hoặc chèn vào hốc ở đầu tấm.
- **724/1.000** bố cục không còn chỗ cho ít nhất một mảnh bắt buộc nếu khóa cứng tất cả mảnh cũ. Với mỗi loại, chọn một tâm nằm trong mảnh và đo khoảng cách tới biên, bớt 0,1 mm rồi lấy đĩa lớn nhất trong các đĩa đã tìm. Mảnh mới dù xoay thế nào cũng chứa đĩa đó. Chia tấm thành các ô vuông và loại ô nếu tâm đĩa không thể cách mép đủ xa, hoặc khoảng cách từ tâm ô tới đa giác cũ gần nhất cộng nửa đường chéo ô nhỏ hơn bán kính. Khoảng cách tới tập cố định là hàm 1-Lipschitz. Chia tiếp ô còn nghi ngờ. Chỉ kết luận bị chặn nếu loại hết, ngay cả khi bỏ khe 1 mm. 276 ca còn lại chưa kết luận, không phải 276 ca thêm được bộ. Đây là phép kiểm số trên hình đã lưu.
- Mật độ trung bình trong dải là 84,9603%. Chỉ 5 ca có mật độ dải từ 90%, cao nhất 90,9109%. Đo trên dải của nghiệm đã xuất, không suy ra mật độ tốt nhất của ô riêng lẻ.

## 3. Đặc trưng để chọn bước đi

| Bộ đang có | Ca | Phủ tấm | Phủ trong dải | Phủ tấm cần cho bộ sau, TB | Ca bị chặn khi cố định |
|---|---:|---:|---:|---:|---:|
|≤10|125|80,52|83,72|90,07|42,4%|
|11–15|249|82,46|84,37|88,89|53,8%|
|16–20|236|83,99|85,07|88,73|73,3%|
|21–30|274|84,72|85,37|88,14|91,6%|
|≥31|116|86,04|86,38|88,56|97,4%|

Nhóm ít bộ nhìn có vẻ kém vì mỗi bộ chiếm diện tích lớn. Đừng xếp hạng cơ hội chỉ theo phủ thấp. Nhóm 21–30 có độ phủ cần cho bộ kế thấp nhất trung bình nhưng hầu hết phải di chuyển mảnh cũ. Có 390 ca trên toàn tập mà thêm một bộ vẫn chỉ cần phủ tối đa 88%, trong đó 132 ca thuộc nhóm 21–30 bộ. Đây là nhóm nên xem trước khi kiểm tra khả năng ghép hình. Ngưỡng diện tích không đảm bảo ghép được.

Độ lõm ở đây đo bằng 1 trừ tổng diện tích mảnh chia tổng diện tích bao lồi của từng mảnh, có tính số bản sao. Trong mỗi nhóm số bộ, chia theo độ lõm và so hai phần tư ngoài cùng.

| Bộ | Phủ trong dải ít lõm → nhiều lõm | Phủ cần cho bộ tiếp theo ít lõm → nhiều lõm |
|---|---:|---:|
|≤10|84,66 → 82,54|90,72 → 88,91|
|11–15|85,83 → 83,09|90,25 → 87,79|
|16–20|86,39 → 83,75|90,02 → 87,56|
|21–30|86,56 → 84,20|89,26 → 86,99|
|≥31|87,49 → 85,37|89,58 → 87,49|

Chênh mật độ dải 2,12–2,74 điểm cùng chiều ở cả năm nhóm. Đây là tương quan. Hốc lõm có thể quá hẹp để tận dụng. Muốn đo phần có thể phục hồi phải kiểm xem lồi của mảnh khác có vừa hốc sau khi chừa khe hay không. Không cộng chênh hai nhóm vào điểm của BOLT. Hai phần tư theo số mảnh mỗi bộ lại có mật độ dải 84,43% (9–19 mảnh) và 84,80% (30–40 mảnh) nên số mảnh đơn thuần chưa giải thích được khác biệt.

## 4. Quy mô thay đổi mà thuật toán phải chứng minh

Đặt dᵢ là mật độ dải hiện có. Giả sử có thể đạt dᵢ + g điểm phần trăm khi dựng dải mới, khai thác toàn tấm, làm tròn xuống số bộ nguyên và giữ nghiệm cũ nếu tốt hơn. Trong mô hình này, để đạt 85%, 88%, 89% cần g khoảng 2,81, 5,50, 6,59 điểm. Khi g = 6, có 886 ca tăng và 250 ca tăng từ hai bộ, trung bình 88,51%. Đây là phân tích độ nhạy, không phải dự báo. Nếu lấy cùng một mức mật độ khả dụng cho mọi ca, các mốc tương ứng là 87,44%, 90,63%, 91,49%. Hai mô hình khác nhau. Không lấy chúng làm điều kiện bắt buộc của từng ca.

Cận diện tích khi nới mảnh 0,5 mm trên mỗi phía và cho phép tấm rộng thêm 1 mm mỗi chiều còn khoảng 95,89% sau làm tròn. Buffer dùng xấp xỉ cung tròn, đây chỉ là kiểm tra sơ bộ, không phải chứng minh 89% khả thi. Riêng các dải n+1 còn thiếu dưới ngưỡng 2% từ nhánh ghép khối chỉ mang lại tối đa 0,2893 điểm nếu mỗi ca tăng một bộ.

## 5. Thử nghiệm có khả năng thay đổi cấu trúc

**Tách điều kiện đủ bộ khỏi từng ô.** Mục tiêu toàn tấm là vector Nq, với q là số lượng từng loại trong một bộ. Một ô không nhất thiết phải chứa đúng kq. Ví dụ bộ cần 1 A, 2 B và 1 C. Ghép ô thứ nhất gồm 2 A, 1 B, 1 C và ô thứ hai gồm 3 B, 1 C thì đủ 2 bộ. Chỉ dùng nếu đề cho phép hoán đổi bản sao giữa các bộ, gán lại nhãn sau khi kiểm đủ số lượng. Mọi mảnh giữ nguyên hình, không lật.

1. **Ghép theo cặp hình trước.** Dùng góc của cạnh, hốc và chiều dài tiếp xúc để sinh các tư thế của hai mảnh. Chấm theo diện tích khoảng trống bị kẹt, bề rộng sau ghép và khả năng lặp. Đo khe trên hình thật. Không ép cố định mọi cặp, chỉ dùng cặp tốt để khởi tạo.
2. **Tạo hai ô bù số lượng.** Bắt đầu với hai ô đủ bộ, đổi 1–3 mảnh giữa chúng. Cho một ô thừa vector δ, ô kia thiếu δ. Giới hạn số loại bị lệch để tránh bùng nổ tổ hợp. Lặp cặp ô hoặc dùng một ô bù ở đầu cuối. Khi một ô lặp nhiều lần, khoản thiếu phải nhân đúng số lần lặp. Phạt sớm nếu phần còn lại không đủ diện tích hoặc thiếu loại không thể bù. So với tìm tổ hợp các ô nguyên bộ ở [D](evidence/period/D/report.md) và [V2](../../../experiments/hybrid_v1/archive/v2/v2_mix.py), thay đổi nằm ở thành phần mảnh trước khi nén.
3. **Chấm cả dải hữu hạn.** Với mỗi phương án, đo chiều dài thực để đủ N, không chọn vì ô có hộp bao ngắn nhất. Khi tổ hợp đủ số lượng nhưng tràn, mở vùng kẹt ở nhiều vị trí rồi nén lại bằng gradient. Chỉ nhận sau kiểm số lượng, checker và margin. Đo N+2 khi N đã thành công. Nếu các cặp bù lại bị ép xuất hiện ngay cạnh nhau và chỉ còn một cách ghép, thuật toán đã trở về khối 2k cũ. Cần kiểm soát hiện tượng này bằng đối chứng.
4. **Dùng nhánh ô gốc để giữ điểm.** Trong 999 ca hợp lệ cũ, 139 ca tăng ở 300 giây. Nhánh ô đạt số bộ thắng mới trên 130 ca trong đó. Nhánh khối đạt số bộ thắng mới trên 24 ca, có trùng. Không gỡ nhánh gốc trước khi chứng minh hiệu quả. Với hai lõi cho ô gốc và một lõi thí nghiệm, vẫn phải so trên cùng 3 CPU. Không cộng hai lượt 120 và 300.

## 6. Thiết kế phép thử có thể bác bỏ giả thuyết

- **Kiểm kho ô trước**. Lưu kiểu mảnh, góc, cạnh tiếp xúc, khoảng dịch, số lượng từng loại, dải N, N+1 và N+2. Kết quả hiện chỉ có bố cục cuối. Không thể suy ra mọi ô từng thử.
- **Tách tác dụng**. Đo cùng trạng thái khởi đầu cho bốn phương án gồm ô nguyên bộ, ô nguyên bộ có ghép cặp theo hình, ô bù số lượng, và phối hợp cả hai. So thêm với một khối 2k tự do cùng số mảnh để tránh gán lợi ích do kích thước khối cho cách phân nhóm. Đo cỡ dải trung gian và số bộ cuối. Nếu chỉ giảm hộp bao nhưng không tăng số bộ hoặc lợi ích biến mất sau khi tính ô bù, loại.
- **Phân tầng**. Trên DEV, tạo 5 nhóm số bộ × 2 mức độ lõm × 2 mức phủ cần cho bộ tiếp theo. Chọn ngẫu nhiên khoảng 4 ca mỗi ô có dữ liệu, để riêng các họ chưa dùng. Ba seed, cùng runner cho từng cặp, 300 giây mỗi cấu hình. Kiểm P10, số ca giảm, mức giảm mạnh nhất, thời gian và tỷ lệ trên 90%. Tính lại trung bình theo tỷ trọng thật của từng nhóm. Bootstrap theo họ, không tách seed thành ca độc lập.
- **Dừng hoặc đầu tư**. Nếu mật độ dải gần như không đổi và chỉ thắng ở vài đuôi tấm, không đầu tư viết lại Rust toàn bộ. Nếu thí nghiệm tạo được nhiều dải hoàn chỉnh trên 90%, chạy kiểm tra độc lập với số bộ nguyên. Chỉ coi 88% có cơ sở khi đạt trên mẫu đại diện giữ riêng, giữ nguyên điều kiện chấm và không chắp kết quả giữa các lượt. Dữ liệu BTC đã được phân tích, không coi là kiểm thử mù.

## 7. Nguồn bổ sung và giới hạn chuyển giao

- [Smart nesting, Journal of Intelligent Manufacturing](https://link.springer.com/article/10.1007/s10845-023-02179-0) tách bài toán nhóm hình theo độ tương thích khỏi đặt hình. Bước đầu có thể đo bằng hình học, chưa cần học mạng đồ thị.
- [Hierarchical algorithm for large-scale irregular packing](https://journal.hep.com.cn/fitee/EN/10.1631/ENG.ITEE.2025.0080) phân loại theo diện tích và độ đầy rồi ghép đường viền. Hữu ích cho thứ tự ghép, chưa chứng minh mức tăng trên BTC.
- [Song và Bennell, column generation](https://ideas.repec.org/a/pal/jorsoc/v65y2014i7p1037-1052.html) xử lý nhu cầu bằng nhiều mẫu trên nhiều tấm. Ở đây phải ghép trên một tấm và đo chi phí đường nối.
- [Pairwise clustering](https://www.sciencedirect.com/science/article/pii/S0377221713005080) ghép các hình đồng dạng theo đặc trưng khớp. Thử cặp khác loại là đề xuất mở rộng. [Partial and full repack](https://www.sciencedirect.com/science/article/pii/S0305054823002629) có thao tác đổi, lấp, xếp lại với góc hạn chế.
- [GeoNest](https://arxiv.org/abs/2609.38863) gợi ý tìm nhóm cản trở. [Santa 2025](https://github.com/terry-u16/santa2025) cho ý tưởng nới vùng, chèn và nén. Cả hai có ràng buộc khác BTC. [Kazesalsa](https://github.com/Kazesalsa/garment-nest-2d/blob/main/src/solver.cpp) đã có chu kỳ và nhiều mẫu. Không tuyên bố các thành phần này là mới.

## Tái lập

[geometry_audit.py](geometry_audit.py) đọc output đã lưu, không đọc đề gốc hoặc chạy solver. [diagnose.py](diagnose.py) tạo bảng và hình. [ceilings.py](ceilings.py) tính cận số bộ nguyên. Các trị số dùng dấu phẩy thập phân trong báo cáo. CSV lưu số theo dấu chấm. Một seed, một lịch chia CPU, không suy ra mọi bố cục sẽ có cùng đặc trưng.
