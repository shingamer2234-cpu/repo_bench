# BOLT · Xếp bộ rập lên vải

**B**lock **O**ptimization and **L**ayout **T**ightening for Complete-Set Garment Nesting

Xếp nhiều **bộ rập hoàn chỉnh** nhất trên một tấm vải trong thời gian cho phép. Mảnh được xoay, cấm lật gương và co giãn, nằm trọn trong tấm và cách mảnh khác ít nhất 1 mm. Bộ thiếu một mảnh không được tính.

[Đề thi và tài liệu BTC](https://drive.google.com/drive/folders/1qbiFZDVQR2JTLp1Ldg--HhynToMFABuj) · [Proposal mới nhất, đủ 5.100 ca](docs/proposal/ITHackathon_5100.pdf) · [Docs chính](https://docs.google.com/document/d/1SlCEXWrLN_4wvJboAZExR6BKYkx-PgC5nmmBeCqXxaQ/edit) · [Lịch sử phát triển](docs/DEVELOPMENT.md) · [Nguồn và giấy phép](THIRD_PARTY.md)

## Hai mốc kết quả trên 1.000 ca BTC

| Cấu hình | Thời gian mỗi ca | Số bộ | Phủ trung bình | Hợp lệ đúng hạn |
|---|---:|---:|---:|---:|
| BOLT time-guard dùng cho báo cáo và web | 120 giây | 19.236 | 83,02% | 1.000/1.000 |
| HYBRID V1 gốc với lịch tìm kiếm dài hơn | 300 giây | 19.379 | 83,61% | 1.000/1.000 |

Hai bản cùng dùng ba lõi CPU. Bản 300 giây là thử nghiệm riêng trên BTC. Báo cáo 5.100 ca vẫn dùng hạn 120 giây.

**Đọc theo chủ đề**

- [Bài toán](#problem) · [Cách BOLT xếp rập](#algorithm) · [Lịch sử từ PackingSolver tới HYBRID](#history)
- [Kết quả BTC](#btc) · [5.100 ca vòng loại](#results) · [Đối chứng ngoài BTC](#nest) · [Hai nhánh trong 300 giây](#branches)
- [Phân tích hình học](#geometry) · [Khả năng đạt 85–89%](#target) · [Các thử nghiệm đã dừng](#lessons)
- [Hướng phát triển](#plan) · [Cách đo đối chứng](#test) · [Tài liệu tham khảo](#refs)
- [Lệnh chạy bản 120 giây](#run) · [Kiểm tra số liệu](#verify) · [Tra cứu mã cũ](#archive) · [Cấu trúc repo](#files)

[Bản báo cáo riêng](docs/research/bolt300/BOLT_300S_TONG_HOP.md) · [Biểu đồ PDF](docs/research/bolt300/BTC_FRONTIER.pdf) · [Kết quả từng ca](docs/research/bolt300/data/PAIRED_COVERAGE.csv)

<a name="problem"></a>

## 1. Bài toán và cách đọc điểm

Một ca BTC gồm tấm vải 6.000 × 1.500 mm cùng danh sách mảnh của một sản phẩm. Các mảnh được dịch chuyển và xoay theo luật đầu vào, giữ nguyên hình, không lật. Khoảng cách giữa hai mảnh phải đạt 1 mm. Đội dùng thêm ngưỡng kiểm tra nội bộ 1,0001 mm. Thiếu một mảnh bắt buộc thì sản phẩm đó chưa được tính.

Gọi **n** là số bộ hoàn chỉnh, **w** là diện tích một bộ chia diện tích tấm, tính theo phần trăm. Độ phủ của ca bằng **n × w**. Độ phủ trung bình là trung bình cộng của từng ca. Một ca quá giờ được tính 0, dù tệp đã ghi có bố cục hợp lệ về hình học.

Ví dụ, thêm một bộ ở ca có w = 8% và mất một bộ ở ca có w = 3% thì tổng số bộ giữ nguyên, nhưng độ phủ trung bình của 1.000 ca tăng 0,005 điểm phần trăm. Vì thế cần theo dõi đồng thời **số bộ, độ phủ và số ca giảm**. Khi biết thang điểm chính thức của chung kết, đối chiếu thêm đúng công thức chấm đó.

<a name="algorithm"></a>

## Thuật toán hoạt động thế nào?

Một **khối** là cách xếp sẵn một hoặc vài bộ. Một **ô** là mẫu chính được chọn để lặp dọc tấm. Cả hai đều chứa cụm mảnh, nhưng cách chọn và sử dụng khác nhau.

1. **Đọc rập và kiểm tra hướng đặt.** Tính giới hạn số bộ theo diện tích. Xét góc xoay phù hợp trước khi kết luận mảnh quá khổ.
2. **Nhánh ghép khối.** Sparrow dựng khối, dùng lại khối nhỏ để khởi tạo khối lớn. Chọn tổ hợp khối theo số bộ và chiều dài, thử xoay 180° để phần lồi lọt vào chỗ lõm. Giữ sơ đồ n bộ hợp lệ, đồng thời thử dải n + 1 bộ.
3. **Rút ngắn dải.** Cho từng mảnh đi qua đường ghép để tận dụng hốc bên cạnh. Khi độ dư sau bước này không quá 4%, thử tinh chỉnh bố trí bằng gradient giải tích từ nhiều cách xếp ban đầu. Dừng lần thử ít tiến triển và giữ nghiệm hợp lệ đã có.
4. **Nhánh lặp ô.** Dùng cách tìm ô của VinhTg, chọn ô chính theo mật độ và đo bước lặp thực tế. Dựng ô phụ để tận dụng cuối tấm. Nhánh này có thể thử nén khi dư tối đa 2% và còn ít nhất 20 giây.
5. **Chia tài nguyên và chọn kết quả.** Hai nhánh chia ba lõi, cùng một đồng hồ. Ưu tiên hai lõi cho ghép khối khi bộ có ≤ 8 mảnh hoặc tổng đỉnh có tính số lượng > 1.800. Các trường hợp còn lại ưu tiên lặp ô. Chỉ chọn sơ đồ qua checker và margin, hòa chọn ghép khối.

Với `time-guard`, nhánh ô dừng tìm ở giây 108, nhánh khối ở 110, chờ nhánh ô tới 110,5. Dùng lại kết quả kiểm tra khi checkpoint trùng từng byte với bản đã kiểm. Khoảng còn lại dành cho chọn và ghi kết quả. Bản `v1` đóng băng giữ mốc 113/116/116,5 để tái hiện số liệu lịch sử.

<a name="history"></a>

## 2. Nhật ký nghiên cứu từ bộ giải đầu tiên đến BOLT

Đọc phần này khi muốn thử lại một ý tưởng cũ. Mỗi lần gặp chữ **C**, **B** hoặc **R1**, hãy tra cùng tên đợt đo. Nhóm từng dùng lại cùng một chữ cho nhiều thay đổi. Chẳng hạn C ở thử nghiệm W là bản parity_i1, còn C trong GEO53 là cách ghép dải theo hình. DEV40 cũng có nhiều danh sách khác nhau.

Để hình dung cả quá trình, giả sử đã xếp được 20 bộ. Bộ thứ 21 vừa đủ diện tích nhưng khi ghép vào lại thò ra ngoài 120 mm trên tấm dài 6.000 mm. Nhóm đã lần lượt thử bốn cách. Ban đầu, nhóm cho máy xếp lại toàn bộ 21 bộ. Sau đó, nhóm giữ những cụm mảnh đã xếp tốt để khỏi làm lại từ đầu. Khi đường nối giữa các cụm trở thành vật cản, nhóm cho phép mảnh đi qua đường nối. Cuối cùng, nhóm tìm thêm một mẫu có thể lặp sát nhau ngay từ đầu. Con số 20 và 21 ở đây chỉ để minh họa. Các bảng bên dưới dùng kết quả thực.

| Giai đoạn | Điều thay đổi | Bằng chứng và quyết định |
|---|---|---|
| PackingSolver → khối Sparrow | Dùng lại cách xếp của một cụm thay vì xếp lại cả tấm | DEV40 đạt 782 → 788 bộ, 80,57% → 81,19% |
| `parity_i1` | Ghép biên, khởi tạo nén từ dải đã ghép, ghi nghiệm sớm | BTC1000 tăng 197 bộ so bản cũ, 1.000/1.000 hợp lệ |
| W → M1 | Tinh chỉnh bố trí bằng gradient giải tích và nhiều điểm khởi tạo, ngưỡng 1% | BTC790 × 3 seed tăng 222 bộ, 44.488 → 44.710 |
| M1 → G2 | Mở biên trước tinh chỉnh bố trí, chọn cách đặt theo dạng rập | MULTI17 DEV880 × 3 tăng 72 bộ so F4, tăng 0,127 điểm độ phủ |
| G2 → ULTIMATE Final | Sửa hướng xoay, lịch dừng và engine Rust, thử nén đến độ dư 4%, xử lý phần cuối dải | Từng thay đổi đo trên mẫu nhỏ. Không gán toàn bộ mức tăng cho riêng Rust |
| Final → HYBRID V1 | Ghép khối và lặp ô tìm độc lập, chia chung ba CPU | So cặp mini310, 7.553 → 7.637 bộ, +0,742 điểm, thắng/hòa/thua 61/231/18 |
| Sau V1 | Chia sẻ khối, đổi CPU, raster, khởi tạo tiếp xúc, Rust mới và bộ chọn theo hình dạng | Có ca tăng nhưng mất bộ ở tập bảo vệ. Giữ V1 cho báo cáo |
| V1 time-guard | Dừng tìm kiếm sớm hơn, dùng lại kiểm tra checkpoint trùng byte | BTC1000 đạt 1.000/1.000 hợp lệ, 19.236 bộ, phủ 83,02%, thời gian tối đa 112,23 s |

Mỗi dòng là một phép đo riêng. Không cộng các mức tăng giữa những tập khác nhau. [Diễn giải các quyết định và mã còn giá trị](docs/DEVELOPMENT.md) · [Thử nghiệm trước G2](docs/EXPERIMENTS.md).

### 2.1. Vì sao cần checker độc lập và nhiều bộ dữ liệu?

Một tệp có thể đọc được nhưng thiếu mảnh, một bố cục có thể đúng hình mà quá giờ, hoặc một chương trình có thể thoát bình thường dù chỉ chạy được cách xếp đơn giản nhất. Vì thế cần lưu riêng trạng thái tiến trình, số bộ trước chấm, số bộ được tính và lý do loại.

- **Đầu vào.** Với dữ liệu tự xây, kiểm hình, số lượng, trùng lặp, nguồn và họ rập. Một bố cục mẫu xếp đủ một bộ chứng minh ca đó có cách giải. Nếu cách xếp hàng không dựng được mẫu, chưa thể kết luận ca đó vô nghiệm.
- **Đầu ra.** Đọc lại JSON, kiểm đủ đúng số mảnh mỗi loại, phép xoay và dịch, biên tấm, khe thật, thời gian. Thử cả nghiệm đúng và nghiệm cố ý bỏ mảnh. Tách điểm checker gốc khỏi ngưỡng an toàn do đội đặt thêm.
- **Chất lượng và độ bền.** BTC dùng để theo dõi mục tiêu chính. MULTI17 có thêm 400 ca FittedGenes, 200 ca chuyển từ GarmentCodeData và 100 ca ESICUP cùng các nguồn khác. Tập 880 ca phát triển chỉ là một phần kho. Phải giữ các biến thể cùng họ trong cùng nhóm khi chia dữ liệu và tính độ bất định. [Nguồn, phép chuyển đổi và cách kiểm](docs/research/bolt300/evidence/multi17/PROVENANCE.md).
- **Mẫu khó.** LOSS260 lấy từ những ca từng thua, nên dễ thấy cải thiện khi đo lại. Trong đó 219 ca đối chiếu được hash, 41 ca chỉ đối chiếu được mã và diện tích. GUARD64 kiểm xem cách sửa có gây hại ở nơi khác. [Danh sách và cách chọn](docs/research/bolt300/evidence/nest4100/stability/REPORT.md).

### 2.2. Từ xếp từng mảnh đến xếp theo khối

#### Những lần thử đầu tiên, trước khi dọn repo

Các liên kết trong bảng trỏ tới đúng bản lưu ngày trước khi dọn kho, commit `7f06be0c`. Trong các báo cáo này, WA là diện tích vải còn thừa. Giảm 2,70% **lượng vải thừa** khác với tăng 2,70 **điểm phần trăm độ phủ**.

| Thử nghiệm | Thiết lập và quan sát | Vì sao đổi hướng |
|---|---|---|
| [Bản chạy đầu](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_E2E_20261210/E2E_RESULTS.md) và [checker độc lập](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_CHECKER_20261210/BENCHMARK_RESULTS.md) | Windows, i5-12500H, 40 giây, seed 42. Chọn năm ca theo diện tích bộ và một ca kiểm tra nhanh. Xếp đơn giản phủ 61,33%, dùng PackingSolver đạt 75,11%. Checker khớp 61/61 ca mẫu, qua 86 bài kiểm tra và đã kiểm tra cấu trúc 1.000 đầu vào. | Sáu ca giúp phát hiện lỗi sớm. Kiểm tra được 1.000 đầu vào không có nghĩa đã giải đủ 1.000 ca. |
| [Mảnh vừa khít](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_FIT_FIX_20261210/RESULTS.md) | 10 đầu vào, 48 lượt, 40 giây, seed 42/43. Bỏ phần lùi vào mép, dùng đúng đường kính hình tròn, ma trận nguyên cho góc vuông. Khe tìm kiếm từ 1,05 về 1 mm cho PackingSolver và 1,001 mm cho Sparrow. | Một khe phòng sai số có thể loại mất nghiệm vừa khít. Ở set_000376, PackingSolver từ 34 lên 35 bộ. Có ca Sparrow giảm một bộ. Khe chấm vẫn là 1 mm. |
| [Chọn lịch thử số bộ](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_PS120_20261210/RESULTS.md) | 96 lượt, 40 ca chia 4/24/12, hạn 120 giây. Trên 12 ca cuối, lịch gốc phủ 77,88%, adaptive 77,95%, frontier 77,68%. | Adaptive chỉ thắng một và thua một. Riêng set_000413 giảm 33 xuống 31. Nhóm giữ cách cũ để làm đối chứng. |
| [Đổi cách tìm nghiệm](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_PS_DEEP_20261210/RESULTS.md) | 116 lượt đủ ngân sách và 72 lần thăm dò ngắn. Trên 36 ca đánh giá seed 42, research_search đạt 78,10% so với 77,49%, thắng 4, hòa 32, không thua. Vải thừa giảm 2,70%. | Giữ research_search kết hợp local_feasible. Thời gian trung bình tăng từ 99,96 lên 110,61 giây. |
| [Dùng lại bố cục làm điểm xuất phát](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_PS_WARM_20261210/RESULTS.md) | Kaggle, 3 CPU, 120 giây, seed 42/314159/271828. 60 lượt phát triển và 432 lượt đánh giá. Trên 36 × 3, đối chứng 78,10%, continuous_prior 74,15%, ladder_cold 78,03%, ladder_warm 77,74%. | Khi tiếp tục từ bố cục cũ, thắng 3, hòa 94, thua 11. Việc tiết kiệm công dựng ban đầu chưa bù được những lần mắc kẹt ở bố cục cũ. |
| [Nhấc một số mảnh rồi xếp lại](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_PS_GEOM_20261210/RESULTS.md) | 52/52 lượt hợp lệ. Ở 20 giây các bản hòa. Ở 60 giây chọn ngẫu nhiên thắng một trong bốn cặp. Ở 120 giây chọn ngẫu nhiên hòa 7, thua 1, còn chọn theo hình học hòa cả 8. | Một lần thắng ở ngân sách ngắn không lặp lại khi chạy đủ giờ. Chuyển sang mẫu chủ động tạo tình huống khó. |
| [Tập thử chịu lỗi](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_STRESS_20261211/RESULTS.md) và [tách từng thay đổi](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_ABLATION_20261211/RESULTS.md) | 48/48 lượt qua kiểm tra. Ca mảnh dài needles tăng 63 → 68 ở hai seed. Sau đó chạy 108 lượt cùng quy tắc thời gian. Riêng needles trên 12 seed, dựng từ đầu được 63 bộ, giữ cả bố cục 66,58, nhấc ngẫu nhiên 66,50, nhấc theo hình 67,25. | Phần lớn lợi ích đến từ bố cục khởi đầu. Chọn theo hình hơn giữ nguyên 0,67 bộ mỗi seed, khoảng 95% từ 0 đến 1,33. Có ba seed thua. |
| [Khớp loại và số mảnh bị nhấc](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_MATCHED_20261211/README.md) | Lần đầu cách chọn theo hình nhấc 29 mảnh dạng kim và không nhấc thanh. Chọn ngẫu nhiên có thể nhấc cả thanh. Kế hoạch 96 lượt giữ cùng cơ cấu loại mảnh để so riêng vị trí. | Bản lưu này chỉ xác nhận kế hoạch. Chưa tìm thấy bảng kết quả đủ để kết luận cách chọn vị trí nào tốt hơn. |
| [Giới hạn góc](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_SPARROW_20261211/RESULTS.md) | 36 ca × 3 seed, hạn 120 giây. Đối chứng 1.938 bộ, bốn góc vuông 1.964, chỉ 0° và 180° đạt 1.976. Bản hai góc thắng 36, hòa 72, không thua, vải thừa giảm 6,20%. | Bớt hướng cần thử giúp tập trung thời gian trên mẫu rập đã thẳng trục. Mẫu này không đại diện cho mảnh nhập ở góc nghiêng. |
| [100 ca để riêng](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_HOLDOUT_20261212/RESULTS.md) và [bản ngày 13/12](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7f06be0c3970ec7e5c3c691ac558ce9ccb83ae04/_research/IT_Hackathon_2026_FINAL_20261213/RESULTS.md) | Lượt 100 ca đầu dùng 2 CPU, năm nhóm diện tích, phủ 79,86%, đủ 100 hợp lệ. Bản sau canh hướng mảnh nghiêng, dùng khe 1,02 mm và xoay rất nhỏ, chạy 1.000 BTC trên 3 CPU, dành 100 giây cho engine và 5 giây xử lý sau. | Cần ghi cấu hình máy cùng kết quả. Không dùng chênh lệch giữa 100 ca và 1.000 ca để đo tác dụng riêng của đổi góc. |

#### Phân biệt các mốc PackingSolver

**Ba mốc dễ nhầm.** PackingSolver nguyên gốc có lớp thử số bộ đạt 17.842 bộ ở phép đo 1.000 BTC về sau. Bản nhóm từng dùng bổ sung các góc 0° và 180°, hướng của hình chữ nhật bao nhỏ nhất, khe dựng 1,02 mm và dịch rất nhỏ để tránh tình huống vừa khít bị loại. Mốc lịch sử của bản tích hợp là 18.606. Khi chạy lại cùng parity_i1, đối chứng đạt 18.615. Chênh lệch giữa các lượt này không đủ để quy riêng cho việc chỉnh góc.

Trên mẫu DEV40 ban đầu, xếp từng mảnh đạt 782 bộ, phủ 80,57%. Dựng khối bằng Sparrow rồi ghép đạt 788 bộ, phủ 81,19%. Dù vậy, 27/40 ca hết thời gian trước khi thử thêm bộ. Từ đây, câu hỏi của nhóm chuyển sang việc nên dành bao lâu để dựng khối và khi nào cần giữ lại phương án đang có. [Lịch sử](docs/DEVELOPMENT.md) · [Mã và cách khôi phục](experiments/README.md).

**Ví dụ về việc chọn sai số bộ cần thử.** Ở ca `serialization_precision`, bản cũ xếp 71 × 33 = 2.343 bộ theo hàng. Máy thử thẳng 3.371 bộ rồi hạ từng bộ. Sau 120 giây mới thử tới 3.368, không tìm được bố cục thay thế. Khoảng 2.344–3.367 chưa được tìm tới. Khi mục tiêu cách xa nghiệm đã có, nên thu hẹp khoảng tìm kiếm trước khi lần lượt thử từng số. [Chẩn đoán](docs/reports/MANY_KITS_DIAG.md) · [11 ca biên ở 20 và 120 giây](docs/reports/EDGE_VS_MINH.md).

### 2.3. Năm vòng kiểm tra toàn quy trình

Các vòng dưới đây chủ yếu dùng seed 42, 3 CPU và hạn 120 giây. Mốc 110 giây là điều kiện nội bộ ở những vòng có ghi rõ. “Thua nhiều nhất” đo mức giảm trên một ca, không phải tổng các ca giảm.

| Đợt | Thay đổi và kết quả | Điều cần nhớ |
|---|---|---|
| [1](docs/reports/CODEX_E2E_REPORT.md) | Dành 35 giây nén thêm bộ, DEV +2 nhưng BTC +0. Chạy ba lần dựng mới kèm SIMD và khối 24–40 mảnh, DEV −9 và BTC −10. Dò 23 tham số có 370/400 cặp đo được. Ghép cặp hình học tăng 10 trên DEV và 5 trên VAL nhưng khoảng tin cậy chạm 0. | Có lần rút ngắn dải nhanh hơn nhưng cuối cùng mất 3 bộ trên BTC. Bản được giữ tăng 110 bộ trên BTC790, song có ca giảm 8 và thua Minh 19 bộ trên 33 ca. |
| [2](docs/reports/CODEX_E2E_ROUND2_REPORT.md) | Hai mốc cắt 55 và 65 cùng tăng 2 bộ ở DEV. Một lần gọi dự phòng chỉ còn 9,8 giây. Khe 1,006 mm cho 1.239 so với 1.245 trên VAL. Hai phương án lặp tạo dải hợp lệ ở 12 và 30 trong 40 ca, không lần nào được chọn. | Khe 1,006 giảm **6** bộ trên VAL. Bản giữ lại vẫn là control90. Đo lại trên cùng mẫu cho +110 ở BTC790, −16 so Minh trên 33 ca. Không cộng hai lần +110. |
| [3](docs/reports/CODEX_E2E_ROUND3_REPORT.md) | Áp mốc cắt cho mọi khối và khe 1,01 mm. DEV40 đạt 984, còn bản mặc định 950 và đối chứng mạnh 992. Hạn dự phòng thấp nhất 38,92 giây. | So mặc định tăng 34, nhưng so đối chứng trực tiếp giảm 8. Dừng sau DEV. |
| [4](docs/reports/CODEX_E2E_ROUND4_REPORT.md) | Chạy cùng cấu hình để ước độ dao động, đặt ngưỡng tăng hơn 8,3267 bộ trên mẫu đó. Bản đủ thay đổi −8. Bỏ bộ canh giờ +5. VAL49 giảm 4, khoảng 95% từ −18 đến +4, ca tệ nhất −6. | Không có cấu hình nào vượt ngưỡng trên DEV. Kiểm 40 bố cục đều đã chạm ít nhất một mép, nên bỏ giả thuyết chừa thừa 1 mm ở cả bốn mép. |
| [5](docs/reports/CODEX_E2E_ROUND5_REPORT.md) | 12/15 ca thua trong 33 tham chiếu thiếu diện tích ở cuối tấm. Giữ mảnh cũ rồi chèn thêm bộ thành công 0/38. Dựng khối 1–4 bộ và nén lâu khiến 36/37 khối ngắn hơn nhưng DEV chỉ +4. | Cần kiểm cả dải sau khi ghép. Khối ngắn hơn chưa chắc làm toàn tấm chứa thêm sản phẩm. |

**Vòng 5 cho thấy vì sao chỉ lấy nghiệm tốt nhất vẫn có thể thua.** Ban đầu VAL49 tăng 15 bộ nhưng một ca giảm 5. Sau khi dựng lại phương án an toàn, ca đó đạt 92 bộ. Lượt VAL mới tăng 45, nhưng ở 790 ca BTC lại giảm 73, với 30 thắng, 652 hòa và 108 thua. Nhánh dự phòng dùng khe 1,02 mm chạy một cách tìm khác với control90. Lấy số lớn hơn chỉ giữ được những phương án mà chương trình đã thực sự tạo ra.

Khi gọi đúng control90, một ca 2.952 mảnh cần 108,86 giây nhưng tiến trình bao ngoài cắt ở giây 107. Chưa kịp ghi bố cục 82 bộ, máy trả về một bộ. Sau khi chuyển thời điểm ghi lên sớm, ca kiểm tra lấy lại đủ 82. Trên VAL49, 49/49 tệp đối chứng nội bộ đều được bảo toàn, nhưng 5C thêm **0** bộ so với chính các tệp ấy. So với đối chứng chạy độc lập, tổng giảm 6. Sửa lỗi lưu kết quả là cần thiết, còn lợi ích của 5C chưa được chứng minh.

### 2.4. Kiểm tra bản chạy trên máy chấm và so với Minh

- [parity_i1](results/i1_btc/BTC_FIX_SUMMARY.md) chốt hạn nén ở giây 103 và hoàn tất ở giây 107. Trên 790 ca đầu tăng 157 bộ, 210 ca còn lại tăng 40. Tổng cùng lượt 18.615 → 18.812, đủ 1.000 ca hợp lệ.
- [Minh v16 và bản fd8f502](docs/research/bolt300/evidence/REF/SUMMARY.md) chạy 33 ca × 3 lần, 120 giây, 3 CPU. Đội đạt 688/690/693, Minh đạt 699/698/699. Trong 72 cặp hòa số bộ, đội nhanh hơn 21, Minh nhanh hơn 51. Mỗi bên đều hợp lệ 99/99. Đây là đối chứng trước HYBRID. Không dùng để xếp hạng V1 300 giây.
- [Tắt sớm và nén cuối](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7020863dad4151a575fef3ae229bd77bc3ffdb5b/docs/reports/CODEX_PARALLEL_REPORT.md) ước tính từ 139 lượt I1 và 73 lượt parity. Thiếu số bộ trước pha cuối ở 77 lượt. Trên 30 dải đã lưu, E0/E1/E2 đưa vừa tấm 4/6/8 lần, mỗi bản chỉ đạt 26/30 hợp lệ. Không đưa vào bản thi.
- [Tương thích Linux](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/7020863dad4151a575fef3ae229bd77bc3ffdb5b/results/portable_bin/SUMMARY.md) cho thấy trên Ubuntu 20.04, bản cũ trả mã thành công nhưng chỉ chạy xếp hàng trong 0,33–0,38 giây. Bộ thực thi tương thích khôi phục C2, thêm 6 và 3 bộ ở hai ca kiểm tra. Khi thử máy mới, cần kiểm cả nhánh nào đã chạy.
- [Bốn bản biên dịch Sparrow](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/fd5f1e3ccbeb54722f1991c472a76b3edb390dd3/results/sparrow_build_ab/SUMMARY.md) chỉ thay binary trên 200 BTC, seed 42. G dùng glibc cũ, M dùng musl, P nhắm glibc 2.17, MM dùng musl và mimalloc. Số bộ lần lượt 3.642 / 3.641 / 3.642 / 3.643. M chậm hơn G khoảng 4,8% theo trung vị tỷ số tốc độ, nhưng chênh lệch số bộ chưa rõ. [Thanh100 chạy hai lần](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/8c7ce0cd9d7f39a0b90ada63ceeb9e742605020a/results/sparrow_p/SUMMARY.md) có trung bình G 1.670,5, M 1.666,5 và P 1.669,5 bộ. Không quy mọi dao động điểm cho thư viện hệ thống.

### 2.5. Từ C đến W rồi M1 — khi nào nên giữ nguyên đầu vào để so?

Nếu hai bộ nén nhận hai bố cục khác nhau, rất khó biết bản thắng nhờ nén tốt hay được giao dải dễ hơn. Nhóm vì thế dùng hai phép đo. Đầu tiên, ghi lại trạng thái sau C2 và cho mọi bộ nén cùng một dải, seed và thời gian còn lại. Sau đó, chạy riêng toàn bộ chương trình từ đầu để tính cả chi phí tạo dải. Khi sửa chính C1, phải dùng phép đo thứ hai.

| Đợt và mẫu | Kết quả | Vì sao giữ hoặc dừng |
|---|---|---|
| [Thêm thời gian C1](docs/research/bolt300/evidence/x20/SUMMARY.md), 150 ca | Dành thêm tối đa 6,5 giây, chừa 32 giây. Tăng 3 bộ, khoảng 95% từ −1 đến +8, tốn 4,97 giây mỗi ca. [Năm thay đổi tiếp theo](docs/research/bolt300/evidence/next3/SUMMARY.md) lệch từ −3 đến +2. | Chưa đủ bằng chứng để kéo dài C1 đồng loạt. |
| [Cùng trạng thái C2](docs/research/bolt300/evidence/freeze/SUMMARY.md), 150 ca | Bắt đầu từ 2.742 bộ, seed ngoài 42, seed nén 542. Dải gốc và chọn lại dải cùng đạt 2.747 khi dùng nén cũ, cùng 2.746 khi dành giờ cho nén chính xác. Lặp lại đối chứng đạt 2.745. | Chênh một, hai bộ cũng xuất hiện khi lặp lại cùng cách làm. |
| [Dựng khối](docs/research/bolt300/evidence/blocks3/SUMMARY.md), 150 ca | C đạt 2.741. K đổi tỷ lệ thời gian +1, W dùng khối nhỏ khởi tạo khối lớn +11, J +4. W giữ khối cũ khi nén vượt mép hoặc dài hơn. | Tái sử dụng cách xếp tốt giúp khối lớn có điểm xuất phát tốt hơn. |
| [Kiểm lại W](docs/research/bolt300/evidence/multiwj/SUMMARY.md), 150 × 3 | C 8.221, W 8.246, W+J 8.247. Phần thêm riêng của J có khoảng 95% từ −10 đến +11. | Giữ W đơn giản hơn. [BTC790 × 3](docs/research/bolt300/evidence/cw823/SUMMARY.md) xác nhận 44.378 → 44.486, tăng 46/39/23 qua ba seed. REF33 nằm trong BTC790, không cộng thêm. |
| [Ba cách nén](docs/research/bolt300/evidence/wc3/SUMMARY.md), 150 × 3 | T/M/R lần lượt +8/+2/+13 so với W. Bản R đã hơn 8 bộ sau C2. | Không gán cả 13 bộ cho bước sau C2. |
| [Tối ưu bước lặp](docs/research/bolt300/evidence/jump/SUMMARY.md), 156 × 3 | So cùng trạng thái của W, giữ nguyên hình khối −3, cho dịch mảnh chung giữa bản sao +4, xử lý thêm hai đầu +8. | Dải hữu hạn còn phụ thuộc đầu và cuối. Phép đo bước lặp một mình chưa đủ. |
| [Ba hướng C1](docs/research/bolt300/evidence/sol3/SUMMARY.md), [dựng thẳng từ mảnh](docs/research/bolt300/evidence/direct/SUMMARY.md), [sửa mối nối](docs/research/bolt300/evidence/seam/SUMMARY.md) | Trên 156 × 3, chênh A/B/D của từng đợt lần lượt là −13/−11/0, −41/−9/−46 và +6/0/−5. Bốn ca chẩn đoán tách riêng. | Có bản lấy tới 47% thời gian C1 cho cách dựng mới. Hai bản mất 36 và 58 bộ ngay sau C2. Cần bảo vệ thời gian của khối nhỏ trước. |
| [Chu kỳ, nén và phối hợp](docs/research/bolt300/evidence/period/SUMMARY.md) | W đạt 8.868, A/B/D đạt 8.878/8.877/8.866. Riêng nhánh mới đóng góp trực tiếp 0/1/0 bộ. | Các lượt dựng lại đầu vào có dao động. Bản tăng 10 bộ tổng lại không thêm bộ trực tiếp ở nhánh đang xét. |
| [Nén với nhiều điểm xuất phát](docs/research/bolt300/evidence/bfast/SUMMARY.md), 156 × 3 | Tính trực tiếp hướng dịch và xoay để giảm phần chồng lấn, tăng 57 bộ từ cùng C2. Thử nhiều điểm bắt đầu tăng thêm 6, tổng +63 với khoảng 95% từ +47 đến +81. | Đủ lý do để chạy từ đầu trên mẫu lớn hơn. |
| [W, M1, M2](docs/research/bolt300/evidence/m790/SUMMARY.md), 790 × 3 | W lần này đạt 44.488, M1 đạt 44.710, M2 đạt 44.727. Mở từ 1% lên 2% tốn thêm 6,16 giây mỗi lượt, chỉ tăng 17 bộ với khoảng từ −7 đến +41. | Giữ mốc 1%. [Sửa C1 và C2 trên M1](docs/research/bolt300/evidence/m12/SUMMARY.md) tăng 22 bộ, khoảng từ −3 đến +48. |

### 2.6. Khi thay thẳng mã Rust mà điểm vẫn đứng yên

Các đợt sau dùng lại 160 ca × 3 seed 42/43/44, 3 CPU, hạn 120 giây. Mỗi dòng có một lượt M1 riêng. Mức tăng tính trên 480 cặp trong dòng đó.

| Đối chứng M1 | Thay đổi | Chênh tổng bộ |
|---|---|---|
| [9.239](docs/research/bolt300/evidence/pj/SUMMARY.md) | J nén chung nhiều bộ tối đa 6 giây. P dịch mảnh để giảm khoảng lặp rồi cắt thành khối hữu hạn. PJ chạy J trước P. | J +7, P +7, PJ +6 |
| [9.246](docs/research/bolt300/evidence/gf/SUMMARY.md) | Sau khi M1 bỏ qua dải dư trên 1%, G tìm cách xếp toàn tấm, F cho mẫu lặp biến đổi, L nhấc và xếp lại một vùng lớn. | G −5, F −8, L −10 |
| [9.247](docs/research/bolt300/evidence/rust3/SUMMARY.md) | S thay nửa số vị trí ngẫu nhiên bằng vị trí gần tiếp xúc. H điều chỉnh mức phạt va chạm. T cho phép chuyển sang nén sau 35% thời gian thăm dò nếu đứng yên ít nhất 15% ngân sách thăm dò và ít nhất một giây. | S +1, H −3, T −2 |
| [9.239](docs/research/bolt300/evidence/combo/SUMMARY.md) | Ghép những thay đổi trên trong cùng một engine. | S +1, SH 0, ST −2, SHT +3 |
| [9.243](docs/research/bolt300/evidence/hp/SUMMARY.md) | HY dùng SHT riêng cho khối ba bộ khởi tạo từ khối cũ. PF giữ phương án M1 và thử thêm khối khác. HP kết hợp hai cách. | HY −9, PF −6, HP −1 |

Vấn đề quan trọng nằm ở chỗ phương án mới có thay đổi được thứ tự các mảnh hay không. Khi hai mảnh đang chắn nhau, dịch vài phần milimét có thể giảm va chạm mà vẫn giữ nguyên cách xếp. Đây là một giả thuyết để kiểm tra bằng log tiếp xúc. Các kết quả trên chỉ cho thấy lợi ích cuối còn nhỏ. Chẳng hạn lượt T không ghi số lần thực sự chuyển sớm, nên chưa thể kết luận điều kiện chuyển pha đã được dùng đủ thường xuyên.

### 2.7. Đổi tập thử đã làm thay đổi hướng nghiên cứu thế nào?

Trên BTC, nhóm tập trung vào trường hợp sắp thêm được một bộ. Khi thử thêm hình tròn, mảnh lõm và những ca có rất nhiều bản sao, cùng một cách xếp tốt hơn có thể thêm nhiều bộ một lúc. Vì thế nhóm bắt đầu đo riêng theo họ hình.

1. **Tìm vị trí cho mảnh và dải.** Trên [MULTI17 DEV 880 × 3](docs/research/bolt300/evidence/multi17/MULTI17_LOOPS.md), P chọn dải chứa một phần bộ bằng tối ưu nguyên, N tìm vị trí tiếp xúc, H kết hợp cả hai. So M1, P/N/H lần lượt −3/+14/+46 bộ. H rút ngắn 1.492 trong 1.862 dải đã thử nhưng trung vị chỉ 0,358 mm. Có sáu lỗi tiến trình ở P và một lần quá giờ ở H. Việc tìm kiếm thêm được đưa vào tiến trình con có giới hạn thời gian.
2. **Chọn cách xếp theo hình.** RTM thử hàng và mẫu so le, DEEP thử chia lưới và dịch hàng, F4 chọn cách ghép riêng cho chữ nhật, mảnh lõm và đĩa tròn. Mức tăng so với M1 chạy lại trong từng vòng là 1.300, 3.030 và 3.243 bộ. F4 tăng 0,441 điểm phủ nhưng chỉ thêm **một bộ ở nhóm rập may**. Khe dựng cũng thay đổi giữa các vòng. Không quy toàn bộ mức tăng cho một thao tác.
3. **Cho mảnh vượt đường nối.** [G2](docs/reports/G2.md) dùng bố cục đã ghép để nén lại cả dải khi dư trên 1% đến 6%. Tăng 47 bộ so F4 ở vòng hai, 72 ở vòng ba. Trong vòng ba, riêng rập may G2 tăng 32, G3 tăng 22 và bản kết hợp B3 tăng 19. Tổng tốt ngang nhau vẫn có thể khác ở nhóm dùng thực tế.
4. **Kiểm lại các cách chọn vị trí và ô.** [Thử lại từ cùng bố cục](docs/EXPERIMENTS.md) trên 48 ca × 3 seed, ba lượt đã đạt cận, còn 141 trạng thái để thử bốn cách trên cùng đầu vào. Cả 564 kết quả hợp lệ. Chỉ phương án kết hợp thêm trực tiếp ba bộ ở hai ca lõm. Không có mức tăng trực tiếp trên rập. Thêm cặp đặt ngược hướng giữ nguyên sức chứa ở 94/95 lần.
5. **Gặp lỗi góc xoay trên dữ liệu mới.** G2 trả 0 ở 46 ca xoay chéo trong lượt 4.010 ca. [GEO53](docs/research/bolt300/evidence/nest4100/GEO53.md) thử dựng dải theo loại, ghép cặp đối hướng và dịch chuỗi tiếp xúc. C tăng 295 bộ trên 120 × 3, nhưng 234 bộ đến từ bốn ca xoay chéo. Bỏ nhóm đó còn +61. Trên 76 ca có đĩa × 3, B và C cùng tăng 55. Log không ghi nhận bộ tăng trực tiếp nhờ dịch chuỗi.
6. **Ghép nhiều loại trong hàng.** [SCOUT](docs/research/bolt300/evidence/nest4100/SCOUT_ABC/REPORT.md) dùng chung nghiệm đầu, tính cả thời gian dựng vào hạn 120 giây. Sau khi [sửa quá giờ](docs/research/bolt300/evidence/nest4100/HET_FIX/REPORT.md), tổng 7.657 → 7.677 trên DEV40 và GUARD62 × 3. [Lồng các hàng](docs/research/bolt300/evidence/nest4100/WEAVE/REPORT.md) thêm 6 bộ, đều ở hai ca lặp ba seed. Không có nghiệm thắng dùng phần lấp đuôi. Chưa đủ lý do triển khai rộng.
7. **Dừng theo tốc độ tiến triển.** [Nén dải dư tới 4%](docs/research/bolt300/evidence/nest4100/PACE4/REPORT.md) so với đối chứng chạy lại, 7.660 → 7.684, 30 thắng, 269 hòa, 7 thua. Tăng 0,218 điểm phủ, khoảng 95% từ +0,078 đến +0,375, thêm 7,38 giây. Ngưỡng và cách dừng cùng thay đổi. Ở bốn ca từng thua Minh, tổng lại giảm một bộ.
8. **Từ ULTIMATE sang hai nhánh.** [Mini310](docs/research/bolt300/evidence/nest4100/ULTIMATE_PILOT.md) cho 7.243 ở G2 lịch sử và 7.540 ở ULTIMATE. [Lần sửa cuối](docs/research/bolt300/evidence/nest4100/LAST_U.md) tăng 613 → 617 trên MIN31 và 658 → 673 trên 17 ca từng thua G2. Nhưng ở 12 ca BTC chọn vì VinhTg từng vượt cả ba seed, Final chỉ đạt 304 so với 317 của VinhTg. Đây là lý do thử kết hợp. Mẫu chọn theo thất bại không thể dùng xếp hạng tổng thể.
9. **Kiểm tra V1.** [72 ca khó](results/hybrid/hard72/REPORT.md) có 72/72 kết quả Final và V1 đạt ngưỡng khe nội bộ, còn bộ giải độc lập VinhTg đạt 66/72. Phải phân biệt bảng trước và sau kiểm khe. Trên 310 ca, Final đạt 7.553 và HYBRID đạt 7.637. 36 ca trùng mẫu khó. Bỏ 36 ca ấy còn +54 bộ trên 274 ca. Các thử nghiệm V2, Contact36, R1 và bộ chọn sau đó được đối chiếu ở [mục 8](#lessons).

### 2.8. Trước khi giao người khác thử tiếp

| Ý định | Điều đã biết | Bằng chứng mới cần có |
|---|---|---|
| Tách mảnh nhỏ | Contact36 từng xếp lớn trước. F4 đã có cách riêng cho vài họ. | Cùng lịch tìm, so có và không giữ chỗ. Đếm số lần còn thiếu đúng một mảnh, thời gian đặt lại và số bộ được nhận. |
| Dùng các ô bù nhau | P của MULTI17 từng chọn dải thiếu bộ. V2 từng dùng chung kho. | So trực tiếp với P và với khối lớn đủ bộ. Đo số tổ hợp trả đủ từng loại sau khi ghép và chiều dài thật tính cả hai đầu. |
| Nén toàn tấm | G2 đã cho mảnh đi qua mối nối. G/F/L từng thử khi dư trên 1%. | Dùng cùng dải n+1, đo riêng ảnh hưởng của việc nhận dải từ 2B, thời gian thêm và thay đổi nhóm mảnh sát nhau. |
| Dừng sớm | Cùng mã và seed có thể cho khối khác. Một lần cắt muộn từng làm mất 81 bộ. | Ghi thời điểm có nghiệm hợp lệ, thử ngắt tiến trình ở nhiều mốc, đọc lại và kiểm đúng tệp trên đĩa. |
| Thay máy hoặc binary | Thoát thành công vẫn có thể chỉ chạy xếp hàng. | Lưu hash, nhánh đã chạy, số lần gọi native, phiên bản hệ thống, CPU, RAM và thời gian thực. |

<a name="btc"></a>

## 3. Đối chứng trên 1.000 ca BTC

### 3.1. Các mốc đã đo

| Phương án | Hạn mỗi ca | Hợp lệ, đúng hạn | Tổng bộ | Phủ TB | Giây TB |
|---|---:|---:|---:|---:|---:|
| PackingSolver gốc + lớp thử số bộ | 120 s | 1.000 | 17.842 | 77,1702% | 39,30 |
| G2, ghép khối | 120 s | 1.000 | 18.952 | 81,7870% | 75,25 |
| HYBRID V1 gốc | 120 s | 999 | 19.217 | 82,9629% | 112,30 |
| BOLT V1 time-guard, mốc báo cáo vòng loại | 120 s | 1.000 | 19.236 | 83,0177% | 107,91 |
| **HYBRID V1 gốc, kéo dài các mốc thời gian** | **300 s** | **1.000** | **19.379** | **83,6138%** | **278,73** |

[Đối chứng PackingSolver và G2](results/ps_g2_btc1000/README.md) dùng cùng máy cho từng cặp, đảo thứ tự ở một nửa số ca. G2 tăng 1.110 bộ, thắng 744, hòa 254, thua 2. Engine PackingSolver giữ nguyên mã upstream. Lớp ngoài thử số bộ mục tiêu trong cùng ngân sách. Các hàng còn lại đến từ những đợt chạy riêng, không phải cả năm bản cùng chạy trên một máy cho mỗi ca.

Bản 300 giây xuất phát từ **V1 gốc**, không dùng bản vá time-guard. Đối chiếu theo ID và SHA-256 đầu vào cho cả hai mốc 120 giây, seed 42, 3 CPU. Thu đủ 120 shard. Ca lâu nhất mất 281,2545 giây. Cận dưới khe nhỏ nhất là 1,003528 mm. [Mô tả lịch](docs/research/bolt300/TIMING.md) · [Hash mã và checker](docs/research/bolt300/EXPERIMENT.json) · [Kết quả từng ca](docs/research/bolt300/data/rows.jsonl).

### 3.2. Thêm 180 giây đem lại gì?

| So 300 giây với | Ca tăng / hòa / giảm | Δ bộ | Δ phủ, điểm % | Khoảng tin cậy 95% của Δ phủ |
|---|---:|---:|---:|---:|
| V1 gốc, 1.000 ca | 140 / 858 / 2 | +162 | +0,6509 | [+0,489 đến +0,882] |
| V1 gốc, chỉ 999 ca đúng hạn cả hai lượt | 139 / 858 / 2 | +138 | +0,5639 | [+0,468 đến +0,665] |
| Time-guard, 1.000 ca | 143 / 856 / 1 | +143 | +0,5962 | [+0,494 đến +0,700] |

Trong 140 ca tăng so với V1 gốc, 138 ca thêm một bộ, một ca thêm hai bộ. Ca còn lại là `set_000125`, từ 0 bộ được tính vì quá giờ lên 24 bộ. Phần lớn lợi ích vẫn còn khi bỏ ca này khỏi phép phân tích phụ.

**Cách tính khoảng tin cậy.** Ghép theo ID, sắp ID tăng dần, lấy hiệu độ phủ của từng cặp từ rows. Với mỗi so sánh, khởi tạo lại NumPy `default_rng(42)`, lấy mẫu có hoàn lại đúng số ID ban đầu 10.000 lần. Dùng phân vị 2,5% và 97,5% của trung bình chênh lệch. Đây là độ nhạy theo thành phần mẫu nếu coi các ca độc lập. Không đo được dao động theo seed, máy hoặc tương quan trong cùng họ rập. Chênh lệch trên chính 1.000 ID là số đo trực tiếp.

### 3.3. Hai ca chạy lâu hơn nhưng mất bộ

| Ca | 120 s gốc, 2A / 2B | 300 s, 2A / 2B | Phủ cũ → mới | Điểm cần giữ |
|---|---:|---:|---:|---|
| `set_000242` | 10 / 11 | 10 / 10 | 87,90% → 79,91% | Ô 11 bộ từng tìm được ở 2B |
| `set_000288` | 25 / 24 | 24 / 24 | 86,39% → 82,94% | Bố cục 25 bộ từng tìm được ở 2A |

Hai lịch chạy phân bổ thời gian khác nhau ngay từ lúc dựng khối và ô, nên 120 giây đầu của lượt dài có thể đi qua các trạng thái khác. Ghi sớm chỉ bảo vệ nghiệm đã tìm thấy trong lượt đang chạy. Muốn kiểm tra khả năng giữ điểm cũ, cần tái hiện lịch ban đầu, ghi nghiệm hợp lệ rồi tiếp tục tìm trong phần còn lại của 300 giây. Cùng seed vẫn có thể cho diễn biến khác khi chạy đa luồng.

Nếu lấy lại đúng hai bộ và mọi ca khác giữ nguyên, trung bình tăng khoảng 0,01145 điểm. Đây là bài toán ổn định. Để tăng vài điểm phần trăm cần cách dựng mới. [So theo ID](docs/research/bolt300/data/PAIRED_COVERAGE.csv) · [Thông tin hai ca](docs/research/bolt300/data/ANALYSIS.json).

<a name="results"></a>

## Kết quả 5.100 ca ở vòng loại

Một lượt mỗi ca, seed kế hoạch 42, 3 CPU, giới hạn 120 giây, checker gốc và khe kiểm tra nội bộ ≥ 1,0001 mm.

| Tập | Ca | Hợp lệ đúng hạn | Tổng bộ | Độ phủ TB |
|---|---:|---:|---:|---:|
| BTC | 1.000 | 1.000 | 19.236 | 83,018% |
| BoundStress | 1.000 | 1.000 | 37.978 | 77,984% |
| Syn-Morph | 1.000 | 1.000 | 17.683 | 76,686% |
| Syn-Adv | 2.000 | 2.000 | 34.920 | 62,140% |
| Syn-Disk | 100 | 100 | 1.969 | 81,283% |
| **Toàn bộ** | **5.100** | **5.100** | **111.786** | **72,568%** |

Độ phủ một ca bằng số bộ × diện tích một bộ ÷ diện tích tấm. Trung bình cho mỗi ca trọng số bằng nhau. Trên riêng 4.100 ca bổ sung, BOLT đạt **70,019%**, tăng **4.286 bộ và 3,740 điểm phần trăm** so với G2 lịch sử. Hai đợt chạy khác thời điểm, nên đây là đối chiếu mô tả.

BTC và 90 ca BoundStress mới dùng `time-guard`. 4.010 ca bổ sung còn lại giữ số liệu V1 đã đo. BTC có thời gian trung bình **107,91 s**, tối đa **112,23 s**. `set_000125` đạt **24 bộ, 87,52%, 103,84 s**. So lượt BTC cũ, 25 ca tăng, 946 giữ nguyên, 29 giảm, tổng **+19 bộ**. [Rows và báo cáo mới](results/hybrid/guard1000/README.md) · [Kết quả full gốc](results/hybrid/full5010/REPORT.md).

Đã đánh giá đủ 5.100 ca, gồm 1.000 BTC và 4.100 bổ sung. 90 ca BoundStress giữ riêng trước đây đã được đo so cặp G2–BOLT, cùng runner, seed 42, 3 CPU và checker gốc. [Rows, biểu đồ và kiểm tra tổng](results/hybrid/full5100/README.md).

PackingSolver gốc được đo trên BTC. Nhóm chưa chạy bản gốc trên đủ 4.100 ca NestBench. [Cách thử số bộ và cấu hình máy](results/ps_g2_btc1000/README.md).

<a name="nest"></a>

## 4. Độ ổn định ngoài BTC

### 4.1. Đối chiếu G2 với BOLT ở 120 giây

| Tập | Ca | G2 → BOLT, bộ | Δ bộ | Phủ G2 → BOLT | BOLT thắng / hòa / thua |
|---|---:|---:|---:|---:|---:|
| BoundStress | 1.000 | 34.948 → 37.978 | +3.030 | 67,56% → 77,98% | 516 / 435 / 49 |
| Syn-Morph | 1.000 | 17.222 → 17.683 | +461 | 74,81% → 76,69% | 384 / 582 / 34 |
| Syn-Adv | 2.000 | 34.143 → 34.920 | +777 | 60,66% → 62,14% | 685 / 1.186 / 129 |
| Syn-Disk | 100 | 1.951 → 1.969 | +18 | 80,50% → 81,28% | 15 / 83 / 2 |
| **Tổng** | **4.100** | **88.264 → 92.550** | **+4.286** | **66,28% → 70,02%** | **1.600 / 2.286 / 214** |

[Toàn bộ 5.100 ca trong báo cáo](results/hybrid/full5100/README.md) đạt **111.786 bộ, 72,5677%, 5.100 ca hợp lệ**. Tổng này gồm 1.000 BTC time-guard, 4.010 ca bổ sung V1 và 90 ca bổ sung time-guard. Trong phần đối chiếu với G2, 90 cặp mới chạy cùng runner, 4.010 cặp còn lại dùng kết quả lịch sử. Không thay số BTC 120 giây bằng số 300 giây trong bảng này. [CSV đối chiếu 4.100 ca](results/hybrid/full5100/historical_G2.csv).

### 4.2. Khi đổi lịch dừng trên cả 4.100 ca

| Lịch 120 giây | Bộ | Phủ TB | So với hàng trước |
|---|---:|---:|---|
| Tổng hợp trong báo cáo | 92.550 | 70,01895% | Mốc cũ |
| [Time-guard toàn tập](docs/research/bolt300/evidence/nest4100/boltguard4100a/SUMMARY/REPORT.md) | 92.490 | 69,96689% | −60 bộ, −0,05205 điểm |
| [Chừa giờ xử lý cuối tấm](docs/research/bolt300/evidence/nest4100/bolttail4100a/SUMMARY/REPORT.md) | 92.539 | 69,96443% | +49 bộ, −0,00247 điểm |

Cả hai lượt chạy lại đều hợp lệ đủ 4.100 ca. Chừa giờ xử lý cuối tấm giúp lấy lại số bộ ở một số họ, nhưng độ phủ trung bình gần như đứng yên. Cần kiểm tra từng họ trước khi đổi lịch chung. Trên chính 90 ca từng chạy cùng cấu hình, hai lượt time-guard vẫn chênh 4 bộ. [Phân tích lịch dừng](docs/research/bolt300/evidence/nest4100/boltguard4100a/SUMMARY/WHY_DIFFERENT.md).

<a name="branches"></a>

## 5. Hai nhánh đang làm gì trong 300 giây?

| Bước | Công việc | Dễ mất điểm ở đâu? |
|---|---|---|
| 2A · C1 | Dựng vài bộ thành khối, thử nhiều kích thước khối. | Một khối ngắn có thể để lại mép khó ghép. |
| 2A · C2 | Ghép các khối đủ bộ vào tấm. Giữ phương án n bộ và dựng thử dải n+1. | Dải n+1 dài hơn 6.000 mm, phần dư rải khắp các mối nối. |
| 2A · C3 | Dịch và xoay mảnh để rút ngắn dải. | Nếu các mảnh đang chắn nhau, dịch từng chút có thể không đổi được vị trí tương đối. |
| 2B · Ô lặp | Tìm một mẫu xếp, đo khoảng dịch khi đặt bản sao kế tiếp, ghép ô phụ và nén nếu gần vừa. | Ô tốt khi đứng riêng có thể lặp kém hoặc để dư cuối tấm. |
| Chọn nghiệm | So số bộ của các phương án hợp lệ và lấy phương án nhiều bộ nhất. | Nếu hai nhánh đều bỏ lỡ một bố cục thì bước chọn cuối không thể khôi phục nó. |

Một **khối** là một cụm mảnh đã xếp để ghép với những cụm khác. Một **ô** là mẫu dự định lặp lại. Chẳng hạn ô dài 1.110 mm nhưng mỗi lần lặp chỉ phải dịch 1.055 mm thì năm ô dài 5.330 mm. Ô dài 1.100 mm cần dịch 1.090 mm lại chiếm 5.460 mm. Khi chọn ô, cần tính cả bước lặp, hai đầu tấm và số bộ cuối cùng.

### 5.1. Đóng góp trong cùng một lượt chạy

| Phần lấy ra từ log 300 giây | Bộ | Phủ TB | Số ca hơn hẳn nhánh còn lại |
|---|---:|---:|---:|
| 2A · Ghép khối và nén | 19.086 | 82,3886% | 11 |
| 2B · Lặp ô | 19.368 | 83,5724% | 287 |
| Chọn nghiệm tốt hơn | 19.379 | 83,6138% | Hai nhánh hòa 702 ca |

Cả hai nhánh đều có kết quả hợp lệ trên 1.000 ca. Đây là đầu ra khi **chia chung ba CPU**, không thể dùng làm kết quả chạy riêng ba CPU cho từng nhánh. Đặc biệt, 19.368 bộ ở đây khác số 19.237 mà repo nhánh lặp ô từng công bố cho một lượt khác.

Trên 982 ca, 2A nhận một lõi, 2B nhận hai lõi. 18 ca còn lại chia ngược lại. Việc để 2A tham gia giúp thêm 11 bộ so với kết quả 2B trong lịch này. Chưa thể suy ra cấp cả ba lõi cho 2B sẽ tốt hơn, nhất là trên các dạng hình ngoài BTC.

### 5.2. Vì sao chưa nên chuyển cả ba CPU sang nén ở giây 90?

[Nhánh ô](experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py#L283) chọn số lần dựng ô ban đầu bằng `max(1, min(3, workers // 2))`. Với một hoặc hai lõi, cả hai trường hợp đều khởi đầu bằng một cỡ ô, một seed nội bộ. Cỡ ô được làm tròn theo số bộ nguyên gần 56 mảnh. Seed tìm ô bắt đầu từ 501, khác seed ngoài 42.

Lần đầu nhận 60% thời gian còn lại tới hạn 282,5 giây, tức tối đa xấp xỉ 169,5 giây trước khi trừ chi phí khởi động và làm tròn. Sau đó 2B vẫn tìm ô phụ, thử seed khác hoặc nén. Nếu cắt ở giây 90 mà giữ lịch cũ, 2B có thể chưa trả được ô đầu tiên.

| Nhóm theo kết quả cuối | Ca | 2B tăng sau nghiệm đầu | Ca tăng cả kết quả chung nhờ phần sau của 2B | Bộ tương ứng |
|---|---:|---:|---:|---:|
| ≤15 bộ | 374 | 215 | 38 | 38 |
| >15 bộ | 626 | 431 | 196 | 199 |
| **Tổng** | **1.000** | **646** | **234** | **237** |

Phép tính từ log lấy số bộ cuối trừ `max(2A cuối, 2B lần ghi đầu)` trên từng ca. Chênh lệch trung bình là **1,0010 điểm**. Đây là giả định bỏ mọi cải thiện sau lần đầu, vẫn giữ 2A như cũ. Con số này không đo tác động của một lịch 90 giây đã được thiết kế lại để trả nghiệm sớm.

### 5.3. Nén lâu hơn giúp được bao nhiêu?

Gọi m là số bộ của C2. Trên 424 ca, kết quả cuối đã lớn hơn m nên độ dư của dải m+1 cũ không còn mô tả mục tiêu tiếp theo. Còn 576 ca mà kết quả cuối vẫn bằng m.

| Dải m+1 dài hơn tấm | Tổng ca | Còn ở m | Điểm tăng nếu tất cả ca còn ở m thêm được một bộ |
|---|---:|---:|---:|
| Đến 1% | 222 | 13 | +0,0485 |
| Trên 1% đến 2% | 191 | 55 | +0,2407 |
| Trên 2% đến 4% | 318 | 240 | +1,1710 |
| Trên 4% | 269 | 268 | +1,8511 |

Giải quyết toàn bộ 68 ca dư tối đa 2% cũng chỉ thêm khoảng 0,289 điểm. Ngay cả khi giải quyết cả 308 ca dư tối đa 4% thì trung bình đạt khoảng 85,07%. Các kết quả giả định này chỉ xét thêm một bộ vào từng ca thuộc nhánh khối. [Bảng theo ID](docs/research/bolt300/FRONTIER.csv).

<a name="geometry"></a>

## 6. Hình học cho thấy nên sửa ở đâu?

![Phân bố độ phủ, phần vải còn trống và mức cần đạt để xếp thêm bộ](docs/research/bolt300/BTC_FRONTIER.png)

[Biểu đồ PDF](docs/research/bolt300/BTC_FRONTIER.pdf) · [Đặc trưng từng ca](docs/research/bolt300/GEOMETRY.csv) · [Phép kiểm hình học](docs/research/bolt300/geometry_audit.py)

### 6.1. Phần dư nằm giữa các mảnh

Xét dải từ mảnh ngoài cùng bên trái tới mảnh ngoài cùng bên phải, tính đủ chiều rộng 1.500 mm. Trung bình 83,61% tấm được các mảnh phủ kín, 1,59% nằm ngoài hai đầu dải và 14,79% là khoảng trống bên trong dải. Như vậy **90,27% diện tích trống nằm bên trong**, bao gồm cả khe bắt buộc và phần sát hai mép vải.

| Giả thiết | Kết quả tính từ bố cục đã lưu |
|---|---|
| Chỉ dùng diện tích trắng ở hai đầu | Chỉ 3 ca đủ diện tích cho một bộ. Kể cả gộp được hai đầu và lấp hoàn hảo, trung bình tối đa 83,6331%. |
| Giữ phần đầu, chỉ xếp lại 25% cuối | Trung bình tối đa 86,107%. Có 416 ca không đủ diện tích để thêm bộ. |
| Chỉ xếp lại 33% cuối | Trung bình tối đa 87,361%. |
| Xếp lại nửa sau để thêm một bộ | Trung vị độ phủ cần đạt trong nửa sau là 91,93%. |
| Giữ cố định mọi mảnh cũ và chèn vào bất cứ hốc nào | 724 ca không thể chèn đủ một bộ theo phép kiểm đĩa nội tiếp. 276 ca còn lại chưa kết luận. |

Phép kiểm cuối chọn một đĩa chắc chắn nằm trong một mảnh bắt buộc. Dù mảnh xoay ra sao, đĩa đó vẫn phải lọt. Chia tấm thành ô nhỏ dần và loại các ô chắc chắn không thể chứa tâm đĩa. Nếu mọi ô bị loại kể cả khi bỏ khe 1 mm, phải dời mảnh cũ. Điều này không bác bỏ khả năng xếp lại toàn tấm.

### 6.2. Chọn ca theo cơ hội thêm bộ

| Số bộ hiện tại | Ca | Phủ TB | Điểm % thêm cho riêng ca nếu +1 | Mức phủ TB cần cho +1 | Ca có mức cần ≤88% | Ca có ≤450 mảnh khi +1 |
|---|---:|---:|---:|---:|---:|---:|
| ≤10 | 125 | 80,52% | 9,55 | 90,07% | 35 | 125 |
| 11–15 | 249 | 82,46% | 6,43 | 88,89% | 91 | 200 |
| 16–20 | 236 | 83,99% | 4,74 | 88,73% | 91 | 108 |
| 21–30 | 274 | 84,72% | 3,42 | 88,14% | 132 | 79 |
| ≥31 | 116 | 86,04% | 2,52 | 88,56% | 41 | 11 |

Trong 374 ca có tối đa 15 bộ, 325 ca có tối đa 450 mảnh ở mục tiêu tiếp theo và 349 ca có tối đa 500 mảnh. Tuy vậy, 139 ca cần vượt 90% mới thêm được bộ. Giao của ba điều kiện **≤15 bộ, ≤450 mảnh ở n+1, mức phủ cần ≤88%** có 119 ca. Nếu cả 119 đều thành công và phần còn lại đứng yên, trung bình mới đạt 84,458%. Vì thế nhóm ít bộ đáng ưu tiên nhưng không đủ để giải quyết một mình.

Nhóm 21–30 có 132 ca chỉ cần phủ tới 88% là đủ diện tích cho bộ kế. Trong nhóm này, một phần tư ca có mảnh lõm nhiều nhất cần trung bình 86,99% so với 89,26% ở một phần tư ít lõm nhất. Độ lõm được tính bằng 1 trừ tỷ lệ giữa diện tích các mảnh và tổng diện tích bao lồi tương ứng. Quan hệ này gợi ý nên tìm các cặp khớp biên, chưa bảo đảm hốc nào cũng lấp được.

### 6.3. Cơ hội từ mảnh nhỏ

Trên **978/1.000** ca, mảnh lớn nhất có diện tích ít nhất gấp 20 lần mảnh nhỏ nhất. Dùng diện tích từng bản sao chia cho diện tích một bộ rồi lấy trung bình theo ca.

| Ngưỡng diện tích một mảnh | Tỷ lệ số mảnh dưới ngưỡng | Phần diện tích chúng chiếm |
|---|---:|---:|
| Dưới 2% diện tích bộ | 49,22% | 7,59% |
| Dưới 3% diện tích bộ | 56,69% | 12,40% |

Với tỷ lệ trung bình ở ngưỡng 2%, một bài 500 mảnh có thể tạm rút khoảng 246 mảnh và còn khoảng 254 mảnh lớn. Đây là minh họa quy mô. Chưa thể suy ra thời gian giải giảm một nửa. Một mảnh nhỏ về diện tích nhưng dài và mảnh vẫn có thể khó đặt hơn nhiều mảnh lớn.

<a name="target"></a>

## 7. Kiểm tra tính khả thi của 85–89%

Hiện chỉ hai ca trên 90%, gồm `set_000295` đạt 90,8724% và `set_000409` đạt 90,1872%. Nếu mọi ca tăng đúng một bộ thì trung bình đạt 88,7546%. Vì vậy, để đạt 89%, nhất thiết phải tăng nhiều bộ trên một số ca.

| Mục tiêu TB | Thiếu điểm % so với 300 s | Kịch bản mỗi ca chỉ thêm tối đa một bộ |
|---|---:|---|
| 85% | 1,3862 | Ít nhất 151 ca tăng nếu chọn các bộ có diện tích lớn nhất và đều xếp được |
| 86% | 2,3862 | Ít nhất 302 ca tăng với cùng giả thiết |
| 88% | 4,3862 | Ít nhất 736 ca tăng |
| 89% | 5,3862 | Không đủ ngay cả khi cả 1.000 ca đều tăng một bộ |

Với một mức trần t%, mỗi ca chỉ nhận được tối đa `floor(t / w) × w` phần trăm vì phải xếp đủ bộ nguyên. Nếu tất cả ca đều bị giới hạn ở 90%, trung bình tốt nhất theo diện tích chỉ đạt **87,4172%**. Để tính số ca buộc phải vượt 90%, cho từng ca nhảy từ mức tốt nhất dưới trần 90% lên mức tốt nhất dưới trần mới, ưu tiên bước nhảy lớn nhất.

| Giả sử không ca nào vượt | Ca tối thiểu phải trên 90% để TB 88% | Để TB 89% | Ca tối thiểu phải tăng ≥2 bộ để TB 89% |
|---|---:|---:|---:|
| 92% | 76 | 306 | 187 |
| 93% | 68 | 253 | 103 |
| 95% | 61 | 196 | 36 |
| 100% | 37 | 113 | 16 |

Cột cuối tính riêng, bắt đầu từ kịch bản mỗi ca thêm tối đa một bộ dưới trần rồi ưu tiên mức tăng còn lại lớn nhất. Không cộng hai số lượng vào nhau. Các phép tính đều bỏ qua hình dạng và khe nên rất lạc quan. Chưa có bằng chứng 88–89% đạt được trong 300 giây, cũng chưa có cận hình học loại trừ mục tiêu ấy. [Phân tích độ nhạy](docs/research/bolt300/FEASIBILITY.md) · [Mã tính](docs/research/bolt300/ceilings.py).

<a name="lessons"></a>

## 8. Những gì đã thử và bài học cho vòng sau

Các con số dưới đây thuộc từng phép so sánh riêng. Một số tập trùng ID, một số bản đối chứng đã được chạy lại. Không cộng chênh lệch giữa các hàng.

| Hướng | Kết quả đã lưu | Quyết định rút ra |
|---|---|---|
| Khối lớn, nén lâu hơn, dùng bố cục có sẵn để khởi tạo | 5C tăng 45 bộ ở VAL49 nhưng giảm 73 trên BTC790. W hơn C 108 bộ trên 790 × 3. | Giữ một nghiệm đầy đủ trước khi chuyển sang cách tìm rủi ro. |
| [M1, M2](docs/reports/M1.md) | M1 hơn W 222 bộ trên 790 × 3. M2 hơn M1 17 bộ, khoảng tin cậy 95% từ −7 đến +41. | Giữ nén bằng gradient giải tích. Chưa đủ căn cứ ưu tiên tiếp tục chỉnh ngưỡng. |
| [Chu kỳ và nén biên](docs/research/bolt300/evidence/period/SUMMARY.md) | 156 × 3, phương án chu kỳ được nhận 0/373, phối hợp 0/369, nén 1/378 lần đủ điều kiện. | Đánh giá chiều dài thật đủ n+1 trên tấm hữu hạn. Chỉ làm đẹp một mối nối có thể không giúp lấy thêm bộ. |
| Khối chung, tìm toàn cục và sửa Rust | J/P/PJ tăng 7/7/6 bộ, G/F/L giảm 5/8/10 trên các đối chứng 160 × 3. SHT tăng 3, khoảng tin cậy từ −18 đến +24. | Cần đo xem cách dựng mới thay đổi được bố cục đến đâu trước khi viết lại engine. |
| [G2](docs/reports/G2.md) | Hơn F4 0,127 điểm trên MULTI17 880 × 3. | Giữ làm mốc đối chiếu cho ghép khối. |
| [HYBRID V1 và Final](results/hybrid/mini310/REPORT.md) | 310 ca, 7.553 → 7.637 bộ, 72,826% → 73,568%, 61 thắng, 231 hòa, 18 thua. | Có lợi khi kết hợp hai cách tìm trên nhiều dạng rập. Đối chứng ở đây là Final, không phải chạy riêng ô lặp. |
| [V2, dùng chung kho khối](results/hybrid/v2/REPORT.md) | Mini310 tăng 10 bộ. Hard72 giảm 57 bộ do một ca quá giờ, 71 ca còn lại tổng bằng nhau. | Không lặp lại nguyên cách trộn kho và chọn khối bằng quy hoạch động cũ. |
| [Xếp mảnh lớn trước bằng tiếp xúc](results/hybrid/contact36/REPORT.md) | 36 × 3, 2.028 → 2.013 bộ, giảm 0,250 điểm, 10 thắng, 78 hòa, 20 thua. Đồng thời thay lịch tìm và nén. | Chỉ thay thứ tự xếp chưa thuyết phục. Phải đo khả năng đặt lại trọn nhóm nhỏ và tách riêng ảnh hưởng của lịch. |
| [Rust R1](results/hybrid/rust_r1/REPORT.md) | LOSS260 × 3 tăng 112 bộ. GUARD64 × 3 giảm 27 bộ và 0,418 điểm. | Thắng các ca đã biết yếu chưa đủ để thay mặc định. |
| [Bộ chọn thích ứng, đã dừng](results/hybrid/adaptive_partial/summary.csv) | 249 cặp hoàn tất, giảm 3 bộ. | Không suy rộng từ đợt chạy dở. |

[Lịch sử phát triển](docs/DEVELOPMENT.md) · [Tổng hợp các vòng nghiên cứu](docs/research/bolt300/RESEARCH.md) · [Các thử nghiệm ổn định](results/hybrid/stability/STOP_REPORT.md).

Trên 260 ca từng thua, bản R1 cải thiện một số khung chữ U nhưng lại làm giảm kết quả ở nhóm đĩa tròn. [Bảng đối chiếu từng nhóm](results/hybrid/README.md) giúp phân biệt kết quả trên mẫu khó với kết quả toàn tập. Đội chưa có phép so cùng máy trên toàn bộ 5.100 ca với cả Minh và Vinh.

## Nên thử gì trước?

**Giữ HYBRID V1 300 giây làm mốc để so sánh.** Trên 1.000 ca BTC, bản này xếp được **19.379 bộ, phủ trung bình 83,6138%**, cả 1.000 ca đều hợp lệ và đúng giờ. Mục tiêu gần nhất là 85%. Để bàn tới 88–89%, đội cần chứng minh có thể thay đổi cách xếp trên phần lớn tấm vải.

Ưu tiên đầu tiên là **tách mảnh lớn và mảnh nhỏ, đồng thời tính trước chỗ đặt lại các mảnh nhỏ**. Trên BTC, gần một nửa số mảnh chỉ chiếm 7,59% diện tích của bộ. Nếu có thể tạm rút chúng ra, bộ giải có cơ hội thay đổi vị trí của các mảnh lớn dễ hơn. Rủi ro lớn nhất là còn nhiều vải nhưng thiếu đúng một chỗ đặt mảnh cuối cùng.

Ưu tiên thứ hai là **cho phép các ô bù số lượng mảnh cho nhau**. Một ô được ghép theo các đường biên ăn khớp. Cả tấm vẫn phải có đúng số lượng từng loại để tạo thành các bộ hoàn chỉnh. Hai thay đổi cần được đo riêng trước khi kết hợp.

**Giữ thời gian tìm ô của nhánh 2B trong lần thử đầu.** Trên các kết quả đã lưu, nếu chỉ lấy nghiệm đầu của 2B rồi so với nghiệm cuối của 2A, tổng điểm giảm 237 bộ. Chưa có cơ sở để lấy hết CPU của 2B ở giây 90.

| Loại bằng chứng | Cách đọc |
|---|---|
| Đã đo | Kết quả solver và checker đã lưu. Phải đọc kèm tập ca, seed, thời gian và đối chứng. |
| Tính lại | Phép tính từ log, tọa độ hoặc số bộ đã có. Không phải một lượt giải mới. |
| Cận có điều kiện | Kết quả tốt nhất có thể theo diện tích khi giữ một giả thiết cụ thể. Xếp được thật hay không còn phụ thuộc hình học. |
| Đề xuất | Ý tưởng chưa đo. Không cộng lợi ích giả định vào kết quả của đội. |

<a name="review"></a>

## 9. Đối chiếu kế hoạch 300 giây với mã và kết quả thực tế

| Đề xuất ban đầu | Đối chiếu mã và dữ liệu | Cách xử lý |
|---|---|---|
| Tập trung 377 ca ít bộ | 377 thuộc lượt 120 giây. Mốc 300 giây có 374 ca. | Chọn theo giá trị của một bộ, độ phủ cần cho n+1, số mảnh và khả năng lồng hình. |
| Chuyển toàn bộ CPU ở giây 90 | 2B hiện có thể đang dựng ô đầu tiên. | Chỉ chuyển khi đã lưu nghiệm, có dải kế tiếp đáng nén và đã đo chi phí mất thời gian tìm ô. |
| Dùng 2–3 cỡ ô cùng lúc | Hai lõi không đủ chạy ba tác vụ một lõi đồng thời. 2B hiện khởi đầu một tác vụ dùng cả hai lõi. | So một tác vụ hai lõi với hai tác vụ một lõi cùng tổng thời gian. Cỡ thứ ba thử tiếp nếu có lợi. |
| Tăng mục tiêu 56 lên 80–120 mảnh mỗi ô | Ô lớn ít đường nối hơn nhưng có thể khó dựng và khó tận dụng đoạn cuối. | Giữ ô nhỏ làm đối chứng. Đánh giá bằng số bộ trên cả tấm. |
| Tăng trần mở biên 22 lên 60–80 giây | [world2.py](experiments/hybrid_v1/frozen/solver/parity_i1/world2.py#L44) giới hạn 22 giây. [Chỗ gọi](experiments/hybrid_v1/frozen/solver/parity_i1/parity_i1.py#L2077) còn giới hạn 23 giây và chừa 24 giây. Chỉ xét độ dư trên 1% tới 6%. | Nếu thử phải thay đồng bộ hai mốc và đo thời gian còn cho C3. |
| Nới ngưỡng 2% lên 4% | Ngưỡng 2% thuộc nén ô 2B. Nhánh 2A đã có đường chạy 4%. | Ghi riêng bước nào nhận được ứng viên và mức rút ngắn sau từng vòng. |
| Hạ khe về 1,002 mm | Cận dưới khe nhỏ nhất của 300 giây là 1,003528 mm, có 26 ca dưới 1,012 mm. Trung vị 1,02127 mm. [Bộ nén](experiments/hybrid_v1/frozen/pace_kernel.py#L63) có bù sai số xấp xỉ cung tròn. | Chỉ thử riêng sau khi đã lưu nghiệm. Nếu mỗi khe dư 0,05 mm, 15–20 khe thẳng hàng cộng thành 0,75–1 mm. Chưa có cơ sở quy ra 15–25 mm. Không hạ ngưỡng checker. |
| Tách mảnh lớn và nhỏ | Xác nhận tỷ lệ 978/1.000. Tỷ lệ diện tích nhỏ không phản ánh độ dài và bề rộng cần để lọt hốc. | Giữ lại các mảnh nhỏ khó đặt trong bước dựng chính. Đo riêng tỷ lệ trả đủ số mảnh đã rút. |

<a name="plan"></a>

## 10. Kiến trúc đề xuất cho lần thử tiếp theo

### A. Tách theo kích thước và chừa chỗ cho mảnh nhỏ

1. **Chọn mục tiêu.** Từ n bộ hợp lệ đang có, tính chính xác danh sách mảnh bắt buộc của n+1. Lưu ngay n bộ bằng cách ghi tệp tạm rồi thay tệp kết quả.
2. **Phân loại.** Thử ngưỡng diện tích 2% trước. Mảnh rất dài, ít hướng đặt hoặc chỉ lọt một số hốc vẫn nằm trong nhóm khó. Tính cả số bản sao.
3. **Xếp nhóm khó.** Bỏ ranh giới khối khi dịch và xoay. Với ca đủ nhỏ, so nén toàn tấm từ dải đã có với dựng lại từ đầu. 450 mảnh là ngưỡng thử ban đầu, chưa chứng minh là giới hạn của Sparrow.
4. **Ước tính sức chứa của từng hốc.** Dùng lưới khoảng cách để tìm chỗ trống. Với từng loại mảnh nhỏ, thử vài góc để biết hốc nào có thể chứa nó. Tránh tính một hốc cho nhiều mảnh cùng lúc. Phạt bố cục khiến một loại mảnh hết chỗ đặt dù tổng diện tích trống vẫn lớn.
5. **Đặt lại và sửa.** Ưu tiên mảnh ít vị trí hợp lệ nhất. Khi thiếu một mảnh, tìm các mảnh đang chắn nó và chỉ di chuyển cụm liên quan trước. Nén lại toàn tấm, kiểm số lượng, khoảng cách và biên trên tọa độ xuất ra.

**Điều cần chứng minh so với Contact36** là việc dành chỗ cho nhóm nhỏ có tăng số bộ hoàn chỉnh hay không. Phải đếm cả những lần xếp nhóm lớn rất đẹp nhưng không trả đủ nhóm nhỏ.

### B. Ghép theo hình rồi cân đối số lượng trên toàn tấm

Giả sử một bộ cần 1 A, 2 B, 1 C. Nếu đường biên hai mảnh A ăn khớp, một ô có thể chứa cả hai A. Ô khác nhận số B còn thiếu.

| Ô | A | B | C |
|---|---:|---:|---:|
| Ô trái | 2 | 1 | 1 |
| Ô bù | 0 | 3 | 1 |
| Tổng | 2 | 4 | 2 |

Toàn tấm đủ hai bộ. Chỉ dùng cơ chế này khi bản sao cùng loại được phép đổi chỗ theo đề. Mỗi mảnh vẫn phải xuất đúng định danh, giữ hình và tuân thủ góc cho phép.

- Tạo vài cặp ứng viên theo mép lồi, hốc lõm, chiều dài tiếp xúc và khe thật. Giữ cả phương án có đường biên khác nhau dù độ dài ô gần bằng nhau.
- Ban đầu chỉ cho lệch 1–3 mảnh giữa các ô. Khi ghép, theo dõi số mảnh còn thiếu theo từng loại và chi phí hai đầu. Loại sớm trạng thái không thể cân bằng.
- So với một khối lớn tự do chứa đúng cùng số mảnh. Nếu hai ô luôn bị ép dính nhau và không hơn khối lớn, bỏ phần phức tạp thêm.

### C. Dùng chung dải ứng viên, nén và đổi vị trí khi bị kẹt

Mỗi nhánh gửi hai loại kết quả riêng. Loại đầu là nghiệm đủ bộ, đã qua kiểm tra và có thể nộp. Loại sau là dải đủ mảnh của n+1 còn vượt chiều dài, chỉ dùng để tìm tiếp. Không ghi loại sau đè lên nghiệm đã hợp lệ.

Giữ 2–3 dải có cách xếp khác nhau. Khi tốc độ rút ngắn giảm, đổi vị trí hoặc góc của cụm cản trở rồi nén lại. Nếu chỉ vướng một vùng, thử xếp lại vùng đó và giữ phần còn lại. Khi vướng nhiều chỗ dọc tấm, cho phép di chuyển trên toàn dải. Tìm n+2 sau khi đã xác nhận và lưu n+1.

### D. Phân bổ thời gian theo tiến độ

Đợt đầu giữ lịch 2B làm mốc. Thử A hoặc B trong phần tài nguyên dành cho nhánh còn lại. Chỉ thử dồn ba CPU sau khi biết thời điểm có nghiệm tốt đầu tiên, độ dư của ứng viên, tốc độ rút ngắn và thời gian kiểm tra. Mọi tác vụ con dùng chung một hạn chót. Dừng tìm kiếm đủ sớm để kiểm tra, ghi và đọc lại JSON.

**Ưu tiên triển khai** — ghi log trước, thử A và B độc lập, sau đó A+B, rồi C và D. Hoãn chỉnh khe, huấn luyện ML/RL và viết lại toàn bộ Rust tới khi đo được khâu nào thật sự giới hạn kết quả.

<a name="test"></a>

## 11. Cách kiểm chứng từng hướng cải tiến

| Đợt | Đối chứng | Biến thể cần thử | Câu hỏi quyết định |
|---|---|---|---|
| 0 · Đo lại lịch | V1 300 giây | V1 thêm log | Việc đo có làm đổi thời gian hoặc kết quả đáng kể không? |
| A | V1, xếp lớn trước không chừa hốc | Tách nhóm có chừa hốc | Có trả đủ mảnh nhỏ và thêm bộ thường xuyên hơn không? |
| B | Ô đủ bộ, khối lớn tự do | Ô bù số lượng | Lợi ích có còn sau khi trả đủ từng loại và tính hai đầu tấm không? |
| A+B | V1, A, B | Cả hai | Có hơn phương án đơn tốt nhất trên cùng ca không? |
| C | Bản đã qua vòng trước | Chuyển dải, sau đó thử riêng thao tác đổi cụm | Tăng bao nhiêu bộ từ cùng trạng thái và thời gian còn lại? |
| D | Lịch chia lõi cũ | Đổi lịch có điều kiện | Có tăng độ phủ mà vẫn giữ được các ca 2B đang thắng không? |

**Chọn mẫu.** Giữ đề xuất DEV130 gồm 100 BTC và 30 ca NestBench kiểm tra độ ổn định. Trong 100 BTC lấy 50 ca tối đa 15 bộ và 50 ca còn lại, phân tiếp theo độ lõm, số mảnh và độ phủ cần cho n+1. Báo cả kết quả từng nhóm và trung bình có trọng số theo tỷ lệ BTC. Dành riêng 100 ID khác để xác nhận sau khi khóa mã. Toàn bộ BTC đã được phân tích nên mẫu này chỉ độc lập với bước chỉnh tiếp theo. Muốn kiểm tra khả năng tổng quát chặt hơn, cần thêm họ rập chưa dùng.

**Điều kiện chạy.** Mỗi biến thể có 300 giây tính từ lúc khởi động, 3 CPU, cùng máy cho từng cặp, đổi thứ tự cân bằng. Dự kiến seed 42, 43, 44. Ghi rõ seed ngoài và seed nội bộ 2B để tránh gọi ba lần lặp là ba khởi tạo ô độc lập. Giữ checker, khe và quy tắc chấm quá giờ. Lưu hash đầu vào, mã, binary và cấu hình. Giữ mọi lượt lỗi trong mẫu.

**Chi phí.** DEV130 × 3 seed × 2 bản = 780 lượt, tối đa 65 giờ nếu chạy nối tiếp, tương đương 195 giờ CPU khi cả ba lõi đều bận. Thử nhỏ trước khi đưa một hướng lên DEV130. Chưa khởi chạy kế hoạch này.

**Các trường cần lưu.** Thời điểm ghi nghiệm đầu, lần cuối tăng bộ, số bộ theo nhánh, số mảnh rút ra và đặt lại, độ dài dải trước và sau từng bước, số mảnh chắn, lý do dừng, thời gian kiểm tra, khe nhỏ nhất, CPU và seed thực tế. Kèm chỉ số cuối gồm độ phủ từng ca, tổng bộ, thắng/hòa/thua, tỷ lệ mất từ hai bộ, nhóm 10% thấp nhất, thời gian lớn nhất và số lỗi.

**Điều kiện đi tiếp.** Mọi ca hợp lệ, khe đạt 1,0001 mm và không quá 300 giây. Tính hiệu theo cặp, gộp các seed của cùng ca trước khi bootstrap 10.000 lần. Nếu có họ rập chung thì lấy mẫu theo họ. Ưu tiên bản có khoảng tin cậy 95% của mức tăng độ phủ nằm trên 0 trên mẫu xác nhận và không xuất hiện đuôi giảm mạnh mới. Nếu chỉ giảm chiều dài trung gian mà số bộ cuối không đổi thì dừng hướng đó. Chỉ công bố mốc 85%, 88% hoặc 89% khi đo được trên tập và điều kiện đã nêu.

<a name="refs"></a>

## 12. Nghiên cứu và mã nguồn tham khảo

| Nguồn | Ý tưởng có thể chuyển sang BOLT |
|---|---|
| [Sparrow](https://github.com/JeroenGar/sparrow) · [jagua-rs](https://github.com/JeroenGar/jagua-rs) · [PackingSolver](https://github.com/fontanf/packingsolver) | Nén theo chiều dài đích, cập nhật va chạm và đối chứng dựng từ mảnh rời. |
| [TileSqueeze](https://github.com/VinhTg/xep-rap-song-song) · [Minh](https://github.com/minhkoytech/it-hackathon-2026-nesting) · [dpvinh](https://github.com/dpvinh30092005/ithackathon2026-fabric-nesting) · [SymMix](https://github.com/Kazesalsa/garment-nest-2d) | So cách lặp ô, nén cả dải, xác định vùng cấm đặt mảnh và xử lý biên tuần hoàn. |
| [Smart Nesting](https://link.springer.com/article/10.1007/s10845-023-02179-0) · [Ghép đường viền](https://journal.hep.com.cn/fitee/EN/10.1631/ENG.ITEE.2025.0080) · [Song và Bennell](https://ideas.repec.org/a/pal/jorsoc/v65y2014i7p1037-1052.html) | Đo độ ăn khớp trước khi đặt mảnh và cân đối số lượng qua nhiều mẫu. BOLT cần kiểm tra trên một tấm hữu hạn. |
| [Santa 2025](https://github.com/terry-u16/santa2025) · [CG:SHOP 2024](https://github.com/gfonsecabr/shadoks-CGSHOP2024) · [Tianchi cắt vải](https://github.com/zjl9959/ClothCutting) | Tạo cụm, phá vùng cản và xếp lại. Luật xoay, mục tiêu và yêu cầu đủ bộ khác nhau. |

[Danh sách 57 repo đã sàng lọc](docs/research/bolt300/REPOS.csv) · [Phân tích nguồn và từ khóa](docs/research/bolt300/RESEARCH.md) · [Kiểm tra cận](docs/research/bolt300/FEASIBILITY.md). Điểm của đội khác chỉ có thể so trực tiếp khi biết cùng dữ liệu, cách lấy trung bình, giới hạn CPU, thời gian và checker. Mốc 85% được dùng làm mục tiêu nội bộ.

<a name="run"></a>

## Chọn bản chạy trên máy và tích hợp web

**HYBRID V1 với `--variant time-guard`** là bản mới nhất để tích hợp web. Đã chạy lại đủ **1.000 BTC**, đạt **1.000/1.000 hợp lệ, 19.236 bộ, phủ 83,02%**. Bản này chạy đồng thời nhánh ghép khối ULTIMATE Final và nhánh lặp ô của Vinh trong cùng 120 giây, rồi chọn sơ đồ hợp lệ nhiều bộ hơn. [Hướng dẫn nối web](docs/WEB_INTEGRATION.md) · [Thông số JSON cho web](results/hybrid/full5100/web_summary.json).

[Mã và cách chạy](experiments/hybrid_v1/README.md) · [Kết quả và rows](results/hybrid/README.md) · [Tổng kết khi dừng nghiên cứu](results/hybrid/stability/STOP_REPORT.md)

Các hướng V2, Rust R1 và bộ chọn thích ứng có ca cải thiện nhưng chưa đủ ổn định để thay thế. Tệp chạy cũ `solver/solve.py` vẫn giữ `parity_i1` để tái hiện kết quả cũ. Muốn chạy bản đã xác nhận BTC mới, dùng lệnh `time-guard` bên dưới.

### Chạy lại bản 120 giây

Linux x86-64-v3, Python 3.12, ba CPU. Wheel của nhánh ô cần glibc ≥ 2.34. Chuẩn bị môi trường một lần.

```bash
python -m pip install -r requirements.lock.txt threadpoolctl==3.6.0
python experiments/hybrid_v1/run.py --verify-only --variant time-guard
python experiments/hybrid_v1/run.py --prepare-runtime
python experiments/hybrid_v1/run.py --input bench/data/btc/set_000000.json --output out.json --variant time-guard
python checker/checker.py --input bench/data/btc/set_000000.json --output out.json
```

Lệnh trên chạy đúng gói mã đã dùng để đo bản 120 giây. Chuẩn bị thư mục và kiểm hash diễn ra ngoài đồng hồ nội bộ của runner. Khi tích hợp để nộp bài, cần kiểm thời gian toàn tiến trình. Kết quả mới có thể dao động theo máy. [Chi tiết môi trường và mã đóng băng](experiments/hybrid_v1/README.md).

Kiểm kết quả đã lưu mà không chạy solver.

```bash
python results/hybrid/verify.py
python results/hybrid/guard1000/verify.py
```

<a name="verify"></a>

## 13. Cách kiểm tra lại

- **Mốc BTC.** Đọc [V1 gốc](results/hybrid/full5010/rows.jsonl) và lọc group BTC. Ghép với [time-guard](results/hybrid/guard1000/rows.jsonl) và [300 giây](docs/research/bolt300/data/rows.jsonl) theo case_id. Xác nhận không trùng, đủ 1.000 ID, cùng SHA-256, seed 42. Dùng n đã chấm thay vì raw_n.
- **Log ô.** Tại thư mục batch của mỗi ca, đổi đuôi tên layout từ `_H.json` thành `_tile.log`. Đọc số bộ ở dòng ghi nghiệm đầu, so với `details.u_n`, `details.tile_n` và n cuối. Dùng diện tích một bộ để tính chênh độ phủ.
- **Mảnh nhỏ.** Từ mỗi layout, tính diện tích đa giác bằng công thức dây giày, đếm số bản sao từng piece_id rồi chia cho n. Tính tỷ lệ số mảnh và tỷ lệ diện tích trong từng ca trước khi lấy trung bình. Không gộp tất cả mảnh của 1.000 ca thành một mẫu.
- **Cận hình học.** [geometry_audit.py](docs/research/bolt300/geometry_audit.py) tạo các đặc trưng từ tọa độ đã xuất. [diagnose.py](docs/research/bolt300/diagnose.py) tổng hợp và vẽ biểu đồ. [ceilings.py](docs/research/bolt300/ceilings.py) tính số ca cần vượt ngưỡng. [frontier.py](docs/research/bolt300/frontier.py) đối chiếu với log C2. Không cần chạy lại solver để đọc các kết quả này.

**Kết luận cho đội.** Bảo vệ khả năng lặp ô đang cho điểm tốt. Dành lần thử mới cho việc tạo chỗ vừa đúng những mảnh còn thiếu, trước hết bằng cách tách quy mô và cho các ô bù mảnh. Đánh giá ở bước trả đủ bộ trên cả tấm. Nếu chỉ trông khít hơn trên một đoạn mà không thêm được bộ, chưa có lý do để thay V1.

<a name="archive"></a>

## 14. Tìm mã và bằng chứng trong kho

[Repo riêng của đội](https://github.com/lenamkhanhh/ITHackPackingSolver) · [Danh mục nhánh cũ](docs/EXPERIMENTS.md) · [Lịch sử dọn kho](docs/CLEANUP_LOG.md) · [Đề và dữ liệu BTC](https://drive.google.com/drive/u/0/folders/1qbiFZDVQR2JTLp1Ldg--HhynToMFABuj).

Bản tổng hợp này đối chiếu cây mã cục bộ `wt_bolt_publish` tại `6ec5e045`, các báo cáo nghiên cứu trong `packingsolver` và gói đo 300 giây riêng. Chạy `solver/solve.py` ở một commit bất kỳ chưa chắc tái hiện V1. Hãy đối chiếu lần lượt [mã đóng băng](experiments/hybrid_v1/frozen/compare.py), [chương trình điều phối](experiments/hybrid_v1/run.py), [thay đổi lịch 300 giây](docs/research/bolt300/EXPERIMENT.json) và [bảng kết quả](docs/research/bolt300/data/ANALYSIS.json).

Khi cần tra lại một nhánh đã dọn, có thể đọc thẳng từ thẻ Git. Ví dụ `git show archive/2026-12-18/codex/parallel-1:results/c3_exact/SUMMARY.md` lấy đúng báo cáo nén mà không chuyển nhánh. Hai thẻ khác cần nhớ là `archive/2026-12-18/codex/minh-v16` và `archive/2026-12-18/codex/sparrow-build-ab`.

**Phạm vi lưu trữ.** Kho này giữ bảng điểm, hình và báo cáo. Log chi tiết và tọa độ của 1.000 bố cục vẫn nằm trên máy nhóm. Xem [dữ liệu đi kèm](docs/research/bolt300/TIMING.md) trước khi tính lại.

<a name="files"></a>

## Đọc repo

| Muốn xem | Nơi lưu |
|---|---|
| Bản đang dùng cho báo cáo | [experiments/hybrid_v1](experiments/hybrid_v1/) |
| Hình minh họa và thuyết minh B5.2 hiện tại | [docs/proposal/B5_2.pdf](docs/proposal/B5_2.pdf) |
| Full 5.100 mới nhất | [results/hybrid/full5100](results/hybrid/full5100/) |
| Full 5.010 lịch sử và so G2 | [results/hybrid/full5010](results/hybrid/full5010/) |
| Mini, V2, Rust và đợt đã dừng | [results/hybrid](results/hybrid/) |
| G2, M1 và thí nghiệm cũ | [experiments](experiments/), [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) |
| Bộ giải mặc định lịch sử | [solver](solver/) |
| Checker, dữ liệu và quy trình đo | [checker](checker/), [bench](bench/) |
| Nguồn các thư viện và giấy phép | [THIRD_PARTY.md](THIRD_PARTY.md) |

Repo private của team. BOLT dùng tối ưu hình học và tìm kiếm heuristic. Hiện chưa dùng ML, DL hay RL.
