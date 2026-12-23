# BOLT trong 300 giây · Khoảng cách tới 85% và 88–89%

Ngày rà 22/12/2026 · BTC1000 · seed 42 · 3 CPU · 120 shard đã lưu · không chạy solver. [Số liệu theo ca](FRONTIER.csv) · [Cách tính](frontier.py) · [Danh sách repo](REPOS.csv) · [Kết quả trước và sau tăng giờ](RESULTS_REPORT.md).

## Quyết định cho đội

Mốc có bằng chứng là 83,6138%, 19.379 bộ. Mốc 85% do Khánh cung cấp. Chưa thấy bảng kết quả công khai chứng minh một đối thủ đạt 85% trên cùng 1.000 ID, cùng khe, cùng cách tính, 300 giây và 3 CPU. Hãy dùng 85% làm đích thực nghiệm đầu tiên. Muốn đo nguy cơ thua, cần rows hoặc output, số ca, luật chấm WA, cách lấy trung bình và số lần được chọn nghiệm. Nếu cuộc thi chấm thắng theo từng ca, ưu tiên tránh mất bộ trên từng ca. Nếu tính tổng WA trên các tấm có cùng diện tích, tối đa độ phủ trung bình là tương đương.

**Việc đáng thử nhất** là cho nhánh dựng ô biết ngay từ đầu cần xếp bao nhiêu bộ trên tấm hữu hạn. Dùng hai lõi tìm ô như hiện tại khi lịch cho phép. Trên lõi còn lại, thử thay đổi nhóm mảnh nằm cạnh nhau ở chỗ gây tràn, sau đó dùng bộ nén hiện có để chỉnh góc và vị trí. Đo trước khi bỏ nhánh ghép khối. Trên nhóm hình khác BTC, nhánh ghép khối có thể quan trọng hơn nhiều.

## 1. Tính ngược từ điểm đích

Với ca i có n bộ và độ phủ u tính bằng %, một bộ mang lại w = u/n điểm phần trăm cho riêng ca đó. Trên 1.000 ca, thay đổi trung bình bằng tổng w × số bộ tăng ròng chia 1.000. Dùng utilization đã làm tròn trong rows nên các số là xấp xỉ. Đủ ID, nhánh và log C2 cho cả 1.000 ca.

| Đích | Thiếu điểm % | Số bộ nếu mỗi bộ có trọng số trung bình | Ít ca nhất nếu mỗi ca chỉ tăng 1, chọn thuận lợi nhất |
|---|---:|---:|---:|
|85%|1,3862|270|151|
|88%|4,3862|854|736|
|89%|5,3862|1.048|Không đủ|

Cột cuối sắp w giảm dần, chưa xét bộ tiếp theo có xếp được hay không. Nếu tăng một bộ ở mọi ca, đạt 88,7546%. Để lên 89% phải tăng ít nhất hai bộ ở một số ca. Ngay cả 88% cũng cần giải được nhiều bố cục rất chặt. Trong 1.000 ca chỉ có 716 ca mà thêm một bộ đòi hỏi độ phủ tối đa 90%. Nếu thành công cả 716 ca đó và giữ nguyên phần còn lại thì đạt 87,0380%. Đây là kịch bản tính điểm, chưa phải cận hình học. Một bộ ở ca 8 bộ có thể đáng giá bằng vài bộ ở ca 35 bộ, nhưng thường khó thêm hơn.

| Số bộ hiện tại | Ca | Phủ TB | Điểm % toàn tập nếu thêm 1 bộ cho cả nhóm |
|---|---:|---:|---:|
|≤10|125|80,52|1,193|
|11–15|249|82,46|1,601|
|16–20|236|83,99|1,118|
|21–30|274|84,72|0,936|
|≥31|116|86,04|0,293|

Phải theo dõi riêng nhóm 11–20. Chọn ca để thử theo độ phủ cần cho bộ tiếp theo, chiều dài còn vượt và diện tích một bộ. Không dùng ID hoặc kết quả test để quyết định trong solver.

## 2. Hai nhánh đang đóng góp gì?

| Đầu ra lưu trong cùng lượt | Bộ | Phủ TB | Thắng riêng |
|---|---:|---:|---:|
|Ghép khối rồi nén|19.086|82,3886%|11|
|Ô lặp và ô phụ|19.368|83,5724%|287|
|Chọn nghiệm hợp lệ nhiều bộ hơn|19.379|83,6138%|702 ca hòa giữa hai nhánh|

Cả hai nhánh có cờ hợp lệ ở mọi ca. Độ phủ nhánh được tính từ số bộ và diện tích một bộ. Giữ nhánh ghép khối đóng góp thêm 0,0414 điểm so với kết quả ô lặp trong lịch chia CPU này. Không suy ra bỏ nó và cấp thêm CPU cho ô lặp chắc chắn tốt hơn. Phải đo lại. Giữ được hai ca từng giảm 242 và 288 mà mọi ca khác y nguyên chỉ thêm 0,01145 điểm.

C2 là bước ghép khối. Gọi m là số bộ sau C2. Log đo chiều dài vượt tấm của dải m+1 trước bước nén cuối. Trong 424 ca kết quả chung đã vượt m, nên độ dư này không còn mô tả bài toán thêm bộ tiếp theo nữa. Tách riêng 576 ca còn lại.

| Dư của dải m+1 | Tổng ca | Cuối cùng vẫn m | Nếu lấy được thêm 1 bộ ở tất cả ca còn thiếu |
|---|---:|---:|---:|
|0–1%|222|13|+0,0485 điểm|
|1–2%|191|55|+0,2407|
|2–4%|318|240|+1,1710|
|>4%|269|268|+1,8511|

Ngay cả khi lấy được cả 308 bộ còn thiếu thuộc ba hàng đầu, chỉ đạt khoảng 85,0741%. Cần lấy gần 95% tổng số điểm còn lại của nhóm đó nếu chỉ dựa vào nhóm này để tới 85%. Dải dư 2–4% tương ứng phải bớt 120–240 mm trên tấm 6 m. Đổi cách ghép trước khi nén có giá trị hơn việc chỉ tăng số vòng nén. Mức dư thuộc nhánh khối, không dùng nó để suy đoán chiều dài ô lặp.

Một lát cắt khác để thiết kế đối chứng là 390 ca mà thêm một bộ cần độ phủ ≤88%. Có 196 ca còn thiếu sau C2 với độ dư ≤4%, 85 ca còn thiếu với độ dư >4%, và 109 ca đã vượt m. Mức tăng giả định tương ứng 0,9743 / 0,5201 / 0,3543 điểm. Đừng cộng bảng này với bảng trước vì trùng ca.

## 3. Kinh nghiệm từ các vòng trước

| Đã làm | Bằng chứng trong kho | Hệ quả |
|---|---|---|
|PackingSolver thử số bộ, sau đó dựng khối Sparrow|DEV40 từ 782 lên 788. Bảng BTC120 từng đo 77,17% và G2 81,79%|Giữ checker, lớp thử n và checkpoint. Không dành cả lượt cho tìm từ mảnh rời kiểu cũ.|
|Khối lớn, nén lâu, warm-start|5C tăng 45 trên VAL49 nhưng giảm 73 trên BTC790. W tăng 108 bộ trên 790 × 3 so C|Phải giữ đường tìm cũ và đo từ đầu tới cuối.|
|M1 và M2|M1 hơn W 222 bộ trên 790 × 3. M2 hơn M1 17, CI 95% [−7,41]|Dùng gradient giải tích, không đặt cược vào thay ngưỡng.|
|Chu kỳ A, nén B, tổ hợp D|Ở 156 × 3, A được nhận 0/373 lần, D 0/369, B 1/378. A chỉ dịch tối đa 16 mảnh biên, khóa góc và phần ruột. Trung vị cần bớt 2,869%, thực tế 0,046% khi chọn chu kỳ tốt nhất theo ngoại suy.|Một mẫu ngắn hơn chưa chắc vừa tấm. Đo chiều dài đủ n+1 có cả hai đầu.|
|J/P/PJ, toàn cục G/F/L, sửa Rust S/H/T và phối hợp|Trên 160 × 3, J/P/PJ +7/+7/+6. G/F/L −5/−8/−10. SHT +3, CI [−18,24]|Đã thử khối chung và chu kỳ tự do. Đề xuất dưới đây cần chứng minh hơn chúng ở đâu.|
|G2, Final và V1|G2 hơn F4 0,127 điểm trên MULTI17 880 × 3. V1 hơn Final 84 bộ trên mini310, +0,742 điểm|Giữ khả năng nén qua đường ghép và tận dụng ô phụ.|
|V2, R1, bộ chọn thích ứng|V2 +10 trên mini310 nhưng −57 trên Hard72. R1 +112 trên LOSS260 × 3, −27 trên GUARD64 × 3. Bộ chọn −3 trên 249 cặp trước khi dừng|Không chọn bản chỉ vì thắng tập từng thua.|
|120 → 300 giây|+162 bộ, +0,6509 điểm. 24 bộ từ ca quá giờ cũ. 140 tăng, 858 hòa, 2 giảm|Mốc mới cần vượt là bản 300s. Lịch 120+phần còn lại chưa được kiểm chứng.|

Đọc lại [lịch sử](../../../docs/DEVELOPMENT.md), [M1](../../../docs/reports/M1.md), [G2](../../../docs/reports/G2.md), [phân tích chu kỳ](evidence/period/SUMMARY.md). Các lượt có dữ liệu và đối chứng riêng, không cộng dồn chênh lệch.

## 4. Bản đồ hướng nghiên cứu

Các cột kiểm tra lần lượt là đủ bộ, tấm hữu hạn, xoay tự do, khe thực, chu kỳ, thay láng giềng và nén. ✓ có mô tả hoặc mã, ~ tương tự một phần, ? chưa xác minh, – khác bài toán. Đây là đối chiếu cơ chế, không phải bảng xếp hạng.

|Nguồn|Bộ|Tấm|Xoay|Khe|Chu kỳ|Đổi chỗ|Nén|Điều đáng học|
|---|---|---|---|---|---|---|---|---|
|BOLT V1 [log]|✓|✓|✓|✓|✓|~|✓|Hai nhánh có cùng checker, thiếu số đo dải kế tiếp từ nhánh ô.|
|[TileSqueeze](https://github.com/VinhTg/xep-rap-song-song) [repo]|✓|✓|✓|✓|✓|~|✓|Đã tích hợp nhánh ô. Repo báo 19.237 bộ, 83,00% ở lượt riêng.|
|[Minh v16](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/main/nest/solve_sparrow.py) [mã]|✓|✓|✓|✓|✓|~|✓|Nén cả dải, dừng theo tiến độ. [README](https://github.com/minhkoytech/it-hackathon-2026-nesting) báo 83,7% trên 20 ca, 812 bộ trên 40 ca. Phân tích mất diện tích trong khối thuộc v8, chỉ là gợi ý.|
|[dpvinh](https://github.com/dpvinh30092005/ithackathon2026-fabric-nesting/blob/main/docs/ALGO.md) [repo]|✓|✓|✓|✓|?|✓|✓|Miền cấm đặt hình và tìm kiếm có hướng. n/ub_gap 0,826 khác định nghĩa phủ.|
|[FT](https://github.com/hoangquan91029/Sparrow-IT-Hackathon-2026) [README]|✓|✓|~|✓|✓|~|✓|Đo khoảng dịch thật, ghép hỗn hợp bằng DP, ưu tiên tác vụ gần lấy được bộ.|
|[SymMix](https://github.com/Kazesalsa/garment-nest-2d/blob/main/src/solver.cpp) [mã]|✓|✓|~|~|✓|?|✓|Có xử lý biên tuần hoàn p1/p2, va chạm với bản sao của chính ô và giữ nhiều ô. Chưa xác minh điểm BTC.|
|[Sparrow](https://arxiv.org/abs/2509.13329) [paper]|~|~|✓|~|–|✓|✓|Thử khả thi ở chiều dài mục tiêu rồi gỡ va chạm.|
|[Santa hạng 2](https://github.com/terry-u16/santa2025) [repo]|–|~|✓|–|✓|✓|✓|Lõi lặp, phá vùng, nới, đặt lại và siết. Các cây giống nhau.|
|[CG:SHOP 2024](https://github.com/gfonsecabr/shadoks-CGSHOP2024) [repo]|–|✓|–|~|~|✓|~|Tạo cụm và chọn đa giác theo giá trị, chỉ tịnh tiến.|
|[GeoNest](https://arxiv.org/abs/2609.38863) [preprint]|–|✓|?|?|?|✓|~|Ghép mảnh đặt thất bại với hốc, tìm đúng vật cản. Thùng tròn, không đòi đủ bộ.|

Các repo cùng đề khác đáng mở gồm [VảiNest](https://github.com/VictorTheDev20032008/VaiNest) với 82,28% trên 40 ca, [BKR](https://github.com/PhucLam798/IT-Hackathon) với trung vị 78,6% trên 1.000 ca, [AdaGraph](https://github.com/Irthn1311/AdaGraph-Nest) tìm tiếp từ nghiệm đã xác minh, [raster bitset](https://github.com/quangminh29102007-a11y/it-hackathon-2026-nesting) và [FFT](https://github.com/tkiet06-us/ITHackathon_Nesting). Các điểm này do tác giả công bố. Không xem fork, web demo hay README giống nhau là các bằng chứng độc lập.

## 5. Các cuộc thi, paper và công cụ nên đọc

- [Santa 2025 hạng nhất](https://github.com/jcottaar/packing) và [bài giải](https://www.kaggle.com/competitions/santa-2025/writeups/1st-place-genetic-algorithm-and-gpu-relaxation) kết hợp tìm kiếm di truyền và tối ưu trên GPU. Điều đáng chuyển sang CPU là giữ vài bố cục có hàng xóm khác nhau và trao đổi vùng tốt. Không bê nguyên chi phí GPU. Hạng hai có [quy trình cụ thể](https://github.com/terry-u16/santa2025) dễ làm đối chứng hơn.
- [CG:SHOP 2024](https://pageperso.lis-lab.fr/~guilherme.fonseca/CGSHOP24conf.pdf) gợi ý gom các mảnh ăn khớp và chèn cụm. Với BTC, hình đã chọn phải trả lại đúng số lượng từng loại. [Tianchi Guangdong 2019](https://github.com/zjl9959/ClothCutting) là đối chiếu ngành cắt vải. Không chuyển điểm thi giữa các đề.
- [Sparrow](https://github.com/JeroenGar/sparrow), [jagua-rs](https://github.com/JeroenGar/jagua-rs) và [paper về phát hiện va chạm](https://arxiv.org/abs/2508.08341) hữu ích để chỉ cập nhật các cặp bị ảnh hưởng khi đổi một cụm. [PackingSolver](https://github.com/fontanf/packingsolver) vẫn là đối chứng cho cách dựng rời. [ESICUP](https://github.com/ESICUP/datasets/tree/main/2d_irregular) là nguồn kiểm tra khả năng tổng quát.
- [Umetani và Murakami](https://arxiv.org/abs/2104.04525) dùng quét theo trục trên lưới để giảm chồng lấn. Dùng lưới để gợi ý vị trí, rồi đo lại chính xác. [Branch-and-bound-and-check](https://www.sciencedirect.com/science/article/pii/S030505482600153X) cho nesting rời rạc đáng cân nhắc trên cửa sổ nhỏ. Không lấy kết quả tối ưu rời rạc làm cận cho bài xoay liên tục.
- [Đóng gói hạt lồi và lõm](https://arxiv.org/abs/1405.0245) gợi ý tối ưu cả ô cơ sở. Trên vải chỉ lặp theo trục dài, cấm vượt biên trên dưới và cấm lật. [FittedGenes](https://github.com/fittedgenes/GarmentCode-Nesting) và [paper](https://arxiv.org/abs/2611.28022) còn tối ưu biến đổi rập. Phần biến dạng không được áp vào đề giữ nguyên hình.
- [Học xếp hình UV](https://arxiv.org/abs/2309.10329), [Nester](https://github.com/alehuger/rl_nester) và [paper RL](https://arxiv.org/abs/2606.10611) cho thấy hướng học chính sách đáng theo dõi. Chính abstract của Nester nói nhỉnh hơn ở 4 đa giác và còn khoảng cách ở 8. BOLT có hàng trăm mảnh. Nếu học, hãy dự báo thao tác nào có xác suất lấy thêm bộ cao trên mỗi giây. Chưa có dữ liệu đối chứng đầy đủ để huấn luyện chính sách đó.

## 6. Ba thử nghiệm theo thứ tự

### A. Chọn ô theo chiều dài thật của cả tấm

Trong [tile_layout.py](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py#L311), offer giữ một ô ngắn nhất cho mỗi số bộ k, chọn ô chính bằng mật độ. Chain.build chọn hướng kế tiếp theo cách tham lam. Một ô dài hơn có thể ghép khít hơn. Ví dụ giả định 5 ô dài 1.100 mm và mỗi bước 1.090 mm dùng 5.460 mm. Ô dài 1.110 mm nhưng bước 1.055 mm chỉ dùng 5.330 mm, bớt 130 mm. Bước đích cho cả tấm quan trọng hơn chiều dài một ô.

Giữ 3–5 ô mỗi k có biên trái/phải khác nhau, cả hai hướng 0° và 180°. Không lật. Chạy thử trước trên đúng các ô mà lịch hiện tại đã sinh. Đo độ dịch nhỏ nhất giữa từng cặp và lưu vào bộ nhớ đệm. Tìm chuỗi cho **đúng N = số tốt nhất + 1**, cho phép ô phụ ở đầu, giữa hoặc cuối. Dùng DP theo số bộ và ô cuối, giữ vài phương án khác nhau theo đường viền bên phải. Khi biên của ô trước nữa vẫn nhô ra thì phải kiểm cả biên đang lộ. Một giá trị cho mỗi ô cuối có thể loại nhầm nghiệm tốt. Kiểm hình học toàn dải trước khi tính là thành công. Thử N+2 nếu N đã xong.

Điểm khác so với D trước đây là dùng trực tiếp kho ô mạnh của nhánh thắng 287 ca, đo phần dài phát sinh tại từng mối ghép và cho phép thay ô chính giữa dải. Nguy cơ là các ô ít khác nhau. Nếu số mẫu hữu ích gần một, dừng tăng độ rộng tìm kiếm, chuyển B.

### B. Dựng ô với biên tuần hoàn có xét hai đầu tấm

Cho mảnh nằm vắt qua đường phân cách giữa hai ô từ khi bắt đầu dựng. Một mảnh ở mép phải va chạm với bản sao của các mảnh ở mép trái, kể cả bản sao của nó. Tối ưu cả bước lặp, vị trí và góc của mọi mảnh trong ô, thử cùng hướng và quay nửa vòng xen kẽ. Ưu tiên k sao cho phần dư N mod k có ô phụ tốt. Tối ưu dải với một số nguyên lần lặp và hai đầu riêng, giữ đủ số mảnh từng loại. Không cắt phần nhô ra. Nếu phải dịch chuyển ở mép thì đo chiều dài sau khi sửa.

Hướng này có tiền lệ ở SymMix. Nhóm mình đã thử cả chu kỳ tự do và khối chung. Điều cần chứng minh là đưa chi phí hai đầu và mục tiêu đủ N vào lúc chọn mẫu có đổi kết quả hay không. Với những ca ít lần lặp, bỏ mục tiêu chu kỳ và tối ưu trực tiếp một vùng. Chỉ can thiệp Rust sau khi biết tốn thời gian ở cập nhật va chạm hay chọn mẫu.

### C. Thay hàng xóm quanh vị trí bị kẹt rồi nén

Lấy dải N gần vừa của **cả hai nhánh**. Giữ nhiều dải có cấu trúc tiếp xúc khác nhau. Với dải tràn 120 mm, tạm ép về chiều dài tấm để phát hiện vùng xung đột. Chỉ dùng phép co tọa độ tâm để gợi ý, giữ nguyên biên dạng. Chọn nhóm mảnh gây cản và các mảnh tiếp xúc gần nó, thử hoán đổi hai cụm khác loại hoặc tháo một vùng rồi đặt lại theo thứ tự khó trước. Mỗi lần tháo phải trả lại đủ danh sách mảnh. Giữ phần ngoài cố định lúc sửa, sau đó mở vùng đệm cho gradient chỉnh góc và tịnh tiến. Thử thêm vùng khác khi cấu trúc va chạm lặp lại.

Khác cách từng chèn một bộ vào các lỗ với mọi mảnh cũ cố định, dải này đã có đủ bộ. Mục tiêu là đổi quan hệ tiếp xúc để thoát điểm kẹt. Khác ba lần nhiễu góc nhỏ, cần đo tỷ lệ đổi cặp hàng xóm. Nếu vùng kẹt phân tán khắp tấm, quay lại B.

## 7. Cách kiểm chứng trong budget

1. Đóng băng V1-300 làm đối chứng. Chỉ dùng ca phát triển, nhóm theo họ hình, số mảnh, số bộ và độ dư. Để riêng nhóm kiểm tra chưa dùng chọn cách. BTC1000 đã xem thống kê, không gọi đây là tập mù. Không huấn luyện theo ID.
2. Người phụ trách runner ghi ô trước khi thay, hướng ghép, độ dịch, N của mỗi dải, lượng tràn trước và sau sửa, thời gian, checker và lý do loại. Log cũ chỉ có output cuối cùng nên không thể đo lại kho ô bằng dữ liệu hiện tại. Đo chi phí ghi.
3. Người phụ trách ghép thử A trên cùng kho, so một ô với nhiều ô, sau đó bật DP. Người phụ trách hình học thử B hoặc C độc lập. Kế hoạch 24 giờ nếu có ba người là 0–3 giờ ghi log và kiểm giao diện, 3–10 giờ dựng A và bản tối thiểu của C, 10–16 giờ đo, 16–21 giờ ghép và kiểm hạn, 21–24 giờ dự phòng. B là hướng dài hơn nếu chưa có phần xử lý biên.
4. Pilot đề xuất 48 ca phát triển × 3 seed, mỗi cặp cùng runner, 3 CPU, 300 giây **cho mỗi phương án** kể cả kiểm và xuất. Đối chiếu A, C, A+C với V1-300, luân phiên thứ tự. Giữ checkpoint tốt nhất của chính lượt đó bằng ghi atomic. Chặn tìm kiếm khoảng giây 285 rồi đo thời gian còn lại. Không cộng thêm lượt 120s. Nếu buộc giữ pha 120s thì coi 120+165 dự phòng 15 là một cấu hình riêng.
5. Báo Δ phủ từng ca, Δ bộ, số thắng/hòa/thua, P10, 10% giảm mạnh nhất, timeout, margin. Bootstrap theo họ 10.000 lần, ba seed cùng một cụm. Nếu điểm tăng nhờ một vài ca, chưa kết luận ổn định. Nếu thời gian lấy từ ô lặp gây giảm, thử chia lại rồi đo lại với cùng điều kiện. Chỉ khóa cấu hình rồi xác nhận trên tập giữ riêng. Đừng chọn nghiệm tốt nhất giữa các lượt để báo thành tích.
6. Tiêu chí quyết định đề xuất là không lỗi checker hay quá giờ, Δ phủ có ích ở nhiều họ, không hy sinh nhóm thấp nhất. Nếu không giảm được độ dài dải N hoặc không chuyển thành thêm bộ, dừng hướng đó. Không dự báo +2 hay +5 điểm từ số mm tiết kiệm.

## 8. Trả lời phản biện và phạm vi tìm kiếm

- **So với Minh và FT?** Đều có ô hoặc khối, ghép và nén. Đề xuất cần kiểm chứng là tối ưu trực tiếp chiều dài tổ hợp đủ N trong kho nhiều mẫu, rồi đổi vị trí ở vùng cản.
- **So với SymMix?** Họ đã có biên tuần hoàn và giữ nhiều ô. Không nhận đây là ý tưởng đầu tiên. Cần so trên cùng đề và đo riêng chi phí hai đầu.
- **Sao cần hai nhánh khi một nhánh chỉ thêm 11 bộ?** Trên BTC phải chứng minh giá trị phần CPU đó bằng đối chứng phân bổ. Trên hình khác cần kiểm riêng độ ổn định. Khi trình bày, để số liệu BTC và NestBench ở hai dòng và ghi rõ budget.

Ba lượt tìm gồm GitHub theo tên cuộc thi và README tiếng Việt, nghiên cứu theo cơ chế, rồi đối chiếu mã các repo gần nhất với log đội. Từ khóa mở rộng gồm irregular strip packing, free rotation, fixed container, translational knapsack, marker making, garment co-nesting, p1 p2 frieze, periodic self collision, finite strip, no-fit polygon, penetration depth, separation, guided local search, adaptive shrinking, raster coordinate descent, LNS, graph policy, GPU relaxation, 布料切割, 排样 và 天池. [Truy vấn GitHub](scan.py) giữ URL, mã blob README rút gọn, từ khóa và trích dòng để kiểm lại. 57 ứng viên gồm repo đội, fork, nền tảng và demo. 56 README đọc được. CSV chỉ dùng sàng lọc, có thể bắt nhầm số. Nguồn chỉ mô tả sản phẩm hoặc thiếu điều kiện đo không dùng xếp hạng. Không bảo đảm tìm thấy repo riêng hay mọi bài mới. Không sửa slide, repo công khai, solver hoặc dữ liệu thi.
