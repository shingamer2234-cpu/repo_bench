# SOTA xếp rập bất quy tắc và các cuộc thi tương tự

Cập nhật ngày 06/12/2026. Phạm vi: thuật toán, nghiên cứu ML/DL, lời giải cuộc thi, benchmark và cách chuyển sang IT Hackathon 2026.

# 0 Kết luận cho đội thi

**Hướng nên ưu tiên là tối ưu hình học kết hợp separation/compaction và tìm kiếm nhiều phương án.** Chọn sparrow làm đối chứng quan trọng; thử PackingSolver bản hiện tại như một ứng viên tích hợp. Nếu có GPU và đủ thời gian, khảo sát thêm thuật toán di truyền kết hợp tối ưu liên tục như lời giải hạng nhất Santa 2025. Chưa có bằng chứng rằng huấn luyện DL/RL từ đầu là lựa chọn tốt nhất cho bài thi này.

Cần điều chỉnh nhận định trước: Bottom-Left Fill + NFP là một cách khởi đầu và đối chứng dễ hiểu. Nó không đại diện đầy đủ cho SOTA. Một hướng mạnh hơn đã có bằng chứng là đặt các mảnh vào một cấu hình có thể chồng lấn tạm thời, rồi tối ưu để loại va chạm, nén bố trí và lặp lại. Đầu ra cuối vẫn phải tuân thủ mọi ràng buộc của đề.

Không có một thuật toán “SOTA cho mọi packing”. Hạng nhất trên cây thông giống hệt nhau, kết quả tốt trên strip packing và một bài RL với 4 đa giác là ba loại bằng chứng khác nhau. Chưa có benchmark được xác minh trên chính đầu vào, checker và ngân sách 120 giây của IT Hackathon.

# 1 Xác định đúng bài toán

Đề có một tấm cố định 6000 × 1500 mm; mảnh là đa giác lõm hoặc tròn, được xoay tự do nhưng không lật; khoảng cách giữa mảnh ít nhất 1 mm; chỉ nhận bộ đầy đủ. Mục tiêu là tối đa số bộ n, tương đương giảm WA = 9.000.000 − n × A. Nguồn: [đề thi](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view).

Tên mô tả gần nhất là **2D irregular packing/nesting với nhu cầu theo bộ lặp lại**, liên hệ với irregular knapsack và bài toán khả thi hình học. Không nên tự mặc định nó trùng hoàn toàn với một biến thể chuẩn trong tài liệu.

| Họ bài toán | Mục tiêu | Liên hệ với đề |
| --- | --- | --- |
| Irregular strip packing | Cho đủ mảnh, cố định chiều rộng, giảm chiều dài | Chọn n bộ rồi tìm chiều dài cần dùng; kiểm tra có ≤ 6000 không |
| Irregular knapsack | Chọn các mảnh có giá trị lớn nhất trong tấm cố định | Cùng tấm cố định, nhưng cần bổ sung ràng buộc đủ bộ |
| Irregular bin packing | Đặt tất cả mảnh vào ít tấm nhất | Dùng các thao tác xếp/chuyển; mục tiêu khác |
| Identical polygon packing | Nhiều bản sao của cùng một hình | Hữu ích cho kỹ thuật lặp mẫu; đề có nhiều loại |
| Minimum square/box packing | Giảm kích thước hộp chứa tất cả mảnh | Có thể học cách nén; tấm vải đề không thay kích thước |
| Rectangle packing | Chỉ xếp hình chữ nhật | Chỉ hỗ trợ phương án dự phòng hoặc tư duy tìm kiếm |

Phép chuyển hữu ích nhất là: với số bộ n đã chọn, tạo đúng n × quantity bản sao cho từng loại rồi giải **feasibility** trên một tấm. Nếu tất cả mảnh đặt được thì gán set_id theo đúng số lượng từng loại. Một bộ là nhóm logic, không cần một khối bao riêng.

Tính khả thi có tính đơn điệu về toán học: đặt được n bộ thì bỏ nguyên một bộ sẽ còn n−1 bộ hợp lệ. Tuy nhiên, một heuristic thất bại ở n không chứng minh n bất khả thi.

## Năng lực cần kiểm tra ở mỗi ứng viên

| Mã | Năng lực |
| --- | --- |
| C1 | Xử lý đúng đa giác lõm và hình tròn |
| C2 | Xoay tùy ý và tắt lật |
| C3 | Khe mảnh 1 mm, được chạm mép vải |
| C4 | Đúng số lượng và bộ hoàn chỉnh |
| C5 | Chạy trên hình mới, không dùng bố trí tra cứu theo test |
| C6 | Có nghiệm hợp lệ trong tổng ngân sách 120 giây |
| C7 | Có code, phiên bản và kết quả tái hiện |

Trong bảng dưới, có năng lực theo tài liệu không đồng nghĩa đã đạt checker của cuộc thi.

# 2 Các cuộc thi thật sự tương tự

## Kaggle Santa 2025

Santa 2025 diễn ra từ 17/11/2025 đến 30/01/2026. Bài toán yêu cầu đặt 1–200 cây thông vào hộp vuông nhỏ nhất; điểm là tổng diện tích vuông chuẩn hóa theo số cây. Đây là ví dụ rất sát về hình lõm và xoay, nhưng chỉ một hình cây lặp lại. Nguồn: [mô tả chính thức](https://www.kaggle.com/competitions/santa-2025/overview).

| Lời giải | Kỹ thuật được tác giả công bố | Có thể học |
| --- | --- | --- |
| Hạng nhất, Jeroen Cottaar | GA nhiều quần thể và GPU relaxation | Duy trì đa dạng bố trí, lai/đột biến, tối ưu liên tục |
| Hạng nhì, KiRaRe | Mẫu ban đầu dày, LNS, Beam Search, ILS, SA | Gỡ cụm rồi đặt lại, làm lỏng rồi nén |
| Hạng tư | sparrow, chỉnh cấu trúc thủ công, thay vùng, SA | Kết hợp nhiều cách tìm và sửa vùng |

Hạng nhất có [writeup](https://www.kaggle.com/competitions/santa-2025/writeups/1st-place-genetic-algorithm-and-gpu-relaxation) và [mã tác giả](https://github.com/jcottaar/packing). Đọc mã cho thấy tối ưu cost hình học theo vị trí/góc xoay, với BFGS/L-BFGS trên GPU. Đây là tối ưu trực tiếp các biến của bố trí; việc dùng PyTorch/CuPy không biến nó thành mô hình học sâu. Nguồn kỹ thuật: [pack_dynamics.py](https://github.com/jcottaar/packing/blob/main/core/pack_dynamics.py), [pack_cost.py](https://github.com/jcottaar/packing/blob/main/core/pack_cost.py).

Notebook tác giả lưu ý chỉ minh họa một số cấu hình; bản nộp còn có nhiều lần chạy, bước kết hợp, tinh chỉnh float64 và mẫu dựng tay. Vì vậy tải notebook rồi chạy một lần không bảo đảm tái hiện điểm hạng nhất. Nguồn: [notebook](https://github.com/jcottaar/packing/blob/main/santa-2025-1st-place-solution.ipynb).

Hạng nhì mô tả rõ chu trình destroy → loose → replace → tighten, kết hợp BS/ILS và SA. Họ tận dụng mẫu lặp trong phần giữa, sửa biên và lấy bố trí N±1 để tạo điểm bắt đầu. Nguồn: [README tác giả](https://github.com/terry-u16/santa2025). Hạng tư cũng nói không tách được chính xác đóng góp từng thuật toán vì họ liên tục phối hợp các bước. Nguồn: [writeup hạng tư](https://www.kaggle.com/competitions/santa-2025/writeups/4th-place-hybrid-packing-with-sparrow-manual-str).

**Khác đề mình:** tối ưu offline trên một bộ bài công khai đã biết, có hình lặp rất đặc biệt, không phải tổng quát hóa trong 120 giây trên bộ rập mới. Không được mang bố trí dựng sẵn hoặc kết quả theo N sang bài thi rồi coi là solver tổng quát.

## CG:SHOP 2024 Maximum Polygon Packing

Cuộc thi đặt các đa giác vào một container lồi, chọn tập con để tối đa tổng giá trị. Chỉ được tịnh tiến, không xoay. Nguồn: [trang cuộc thi](https://cgshop.ibr.cs.tu-bs.de/competition/cg-shop-2024/).

Tổng kết của BTC xếp Shadoks thứ nhất, SmartPlacer thứ hai, CGA Lab Salzburg thứ ba và TU Dortmund thứ tư. Các đội dùng những tổ hợp khác nhau: greedy/ILP/local search; chia nhỏ + local/tabu search; lưới phân cấp; hoặc ILP/GA/best-fit theo quy mô. Nguồn: [bài tổng kết của BTC](https://arxiv.org/html/2403.16203v1).

Shadoks tạo nghiệm đầu bằng ILP hoặc greedy rồi di chuyển/thay mảnh qua local search. Có [paper](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SoCG.2024.84) và [mã nguồn](https://github.com/gfonsecabr/shadoks-CGSHOP2024). Hướng này hữu ích để học chọn mảnh, thay cụm và kiểm tra va chạm, nhưng phải bổ sung xoay, khe và bộ hoàn chỉnh.

Số đội đăng ký/hoạt động và số đội đồng ý được xếp hạng khác nhau giữa các nguồn; không dùng các con số này làm thước đo độ mạnh. Kết quả thứ hạng được đối chiếu với tổng kết BTC, thay vì chỉ tin tên repository.

## ROADEF/EURO 2018 Cutting Optimization

Bài của Saint-Gobain là xếp các miếng kính chữ nhật, có khuyết tật và ràng buộc cắt guillotine. Đây là cuộc thi thuật toán công nghiệp có đầu vào/checker, nhưng hình học và phép cắt khác rõ với rập lõm xoay tự do. Nguồn: [đề chính thức](https://www.roadef.org/challenge/2018/files/Challenge_ROADEF_EURO_SG_Description.pdf).

Có thể học cách làm chương trình anytime, tổ chức tìm kiếm và đánh giá theo thời gian. Không coi thuật toán tốt ở guillotine rectangle packing là bằng chứng thắng irregular nesting.

## AtCoder Heuristic Contest 040

AHC040 là Packing Uncertain Rectangles: các hình chữ nhật có kích thước đo nhiễu, được hỏi đáp qua các lượt; mục tiêu liên quan kích thước hộp. Bài có tư duy tìm kiếm trong thời gian ngắn, nhưng không có hình lõm hoặc xoay liên tục như đề mình. Nguồn: [statement chính thức](https://atcoder.jp/contests/ahc040/tasks/ahc040_a?lang=en).

Tìm kiếm trong cùng IT Hackathon 2026 chưa xác minh được một repository lời giải hoặc danh sách đội có kết quả. Không lấy bài khác trùng chữ Hackathon làm đối thủ cùng cuộc thi.

# 3 SOTA heuristic có bằng chứng mạnh

## sparrow và separation/compaction

Bản paper quan sát là arXiv v4, 06/10/2026. sparrow biến strip packing thành chuỗi bài toán khả thi: thu nhỏ container, cho phép xung đột tạm thời, rồi tìm cách tách. Guided Local Search thay đổi trọng số các xung đột để thoát bế tắc. Đây là một điểm xuất phát quan trọng hơn việc chỉ xếp từng mảnh một lần.

Trên benchmark học thuật, paper báo cáo 100 lần chạy/instance, thường 20 phút, 3 luồng trên Ryzen 9 7950X. Một số kết quả trung bình:

| Instance | sparrow | ROMA trong bảng đối chiếu |
| --- | --- | --- |
| SWIM | 78,26% | 74,29% |
| SHIRTS | 89,66% | 87,62% |
| TROUSERS | 91,73% | 90,48% |

Đây là số do paper công bố, không phải phép chạy lại trong nghiên cứu này. ROMA và các thuật toán văn học được lấy từ công bố của chúng; điều kiện phần cứng không hoàn toàn đồng nhất. Nguồn: [paper sparrow](https://arxiv.org/html/2509.13329v4).

Đối chứng PS trong paper là bản PackingSolver được trích dẫn từ 2023; không được suy rằng mọi bản PackingSolver mới đến 2026 đều kém đúng bằng chênh lệch bảng. Các số 20 phút cũng không phải số 120 giây.

Kho hiện tại có chế độ xoay continuous và trường min_item_separation; mặc định bỏ trường này thì khe là 0. Dùng cho đề cần đặt khe, cấm lật, giữ đúng số bản sao và kiểm chứng tọa độ gốc. Nguồn: [README sparrow](https://github.com/JeroenGar/sparrow).

jagua-rs là bộ máy hình học/va chạm được sparrow sử dụng; nó không tự quyết định cách xếp tối ưu. Thiết kế tách hình học khỏi tìm kiếm là bài học quan trọng: có thể thay cách tìm mà vẫn dùng cùng bộ kiểm tra. Nguồn: [jagua-rs](https://github.com/JeroenGar/jagua-rs).

## PackingSolver bản hiện tại

Tài liệu hiện hỗ trợ đa giác lõm, hình tròn, xoay liên tục, tắt/mở lật, khe giữa mảnh và mép, cùng mục tiêu feasibility. Nó có thể giúp xây cầu nối từ đề sang bài toán đặt đúng n bộ mà không tự viết toàn bộ hình học. Nguồn: [tài liệu irregular](https://fontanf.github.io/packingsolver/irregular.html).

Tài liệu có cả ví dụ cây thông Santa với xoay tùy ý. Việc hỗ trợ tính năng không chứng minh chất lượng tối ưu trong 120 giây. Vì mã mới vẫn thay đổi, cần so trực tiếp bản đã ghim với sparrow, không dựa vào bảng so sánh cũ.

## RKO và portfolio quy tắc đặt năm 2026

Bài Random-key optimization for 2D irregular packing with reusable area evaluation dùng bộ giải mã với 11 quy tắc đặt. Biến tìm kiếm chọn quy tắc và góc cho từng mảnh; không chỉ tối ưu một thứ tự rồi luôn dùng Bottom-Left.

Tác giả báo cáo trên 15 irregular knapsack instances: bằng đối chứng tốt nhất ở 11, cải thiện ở 4. Có cả mục tiêu giữ phần vải thừa liên thông để tái sử dụng. Các thí nghiệm dùng Python/Shapely, i7-9700K, 16 GB RAM; báo cáo trung bình 10 lần chạy.

Các góc được ánh xạ từ tập góc cho phép, thường 0/90/180/270; không coi đây là chứng minh SOTA xoay liên tục. Nguồn: [paper đầy đủ](https://optimization-online.org/wp-content/uploads/2026/07/Int-Trans-Operational-Res-2026-Roberto-Random%E2%80%90key-optimization-for-2D-irregular-packing-with-reusable-area-evaluation.pdf), [trang bài báo](https://onlinelibrary.wiley.com/doi/10.1111/itor.70246).

Áp dụng đáng thử cho đề: một portfolio gồm vài quy tắc đặt, thay vì cố định một quy tắc. Mục tiêu giữ remnant đẹp có thể giúp tìm kiếm nhưng không thay WA chính thức.

## Các nghiên cứu 2026 khác cần phân biệt phạm vi

| Công trình | Phần xác minh được | Giới hạn |
| --- | --- | --- |
| A parallel branch-and-bound-and-check algorithm for nesting | Thuật toán exact cho discrete nesting; abstract báo giải thêm các instance mở | Tối ưu trên miền rời rạc; không tự thành chứng minh liên tục |
| Large neighborhood search for the two-dimensional irregular bin packing problem | LNS, khởi tạo round-robin/best-fit, tối ưu ít bins | Xoay hạn chế, mục tiêu khác |
| A permutation-coded evolutionary algorithm for optimizing the irregular bin packing layout | EA mã hóa hoán vị và bộ giải mã heuristic | Irregular bin packing, không có bộ hoàn chỉnh của đề |
| Q-learning-based hyper-heuristic algorithm for open dimension irregular packing | Q-learning chọn heuristic cho một/hai chiều mở | Học chọn quy tắc; không đồng nghĩa DL end-to-end |

Nguồn lần lượt: [branch-and-bound-and-check](https://www.sciencedirect.com/science/article/pii/S030505482600153X), [LNS](https://www.sciencedirect.com/science/article/abs/pii/S0377221726005941), [EA](https://www.sciencedirect.com/science/article/pii/S0952197626007335), [Q-learning hyper-heuristic](https://www.sciencedirect.com/science/article/abs/pii/S0305054825003089).

Với các bài này, quyền truy cập đầy đủ không ổn định. Chỉ sử dụng nội dung abstract/highlights có thể kiểm chứng; không lấy chúng làm bằng chứng xếp hạng tuyệt đối hoặc tuyên bố đã tái hiện.

## SVGnest và libnest2d ở vị trí nào

SVGnest hữu ích để học NFP, thứ tự/góc xoay và GA. Nó là baseline kinh điển có mã, không mặc định là chuẩn mạnh nhất hiện tại. Nguồn: [SVGnest](https://github.com/Jack000/SVGnest).

README libnest2d cảnh báo phạm vi xử lý lõm chưa đầy đủ trong triển khai được mô tả. Không nên chọn nó chỉ vì C++ hoặc vì được dùng trong phần mềm khác rồi mặc định dữ liệu rập sẽ hợp lệ. Nguồn: [libnest2d](https://github.com/tamasmeszaros/libnest2d).

# 4 ML và DL đã đi tới đâu

## GFPack++ ở ICCV 2025

Đây là hướng DL thực sự: encoder hình học/quan hệ, học trường gradient với mô hình sinh, rồi có bước xử lý hình học để loại va chạm và tăng độ kín.

Trên Garment gồm 48 đa giác, Table 1 báo GFPack++ với batch 512 và enhancement đạt trung bình 77,04%, thời gian 10,5 giây; SVGnest trong cùng bảng là 72,75%, 80,21 giây. Những con số này không phải phép so với sparrow hoặc bộ chấm IT Hackathon.

Paper cũng thử số lượng đa giác lớn hơn trong một số miền, nhưng không chứng minh đạt khe 1 mm, đủ bộ và tổng runtime 120 giây trên bộ rập mới. Phần trăm overlap in thành 0,00 không thay được kiểm tra khoảng cách theo đề. Nguồn: [paper chính thức](https://openaccess.thecvf.com/content/ICCV2025/papers/Xue_GFPack_Attention-Driven_Gradient_Fields_for_Optimizing_2D_Irregular_Packing_ICCV_2025_paper.pdf).

Kho tác giả có bước dựng extension C++, dữ liệu và checkpoint. Đây là ứng viên nghiên cứu nếu đội muốn khai thác DL, nhưng cần đo tổng thời gian nạp model, sinh nhiều mẫu, sửa hình và xuất kết quả. Nguồn: [GFPack++ repository](https://github.com/TimHsue/GFPack-pp).

## Nest smarter not harder năm 2025

Bài đăng online 25/05/2025, volume 2026. Nó học chính sách chọn góc xoay bằng DRL/PPO; thứ tự và đặt theo xy vẫn dùng quy tắc. Tác giả báo cải thiện so với DeepNestPort trên tập sheet-metal TRU, không phải kết quả so với sparrow trên đề mình.

Thực nghiệm có cấu hình góc 45 độ. Tác giả nêu việc học chậm do môi trường hình học tốn CPU. Đây là bằng chứng cho hướng hybrid học một quyết định nhỏ trong bộ giải, không phải bằng chứng “DL đã giải xong mọi nesting”. Nguồn: [bài báo đầy đủ](https://link.springer.com/article/10.1007/s10845-025-02620-6).

## Geometry-Aware RL năm 2026

Bản arXiv v3 ngày 13/10/2026 dùng Polygon Transformer, PPO và hành động hai giai đoạn. NFP hỗ trợ chọn vị trí; góc được rời rạc hóa thành 720 mức, mỗi mức 0,5 độ.

| Tập tác giả | PoT RL | sparrow được điều chỉnh |
| --- | --- | --- |
| P4, 4 đa giác | 81,18% | 81,07% |
| P8, 8 đa giác | 81,79% | 85,19% |

Tập đánh giá là bài bounding-box không ràng buộc giống đề. Paper công bố ngân sách inference khoảng 10 giờ trên 8 GPU cho mỗi seed/tier, gồm 15 instances/tier, không phải 120 giây mỗi test. Không được đọc nhầm đây chỉ là chi phí train rồi coi inference tức thì.

RL nhỉnh hơn 0,11 điểm phần trăm ở P4 và kém 3,40 điểm ở P8. Nguồn: [paper và phụ lục](https://arxiv.org/html/2606.10611v3). Có [mã nguồn tác giả](https://github.com/alehuger/rl_nester), nhưng chưa có bằng chứng trong báo cáo này cho quy mô hàng trăm mảnh.

## Kết luận về ML/DL

Các công trình trên cho thấy học máy là hướng thật và có ích. Bằng chứng hiện có chưa đủ để đặt nó làm lựa chọn chính cho nhiệm vụ cụ thể này. Nếu đội muốn đưa ML vào, cách tiết kiệm hơn có thể là học chọn mảnh, góc ứng viên hoặc toán tử sửa; hình học và bộ kiểm tra vẫn quyết định tính hợp lệ.

Đây là đề xuất thiết kế, chưa là kết quả thực nghiệm. Cần tính chi phí tạo nghiệm huấn luyện và kiểm tra khả năng tổng quát hóa theo họ hình, không chỉ chia ngẫu nhiên các file gần giống nhau.

# 5 Ma trận phù hợp với đề

Ký hiệu: ✓ tài liệu có hỗ trợ; ~ cần chuyển bài toán hoặc bổ sung; ? chưa xác minh; — phạm vi khác. Cột 120 giây nói về chính IT Hackathon, không về thời gian trong paper.

| Ứng viên | Hình lõm | Xoay tự do | Khe đúng đề | Đủ bộ | 120 giây ở đề | Loại bằng chứng |
| --- | --- | --- | --- | --- | --- | --- |
| sparrow hiện tại | ✓ | ✓ | ~ | ~ | ? | Paper + code |
| PackingSolver hiện tại | ✓ | ✓ | ✓ theo docs | ~ | ? | Docs + code |
| Santa hạng nhất | ✓ cho cây | ✓ | ~ | ~ | ? | Writeup + code |
| Santa hạng nhì | ✓ cho cây | ✓ | ~ | ~ | ? | Writeup + code |
| Shadoks CG2024 | ✓ | — không xoay | ~ | ~ | ? | BTC + paper + code |
| RKO 2026 | ✓ | ~ tập góc | ~ | ~ | ? | Paper + code được dẫn |
| GFPack++ | ✓ | ✓ theo paper | ~ | ~ | ? | Peer-reviewed paper + code |
| Geometry-Aware RL | ✓ ở P4/P8 | ~ lưới 0,5° | ~ | ~ | ? | Preprint + code |
| Exact discrete nesting | ✓ tùy mô hình | ~ miền rời rạc | ~ | ~ | ? | Abstract; chưa tái hiện |

Không có dòng nào đã được chứng minh tốt nhất trên bài thi. Nhãn SOTA trong tên repository hoặc abstract chỉ có ý nghĩa khi gắn với benchmark, phiên bản và quy tắc của nó.

# 6 Bộ benchmark nên dùng

**Lớp 1: 1.000 đầu vào của cuộc thi.** Đây là nguồn chính để phát triển. Kết quả audit ngày 05/12 cho thấy 6–16 loại/file, 9–40 mảnh/bộ, 4–96 đỉnh và khoảng 71,87% hình lõm. Số mảnh đầu ra có thể lớn hơn 40 vì có nhiều bộ. Đây là thống kê đầu vào, không có nhãn bố trí tối ưu.

**Lớp 2: benchmark học thuật ESICUP.** Các tên quan trọng gồm ALBANO, DAGLI, FU, JAKOBS, MAO, MARQUES, SHAPES, SHIRTS, SWIM, TROUSERS. Phải giữ nguyên chiều rộng và tập góc quy định khi đối chiếu điểm văn học. Nguồn dữ liệu: [ESICUP](https://github.com/ESICUP/datasets), [OR-Datasets](https://github.com/Oscar-Oliveira/OR-Datasets).

**Lớp 3: GARDEYN0–9.** sparrow bổ sung những trường hợp công nghiệp mới, có biến thể góc rời rạc và liên tục. Nên ưu tiên nhóm này khi muốn đánh giá tổng quát hóa trên hình thực tế và cấu trúc lặp. Nguồn: [dữ liệu/thí nghiệm sparrow](https://github.com/JeroenGar/sparrow).

**Lớp 4: bài kiểm tra theo checker của đề.** Bổ sung hình tròn, đa giác 256 đỉnh, cạnh thẳng hàng, tọa độ lẻ, góc bất kỳ, hõm lõm, containment, khe sát 1 mm, sát mép và bộ thiếu. Không sửa hình gốc để vượt kiểm tra.

ESICUP là cộng đồng và kho benchmark; nó không phải một bảng xếp hạng cuộc thi đang mở thống nhất cho mọi solver. Được phép chạy biến thể continuous để phục vụ đề, nhưng không đem điểm đó so trực tiếp với baseline chỉ được xoay 0/180 độ rồi tuyên bố hơn thuật toán.

# 7 Hướng giải đề xuất sau khi đọc SOTA

## Tầng ngoài là số bộ

Tính cận diện tích floor(LW/A), giữ nghiệm đủ bộ tốt nhất và thử tăng n. Có thể dùng nghiệm n bộ để khởi tạo n+1, thay vì bắt đầu ngẫu nhiên mọi lần. Thất bại của một lần tìm không phải chứng minh cận trên.

## Tầng trong là đặt đủ các mảnh

Dùng một hoặc nhiều cấu hình đầu. Khởi tạo nhanh có thể dùng greedy/portfolio. Sau đó thử separation/compaction: tạm có chồng lấn, dịch/đổi góc, cập nhật trọng số xung đột và kiểm tra lại.

Hàm dẫn đường cần phạt đủ gần và ra ngoài vải, không chỉ phạt diện tích giao. Hai mảnh không giao nhau nhưng cách 0,2 mm vẫn sai đề. Với hình nằm trong hình khác, chỉ kiểm tra giao cạnh cũng chưa đủ. Mỗi phép biến đổi cuối phải tính từ đỉnh gốc.

## Tận dụng tính lặp của bài

Đề có nhiều bản sao của một nhóm loại hình. Có thể thử tìm cụm ghép tốt từ đầu vào hiện tại, lặp cụm đó, rồi sửa những vùng biên. Kỹ thuật mẫu/tiling ở Santa gợi ý hướng này. Không ép toàn bộ solver luôn lặp một khối chữ nhật của đúng một bộ vì dễ bỏ lỡ khả năng xen kẽ.

Đây là hướng đáng benchmark, chưa phải khoảng trống thuật toán được xác minh hoặc ý tưởng mới. Không dùng nhận diện file/hash để trả bố trí dựng sẵn; nếu tạo cụm thì phải tính nó từ input đang chạy.

## Bộ đối chứng cần có

| Bản | Vai trò |
| --- | --- |
| B0 | Cách đặt đơn giản, luôn giữ được một nghiệm hợp lệ |
| B1 | PackingSolver đã ghim phiên bản, cấu hình đúng bài |
| B2 | sparrow đã ghim phiên bản, chuyển mục tiêu số bộ |
| B3 | B2 + tìm nhiều điểm bắt đầu và chuyển nghiệm n sang n+1 |
| B4 | B3 + thay cụm/mẫu tính từ input |
| B5 nếu có điều kiện | GPU GA + relaxation hoặc learned proposals |

Chưa thực hiện các benchmark này. Việc chọn B2 hay B1 làm nền chính phải dựa trên tổng WA, độ hợp lệ và thời gian đo được, không dựa vào dự đoán từ tên thuật toán.

Cần hỏi BTC trước khi tích hợp nguồn có sẵn vào bản thi, vì thể lệ phân biệt phần chuẩn bị trước và phần tự làm trong thời gian thi. Nguồn: [thể lệ Điều 9–10](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

# 8 Cách chứng minh một cải tiến có ích

Mỗi phương án phải dùng cùng tập input, máy, số luồng và tổng 120 giây gồm đọc, chuyển định dạng, tìm kiếm, xác minh và xuất. Nếu so GPU với CPU thì công bố riêng điều kiện, không gộp thành một bảng “nhanh hơn” thiếu ngữ cảnh.

Các chỉ số chính là tỉ lệ test hợp lệ, tổng WA, số bộ từng test, thời gian lớn nhất/p95 và bộ nhớ đỉnh. Với ngẫu nhiên, giữ seed và danh sách test cố định; báo trung bình và phân tán qua một số seed. Không chọn một lần chạy may mắn làm đại diện.

Để so đúng SOTA, cần phân biệt:

- Kết quả tác giả công bố và kết quả tự tái hiện.
- Best-ever và kết quả kỳ vọng trong một lần chạy.
- Miền hình/cấu hình được train và hình chưa gặp.
- Có/không preprocessing và chi phí tính NFP/cache.
- Khe 0 và khe 1 mm.
- Xoay rời rạc và liên tục.
- Dùng hình gốc và hình xấp xỉ.
- Nghiệm đủ mọi mảnh và nghiệm chỉ chọn các mảnh có lợi.

Mục tiêu nên viết khi chưa benchmark: “Tối ưu số bộ hoàn chỉnh trong ngân sách chạy bằng tìm kiếm hình học có kiểm chứng.” Chỉ thêm “tốt hơn baseline X” sau khi có phép đo phù hợp.

# 9 Những gì đã có và khoảng trống chưa thể nhận

Đã có đầy đủ prior art cho NFP, GA, SA, LNS, separation/compaction, học chọn góc, Transformer/RL và mô hình sinh trường gradient. Không nhận bất kỳ kỹ thuật riêng lẻ nào trong danh sách là phát minh mới.

Các câu hỏi còn mở đối với riêng cuộc thi là: phương pháp nào tốt nhất ở 120 giây, cách khai thác số bộ lặp lại có cải thiện ổn định không, và kết hợp solver/khởi tạo nào chịu được test ẩn. Chưa có kết quả để gọi đó là đóng góp đã thành công.

Không thấy bằng chứng công khai đủ mạnh về một lời giải cùng IT Hackathon đã được chấm. Điều đó không chứng minh không có đội khác làm cùng hướng.

Các tìm kiếm khoảng trống đã dùng ít nhất hai nhóm từ khóa cho ràng buộc đủ bộ/cụm lặp và cho cùng cuộc thi. Kết quả chỉ đủ để xác định bài toán cần chuyển đổi, không đủ tuyên bố đây là năng lực mà mọi giải pháp khác đều thiếu.

# 10 Câu trả lời để đội giải thích hướng chọn

**Vì sao không bắt đầu bằng DL?** Vì hiện có solver hình học có mã và bằng chứng benchmark mạnh; các nghiên cứu learned cần xem đúng phân bố, scale, chi phí và phép sửa nghiệm. Quyết định này là theo bằng chứng phù hợp bài thi, không phải phủ nhận ML.

**Khác việc dùng sparrow nguyên bản ở đâu?** Phải chuyển từ mục tiêu strip sang số bộ, đặt đúng khe và cấm lật, quản lý thời gian toàn luồng, sinh bộ đầy đủ và kiểm tra trên đỉnh gốc. Mọi cải tiến thêm phải được ablation.

**Có thể lấy lời giải hạng nhất Santa không?** Học được GA/GPU relaxation và cách khai thác cấu trúc. Code có giả định riêng cho cây thông, các bước offline và giấy phép cần đọc; không phải thay input là giải được ngay rập bất kỳ.

**NFP có bắt buộc không?** Không. Nó là một công cụ hình học. Một solver mạnh có thể dùng engine va chạm và proxy khác, như sparrow. Chất lượng phụ thuộc cả tìm kiếm và tính chính xác của kiểm tra cuối.

**Có bảo đảm tối ưu không?** Không với heuristic trong 120 giây. Exact methods có thể chứng minh trên một mô hình/miền thích hợp, nhưng rời rạc hóa vị trí hoặc góc chỉ chứng minh tối ưu trong miền đó.

# 11 Phiên bản mã nguồn đã ghi nhận

| Kho | HEAD quan sát | Ngày commit | Ghi chú |
| --- | --- | --- | --- |
| sparrow | 6186a79ecc33 | 27/11/2026 | README có continuous rotation |
| jagua-rs | c698d366f470 | 01/12/2026 | Engine hình học |
| PackingSolver | c3b60a6dfd7f | 06/12/2026 | Bản mới cần benchmark riêng |
| Santa hạng nhất | 3067f59304b6 | 08/02/2026 | Code tối ưu vị trí/góc |
| Geometry-Aware RL | fe29036dfbb6 | 12/10/2026 | Liên hệ paper v3 |
| GFPack++ | ff75815e24ec | 13/10/2026 | Chưa đánh giá checkpoint |

SHA đầy đủ, metadata và giấy phép được công cụ API trả nằm trong repository_versions.json. sparrow và PackingSolver có MIT ở cấp dự án; jagua-rs hiện trả MPL-2.0. Santa nêu CC BY-SA 4.0 trong README/header code. Không suy giấy phép của toàn dependency từ giấy phép wrapper.

# 12 Phạm vi bằng chứng và tài liệu kèm theo

Đã đọc sâu paper sparrow, Geometry-Aware RL, GFPack++, Shadoks, tổng kết CG:SHOP, Nest smarter và RKO; đọc code/README quan trọng của Santa hạng nhất/nhì và các thư viện. Bảng kết quả GFPack++ được đối chiếu trực quan trên trang PDF.

Một số trang Kaggle không trả nội dung khi mở trực tiếp; thông tin được đối chiếu qua bài tác giả được máy tìm kiếm lập chỉ mục và repository của chính tác giả. Không điền thông tin hạng ba Santa khi chưa xác minh được lời giải. Những kết quả tìm nhầm Santa 2024 hoặc nội dung khác bị loại.

Nguồn supplement GFPack++ là ZIP khoảng 171 MB; chưa tải hoặc đọc toàn bộ. Một lần thử đường PDF supplement trả 404 đã được giữ trong log; đường ZIP đúng được xác định từ trang CVF. Một lần tìm OR-Datasets sai tổ chức trả 404, sau đó đã xác minh kho Oscar-Oliveira/OR-Datasets.

Đây là nghiên cứu tài liệu và mã nguồn, không phải nghiên cứu thực nghiệm solver: không train, không chạy packing benchmark, không sửa nguồn dự án có sẵn, không thay reward/simulator, không nộp bài hay liên hệ người khác.

Các tài liệu kèm theo gồm bảng bằng chứng, bản nguồn công khai đã tải, manifest SHA-256, phiên bản kho và nhật ký lệnh. Chúng giúp phân biệt kết quả được công bố với điều đội còn phải tự đo.

# 13 Danh mục nguồn bổ sung

Ngoài các nguồn gắn tại từng đoạn, có thể đọc:

- [Paper NFP: Complete and robust no-fit polygon generation](https://doi.org/10.1016/j.ejor.2006.03.011).
- [Heuristics for two-dimensional knapsack and cutting stock with irregular shapes](https://www.ic.unicamp.br/~fkm/publication/irregular.pdf).
- [AutoNester-T của Fraunhofer](https://www.scai.fraunhofer.de/en/business-research-areas/optimization/products/autonester-t.html): nguồn nhà cung cấp về local search/SA, heuristic và Minkowski; không dùng ví dụ hiệu suất của họ để xếp hạng solver trên đề.
- [AccuNest](https://gerber-help.lectra.com/AccuNest/Getting_Started_with_AccuNest.htm): sản phẩm ngành may đã có, đối chiếu quy trình sử dụng; không có benchmark chung được kiểm chứng trong báo cáo.
