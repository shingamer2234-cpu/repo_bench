# Quá trình phát triển BOLT

[README](../README.md) giới thiệu bản hiện tại. Tài liệu này ghi vì sao chuyển hướng và các thử nghiệm nào nên đọc trước khi cải tiến tiếp. Số liệu của từng đợt có mẫu và đối chứng riêng.

## 1. Xếp từng mảnh với PackingSolver

Nhóm bắt đầu bằng cách thử xếp đủ N bộ trong tấm cố định. Các góc theo cạnh và hộp bao giúp tránh bỏ mảnh vừa khít nhưng ban đầu nằm nghiêng. Khe dựng được chừa rộng hơn 1 mm, kết quả qua checker độc lập và ghi sớm.

Giới hạn xuất hiện khi phải tìm lại vị trí của hàng trăm mảnh giống nhau. Lấy mảnh gần hốc ra rồi đặt lại chưa thêm được bộ trên tám ca đầu. Trên DEV40, PackingSolver đạt 782 bộ, độ phủ 80,57%. [Báo cáo các vòng đầu](reports/CODEX_E2E_REPORT.md) · [bản cũ](../solver/solve_legacy.py).

Ở DEV40, đây là bản tích hợp dựa trên PackingSolver của nhóm, không phải lượt engine upstream mới. Để tách hai mốc, nhóm bổ sung phép đo engine gốc kèm lớp thử số bộ và G2 đóng băng trên cùng 1.000 BTC, cùng runner, seed 42, ba CPU và 120 giây mỗi bản. PackingSolver đạt 17.842 bộ, phủ 77,17%; G2 đạt 18.952 bộ, phủ 81,79%; cả hai 1.000/1.000 hợp lệ, đúng hạn. Engine giữ nguyên nguồn upstream; lớp ngoài chỉ chọn mục tiêu số bộ rồi gọi feasibility. Giai đoạn PackingSolver ban đầu có trước NestBench; lượt bổ sung này chưa đo engine gốc trên 4.100 ca mở rộng. [Rows, cấu hình và phạm vi đối chứng](../results/ps_g2_btc1000/README.md).

## 2. Dựng và dùng lại khối

Một khối chứa đủ một hoặc vài bộ. Nhóm dùng Sparrow để thu ngắn khối, sau đó ghép các khối trên tấm. DEV40 đạt 788 bộ, phủ 81,19%. Tuy vậy, 27/40 ca hết thời gian trước lần thử thêm bộ. Bài toán điều khiển thời gian quan trọng ngang chất lượng khối.

Phiên bản parity_i1 bổ sung ghép theo biên, khởi tạo nén từ dải đã ghép và ghi checkpoint. Trên BTC1000, tăng 197 bộ so bản cũ, 1.000/1.000 hợp lệ. Mốc này vẫn được giữ tại [solver/solve.py](../solver/solve.py). [Số liệu](../results/i1_btc/BTC_FIX_SUMMARY.md).

Nhóm thử khối lớn hơn và nén lâu hơn. VAL49 tăng 45 bộ nhưng BTC790 giảm 73. Chọn nghiệm tốt nhất chỉ bảo vệ những nghiệm đã tìm được trong lịch mới. Nếu mất thời gian dựng khối và chưa tái tạo được nghiệm control cũ, vẫn có thể thua. [Vòng 5](reports/CODEX_E2E_ROUND5_REPORT.md).

## 3. W và M1, nén phần còn vượt mép

Giữ khối nhỏ làm điểm xuất phát cho khối lớn giúp giảm việc dựng lại. Với dải n + 1 bộ đã gần vừa tấm, nhóm bổ sung gradient giải tích và nhiều khởi tạo để dịch, xoay mảnh.

Trên BTC790 × 3 seed, W dùng bước nén Sparrow đạt 44.488 bộ. M1 dùng nén tinh ở ngưỡng 1% đạt 44.710, tăng 222. M2 mở ngưỡng lên 2% đạt 44.727 nhưng thêm 6,16 giây/lượt so M1. CI cho 17 bộ tăng thêm là [−7; +41], nên giữ M1. Mã C1–C2 giống nhau giữa các phương án nhưng thời gian thực có thể tạo ra khối khác nhau. [M1](reports/M1.md) · [mã nén](../experiments/m1/native/).

## 4. G2, thử trên nhiều dạng hình

Phân phối BTC chưa đủ để đánh giá mảnh tròn, hốc sâu, đa giác nhiều đỉnh và kích thước chênh nhau lớn. Nhóm chuyển sang MULTI17 để so riêng rập may, stress, ca biên và dữ liệu chuyển đổi.

G2 thêm bước cho mảnh đi qua đường ghép trước nén tinh. So F4 trên DEV880 × 3 seed, tổng tăng 72 bộ và 0,127 điểm độ phủ, tốn thêm 5,92 giây/lượt. [Phân tích](reports/G2.md) · [mã G2](../experiments/g2/README.md).

Nhóm thử đặt mảnh theo xung đột, ô lặp hỗn hợp và kết hợp hai cách. Phép đo abc2 chưa cho CI tách khỏi 0. Các bản này giữ trong [G2 archive](../experiments/g2/archive/). [Danh sách trước G2 và mốc khôi phục](EXPERIMENTS.md).

Khi chạy G2 trên 4.010 ca NestBench, đạt 85.286 bộ, phủ 66,24%. Có 46 ca xoay chéo trả 0 vì bộ lọc góc. Đây là bằng chứng cần sửa trường hợp hình học cụ thể trước khi chỉ tăng thời gian nén.

## 5. ULTIMATE và Final, sửa engine cùng cách điều phối

Nhóm kết hợp các hướng còn giá trị vào nhánh chính, sửa hướng xoay và điều kiện dừng, thay đổi phần tìm kiếm Rust để chỉnh theo vùng. Với phần vượt nhỏ, theo dõi tốc độ giảm điểm phạt để dừng lần thử không tiến triển.

Trong phép so DEV40 và GUARD62, mỗi ca ba seed, bản cho nén sau mở biên tới 4% tăng tổng 24 bộ và thêm 7,38 giây/lượt. Đây là tác động của cả ngưỡng và điều kiện dừng, chưa đo riêng hai thành phần. Mốc 2% về sau ở nhánh ô là điều kiện riêng.

Final còn thử tận dụng phần cuối các khối và phần dư. Các phép sửa engine không được gộp thành một tuyên bố “Rust tăng X%”. Mã đúng bản đo nằm trong [frozen](../experiments/hybrid_v1/frozen/) và [patch Rust](../experiments/hybrid_v1/build/rust/U.diff).

## 6. HYBRID V1, hai cách dựng tìm song song

Khối gọn cho từng bộ có thể chưa tạo ra chỗ nối tốt khi lặp cả tấm. Nhóm dùng nhánh tìm ô của VinhTg để thử trực tiếp một mẫu chính và các ô phụ, chạy cùng Final. Hai nhánh chia ba CPU, có hạn giờ chung và chọn kết quả qua checker/margin.

Trên 72 ca khó, V1 và Final đều đạt margin ở 72/72 ca. Bộ giải đầy đủ của Vinh có 66/72 ca đạt margin nội bộ. Không dùng điểm checker trước margin làm kết quả hợp lệ cuối. [Báo cáo chi tiết](../results/hybrid/hard72/REPORT.md).

Trên mini310 so cặp cùng máy, Final đạt 7.553 bộ, V1 đạt 7.637. Tăng 84 bộ và 0,742 điểm độ phủ, thêm 18,57 giây/lượt. Thắng/hòa/thua 61/231/18. Đây là một lượt mỗi bản, chưa đo biến thiên nhiều seed. [Rows và CI](../results/hybrid/mini310/REPORT.md).

V1 được đóng băng rồi chạy đủ 5.010 ca. Đạt 108.533 bộ, phủ trung bình 72,450%, 5.009 lượt hợp lệ. Riêng BTC phủ 82,963%. Có một timeout được tính 0 và giữ trong tổng. [Full5010](../results/hybrid/full5010/REPORT.md).

## 7. Những hướng sau V1 chưa được chọn

| Hướng | Kết quả cần nhớ | Quyết định |
|---|---|---|
| Chia sẻ khối, đổi CPU, raster cùng nhau trong V2 | Mini310 +10 bộ, CI độ phủ chứa 0. Mẫu khó72 −57 bộ, gồm một timeout | Giữ V1 |
| V2 sửa hạn giờ | Sáu ca chậm nhất đều qua smoke, chưa đo lại toàn tập | Giữ làm nhánh tham khảo |
| Khởi tạo theo tiếp xúc | 36 ca × 3 seed, −15 bộ | Chưa mở rộng |
| Rust R1, ghép cụm và nén theo vùng | LOSS260 × 3 tăng 112 bộ. GUARD64 × 3 giảm 27 | Có giá trị với khung U, chưa ổn định theo nhóm |
| Chọn V1 hay R1 theo hình dạng | Đã dừng với 249 cặp, 83/160 ID đủ ba seed. Tổng giảm 3 bộ | Chưa áp dụng, không chạy bù |

Tập 260 ca được chọn từ những ca từng thua, nên mức tăng trên đó không đại diện toàn phân phối. 219 ca có đối chứng trùng SHA, 41 chỉ đối chiếu được mã và diện tích theo bảng Vinh. 64 ca bảo vệ giúp phát hiện việc cải thiện ca khó làm giảm kết quả nơi khác. [Tổng kết dừng](../results/hybrid/stability/STOP_REPORT.md).

## 8. Tiếp tục từ đâu?

Dùng V1 đóng băng làm đối chứng. Ưu tiên tránh mất bộ ở các nhóm đã biết hơn là chỉ tăng tổng trên tập thua. Ví dụ Rust R1 đưa các khung U 040/090 lên 24 bộ qua ba seed nhưng làm disk_0088 giảm từ 33 xuống 30.

Mỗi thay đổi nên giữ riêng chất lượng khối sau dựng, kết quả sau ghép, độ dư và mục tiêu n + 1, thời gian còn lại, nhánh cuối được chọn và lý do loại nghiệm. Chỉ tăng chất lượng khi toàn sơ đồ hợp lệ và đủ bộ. Không lấy kết quả tốt nhất của các đợt khác nhau để dựng một “solver” chưa thực sự chạy trong 120 giây.
