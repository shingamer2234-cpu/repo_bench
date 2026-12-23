# Kế hoạch bộ data cho IT Hackathon 2026

Viết ngày 12/12/2026, đồng bộ handoff/research sau review ngày 13/12/2026. Mục tiêu: bộ input đáng tin, có bản đồ độ phủ và phân phối được công bố, phục vụ benchmark heuristic trước và tạo nhãn chọn solver cho ML/RL sau. Không coi bộ data này là bằng chứng đã phủ hết test ẩn.

**Cập nhật 13/12: người dùng đã yêu cầu build MVP E2E ngay, chạy build/test/bench trên GitHub Actions, giữ checker và seed `20261213`.** Xem [MVP_EXECUTION.md](MVP_EXECUTION.md) để phân biệt việc đã có bằng chứng với phần dự kiến; các mốc ngày bên dưới là lịch ưu tiên ban đầu, không còn yêu cầu đợi tới ngày đó mới làm.

Tài liệu liên quan: [HANDOFF_DATA_PIPELINE.md](HANDOFF_DATA_PIPELINE.md), [VERIFICATION_RESEARCH.md](VERIFICATION_RESEARCH.md), [ISA_ADDENDUM.md](ISA_ADDENDUM.md), [AUGMENT_RESEARCH.md](AUGMENT_RESEARCH.md). Giữ phạm vi MVP, áp dụng phụ thuộc kỹ thuật trong từng giai đoạn, không bắt hoàn tất ISA/IRT/tám tầng trước proposal. MVP đã triển khai theo chỉ dẫn mới; kết quả thực tế ở [README_MVP.md](README_MVP.md) và [MVP_EXECUTION.md](MVP_EXECUTION.md).

## Bản tối thiểu cho proposal (đến 17/12)

Hạn proposal là **20/12/2026**; buổi meet viết proposal là **17–18/12**. Ưu tiên có snapshot nhỏ, kiểm duyệt được trước buổi meet 17/12, thay vì hoàn tất toàn bộ kế hoạch nghiên cứu trong tám ngày.

**Bản tối thiểu chỉ dùng BTC + stress của Vinh làm data benchmark.** Chia theo family, có manifest/hash, trạng thái khả thi và histogram đơn giản theo tầng. Cỡ dự kiến: **450 canonical = dev 100 + val 50 + test_locked 300**, cộng **60 bản robustness xoay** ở thư mục riêng, không tính vào 450. Lấy mẫu BTC/Vinh theo nguồn và nhóm stress đã biết, công bố số ca/family thực tế; không ép tỉ trọng giả định về test ẩn. Nếu không đủ family hợp lệ thì báo thiếu, không lấp bằng bản sao.

FittedGenes trước proposal **chỉ làm canary 98 ca** theo danh sách paper để kiểm **cm → mm (hệ số 10), panel, seam allowance và quantity**. Có bảng đủ 98 ca với trạng thái PASS/UNSUPPORTED/NEEDS_REVIEW và lý do; không bắt mọi ca chuyển đổi thành công, không đưa chúng vào điểm benchmark hoặc locked test của MVP. **Chưa lấy mẫu hàng loạt pool 3.450 pattern.**

| Mốc | Phải làm / giới hạn |
|---|---|
| 13–14/12 | Sau khi được yêu cầu build: inventory BTC/Vinh, sổ ca đã xem, family/split, manifest và QA cơ bản; chọn trước quota xoay; audit canary 98 FittedGenes. |
| 15–16/12, trước meet 17/12 | Khóa snapshot/manifest, histogram theo tầng, witness và audit khe hở khi có witness. Chạy pilot dev nhỏ theo mục 7 nếu hạ tầng sẵn sàng; chỉ báo phần đã thu hồi/kiểm hash. Không đợi full benchmark mới bàn giao bộ tối thiểu. |
| 17–18/12 | Meet viết proposal từ snapshot và bằng chứng đã xác minh. Ghi số ca/family, phần đã bench, nguồn chưa chuyển đổi được và giới hạn; không trình bày dự kiến như kết quả đã có. |
| 19–20/12 | Chốt proposal; chỉ bổ sung kết quả của cấu hình/dataset đã khóa nếu thu đủ. Không mở rộng gấp nguồn/augment hoặc tune bằng locked test để kịp số đẹp. |
| Sau 20/12 | Mở pool FittedGenes 3.450, bổ sung nguồn nếu thiếu; tự sinh stress mới từ ý tưởng công khai; ECDF/KS và bản đồ đa chiều, độ nhạy trọng số, bộ 1.000 canonical đầy đủ, seed bổ sung và nhãn ML/RL. |

Nghiệm thu MVP và bản đầy đủ tách riêng ở mục 10. Các yêu cầu phân phối/độ phủ nặng thuộc giai đoạn sau 20/12, không chặn bản dùng cho proposal.

## 0. Bối cảnh và nguyên tắc

- Bộ chính theo đề: tấm **6000 × 1500 mm**, tối đa 30 loại và 40 mảnh/bộ, đa giác 3–256 đỉnh hoặc hình tròn; tọa độ tối đa sáu chữ số thập phân. Xoay tự do, cấm lật từng mảnh, khe tối thiểu 1 mm, tối đa hóa số bộ hoàn chỉnh trong 120s. Train BTC quan sát được 6–16 loại, không phải giới hạn số loại của đề.
- Data BTC: `_research/IT_Hackathon_2026_20261205/sources/ITHackathon/train/`, nguồn `miqua2308/ITHackathon` @ `74dc598ba24ae50e4b483cc6d452a932927db66c`. Audit hiện có ghi 1.000 file, không có nhãn tối ưu, không có hình tròn, 4–96 đỉnh/đa giác. Dùng làm phân phối tham chiếu, không suy diễn rằng test ẩn có cùng phân phối.
- Checker giữ nguyên: `_research/IT_Hackathon_2026_CHECKER_20261210/checker.py`; dùng `parse_instance(load_json_text(...))` cho input và checker gốc cho witness/output. Các kiểm tra đặc thù dataset nằm ngoài checker.
- Tận dụng `_research/IT_Hackathon_2026_SPARROW_20261211/features.py`, `bounds.py`, `analysis/features.csv`; kiểm lại định nghĩa từng đặc trưng/cận trước khi dùng. Cận trên không phải số bộ tối ưu hay bằng chứng tồn tại nghiệm.
- Data của Vinh (`VinhTg/xep-rap-song-song`, `Demo_Hackathon/luyen-tap-1000.zip`) là nguồn stress có cấu trúc nghiệm được dựng trước. Giữ nguồn/template riêng; có thể so solver trong tầng này, nhưng không dùng riêng tầng đó để suy ra thứ hạng toàn cuộc thi.
- Khác thứ hạng giữa BTC và data tổng hợp có thể phản ánh khác phân phối. Mọi số liệu so solver phải kèm tập input, metric, seed và budget; không gộp các đợt khác điều kiện thành một bảng xếp hạng.

## 1. Nguồn dữ liệu theo hai giai đoạn

| Ưu tiên / nguồn | Vai trò | Cách sử dụng |
|---|---|---|
| 1. Data BTC 1.000 file | Lõi MVP và tham chiếu BTC | Dùng snapshot đã audit, giữ nguyên input gốc; chia theo family và lịch sử đã dùng. |
| 2. Stress của Vinh | Nguồn thứ hai của MVP | Giữ nguồn/template riêng, đặc biệt nhóm xoay chéo. Báo từng nhóm, không lấy cấu trúc lát lưới làm đại diện mọi test ẩn. |
| 3. [FittedGenes / GarmentCode-Nesting](https://github.com/fittedgenes/GarmentCode-Nesting) | Canary trước 17/12; nguồn mở rộng ưu tiên sau 20/12 | Trước proposal chỉ kiểm 98 ca từ `nesting-assets/patterns_paper98.txt`. Sau 20/12 mới lấy mẫu từ pool 3.450 pattern mà README công bố trong `nesting-assets/pattern_files/`; cần kiểm inventory, nguồn và bộ lọc. Không mặc định đó là 3.450 family độc lập đã kiểm duyệt. |
| 4. [GarmentCodeData v2, ETH](https://www.research-collection.ethz.ch/items/9d16a4da-0d30-4963-8842-af20fcf82899) | Nguồn bổ sung sau 20/12 | Chỉ mở rộng nếu pool FittedGenes thiếu family hoặc thiếu vùng đặc trưng đã đăng ký. Không tải toàn bộ 115k mẫu mặc định. |
| 5. [ESICUP](https://github.com/ESICUP/datasets) | Tham khảo bổ sung sau 20/12 | Ưu tiên instance đã có trong FittedGenes để tránh chuyển đổi lặp. Kiểm đơn vị, khổ và quy tắc xoay; không so trực tiếp điểm paper với bản đã đổi về đề. |

GarmentCodeData là **rập tổng hợp theo tham số có ngữ nghĩa may mặc**, không gọi là rập sản xuất được thu thập thực tế. FittedGenes lấy dữ liệu từ nguồn này. [Trang dự án ETH](https://igl.ethz.ch/projects/GarmentCodeData/) mô tả nguồn và quy mô; bản v2 được record ETH ghi CC BY 4.0.

Trình tự tận dụng FittedGenes (canary trước proposal, mở rộng sau 20/12):

1. Pin tag/commit, inventory các JSON pattern, danh sách 98 pattern và metadata cần thiết. Đường dẫn phải được xác nhận ở đúng revision; không lấy `main` trôi nổi khi build lại.
2. Kiểm danh sách 98 ca làm conversion canary: xác minh nguồn cm và phép đổi ×10 sang mm, panel/quantity/đường cong, seam allowance đã thêm hay chưa. Ghi PASS/UNSUPPORTED/NEEDS_REVIEW cho đủ 98; canary nằm riêng, family đã xem không vào locked test về sau. Không benchmark 98 ca trong MVP.
3. **Sau 20/12** mới lấy mẫu phân tầng từ pool rộng 3.450 pattern sau kiểm duyệt, không chỉ từ 98 pattern paper. Báo cách pool đã được nguồn lọc và độ lệch có thể có.
4. Chỉ lấy JSON 2D và metadata cần thiết; tận dụng loader/converter phù hợp có sẵn. Không dựng lại pipeline sinh rập/3D simulation, không tải mesh/render nếu không cần.
5. Chỉ dùng hình học panel đầu vào đã chốt. Các phép split panel hoặc đổi design trong thuật toán FittedGenes không phải phép biến đổi lời giải hợp lệ của bài thi này.

Ghi giấy phép **code và dữ liệu riêng** trong `SOURCES.md`, gồm upstream, revision, đường dẫn, attribution và các điều kiện liên quan. MIT của repo code không tự chứng minh điều kiện của mọi file data kế thừa. Xác minh provenance/giấy phép của tập con FittedGenes và từng nguồn ESICUP trước khi commit data; nguồn chưa rõ chỉ giữ manifest tham chiếu và bản local phục vụ rà soát.

### 1.1. Hai nguồn công khai chỉ để tham khảo ý tưởng stress

Bản clone đã có tại `D:/Code/Code/AIO/Code/ZaloAIC/_research/IT_Hackathon_2026_COMPETITORS_20261212/`. Ở các revision dưới đây không thấy LICENSE cấp repo; license thư viện third-party không thay cho license repo. **Chỉ ghi ý tưởng/phân bố cần thử, tự viết generator và tự sinh lại sau 20/12; không chép code, import/chạy generator của họ hoặc chép JSON stress đã sinh.** Đây không phải nguồn data bổ sung cho MVP.

| Nguồn / snapshot | Ý tưởng lấy làm checklist cho stress tự sinh |
|---|---|
| [`minhkoytech/it-hackathon-2026-nesting`, `scripts/stress_inputs.py`](https://github.com/minhkoytech/it-hackathon-2026-nesting/blob/eceb083bc320055a578426441c0198373790b264/scripts/stress_inputs.py), commit `eceb083` | 18 input tham khảo ngoài vùng train: tròn/mix tròn, 256 đỉnh, 30 loại/40 mảnh mỗi kit, scale ×0,4 đến ×4, dải mỏng, đỉnh thẳng hàng và mảnh quá khổ. README báo một số layout thu nhỏ tới khoảng 5.800 mảnh: đây là tổng placements trên tấm qua nhiều kit, **không phải 5.800 mảnh trong một kit**. Tự chọn hình, tham số, seed và witness; không chép các case/generator. |
| [`dpvinh30092005/ithackathon2026-fabric-nesting`, `docs/data-report.md`](https://github.com/dpvinh30092005/ithackathon2026-fabric-nesting/blob/434f6bc5833145448ac225f3c35411438c35858e/docs/data-report.md), commit `434f6bc` | Tham khảo trục histogram và khoảng trống so với BTC: số loại/mảnh, số đỉnh, diện tích/cận số bộ, độ lồi, độ đầy hộp bao, kích thước và hình tròn vắng trong train. Đối chiếu audit BTC của mình; không sao chép `tools/stats.py` hay bộ sinh của repo. |

Ca quá khổ hoặc nhiều placements chỉ được phân loại sau kiểm spec: input hợp lệ có thể có optimum 0; cần chứng minh trước khi gán `PROVEN_ZERO`. Tách stress correctness khỏi điểm xếp hạng tối ưu hóa, giữ giới hạn số mảnh **mỗi kit**.

Repo `dpvinh30092005/...` ở bảng này là nguồn tham khảo riêng; không mặc định đồng nhất với nguồn stress `VinhTg/...` của MVP.

## 2. Chuyển đổi về định dạng đề

- Định dạng: `L=6000`, `W=1500`; mỗi phần tử `pieces` có `id`, `quantity` và đúng một trong hai trường `vertices` hoặc `radius`. Xác định đơn vị nguồn trước khi đổi sang mm; không tự rescale từng kit để vừa tấm mà không ghi thành augment.
- Đường cong được rời rạc hóa có kiểm soát sai số; bỏ đỉnh trùng liên tiếp, chuẩn hóa winding CCW, kiểm đa giác đơn và giới hạn 3–256 đỉnh, sáu chữ số thập phân. Chốt ngưỡng sai lệch đường biên/diện tích trong config trên canary **trước khi chuyển đổi hàng loạt và trước khi xem điểm solver**. Ca không đạt sai số dưới giới hạn đỉnh phải báo unsupported, không ép đơn giản hóa chỉ để qua parser.
- Kiểm rõ seam allowance đã có trong contour hay do loader thêm; ghi `seam_allowance_applied_mm`, tránh cộng hai lần. Seam allowance của nguồn và khe 1 mm của đề là hai khái niệm riêng.
- Không âm thầm bỏ lỗ hoặc chọn một đường bao khi nguồn có nhiều thành phần. Nguồn không biểu diễn được bằng polygon đơn phải được đánh dấu; nếu tạo bản fill-hole thì đó là biến thể hình học có manifest riêng, không gọi là bản gốc giữ nguyên.
- Panel trùng nhau qua **xoay + dịch** có thể gộp bằng `quantity`, giữ mapping về panel gốc. Hai panel gương chỉ được gộp nếu thực sự tương đương qua xoay + dịch; mảnh gương không tương đương phải là loại riêng. Không dùng reflection để hợp thức hóa lời giải.
- Giữ hướng gốc và grain metadata nếu có để phân tích. Ràng buộc chấm vẫn là xoay tự do; không áp thêm giới hạn 0/180 chỉ vì paper FittedGenes dùng canh sợi.
- Chỉ cố định `L=6000`, `W=1500` trong bộ chính và stress đúng đề. Khổ khác, nếu nghiên cứu sau này, thuộc `exploratory_out_of_spec`, không tính vào quota, nhãn chính hoặc điểm tổng hợp. Câu “khác khoảng giá trị” chưa đủ để suy ra khổ vải được thay đổi.

## 3. Augment và đơn vị độc lập

Mỗi biến thể có `parent_ids`, family, tên phép, tham số, seed và hash trước/sau. Tách rõ **bài toán mới** với **biến thể biểu diễn của cùng bài toán**. Không tăng số family hoặc cỡ mẫu độc lập bằng cách sinh nhiều biến thể.

**MVP chỉ triển khai robustness xoay ở mục 3.1.** Các phép augment khác trong bảng là hướng sau 20/12; trước proposal không tự sinh thêm scale, quantity, circle hoặc bộ lát lưới ngoài BTC/Vinh đã có.

| Phép | Vai trò / giới hạn |
|---|---|
| Xoay/dời từng mảnh trong input, đổi thứ tự mảnh | Kiểm độ bền biểu diễn; với xoay tự do đây là bài toán tương đương. Cùng family, báo paired với bản canonical. |
| Thêm đỉnh thẳng hàng / chia cạnh | Stress biểu diễn và chi phí xử lý đỉnh; không coi là hình học mới hay thêm độ phủ hình dạng. |
| Lật gương toàn kit | Kiểm đối xứng toàn cục trên tấm chữ nhật; cùng family. Không đồng nghĩa được lật từng mảnh khi giải một input. |
| Co giãn đồng đều cả kit | Thay đổi độ khó tương đối với tấm và khe 1 mm cố định. Khoảng 0,6–1,5 là ứng viên để khảo sát, phải kiểm kích thước/cận và ghi scale; không hứa chắc tạo được optimum 3–100+. |
| Đổi quantity hoặc thêm hình tròn | Biến thể nhu cầu/hình học, ưu tiên tầng stress; giữ tổng giới hạn đề và metadata nguồn. Không gọi là garment kit gốc. |
| Đơn giản hóa đường biên | Có thể đổi bài toán; phải qua sai số/topology gate ở mục 2, giữ family và nhãn phép biến đổi. |

Chưa gộp hai kit hoặc thay panel trong pha đầu để tránh phức tạp lineage. Nếu bổ sung sau, ghi **toàn bộ** `parent_ids`, `donor_panel_ids`, `donor_family_ids`, không chỉ kit nhận. Chọn trước một quy tắc: union ancestry/donor thành connected components trước split, hoặc chỉ lấy donor cùng split **và cùng training fold** đã gán. Không kéo panel locked vào dev/train. Component nối tới family đã tune/seen không được gọi unseen; nếu component quá lớn thì báo và hạn chế ghép, không cắt lineage để đạt quota. Family không định nghĩa chỉ bằng seed/tên file.

Qua phép tương đương đúng tiền điều kiện, có thể chuyển witness khả thi hoặc chứng minh optimum rồi kiểm lại trên bản serialized; **không sao chép nhãn n/WA/runtime theo run/seed hoặc nhãn engine tốt nhất** sang representation mới. Các nhãn hiệu năng phải bench lại; xem handoff mục 5 và verification mục 3.

Bảng điểm chính dùng tối đa một bản canonical mỗi family. Biến thể tương đương dùng cho robustness hoặc train sau này, báo riêng số instance và số family. Các mẫu dựng kèm nghiệm lát lưới thuộc stress có nhãn, không lẫn vào tầng BTC hoặc rập tham số khác.

### 3.1. Robustness xoay: bắt buộc đo trong bản tối thiểu

Xoay hướng polygon trong input là bài toán tương đương về lý thuyết khi được xoay tự do, nhưng **không bảo đảm solver hữu hạn góc trả cùng kết quả**. Ghi nhận hiện tại: bản 0/180° của mình trả 0 bộ ở nhóm “xoay chéo” của Vinh. Đây là lý do đo robustness thực nghiệm, không được bỏ phép đo chỉ vì optimum lý thuyết bất biến.

Chốt quota MVP: **60 canonical parent khác family**, lấy từ bộ 450, kèm **một bản xoay/parent**. Chọn trước theo nguồn/template, không theo điểm: 30 BTC + 30 Vinh; phân bổ `dev` 24 (12+12), `val` 12 (6+6), `test_locked` 24 (12+12). Nếu không đủ family có polygon thì báo thiếu, không nhân bản hoặc dùng kit toàn tròn để lấp quota.

- Một nửa dùng hướng chéo chung 45° cho polygon, một nửa dùng góc độc lập cho từng type trong 0–360°, seed cố định và phân bổ cân đối theo nguồn/split. Circle giữ radius. Ghi góc, phép dịch chuẩn hóa và sai số lượng tử hóa sáu chữ số; kiểm lại input và witness nếu có.
- Parent/variant cùng family và cùng split. Lưu ở `robustness/rotation/`, gắn `canonical_parent_id`; **không cộng 60 variant vào 450 canonical** hoặc coi là 60 mẫu độc lập mới.
- Chạy canonical và rotated với cùng solver/config/seed/120s/quota CPU, ưu tiên cùng worker/chunk và luân phiên thứ tự. Canonical run đã nằm trong ma trận chính chỉ tính một lần khi đúng cùng protocol, không chọn kết quả tốt nhất qua nhiều lượt.
- Báo paired `n_rotated - n_canonical`, chênh WA, số ca tụt về 0 bộ, invalid/timeout và phân bố theo BTC/Vinh/template. Không lấy riêng điểm canonical làm bằng chứng solver bền vững với hướng input.

## 4. Phân phối và bản đồ độ phủ

**Trước 17/12:** chỉ cần số ca/family và histogram theo tầng BTC/Vinh (và template Vinh), dựa trên đặc trưng nhẹ đã có: số loại, mảnh/kit, số đỉnh, diện tích/cận số bộ, tỉ lệ tròn. Kiểm các nhóm biên đã biết bằng checklist; chưa yêu cầu KS/ECDF, matching joint distribution hoặc bản đồ coverage đa chiều để bàn giao MVP.

**Sau 20/12:** mục tiêu đầy đủ khoảng 1.000 canonical, với **60% BTC / 25% rập tham số khác từ FittedGenes / 15% stress trong đề**. Đây là lựa chọn thiết kế, không phải ước lượng phân phối test ẩn. Các phần đặc trưng/coverage sâu dưới đây dành cho giai đoạn này. Không bù thiếu family bằng bản xoay/thêm đỉnh; nếu nguồn/quyền sử dụng/độ phủ không cho phép thì báo thiếu, không ép đủ số.

Đặc trưng ưu tiên từ code có sẵn:

- Số loại và tổng mảnh/bộ; diện tích kit và cận trên số bộ có ghi phương pháp.
- Độ lồi trung bình/nhỏ nhất, độ mảnh, chiều dài và kích thước mảnh tương đối với tấm.
- Chênh lệch diện tích giữa các loại; tỉ lệ mảnh lớn nhất/diện tích kit; độ lệch quantity.
- Tỉ lệ hình tròn, độ phức tạp đường biên và số đỉnh; độ thẳng trục như một đặc trưng biểu diễn riêng.

Chia các trục chính thành 3–5 khoảng theo phân vị BTC và các vùng ngoài miền BTC cần kiểm tra. Đăng ký trước các cặp tương tác quan trọng, tối thiểu: số loại × tổng mảnh, độ lõm × độ mảnh, chênh kích thước × quantity, tỉ lệ tròn × độ lõm, kích thước tương đối × cận số bộ.

Lấy mẫu phân tầng theo nguồn, vùng đặc trưng và các cặp trên; Latin hypercube có thể hỗ trợ phủ biên một chiều, **không bảo đảm phủ mọi ô đa chiều**. Chỉ đặt quota cho ô khả thi có candidate, có trần mỗi family/template. Báo ô có/không có ca và nguyên nhân; không tạo tuyên bố “phủ hết tổ hợp”. Khóa bins, quota và seed trước khi xem thứ hạng solver.

Luôn báo kết quả từng tầng. Điểm tổng hợp 60/25/15 chỉ là một kịch bản; báo thêm độ nhạy khi đổi trọng số giữa các tầng. Không đổi trọng số sau khi thấy solver nào thắng để làm kết luận thuận lợi hơn.

## 5. Cổng chất lượng và trạng thái khả thi

1. **Hợp lệ input:** parser gốc không lỗi; thêm kiểm tra spec của dataset (khổ cố định, giới hạn số loại/mảnh/đỉnh, precision). Không sửa checker để nhận dữ liệu sai.
2. **Chuyển đổi:** qua unit, contour, seam allowance, topology và sai số gate ở mục 2. Không tự chữa polygon bằng thao tác có thể đổi hình rồi gọi là dữ liệu gốc.
3. **Mảnh đơn có vừa tấm:** một pose cụ thể được kiểm chứng là bằng chứng vừa. Hộp bao xoay nhỏ nhất dùng để tìm candidate pose, không phải phép thử đủ để kết luận không có bất kỳ góc nào vừa. Nếu chưa tìm được pose và chưa có chứng minh không vừa, giữ trạng thái chưa biết; không loại như ca sai format.
4. **Trùng lặp/family:** phân biệt raw hash, hình học tương đương qua xoay + dịch và near-duplicate. Dùng chữ ký để tìm candidate rồi xác minh; chuẩn hóa theo hộp bao nhỏ nhất đơn thuần không bảo đảm đúng ở hình đối xứng hoặc góc tùy ý. Kiểm cả cyclic vertex order, winding, đỉnh thẳng hàng và thứ tự type. Không gộp mảnh gương không tương đương qua xoay. Chỉ khác quantity là bài toán nhu cầu khác trong cùng family, không tự động là raw duplicate.
5. **Khả thi cả kit:** ghi một trong ba trạng thái dưới đây, tách khỏi hợp lệ input.

| Trạng thái | Bằng chứng bắt buộc / cách dùng |
|---|---|
| `FEASIBLE` | Có witness ≥ 1 bộ, được checker gốc xác nhận; lưu output và hash. Nghiệm có thể từ nguồn, construction độc lập hoặc một bộ tìm witness đã đăng ký trước. |
| `PROVEN_ZERO` | Có chứng minh không xếp nổi một bộ, ví dụ cận diện tích/chiều rộng/khe có lập luận hợp lệ. Dùng làm kiểm thử correctness, báo riêng khỏi thứ hạng tối ưu hóa chính. |
| `UNKNOWN` | Input hợp lệ nhưng chưa có witness/chứng minh. Giữ trong candidate pool và báo riêng, không gán nhãn tối ưu 0, không coi là data sai. Việc đưa vào ma trận benchmark phải được đăng ký trước; không loại sau khi xem solver đều trả 0. |

`pipeline.baseline` chỉ là **một cách tìm witness**. Baseline thất bại không chứng minh vô nghiệm, không đủ lý do để loại ca khó. Không lọc dataset theo việc solver của Khánh hoặc Vinh có giải được hay theo solver nào thắng. Nếu tập đã chứng thực còn thiếu vùng khó, báo khoảng trống thay vì chỉ giữ những ca dễ cho baseline.

Manifest mỗi ca tối thiểu có: id, nguồn/revision/đường dẫn nguồn, license reference, source design/template id nếu có, `parent_ids`, family, augment/seed, tầng, split, đặc trưng, cận và loại cận, trạng thái khả thi, witness/proof reference, tham số chuyển đổi và SHA-256. Near-duplicate chưa phân giải phải được rà hoặc gom nhóm chống rò rỉ, không lờ đi để đủ quota.

**Thêm cột phụ `witness_min_pair_gap_mm` trong manifest:** khoảng cách nhỏ nhất giữa mọi cặp mảnh của đúng witness đã serialize, đo bằng luồng hình học độc lập với hàm kiểm gap của checker. Đo polygon–polygon trực tiếp; circle–circle và circle–polygon dùng khoảng cách giải tích, tránh xấp xỉ circle thành polygon cho audit sát 1 mm. Nếu dùng chung GEOS phải ghi rõ: độc lập về luồng/logic, không phải oracle hoàn toàn độc lập về thư viện.

- Lưu witness hash, cặp đạt min, phương pháp/phiên bản và độ chính xác trong sidecar audit; giữ giá trị mm đủ chính xác để phân biệt vùng quanh 1 mm. Không nhầm khoảng cách hai mảnh với khoảng cách tới mép tấm.
- Không có witness hoặc witness dưới hai placements: giá trị `null` kèm lý do (`missing_witness`/`not_applicable`), không điền 1 mm hay vô cực. Các ca có witness nhiều mảnh phải có kết quả đo, hoặc trạng thái lỗi audit rõ ràng.
- Hợp đồng checker đóng băng hiện tại: `GAP=1`, `EPSILON=1e-6`, reject khi `distance < GAP-EPSILON`. Khe `1-1e-7` có thể PASS theo contract; audit yêu cầu vật lý ≥1 mm và verdict là hai cột riêng. Test biên phải tính từ tọa độ đã serialize; fallback high precision chỉ audit ngoài, không thay checker. Chi tiết tiền điều kiện ở `VERIFICATION_RESEARCH.md`.
- Gắn cờ ca khe sát 1 mm và ca verdict/audit bất đồng để rà soát. **Không sửa checker gốc, không thay score/epsilon và không tự chỉnh output để né checker website trong tác vụ dataset.** Phép đo này là metadata chẩn đoán, không âm thầm thay cổng hợp lệ hiện có. Nếu witness lớn làm audit nặng, chạy phần đo trên Kaggle.

Cơ sở rủi ro: [báo cáo the-aris-club, commit `2b3d5ad`](https://github.com/the-aris-club/it-hackathon-2026-nesting/blob/2b3d5ad400c28372a2042842cc77d9900cca2c0c/docs/KIEM-TRA-WEBSITE.md) ghi checker website `it-hackathon-2026.vercel.app` trả `GAP_VIOLATION` ở **529/1.000 nghiệm**, trong khi các cặp bị báo lỗi có khoảng cách đo độc lập **≥ 1,00101 mm**. Đây là ghi nhận của repo đó, chưa được chạy lại trong tác vụ sửa plan này. **Chưa xác nhận checker website có phải checker dùng chấm chính thức hay không**; cũng không suy ra checker gốc của mình có cùng lỗi.

## 6. Chia tập và chuẩn bị cho ML/RL

- Chia **theo family/lineage trước khi augment**. Mọi bản xoay, scale, đổi quantity, mirror toàn kit và near-duplicate đã xác định thuộc cùng nhóm chia tập. Với dữ liệu tham số, rà cả quan hệ design/template và biến thể body; không coi mỗi tên file là một family độc lập một cách mặc định.
- MVP: **`dev` 100 / `val` 50 / `test_locked` 300 = 450 canonical**, chỉ BTC + Vinh. Chọn theo nguồn/template/family, công bố phân bổ trước bench; không bắt 60/25/15 vì MVP chưa có tầng FittedGenes. Robustness xoay 24/12/24 variant ở cùng split tương ứng, báo riêng.
- Sau 20/12 mới mở bản đầy đủ khoảng 1.000 canonical; cỡ khởi điểm `dev` 450 / `val` 250 / `test_locked` 300. Đây là phiên bản mới, không sửa âm thầm snapshot MVP. Locked test cũ có kết quả đã xem phải vào sổ seen-family và không được gọi là unseen ở phiên bản mới; lập locked test mới trước khi dùng để chọn thuật/model.
- `dev` dùng phát triển; `val` chọn cấu hình; `test_locked` chỉ đánh giá sau khi khóa solver/model/config. Được kiểm format, witness và phân phối input để xây tập; không dùng kết quả solver trên locked test để chọn data hay tune.
- Loại khỏi `test_locked` **cả family**, không chỉ tên file, của 40 input đã dùng trong `_research/IT_Hackathon_2026_PS_WARM_20261210/remote_reports/PLAN.json`, 100 input trong `_research/IT_Hackathon_2026_HOLDOUT_20261212/PLAN.json`, các canary của FittedGenes và mọi ca đã dùng để quyết định thuật toán. Lập sổ lịch sử sử dụng; lấy hợp các danh sách, không mặc định chúng không trùng nhau.
- Khóa manifest/split/seed và family trước benchmark chất lượng, giữ snapshot cũ bất biến. Khi test đã dùng để tune hoặc quyết định hướng nghiên cứu, ghi seen/dev trong phiên bản tiếp theo và thay holdout mới; không tiếp tục gọi là unseen hoặc sửa lịch sử bản cũ.
- Train model là bước sau: group k-fold trên phần dữ liệu dành cho train/dev, mọi ancestry nằm cùng fold; val và locked test giữ vai trò đã chốt. Nhãn là kết quả solver dưới budget/CPU/seed đã ghi, không phải nhãn optimum. Giữ các run lỗi/tie và độ biến thiên qua seed; không lấy winner một run nhiễu làm chân lý.

## 7. Kiểm chứng phân phối và benchmark thử

### 7.1. Phần làm trước 17/12

- Chỉ cần histogram và số ca/family theo tầng BTC/Vinh/template, trạng thái witness/audit gap, canonical và rotation tách riêng. **KS, ECDF và bản đồ độ phủ đa chiều để sau 20/12**, không phải điều kiện nghiệm thu MVP.
- Khóa trước manifest/split/quota xoay và hai solver/config/source hash: baseline Khánh `final_tuned.py --rot-mode mrr180` theo handoff (không dùng nhãn `final_solver` chung cho các cấu hình khác nhau), solver Vinh @ `56d4b38`; ghi chính xác file/ref/commit/config trước chạy. Mỗi run 120s, 3 logical CPU; seed chung **42 và 314159**. Canary 98 FittedGenes không nằm trong ma trận benchmark này.
- Pilot giới hạn: **40 canonical từ dev + 12 rotated của các parent trong 40 ca đó**, chọn trước theo nguồn/template. Hai solver × hai seed = **208 lượt**; dùng kiểm thu hồi artifact, checker và paired rotation. Không coi hai seed là bằng chứng đủ về ổn định; không lấy pilot để chọn locked test.
- Locked thực tế chốt **300 canonical, hai solver, hai seed**; thêm 24 rotated đã chọn từ locked để có báo cáo paired. Chỉ chạy sau khi khóa cấu hình, không cần hoàn tất toàn bộ locked trước meet mới nghiệm thu bộ data MVP. Nếu chưa đủ thời gian/hạ tầng, ghi “chưa chạy/chưa hoàn tất”, không lấy val hoặc pilot làm kết quả locked.
- Báo n/WA, số ca 0 bộ, invalid/timeout, kết quả theo tầng/family và chênh canonical–rotated. Giữ run lỗi theo scoring gốc. Thứ hạng đổi theo tầng không làm dataset thất bại nghiệm thu; không chạy lại riêng các lượt có điểm xấu.

**Metric và nhiễu:** n là metric chính; với input cố định, `WA = sheet_area - n*kit_area`, utilization và `n/upper_bound` vẫn là biến đổi rời rạc của n, không phân giải hai layout cùng n. Không suy “số bộ lẻ”. Compactness hoặc certificate N+1 nếu run gốc có là diagnostic theo handoff 8.1; thiếu thì N/A + lý do, không chặn MVP, không tối ưu thêm ngoài 120s.

Diagnostic noise đăng ký riêng **40 canonical dev**, root seeds **42, 314159, 271828**, cùng 120s/3 CPU. Main locked vẫn hai seed. Báo mean/sample SD/range theo seed; so Δn bằng mean theo family và **paired hierarchical bootstrap 10.000 lượt, bootstrap seed 20261213**, resample family rồi chỉ số root seed chung trong family, giữ cặp solver/canonical–rotated theo handoff 8.2. Không phân loại từng ca A/B thắng vượt nhiễu chỉ vì có ba seed; diagnostic pending không chặn dataset MVP. Outcome chưa chạy là missing, không tự gán 0; invalid/timeout giữ scoring harness gốc.

### 7.2. Chi phí benchmark và nơi chạy

Công thức phần timed: `số input × số solver × số seed × 120s`; mỗi run dùng một worker với quota CPU ở trên. Sáu máy là **trần kế hoạch** acc1/acc2/acc3 × hai slot, không phải xác nhận đang có sáu máy sẵn sàng; bỏ acc4. Chạy benchmark nặng trên **Kaggle**, qua bộ điều phối hiện có sau khi kiểm owner/capacity và freeze protocol.

| Ma trận | Lượt timed | Tổng worker-giờ ở đủ 120s/lượt | Thời gian lý tưởng với 6 worker |
|---|---:|---:|---:|
| Phương án cũ: locked 500 × 2 solver × 3 seed | 3.000 | 100 giờ | 16 giờ 40 phút, xấp xỉ 17 giờ |
| **Đã chốt: locked 300 × 2 solver × 2 seed** | **1.200** | **40 giờ** | **6 giờ 40 phút** |
| Thêm 24 rotated của locked; canonical đã tính ở dòng trên | 96 | 3 giờ 12 phút | 32 phút |
| Locked + robustness xoay của locked | 1.296 | 43 giờ 12 phút | 7 giờ 12 phút |
| Pilot 40 canonical dev + 12 rotated, cùng 2 solver × 2 seed | 208 | 6 giờ 56 phút | khoảng 1 giờ 10 phút |
| Nếu chạy hết MVP: 450 canonical + 60 rotated, 2 solver × 2 seed | 2.040 | 68 giờ | 11 giờ 20 phút |

Diagnostic seed thứ ba trên 40 canonical dev × 2 solver thêm **80 lượt = 2 giờ 40 phút worker**, lý tưởng sáu worker khoảng 26 phút 40 giây, chỉ khi tái dùng đúng 160 lượt canonical hai seed cùng source/config/input/protocol. Đây là lịch phụ đăng ký riêng, không thay pilot 208 lượt hoặc mở rộng locked.

Các dòng là các kịch bản/phạm vi riêng có phần chồng nhau, **không cộng tất cả dòng**. Canonical của paired test chỉ tính một lần khi đúng cùng source/config/input/seed/budget. Thời gian trên chưa tính setup, checker/audit, thu file, lỗi hạ tầng và queue; nếu chỉ có hai worker, riêng locked canonical cần 20 giờ, toàn MVP cần 34 giờ timed. Dành một ngày vận hành làm buffer kế hoạch khi sáu worker khỏe, cập nhật theo capacity thực tế; đây không phải dự báo thời gian cấp máy, không hứa xong trước meet chỉ từ phép chia lý tưởng.

Phút **GitHub Actions repo private còn khoảng 250 phút theo thông tin hiện tại của người dùng**, cần kiểm lại khi sử dụng. **Không coi Actions là nơi chạy benchmark chính hoặc phương án tự động thay Kaggle**; phần ngân sách đó chỉ dành kiểm tra nhẹ khi được yêu cầu. Không giảm budget 120s âm thầm để vừa quota.

### 7.3. Phần đầy đủ sau 20/12

- So với tham chiếu 1.000 BTC bằng histogram/ECDF, quantile, KS `D`, vùng hiếm và bản đồ tương tác ở mục 4; lưu rõ mẫu nào là subset của tham chiếu.
- Không dùng `p > 0,05` làm chứng nhận hai phân phối giống nhau. Marginal giống nhau chưa bảo đảm joint distribution giống; so subset với tập gốc không có diễn giải hai mẫu độc lập thông thường.
- Chốt bins/ngưỡng/quota trước benchmark phiên bản mới, báo độ nhạy trọng số; không sửa dataset vì thứ hạng solver không như mong đợi. Nếu thêm seed phải đăng ký lịch mở rộng chung và dự toán lại chi phí.
- ISA/IRT đầy đủ là tùy chọn sau 20/12. Bản đồ feature-only trên pool chỉ thăm dò; SIFTED/PILOT có outcome, preprocessing học được và selector chỉ fit dev training (fit lại trong training fold), heldout chỉ transform bằng mô hình frozen. Missing outcome là NaN + availability mask, không điền 0; training panel phải đủ và nhất quán, complete-case subset phải báo selection/coverage. Footprint/boundary 2D không bảo đảm mọi ca mới tốt hoặc mọi ô trống sinh được; xem `ISA_ADDENDUM.md`.

`DATASET_REPORT.md` có số ca/family theo nguồn/tầng/split/trạng thái khả thi, các ca loại/unsupported và lý do, histogram, hình minh họa và phần còn thiếu. Bản trước 17/12 có thể ngắn; các phân tích thống kê đầy đủ bổ sung theo phiên bản sau 20/12.

## 8. Thứ tự triển khai sau khi được yêu cầu build

**Trước 17/12 — ưu tiên bàn giao MVP:**

Cổng nào dùng nhận/loại dữ liệu phải qua ca đúng/sai và chiến dịch kiểm liên quan theo handoff mục 3 trước. Inventory/staging/thăm dò canary có thể song song nhưng gắn UNVALIDATED; không nhận dataset final bằng gate chưa qualified. Mutation chỉ trên bản sao, báo mẫu số sau triage equivalent/uncompilable/unreachable; không ép “giết gần hết” không điều kiện. Không thấy counterexample chỉ có ý nghĩa trong campaign đã chạy, không chứng minh đúng toàn cục.

1. Inventory/giấy phép BTC và Vinh, rà family/seen-family, chọn 450 canonical và split 100/50/300; không thêm nguồn mới để lấp quota.
2. Đăng ký 60 rotation parent/variant theo mục 3.1, giữ cùng family/split. Lập manifest, witness/proof/status và cột min-gap độc lập; làm histogram theo tầng.
3. Song song kiểm conversion canary **98 FittedGenes**: cm→mm, panel, seam allowance, quantity, sai số/unsupported. Để riêng khỏi benchmark, không mở pool 3.450.
4. Khóa snapshot/manifest, bàn giao báo cáo tối thiểu. Pilot dev 208 lượt theo mục 7 nếu hạ tầng đáp ứng; locked 1.296 lượt gồm rotation là đợt đánh giá riêng sau khi khóa cấu hình, không chặn bàn giao data. Báo cả các đợt chưa hoàn tất.

**Sau 20/12 — mở rộng nghiên cứu:**

5. Mở pool FittedGenes rộng, lấy mẫu phân tầng từ 3.450 pattern sau kiểm duyệt; chỉ thêm GarmentCodeData đầy đủ khi thiếu vùng cụ thể. Tự sinh stress mới từ checklist mục 1.1 bằng code của mình.
6. Làm ECDF/KS, coverage đa chiều, độ nhạy trọng số; chốt phiên bản data đầy đủ và locked mới với seen-family exclusion được cập nhật. Đăng ký số seed/ma trận và chi phí trước benchmark mới; ML/RL và nhãn chọn engine để sau bước này.

Không chạy solver nặng trên laptop. Sinh/chuyển đổi/kiểm hình học nhẹ có thể chạy local sau khi bắt đầu build; phần nặng, kể cả audit witness nhiều placements, chuyển Kaggle. Tận dụng `IT_Hackathon_2026_SPARROW_20261211/orchestrate.py` và `orch/README.md`, pin nguồn/CPU/budget, không để auto-update bundle trộn phiên bản. Kiểm owner/capacity trước cấp máy, bỏ acc4; thu/check SHA định kỳ và trước khi dừng worker, không chờ hết batch dài mới tải. Budget/thời gian theo mục 7.2; Actions không phải phương án chính.

Lệnh hiện có trong Actions là `python build_dataset.py --out output`, với seed 20261213 và explicit selection đã khóa. Nó kiểm lại nguồn, eligibility, quota và hash manifest; helper supplement_witnesses bổ sung chứng cứ mà không đổi manifest benchmark. Rebuild hiện cần truy cập nguồn public đã pin và encrypted Vinh bundle; offline đầy đủ là phần mở rộng. Không sửa checker/solver hoặc commit raw data chưa rõ quyền phân phối. Các commit/workflow phục vụ Actions nằm trong phạm vi build mới được người dùng cho phép; repo private chưa commit/push đợt này.

## 9. Sản phẩm của giai đoạn build sau này

Trong `_research/IT_Hackathon_2026_DATASET_20261213/`:

- `SOURCES.md`: nguồn, inventory, revision, giấy phép code/data, attribution; cơ chế lọc của nguồn và các hạn chế đã biết.
- Config/sổ ca đã dùng: quota theo nguồn và xoay, seed, sai số, family rule, seen-family exclusions; có phiên bản/hash. Bins/coverage đa chiều là phần mở rộng sau 20/12.
- `build_dataset.py`: tận dụng source/loader có sẵn, chuyển đổi, augment có lineage, QA, lấy mẫu và chia tập; hỗ trợ tái tạo offline từ snapshot đã pin.
- `validate_dataset.py`: kiểm lại input/spec/conversion, duplicate, lineage/split và các chứng cứ khả thi; không thay checker.
- `data/{dev,val,test_locked}/*.json`, `manifest.jsonl`, witness/proof và sidecar audit gap; cột `witness_min_pair_gap_mm` có giá trị hoặc lý do null. `robustness/rotation/` có parent link và manifest riêng; canary FittedGenes 98 ca ở khu riêng, không cộng vào canonical. `exploratory_out_of_spec` không thuộc MVP.
- `DATASET_REPORT.md`: MVP có bảng nguồn/tầng/family/split, histogram, gap audit, quota xoay, ca bị loại/unknown, provenance và giới hạn. ECDF/KS và bản đồ đa chiều thuộc bản sau 20/12.
- Test nhỏ cho unit/panel/quantity/seam allowance, chuyển đổi đường cong, hình đối xứng/chiral, các quan hệ xoay/dời/thứ tự/đỉnh thẳng hàng **đúng tiền điều kiện** của verification/handoff; family/donor split/fold và trường hợp baseline bỏ sót witness đã biết. Không mặc định mọi feature bất biến hoặc xoay toàn layout luôn giữ containment.

## 10. Tiêu chí nghiệm thu

### 10.1. Nghiệm thu bản tối thiểu — trước meet 17/12

- Chỉ BTC + stress Vinh trong data benchmark; đích 450 canonical chia 100/50/300, báo số family và phân bổ thực tế. Nếu thiếu family hợp lệ thì ghi thiếu/điều chỉnh trước bench, không nhân bản hay làm rò split để đủ cỡ.
- Input được nhận qua parser gốc và spec gate, khổ 6000 × 1500; không sửa checker/solver. Mỗi ca có nguồn/hash/family/split và `FEASIBLE`/`PROVEN_ZERO`/`UNKNOWN`; không loại ca khó chỉ vì baseline thất bại.
- Manifest có `witness_min_pair_gap_mm`: witness ≥ 2 placements có đo độc lập; witness thiếu hoặc không có cặp thì null có lý do. Bất đồng/lỗi audit phải có cờ và danh sách rà, không được ghi thành đã xác nhận. Không gọi website checker là checker chấm chính thức khi chưa có xác nhận.
- Có 60 bản xoay paired theo quota 24/12/24, hoặc báo rõ phần còn thiếu; cùng family/split với parent, không cộng vào canonical. Protocol có số ca 0 bộ và chênh điểm canonical–rotated, không suy độ bền từ lý thuyết bất biến.
- Canary FittedGenes có bảng **98/98 ca đã audit trạng thái** về cm→mm/panel/seam allowance/quantity, kèm lỗi/unsupported. Không yêu cầu 98/98 chuyển đổi thành công hoặc được bench; không lấy hàng loạt 3.450 trước proposal.
- Có histogram theo tầng/template, bảng QA/nguồn/ca đã xem và snapshot/manifest hash tái lập. Chưa bắt KS/ECDF, coverage đa chiều, tỉ trọng 60/25/15 hoặc nhãn ML/RL.
- Có dự toán/ngân sách và pilot report **nếu đã chạy**; các kết quả ghi trong proposal phải có raw/hash/checker đầy đủ. Full locked chưa xong không chặn nghiệm thu data MVP; trạng thái chưa chạy/chưa hoàn tất phải được công bố.

### 10.2. Nghiệm thu đầy đủ — sau 20/12

- Đạt các cổng input/spec, conversion/sai số/topology và provenance cho nguồn mở rộng; ghi mọi sửa hình học, seam allowance và unsupported.
- Không có duplicate đã xác nhận; không family/ancestry rò giữa split/fold, cập nhật seen-family khi tạo locked mới. Báo giới hạn phát hiện near-duplicate, không chứng nhận chỉ bằng hash hộp bao.
- Witness/proof/trạng thái khả thi và audit gap đầy đủ theo quy tắc trên; không gán optimum 0 từ baseline thất bại. Robustness xoay tiếp tục báo paired, với quota mới được đăng ký trước nếu mở rộng.
- Tỉ trọng thiết kế 60/25/15 đạt sai lệch tối đa 5 điểm phần trăm khi nguồn cho phép; nếu không thì chốt lại trước benchmark và báo lý do. Không lấp quota bằng biến thể tương đương.
- Có histogram/ECDF, KS `D`, quantile, vùng hiếm và coverage các cặp đã đăng ký; nêu vùng thiếu, không lấy riêng p-value làm điều kiện qua gate.
- Dataset/source/split/quota và lịch seed được khóa trước kết quả solver; báo từng tầng và độ nhạy trọng số, không đòi mọi tầng cùng thứ hạng. Chạy đủ ma trận đã đăng ký với artifact/rejudge/checkpoint xác minh.
- Build lại từ snapshot/config/seed cho đúng SHA-256 input/manifest; đủ license/provenance cho file được đưa vào repo. Nhãn ML/RL phản ánh kết quả solver dưới budget, không gọi là optimum.

**Đây là thiết kế gốc. MVP đã được kiểm theo bằng chứng trong MVP_EXECUTION.md; các tiêu chí mở rộng vẫn là dự kiến, không tự tính là đã thực hiện.**
