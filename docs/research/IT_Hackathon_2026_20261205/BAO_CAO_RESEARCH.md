# Nghiên cứu IT Hackathon 2026 và hướng giải bài toán xếp rập

Cập nhật ngày 05/12/2026, giờ Việt Nam. Dành cho việc quyết định tham gia, chuẩn bị proposal và chọn hướng kỹ thuật.

**Kết luận:** Đây là cuộc thi có bài toán tối ưu hình học rõ ràng: đặt nhiều bộ rập hoàn chỉnh lên tấm vải 6000 × 1500 mm. Hướng nên ưu tiên là một bộ giải hình học đáng tin cậy, kết hợp heuristic và tìm kiếm cải thiện bố trí. Chưa có cơ sở để ưu tiên huấn luyện RL hoặc diffusion từ đầu. Hai việc cần chốt sớm với BTC là quan hệ giữa điểm thuật toán và điểm thuyết trình, cùng ranh giới mã nguồn được chuẩn bị trước ngày thi.

Tài liệu có các mâu thuẫn ảnh hưởng trực tiếp đến cách thi và cách kiểm tra kết quả. Đáng chú ý nhất: lịch 24 giờ thực tế ghi 26 giờ; tối đa 10 đội đối lập với bảng sơ loại ghi [30]; mẫu đăng ký hỏi CCCD/tài khoản ngân hàng từ đầu; dữ liệu công khai khác thống kê trong đề; phần nhập JSON của demo chưa nhận được phép xoay tự do đúng như đề.

# 1 Tài liệu và phạm vi xác minh

Thư mục Drive được cung cấp chứa đúng ba file trực tiếp, không có thư mục con trong danh sách trả về:

| Tài liệu | Vai trò | Phiên bản quan sát |
| --- | --- | --- |
| [01 Hồ sơ đăng ký](https://drive.google.com/file/d/1MsSBKgikpohKFWonOSFVT1WQr196bjm5/view) | Mẫu thuyết minh đề tài và thông tin đội | Sửa ngày 03/12/2026 |
| [02 Đề thi chính thức](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view) | Định nghĩa bài toán, JSON, hình học và chấm thuật toán | Sửa ngày 03/12/2026 |
| [03 Thể lệ](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view) | Đăng ký, lịch, hồ sơ, chấm giải, sở hữu sản phẩm | Sửa ngày 04/12/2026 |

Đã đọc văn bản của cả ba tài liệu; đối chiếu các bảng trong file DOCX gốc; đọc mẫu DOC bằng Microsoft Word ở chế độ chỉ đọc. Hai DOCX không có ảnh nhúng trong thư mục media. Đã kiểm tra toàn bộ 1.000 JSON trong kho dữ liệu và mã JavaScript công khai được trang demo tải về. Nghiên cứu bên ngoài tập trung vào nguồn của tác giả, tài liệu thư viện và nhà cung cấp.

Phần dữ liệu là thống kê đầu vào; phần kiểm tra demo là tái hiện một hàm nhập JSON. Chưa chạy bộ giải, chưa dùng checker chính thức, chưa có điểm benchmark hay kết quả trên test ẩn. Những nhận định về hướng triển khai dưới đây là lựa chọn kỹ thuật đề xuất.

# 2 Thông tin tham gia và quyền lợi

Theo thể lệ, đơn vị tổ chức là Đoàn – Hội Sinh viên Khoa CNTT, Trường Đại học Quốc tế. Nhà tài trợ được ghi là Công ty Cổ phần Quốc tế Phong Phú, PPJ GROUP. Địa chỉ 48 Tăng Nhơn Phú cũng xuất hiện trên [trang liên hệ chính thức của PPJ](https://ppj-international.com/contact.html); việc này xác nhận sự phù hợp của địa chỉ, không tự xác nhận toàn bộ thông tin tài trợ ngoài tài liệu cuộc thi.

Điều kiện chính:

- Sinh viên chính quy tại đại học hoặc cao đẳng ở Việt Nam; có giấy tờ xác nhận sinh viên còn hiệu lực.
- Đội 3–5 người, có trưởng nhóm; mỗi người chỉ được tham gia một đội.
- Được đổi tối đa hai thành viên trước thời hạn chốt danh sách chung kết.
- Không thu phí tham gia.
- Điều 6 ghi tối đa 10 đội chung kết. Bảng lịch lại ghi sơ loại chọn tối đa [30] đội, cần xác nhận.
- Chung kết yêu cầu ít nhất một thành viên có mặt tại khu vực thi trong suốt thời gian thi; nội quy cấm rời khu vực thi trong khung giờ đêm.
- Địa điểm cụ thể và đường dẫn biểu mẫu đăng ký chưa được xác định từ ba file.

Nguồn: [thể lệ, Điều 5–9 và Điều 13](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

## Lịch dự kiến

| Mốc | Thời gian trong tài liệu |
| --- | --- |
| Đăng ký và công bố đề sơ loại | 03–20/12/2026 |
| Sơ loại nếu có | 21/12/2026 |
| Công bố danh sách | 22/12/2026 |
| Khai mạc và công bố đề chung kết | 08:00 ngày 26/12/2026 |
| Lập trình | 09:00 ngày 26/12 đến 11:00 ngày 27/12/2026 |
| Nộp bài | Trước 11:15 ngày 27/12/2026 |
| Thuyết trình | 13:00 ngày 27/12/2026 |
| Trao giải | 14:30 ngày 27/12/2026 |

Khoảng lập trình ghi trong bảng dài 26 giờ. Điều 12 lại nói hồ sơ phải nộp trước khi hết 24 giờ. Chưa thể xác định giờ đóng mã chính thức chỉ từ tài liệu này. BTC có quyền điều chỉnh lịch và thường phải báo trước ít nhất một ngày. Nguồn: [thể lệ, Điều 8, Điều 12 và bảng lịch](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

## Giải thưởng

| Giải | Số lượng | Mỗi giải |
| --- | --- | --- |
| Nhất | 1 | 15,5 triệu đồng |
| Nhì | 2 | 5,5 triệu đồng |
| Ba | 3 | 2,5 triệu đồng |
| Ý tưởng sáng tạo | 1 | 1,1 triệu đồng |
| Ý tưởng được yêu thích nhất | 1 | 1,1 triệu đồng |
| Nhà tài trợ bình chọn | 1 | 1,1 triệu đồng |

Tổng tiền theo bảng là **37,3 triệu đồng**. Một đội nhận tối đa một giải chính, có thể nhận thêm giải phụ. Thí sinh hoàn thành thời gian thi và nộp bài hợp lệ được cấp giấy chứng nhận. Các giải chính có ghi ưu tiên chương trình ươm tạo/thực tập của nhà tài trợ; đây không phải cam kết tuyển dụng. Nguồn: [thể lệ, Điều 17–18 và bảng giải thưởng](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

# 3 Bài toán thực sự cần giải

Một đầu vào mô tả một tấm vải và một bộ sản phẩm. Bộ sản phẩm có nhiều loại mảnh, mỗi loại có số lượng cố định. Chương trình được đặt nhiều bản sao của bộ đó lên cùng tấm vải, miễn mọi bộ đều đầy đủ.

Diện tích vải là **9.000.000 mm² = 9 m²**. Nếu diện tích các mảnh của một bộ là A và đặt được n bộ hoàn chỉnh, phần thừa là:

**WA = 9.000.000 − n × A.**

Với cùng một đầu vào, A không đổi: muốn giảm WA phải tăng số bộ hoàn chỉnh. Hai bố trí có cùng n thì có cùng WA dù một bố trí nhìn gọn hơn. Sự gọn chỉ có ích khi mở được chỗ cho bộ tiếp theo hoặc phục vụ một mục tiêu phụ trong tìm kiếm. Khi WA bằng nhau, đề ưu tiên thời gian chạy.

Các ràng buộc bắt buộc:

- Đa giác đơn có thể lõm, không có lỗ; hoặc hình tròn.
- Mảnh được xoay góc bất kỳ và tịnh tiến; không được lật hoặc thay đổi kích thước.
- Mỗi mảnh phải nằm trọn trên tấm vải. Được chạm mép vải.
- Khoảng cách Euclid nhỏ nhất giữa mọi cặp mảnh ít nhất 1 mm, kể cả hai mảnh cùng bộ.
- Mảnh có thể nằm trong hõm của mảnh khác, miễn không giao nhau và đủ khe.
- Không được để lại bộ thiếu hoặc bộ có số lượng sai.
- Đầu ra JSON ghi từng đỉnh sau biến đổi, giữ số đỉnh và thứ tự đầu vào; hình tròn ghi tâm.
- Chỉ một vi phạm cũng làm cả test không hợp lệ, n = 0, WA = 9.000.000.
- Danh sách placements rỗng hợp lệ và có n = 0.
- Không truy cập mạng lúc chương trình chạy; không nhận diện test để trả bố trí có sẵn.

Nguồn: [đề thi chính thức](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view).

## Độ chính xác và giới hạn

Đề ghi tối đa 30 loại mảnh, 40 mảnh trong một bộ, 3–256 đỉnh cho đa giác và thời gian tối đa hai phút cho mỗi đầu vào theo cách hiểu cần được BTC xác nhận. Không được hiểu 40 là tổng số mảnh của toàn bộ lời giải: nếu đặt nhiều bộ, đầu ra có thể chứa hàng trăm mảnh.

Checker mô tả dùng double, sai số 0,000001 mm; có bước khớp phép quay và tịnh tiến rồi kiểm tra trên hình khớp. Nên xuất ít nhất chín chữ số thập phân, tính tọa độ từ đỉnh gốc và một phép biến đổi duy nhất. Không nên cộng dồn nhiều phép xoay lên kết quả đã làm tròn. Nguồn: [phần hình học và giới hạn trong đề](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view).

## Điểm tổng có trọng số theo diện tích bộ

Nếu tổng WA được cộng trên các test, mục tiêu tương đương tối đa hóa tổng n_i × A_i. Thêm một bộ trên test có A lớn làm giảm tổng WA nhiều hơn thêm một bộ trên test có A nhỏ. Đếm tổng số bộ trên mọi test mà bỏ qua A sẽ không phản ánh đúng thứ hạng. Với tấm vải cùng diện tích ở mọi test, giảm tổng WA cũng tương đương tăng tỉ lệ sử dụng trung bình.

Đây là suy luận đại số từ công thức chấm trong [đề](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view), không phải một công thức chấm mới.

# 4 Hai cách chấm chưa được nối với nhau

Đề thuật toán xếp hạng bằng tổng WA rồi thời gian chạy. Thể lệ lại chấm qua giám khảo:

| Tiêu chí | Điểm |
| --- | --- |
| Sáng tạo | 20 |
| Kỹ thuật và AI | 25 |
| Khả thi và giá trị ứng dụng | 20 |
| Sản phẩm và demo | 15 |
| Thuyết trình và phản biện | 10 |
| AI có trách nhiệm và tuân thủ | 10 |

Điểm cuối trong thể lệ là trung bình điểm giám khảo, với ưu tiên phá hòa lần lượt là kỹ thuật, sáng tạo, tuân thủ. Chưa có công thức chuyển tổng WA thành điểm kỹ thuật hoặc điểm chung cuộc. Vì vậy chưa thể khẳng định hạng nhất thuật toán sẽ giành giải Nhất. Nguồn: [đề](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view), [thể lệ Điều 15–16](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

Cách chuẩn bị hợp lý là có bộ giải mạnh và chứng minh kết quả bằng demo, báo cáo đo lường, giải thích kỹ thuật. Không cần gắn thêm mô hình học máy chỉ để có chữ AI: tiêu chí yêu cầu mức độ áp dụng phù hợp, còn đề mô tả trực tiếp một bài toán tối ưu.

# 5 Kiểm tra toàn bộ dữ liệu công khai

Kho dữ liệu: [miqua2308/ITHackathon](https://github.com/miqua2308/ITHackathon), bản tải có commit **74dc598ba24ae50e4b483cc6d452a932927db66c**. Các con số sau được tính trực tiếp từ 1.000 file, không lấy lại thống kê trong README.

| Thuộc tính | Kết quả |
| --- | --- |
| Số file và tên | Đủ set_000000.json đến set_000999.json |
| Nội dung file | 1.000 nội dung khác nhau theo SHA-256 |
| Tổng dung lượng JSON | 8.092.573 byte |
| Kích thước vải | Tất cả 6000 × 1500 mm |
| Loại mảnh mỗi file | 6–16, trung vị 12 |
| Mảnh mỗi bộ | 9–40, trung vị 25 |
| Tổng loại mảnh qua mọi file | 11.593 |
| Tổng số mảnh nếu lấy một bộ mỗi file | 24.974 |
| Đỉnh mỗi đa giác | 4–96, trung vị 36 |
| Số lượng mỗi loại trong một bộ | 1–4 |
| Hình tròn | 0 |
| Đa giác lõm | 8.332 / 11.593, khoảng 71,87% |
| Diện tích một bộ | 201.517,706324–1.350.210,0565395 mm² |
| Trung vị diện tích một bộ | 420.050,40398725 mm² |
| Cận trên số bộ chỉ xét diện tích | 6–44, trung vị 21 |
| Đường kính bao quanh trọng tâm diện tích lớn nhất | Khoảng 603,491 mm |
| Số chữ số thập phân quan sát ở tọa độ | Tối đa 3 |
| Lỗi trong các kiểm tra đã chạy | 0 |

Kiểm tra đã chạy: phân tích JSON, tên file, kích thước tấm vải, ID không trùng trong file, quantity nguyên dương, đa giác có diện tích dương và ngược chiều kim đồng hồ, tính hợp lệ/đơn theo Shapely, không trùng đỉnh liền kề. Không phát hiện lỗi theo các tiêu chí này không có nghĩa đã kiểm chứng mọi cam kết của bộ chấm.

Cận trên floor(9.000.000 / A) **không phải số bộ thực tế đặt được**: nó bỏ qua khe cắt và khoảng trống do hình dạng. Số mảnh tương ứng với cận trên diện tích có trung vị 483, lớn nhất 1.428; đây là quy mô giả định khi đạt cận, không phải kết quả tối ưu đã đo.

Kết quả đầy đủ nằm trong dataset_audit.json và dataset_per_file.json cạnh bản báo cáo. Dấu vân tay danh sách tên file và SHA-256 là **3cfa2fae904b2d8bd06a596bd5d0c30ce7bb7dc3791cf737d15ee5a379dd6f86**.

## Khác biệt với mô tả

| Mục | Đề | Dữ liệu quan sát |
| --- | --- | --- |
| Mảnh một bộ | 8–40 | 9–40 |
| Đỉnh một đa giác trong tập công khai | 52–75 | 4–96 |
| Đường kính bao quanh trọng tâm tối đa | 583 mm | Khoảng 603,491 mm |

README hiện ghi 9–40 mảnh và 4–96 đỉnh, phù hợp phép đếm. Các mảnh quan sát vẫn nhỏ hơn bề rộng 1500 mm theo phép đo đường kính quanh trọng tâm; con số 583 trong đề không khớp.

Ảnh hưởng kỹ thuật: phải xử lý hình lõm thật; chỉ tối ưu hộp chữ nhật sẽ bỏ phí nhiều khoảng trống. Cần chủ động bổ sung bài kiểm tra hình tròn và đa giác đến 256 đỉnh, vì tập công khai không phủ hết định dạng mà đề cho phép. Không được suy từ 1.000 file này rằng test ẩn có cùng đường viền, độ lớn hoặc số đỉnh. Nguồn đối chiếu: [đề](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view), [README](https://github.com/miqua2308/ITHackathon/blob/main/README.md).

# 6 Kiểm tra trang demo công khai

[Trang demo](https://it-hackathon-2026.vercel.app/) trả HTTP 200 khi tải trực tiếp. Bản quan sát dùng tài nguyên assets/index-DDIBCydP.js. Mã trang có trình thao tác mảnh, nhập/xuất JSON và kiểm tra hình học ở phía trình duyệt. Kho dataset chỉ có README và dữ liệu, chưa cung cấp một gói checker độc lập trong bản tải.

Có ba giới hạn cần phân biệt với đề:

1. **Nhập phép xoay tự do:** hàm nhập bố trí từ danh sách đỉnh chỉ thử lại các góc 0, 90, 180, 270 độ. Phép thử độc lập trên sáu hàm thuần đã đọc từ bundle cho kết quả: 0/90/180/270 được nhận, 37 độ không được nhận. Đầu vào thử dùng cùng hình chữ nhật và cùng phép biến đổi của chính demo. Đây là giới hạn đường nhập JSON chuẩn của demo, không chứng minh checker chính thức cấm góc 37 độ.
2. **Số mảnh:** giao diện và phần nhập có giới hạn 400 mảnh để giữ độ mượt. Đề không nêu giới hạn 400 cho lời giải. Không nên giảm chất lượng bộ giải chỉ để đáp ứng giới hạn hiển thị này.
3. **Đo thời gian:** phần kết quả demo tính thời gian thao tác kể từ lúc bắt đầu đặt mảnh đến thao tác nộp trong giao diện. Con số này không xác nhận cách đo thời gian CPU/wall time của chương trình thi.

Tài nguyên công khai đã đọc không cho thấy tích hợp bảng xếp hạng hoặc API nộp bài từ xa. Điều đó chỉ mô tả bản demo quan sát; không loại trừ nền tảng chấm riêng được công bố sau. Cần hỏi BTC địa chỉ leaderboard, checker chạy độc lập và giao thức nộp chương trình.

Bằng chứng tái hiện được lưu trong demo_import_check.json; chương trình tái hiện chỉ chạy các hàm đã kiểm tra trong môi trường cục bộ, không nộp bất kỳ bố trí nào lên website.

# 7 Nghiên cứu các hướng đã có

Các năng lực cần so sánh là: xử lý hình lõm, xoay tự do, khe giữa các mảnh, chạy cục bộ, lựa chọn mục tiêu tối ưu và khả năng ghép đúng số bộ. Từ khóa đã dùng gồm irregular nesting, marker making, irregular strip packing, irregular knapsack, no-fit polygon, continuous rotation, complete sets/kits và tên cuộc thi.

Không có cơ sở để tuyên bố ý tưởng xếp rập tự động là mới. Ngoài công cụ mã nguồn mở, phần mềm ngành may đã giải quyết khâu giác sơ đồ lâu năm.

| Giải pháp | Hình lõm | Xoay tự do | Khe mảnh | Vai trò phù hợp | Điểm cần điều chỉnh |
| --- | --- | --- | --- | --- | --- |
| PackingSolver irregular | Có theo docs | Có theo docs | Có, tách khe mảnh và mép | Ứng viên thư viện cần thử đầu tiên | Chuyển định dạng, khóa lật, tổ chức đủ bộ |
| sparrow / jagua-rs | Có | Có trong định dạng hiện tại | Có trường min_item_separation | Ứng viên tìm kiếm bố trí và xử lý va chạm | Mục tiêu strip packing cần chuyển sang bài toán số bộ |
| SVGnest | Có theo README | Lựa chọn góc rời rạc trong cấu hình | Có | Tham khảo NFP, thứ tự đặt và GA | Không bê nguyên demo SVG thành bài thi JSON |
| libnest2d | README cảnh báo hỗ trợ lõm chưa đầy đủ | Cần xác minh cấu hình cụ thể | Cần kiểm thử đúng khoảng cách | Tham khảo kiến trúc C++ | Không mặc định đáp ứng dữ liệu lõm |
| Deepnest | Công cụ nesting đã có | Cần xác minh phiên bản | Cần kiểm chứng | Đối chiếu sản phẩm và thao tác người dùng | Không phải gói chấm đúng schema cuộc thi |
| GFPack++ | Bài báo nghiên cứu packing | Có theo bài báo | Chưa xác nhận đạt chuẩn khe đề thi | Hướng nghiên cứu học máy nâng cao | Môi trường, trọng số, sửa va chạm, test ẩn |
| AutoNester-T / AccuNest | Tối ưu rập ngành may | Có cấu hình tùy sản phẩm | Cần đối chiếu cấu hình | Chứng minh nhu cầu công nghiệp và prior art | Giấy phép, tích hợp, không phải baseline đã chạy |

Dấu “có” là năng lực được tài liệu công bố, không phải bảo đảm thư viện sẽ vượt checker cuộc thi.

## Hai ứng viên kỹ thuật đáng thử trước

**PackingSolver** có tài liệu hỗ trợ đa giác lõm, hình tròn, xoay rời rạc/liên tục, khe giữa mảnh và mép, cùng mục tiêu feasibility. Dự án có giấy phép MIT. Hướng chuyển bài toán: chọn n, yêu cầu đúng n × quantity bản sao của mỗi loại trên một tấm, rồi kiểm tra tất cả có được đặt hay không. Không được dùng mục tiêu chọn các mảnh có lợi nhất rồi đếm nhầm thành bộ hoàn chỉnh. Nguồn: [tài liệu irregular](https://fontanf.github.io/packingsolver/irregular.html), [giấy phép](https://github.com/fontanf/packingsolver/blob/master/LICENSE).

**sparrow** giải strip packing và dựa trên jagua-rs. README hiện mô tả hỗ trợ chế độ xoay continuous; min_item_separation phải có trong đầu vào nếu muốn khe khác 0. Có thể khảo sát cách tối ưu chiều dài khi cho đúng n bộ và chiều rộng 1500, rồi kiểm tra chiều dài có vượt 6000 không. Phải tắt lật và kiểm tra đầu ra bằng bộ chấm độc lập. Dự án có MIT. Nguồn: [README](https://github.com/JeroenGar/sparrow), [license](https://github.com/JeroenGar/sparrow/blob/main/LICENSE).

Cả hai cần thử trên dữ liệu cuộc thi trước khi quyết định. Chưa có bằng chứng đo trực tiếp để nói thư viện nào nhanh hơn hoặc đạt WA tốt hơn ở đây.

## NFP và heuristic truyền thống

No-Fit Polygon biểu diễn vùng vị trí tương đối làm hai hình giao nhau hoặc tiếp xúc. Nó hỗ trợ sinh các vị trí sát mảnh đã đặt; một tầng tìm kiếm bên ngoài thay đổi thứ tự, góc xoay và lựa chọn vị trí. SVGnest công bố kết hợp NFP với thuật toán di truyền. Những ý tưởng này đã có trong nghiên cứu và công cụ công khai, không nên nhận là sáng kiến mới của đội. Nguồn: [SVGnest](https://raw.githubusercontent.com/Jack000/SVGnest/master/readme.md), [Burke và cộng sự về NFP](https://doi.org/10.1016/j.ejor.2006.03.011).

Với hình lõm, việc tạo đầy đủ vùng khả thi và xử lý sai số khó hơn nhiều so với hộp bao. Clipper2 là công cụ clipping/offset, không tự trở thành một bộ giải nesting hoàn chỉnh. Thư viện dùng tọa độ nguyên bên trong ngay cả với giao diện double, nên phải chọn tỉ lệ chuyển đổi và kiểm tra khoảng cách sau cùng. Nguồn: [Clipper2 FAQ](https://angusj.com/clipper2/Docs/FAQ.htm).

## Học máy và các phần mềm công nghiệp

GFPack++ ở ICCV 2025 nghiên cứu packing bằng trường gradient và mô hình học sâu, có xoay liên tục. Kho mã yêu cầu môi trường và các extension native riêng. Đây là hướng có thật, nhưng năng lực học bố trí không tự bảo đảm mọi cặp mảnh đạt khe 1 mm hoặc đạt chuẩn sai số của đề. Nguồn: [bài báo](https://openaccess.thecvf.com/content/ICCV2025/papers/Xue_GFPack_Attention-Driven_Gradient_Fields_for_Optimizing_2D_Irregular_Packing_ICCV_2025_paper.pdf#page=1), [mã tác giả](https://github.com/TimHsue/GFPack-pp).

AutoNester-T công bố giới hạn thời gian, điều chỉnh xoay, ràng buộc hướng vải, bundle, lỗi vải và sọc/caro; AccuNest có quy trình nesting/packing trong phần mềm may. Lectra còn có trường hợp triển khai marker making tại Hà Nội. Những nguồn này phản bác lập luận “ngành may chưa có tự động xếp rập”; chúng không cho biết điểm trên bộ test hackathon. Nguồn: [Fraunhofer](https://www.scai.fraunhofer.de/en/business-research-areas/optimization/products/autonester-t.html), [AccuNest](https://gerber-help.lectra.com/AccuNest/Getting_Started_with_AccuNest.htm), [trường hợp Pan-Pacific](https://www.lectra.com/sites/default/files/2021-09/customer-story-pan-pacific-en.pdf#page=2).

## Tình hình trong cùng cuộc thi và giới hạn của việc tìm khoảng trống

Đã tìm theo tên cuộc thi, năm, cắt vải/rập/nesting, GitHub, tên đơn vị tổ chức và các mốc lịch. Chưa tìm được một danh sách đội hoặc lời giải công khai có thể xác minh. Các kết quả hackathon trùng từ khóa nhưng khác đơn vị/chủ đề không được dùng để suy luận đối thủ.

Chưa xác minh được khoảng trống thị trường hay đóng góp thuật toán mới sau các tìm kiếm này. Mục tiêu làm tốt ở cuộc thi vẫn rõ: đáp ứng đúng schema, bảo toàn bộ hoàn chỉnh, tối ưu trong giới hạn thời gian và có bằng chứng định lượng. Đây là khác biệt cần chứng minh bằng sản phẩm và phép đo, không phải tuyên bố “đầu tiên”.

Cách giới thiệu phù hợp: “Bộ giải xếp rập cho bài toán số bộ hoàn chỉnh, kết hợp kiểm tra hình học và tìm kiếm bố trí trong giới hạn thời gian.” Không nên nói “đầu tiên”, “không ai làm”, hay “vượt phần mềm công nghiệp” khi chưa có so sánh hợp lệ.

# 8 Hướng triển khai nên chọn

**Ưu tiên:** hình học vector để xác nhận tính hợp lệ; heuristic/tìm kiếm để cải thiện số bộ. C++ hoặc Rust phù hợp phần tính toán nặng nếu đội sử dụng thành thạo; Python phù hợp phân tích, điều phối và thử nghiệm. Chọn ngôn ngữ cuối sau khi BTC công bố môi trường chấm.

## Tách bốn phần

1. **Đọc và xuất đúng định dạng.** Giữ nguyên ID, thứ tự đỉnh và bản hình gốc. Đầu ra sinh từ góc xoay và phép tịnh tiến của mỗi mảnh.
2. **Kiểm tra tính hợp lệ.** Kiểm tra đủ bộ, không biến dạng/lật, không ra ngoài vải và đủ khe. Hộp bao hoặc cấu trúc không gian chỉ lọc nhanh; quyết định sau cùng dựa trên hình gốc. Shapely có phép tính khoảng cách tối thiểu thích hợp làm công cụ đối chiếu cục bộ; nó không được coi là checker chính thức. Nguồn: [Shapely distance](https://shapely.readthedocs.io/en/stable/manual.html#object.distance).
3. **Sinh bố trí ban đầu.** Một cách đơn giản dùng hộp bao làm phương án dự phòng; một cách tốt hơn dùng hình thật, vị trí bottom-left/contact và tập góc ban đầu.
4. **Cải thiện trong thời gian còn lại.** Thử đổi thứ tự, đổi góc, gỡ một cụm mảnh rồi chèn lại, nén cục bộ. Luôn giữ một phương án đầy đủ đã kiểm tra, để khi hết giờ xuất được kết quả an toàn.

Dùng thư viện công khai sẽ giảm phần xây dựng nền tảng, nhưng phần ghép mục tiêu số bộ, chuyển đổi dữ liệu, thời gian và kiểm chứng vẫn phải làm đúng. Ranh giới mã được chuẩn bị cần được BTC xác nhận trước khi biến nghiên cứu này thành mã dự thi.

## Chiến lược số bộ

Có thể bắt đầu bằng một bố trí có n bộ, sau đó thử n+1. Khi thử một mức n bất thành, đó chỉ là thất bại của heuristic trong ngân sách hiện tại, không chứng minh n bất khả thi.

Bài toán khả thi về mặt toán học có tính đơn điệu: đặt được n bộ thì bỏ nguyên một bộ sẽ còn n−1 bộ hợp lệ. Tuy vậy, không được dùng một lần heuristic thất bại như chứng minh để tìm kiếm nhị phân cắt bỏ toàn bộ mức cao hơn. Cần phân biệt cận toán học với tín hiệu tìm kiếm.

Cho cùng một mức n, có thể thử nhiều thứ tự đặt hoặc nhiều góc. Chỉ giữ kết quả tốt nhất đã vượt kiểm tra. Nếu thử thêm bộ nhưng không đủ chỗ, loại trọn các mảnh tạm của bộ chưa hoàn chỉnh trước khi xuất.

## Các lựa chọn không nên ưu tiên ngay

- Huấn luyện RL/diffusion từ đầu trước khi có baseline hợp lệ và môi trường chấm.
- Dùng ảnh raster làm tiêu chuẩn cuối cùng cho khe 1 mm.
- Cố định mỗi bộ thành một khối chữ nhật rồi chỉ lặp khối đó như phương án tối ưu duy nhất.
- Dùng convex hull thay hoàn toàn hình lõm.
- Dùng buffer/offset xấp xỉ và mặc định khoảng cách thật luôn đủ.
- Dồn toàn bộ công sức vào giao diện trong khi chưa đo độ hợp lệ và WA.

Đây là thứ tự ưu tiên theo rủi ro kỹ thuật và thời gian chuẩn bị, không phải khẳng định các hướng học máy luôn kém heuristic.

# 9 Kế hoạch đánh giá trước khi chốt thuật toán

Phải ghi phiên bản dữ liệu, máy chạy, phiên bản công cụ, giới hạn thời gian, số luồng và seed nếu có ngẫu nhiên. Chia tập phát triển/xác nhận theo danh sách cố định; không thay tập sau mỗi lần thấy kết quả. Với họ hình lặp lại, nên kiểm tra thêm việc chia theo nhóm đường viền để tránh kết luận quá lạc quan.

Các chỉ số cần báo cáo:

| Chỉ số | Ý nghĩa |
| --- | --- |
| Tỉ lệ hợp lệ | Chỉ cần một lỗi có thể mất toàn bộ điểm test |
| Tổng WA | Gần nhất với công thức xếp hạng đề |
| Tỉ lệ sử dụng trung bình | Dễ trình bày khi tấm vải có cùng diện tích |
| Số bộ mỗi test | Giúp tìm trường hợp hồi quy |
| Thời gian p50, p95, lớn nhất | Không che các ca vượt hạn |
| Bộ nhớ đỉnh | Cần đối chiếu môi trường chấm |
| Khoảng cách nhỏ nhất | Theo dõi mức an toàn với khe cắt |
| Độ biến động qua seed | Phân biệt cải thiện ổn định với may mắn |

Dành ngân sách cho bước kiểm tra và xuất JSON trong tổng thời gian. Không coi riêng thời gian tìm kiếm là toàn bộ runtime. Chỉ dùng mạng khi chuẩn bị nếu được phép; chương trình chấm phải hoạt động cục bộ theo đề.

Nhóm kiểm tra bổ sung cần có hình tròn–tròn, tròn–đa giác, mảnh nằm trong hõm, một hình nằm trong hình khác, cạnh thẳng hàng, tọa độ thập phân, 256 đỉnh, quay góc không chia hết 90, sát mép, khe gần 1 mm, bộ thiếu và đầu ra rỗng. Không tự sửa hình gốc để làm lời giải vượt kiểm tra.

# 10 Quy định mã nguồn AI và sở hữu sản phẩm

Thể lệ yêu cầu repository mới sau khi công bố đề; commit thường xuyên, khuyến nghị ít nhất hai giờ/lần; BTC có quyền đọc. Mã do đội viết từ trước chỉ được dùng nếu đã công khai trước khai mạc và khai báo, phần đó không được tính điểm sáng tạo/kỹ thuật. Cấm dùng sản phẩm đã dự thi cuộc thi khác hoặc nhờ người ngoài đội viết mã; mentor không viết hộ. Nguồn: [Điều 9](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

Được dùng công cụ AI nếu khai báo tên, phạm vi, mục đích và giải thích được kết quả. Dùng AI không tự làm giảm điểm theo thể lệ; khai báo sai có thể bị trừ đến 30 điểm hoặc truất quyền. API được phép trong phát triển không có nghĩa được truy cập mạng lúc chạy solver. Nguồn: [Điều 10 và bảng vi phạm](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view), [đề thi](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view).

Sản phẩm do đội tạo thuộc đồng tác giả/đồng chủ sở hữu trong đội theo nội dung thể lệ, trừ tài nguyên có sẵn hoặc của bên khác. Nhận giải không tự chuyển quyền sở hữu cho BTC/nhà tài trợ. BTC/nhà tài trợ có quyền dùng tên, ảnh, slide và video để truyền thông cuộc thi trong 24 tháng, không mặc nhiên có quyền khai thác thương mại mã nguồn. Có điều khoản ưu tiên đàm phán 60 ngày với nhà tài trợ; đội được từ chối đề nghị. Cần đọc kỹ nghĩa vụ phản hồi trước giao dịch độc quyền với bên thứ ba. Đây là tóm tắt điều khoản cuộc thi, không phải xác nhận hiệu lực pháp lý của toàn bộ văn bản. Nguồn: [Điều 19–23](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

# 11 Chuẩn bị hồ sơ theo mẫu đăng ký

Mẫu S1 yêu cầu tên đội, tên đề tài Việt/Anh, trưởng nhóm, thành viên và sáu nhóm nội dung B1–B6. Đề tài bắt buộc bám bài toán đã công bố; không phải tự chọn một ứng dụng AI bất kỳ. Nguồn: [mẫu đăng ký](https://drive.google.com/file/d/1MsSBKgikpohKFWonOSFVT1WQr196bjm5/view).

| Mục | Nội dung nên đưa vào |
| --- | --- |
| B1 Tổng quan | Nesting/marker making; NFP, heuristic, PackingSolver, sparrow; phân biệt nghiên cứu với sản phẩm |
| B2 Ý tưởng và tính mới | Mục tiêu số bộ hoàn chỉnh, kiểm tra khe, ngân sách thời gian; chỉ nhận đóng góp đã có bằng chứng |
| B3 Kết quả sơ khởi | Có thể nêu audit đầu vào; chưa có điểm solver thì không ghi thành tích tối ưu |
| B4 Tài liệu tham khảo | Chỉ liệt kê nguồn thực sự trích dẫn |
| B5 Kế hoạch và phương pháp | Tính hợp lệ, baseline, tìm kiếm cải thiện, đo lường, demo |
| B6 Sản phẩm | Chương trình nhận JSON/xuất JSON, hướng dẫn chạy cục bộ, báo cáo đánh giá; giao diện trực quan nếu còn thời gian |

Tên làm việc có thể dùng: “Tối ưu số bộ rập hoàn chỉnh trên tấm vải bằng tìm kiếm hình học có kiểm chứng”. Tên này mô tả mục tiêu, không tuyên bố một thuật toán mới.

Hồ sơ chung kết theo Điều 12 gồm repository và README, slide tối đa 12 trang, video demo tối đa ba phút. Thuyết trình tối đa năm phút và hỏi đáp tối đa ba phút. Đề còn cần đầu ra JSON và cách chạy chương trình; cần BTC công bố cách nộp hai nhóm hồ sơ này với nhau. Nguồn: [thể lệ](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

# 12 Phân công và tiến độ chuẩn bị đề xuất

Với bốn thành viên, có thể chia một người hình học/kiểm tra, hai người nghiên cứu và triển khai tối ưu, một người dữ liệu/đánh giá/demo và hồ sơ. Nếu ba người, gộp dữ liệu với tối ưu và giữ giao diện vừa đủ. Đây là cách chia trách nhiệm đề xuất, không phải phân công đã xác nhận.

Từ nay đến hạn đăng ký 20/12, ưu tiên đọc hiểu đề, chọn đội, hoàn thành proposal và làm rõ quy định chuẩn bị mã. Đến 22/12, chốt môi trường, thư viện và tiêu chí đánh giá nếu BTC đã phản hồi. Việc chuẩn bị solver hoàn chỉnh trước chung kết chỉ nên thực hiện sau khi được xác nhận phù hợp Điều 9; nghiên cứu thuật toán và thống kê đầu vào phải được phân biệt với mã được nhận điểm trong 24 giờ.

Trong giờ thi đã được BTC chốt, dành phần đầu cho đầu vào/đầu ra và phương án hợp lệ, phần giữa cho tối ưu và đo lường, phần cuối cho kiểm tra, tag phiên bản, hồ sơ và demo. Không để đến sát hạn mới phát hiện bộ thiếu hoặc sai thứ tự đỉnh.

# 13 Những câu cần BTC trả lời

Danh sách này là câu hỏi chuẩn bị, chưa gửi cho BTC.

1. Chung kết giữ nguyên đề xếp rập hiện có hay công bố đề/biến thể mới ngày 26/12?
2. Điểm tổng WA liên hệ thế nào với bảng 100 điểm và quyết định giải thưởng?
3. Giờ bắt đầu, đóng mã và nộp bài chính xác là gì? Vì sao khung “24 giờ” đang dài 26 giờ?
4. Có 10 hay 30 đội vào vòng tiếp theo/chung kết?
5. Đăng ký ở biểu mẫu nào, có cần nộp file S1 và ký hay không? Địa điểm thi cụ thể?
6. Mã/thí nghiệm chuẩn bị trước được phép đến đâu? Được dùng PackingSolver/sparrow công khai không, và phải khai báo phần nào?
7. Môi trường chấm gồm CPU, RAM, hệ điều hành, ngôn ngữ, số luồng/GPU? Hai phút được tính cho một file hay theo cách khác; có gồm khởi động, đọc/xuất và kiểm tra không?
8. Chương trình nhận đường dẫn hay stdin, xuất file hay stdout? Có giới hạn dung lượng JSON và số placements?
9. Checker độc lập, leaderboard và kênh nộp bài ở đâu? Phiên bản nào được coi là chuẩn?
10. Demo có được sửa để nhập đỉnh ở góc bất kỳ và nhận hơn 400 mảnh không?
11. Thống kê dữ liệu nào là đúng khi đề và repository không khớp?
12. Vì sao mẫu đăng ký hỏi CCCD, tài khoản ngân hàng, ngày sinh/địa chỉ từ đầu trong khi thể lệ giới hạn một số dữ liệu đến giai đoạn nhận giải?

Địa chỉ BTC trong tài liệu: ityouthunion@iuyouth.edu.vn; fanpage [cseiu.info](https://www.facebook.com/cseiu.info). Chưa kiểm tra được bài phát động trên Facebook bằng nguồn công khai truy cập được; không dùng các cuộc thi trùng tên để thay thế thông báo này.

# 14 Những kết luận có thể dùng ngay

- Có thể chuẩn bị một đề tài mạnh xoay quanh tối ưu và hình học mà chưa cần huấn luyện mô hình học sâu.
- Cần đo trên đúng dữ liệu và checker; danh sách 1.000 JSON không phải tập lời giải tối ưu để huấn luyện có giám sát.
- Phương án mạnh phải bảo vệ tính hợp lệ trước, sau đó cải thiện số bộ và tốc độ.
- PackingSolver và sparrow là hai ứng viên cần benchmark trước khi quyết định tự xây toàn bộ.
- Chưa có bằng chứng về tính mới, ưu thế trước đối thủ hoặc tỉ lệ sử dụng đạt được; những phần đó phải được chứng minh sau.
- Các mâu thuẫn tài liệu là lý do cần xác nhận với BTC, không phải căn cứ kết luận cuộc thi không đáng tin.

# 15 Nguồn đọc thêm

Các nguồn đã được dùng ở đúng đoạn liên quan:

- [NFP và nesting truyền thống: Burke và cộng sự](https://doi.org/10.1016/j.ejor.2006.03.011).
- [Del Valle và cộng sự: heuristic cho irregular knapsack và cutting stock](https://www.ic.unicamp.br/~fkm/publication/irregular.pdf).
- [An open-source heuristic to reboot 2D nesting research](https://arxiv.org/abs/2509.13329), bản arXiv hiển thị sửa tháng 10/2026.
- [jagua-rs và tách hình học khỏi tối ưu](https://github.com/JeroenGar/jagua-rs).
- [libnest2d và giới hạn được README nêu](https://github.com/tamasmeszaros/libnest2d).
- [Deepnest](https://deepnest.io/).
- [Clipper2](https://angusj.com/clipper2/Docs/FAQ.htm).
- [Shapely manual](https://shapely.readthedocs.io/en/stable/manual.html).

Các số hiệu luật trong thể lệ chưa được kiểm tra độc lập toàn bộ. Báo cáo tập trung vào nội dung điều kiện tham gia và cách giải; không suy diễn rằng việc một số viện dẫn có thật làm mọi điều khoản tự động chính xác.

# 16 Bằng chứng cục bộ và giới hạn sử dụng lại

Các file cạnh báo cáo gồm:

- dataset_audit.json: thống kê và kết quả kiểm tra toàn bộ đầu vào.
- dataset_per_file.json: diện tích, số mảnh và cận diện tích của từng file.
- demo_import_check.json: kết quả tái hiện đường nhập JSON ở năm góc.
- audit_dataset.py và check_demo_import.cjs: chương trình tái hiện kiểm tra, nằm riêng trong thư mục nghiên cứu.
- sources: ba tài liệu gốc, phần văn bản trích xuất, bản tải kho dữ liệu và tài nguyên công khai của demo.
- COMMANDS.md: nhật ký thao tác và xác minh.
- artifacts_manifest.json: danh sách file trong thư mục nghiên cứu, trừ dữ liệu quản trị Git.

Kho dataset tải về không có file LICENSE ở cây nguồn quan sát. Điều này không ngăn việc nghiên cứu dữ liệu được BTC phát cho cuộc thi, nhưng không đủ để mặc định có quyền tái phân phối hoặc sử dụng thương mại ngoài phạm vi đó. Giấy phép và dependency của mọi thư viện được tích hợp cần được kiểm tra theo phiên bản thực tế; báo cáo chưa thực hiện một cuộc rà soát pháp lý dependency.
