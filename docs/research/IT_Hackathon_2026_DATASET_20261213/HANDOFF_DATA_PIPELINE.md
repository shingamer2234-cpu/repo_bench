# Handoff: pipeline dữ liệu, kiểm chứng và benchmark (13/12/2026)

**Thiết kế được đồng bộ sau review; từ 13/12 người dùng đã yêu cầu bắt đầu build E2E ngay trên GitHub Actions, giữ nguyên checker.** Trạng thái thực thi và bằng chứng nằm ở [MVP_EXECUTION.md](MVP_EXECUTION.md); các checklist thiết kế bên dưới không tự chứng nhận đã hoàn tất. Không đợi lịch ngày để làm bước đã đủ phụ thuộc.

Tài liệu điều phối:
- [DATASET_PLAN.md](DATASET_PLAN.md): phạm vi, quota, split, lịch MVP và chi phí.
- [VERIFICATION_RESEARCH.md](VERIFICATION_RESEARCH.md): hợp đồng checker, oracle và điều kiện của từng phép thử.
- [ISA_ADDENDUM.md](ISA_ADDENDUM.md): dữ liệu thiếu, fit/transform và giới hạn của ISA.
- [AUGMENT_RESEARCH.md](AUGMENT_RESEARCH.md): các hướng sinh đề và quy tắc nhãn/lineage.

**Giữ phạm vi MVP trong DATASET_PLAN.md và làm theo phụ thuộc kỹ thuật.** Chỉ dẫn mới của người dùng cho phép build/test/bench trên Actions ở lenamkhanhh, KenGieth và wibulord2k7/geo-sweeps; không đợi mốc lịch. Phần mở rộng ngoài MVP vẫn cần bằng chứng/cổng tương ứng, không tự tính là đã làm.

## 0. Bản tối thiểu và phần mở rộng

### 0.1. Đến 17/12, phục vụ meet 17–18/12 và proposal 20/12

- Chỉ BTC + stress Vinh trong benchmark: đích **450 canonical**, dev/val/test_locked = **100/50/300**, chia theo family; thiếu family hợp lệ thì báo thiếu, không nhân bản để đủ quota.
- **60 biến thể xoay** của 60 parent khác family, cùng split: 24/12/24; 30 BTC + 30 Vinh. Không cộng vào 450 canonical. Giữ lịch góc, seed, lượng tử hóa và paired report của plan.
- FittedGenes chỉ **canary 98 ca**: kiểm cm→mm, panel, seam allowance, quantity; không lấy hàng loạt 3.450 ca và không đưa canary vào benchmark.
- Manifest, nguồn/hash, family/split/seen-family, trạng thái khả thi và audit khe; histogram theo tầng. Chuẩn bị protocol và pilot; locked chưa hoàn tất thì ghi rõ, không thay bằng pilot.
- Cổng nào dùng để nhận/loại dữ liệu phải được kiểm trên ca đúng/sai và các phép thử liên quan trước. ISA đầy đủ, IRT, tám tầng sinh và metric phụ không sẵn có **không chặn nghiệm thu MVP**.

### 0.2. Sau 20/12

Mở rộng FittedGenes rồi mới cân nhắc nguồn/bộ sinh khác; sinh đề nhiều tầng, ISA có hiệu năng, IRT, KS/ECDF và độ phủ đa chiều theo phiên bản riêng. Không đổi split khóa để làm đẹp thứ hạng. Không tuyên bố phủ hết test ẩn hoặc mọi phương pháp dưới đây đã được triển khai.

## 1. Bối cảnh và hợp đồng bất biến

- Tấm 6000 × 1500 mm; ≤30 loại, ≤40 mảnh/bộ; polygon 3–256 đỉnh hoặc circle; ≤6 chữ số thập phân; xoay tự do, cấm lật từng mảnh; khe vật lý yêu cầu ≥1 mm; tối đa số bộ hoàn chỉnh trong **120s**.
- BTC: sources/ITHackathon/train trong IT_Hackathon_2026_20261205; miqua2308/ITHackathon @ 74dc598, 1.000 ca rập quần, 6–16 loại, không circle.
- Vinh: VinhTg/xep-rap-song-song @ 56d4b38, Demo_Hackathon/luyen-tap-1000.zip, 10 nhóm ×100. Dùng riêng tầng stress; có cấu trúc dựng kèm nghiệm/lát lưới, không xem là đại diện rập BTC.
- Checker đóng băng: ../IT_Hackathon_2026_CHECKER_20261210/checker.py, SHA-256 **532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b**.
- Mã checker hiện tại có GAP=1, EPSILON=1e-6, từ chối cặp mảnh khi **distance < GAP − EPSILON**. Phân biệt hợp đồng dung sai này với audit khe vật lý ≥1 mm; không sửa epsilon hoặc thay verdict bằng audit.
- Đặc trưng/cận dùng lại từ ../IT_Hackathon_2026_SPARROW_20261211/features.py và bounds.py. Cận phải có lập luận chứng minh; baseline thất bại không chứng minh vô nghiệm.

Bằng chứng lịch sử để định hướng, **không phải kết quả chạy lại trong lần sửa tài liệu**: bản góc 0/180 được 0 bộ ở nhóm xoay chéo của Vinh, mrr180 khắc phục được; các tổng điểm khác phải dẫn đúng report/config/budget trước khi dùng trong proposal, không ghép thành một ma trận cùng protocol.

Repo the-aris-club báo website trả GAP_VIOLATION ở 529/1.000 nghiệm dù khe đo ≥1,00101 mm. Đây là báo cáo bên ngoài, chưa tái hiện trong công việc này; **chưa xác nhận checker website là checker chấm chính thức**. Không suy từ đó rằng checker đóng băng của mình có cùng lỗi.

## 2. Kiến trúc và chứng cứ

| Vai dự kiến | Trách nhiệm | Ranh giới |
|---|---|---|
| validator | Input đúng spec và schema dataset | Không tự sửa input để cho qua |
| generator | Một ca mỗi lần gọi, tham số/seed/provenance đầy đủ | Chưa triển khai trong đợt tài liệu này |
| checker | Chấm output bằng checker đóng băng | Giữ cả đường parse/kiểm input hiện có; tách wrapper không có nghĩa bỏ kiểm trong checker |
| gates | Duplicate, lineage, split, feasibility, min-gap | Mỗi cổng có ca đúng/sai và báo giới hạn |

Mỗi ca ghi FEASIBLE (witness qua checker), PROVEN_ZERO (chứng minh), hoặc UNKNOWN. Không lọc ca khó vì solver tìm không ra. Witness lưu bản serialized đã chấm và hash, không chỉ tọa độ trước làm tròn.

Manifest bổ sung **witness_min_pair_gap_mm**: minimum giữa mọi cặp placement khác nhau, đo độc lập từ witness serialized; polygon–polygon đo trực tiếp, circle–circle/circle–polygon dùng hình học có bán kính thật, không thay circle bằng đa giác gần đúng. Sidecar ghi pair đạt min, phương pháp/phiên bản/độ chính xác/hash. Nếu dùng chung GEOS với checker thì công bố mức độc lập hạn chế. Không có witness hoặc <2 placement thì null kèm lý do. Audit này không đổi scoring.

## 3. Kiểm các cổng trước khi dùng chúng

Có thể song song **inventory, đọc nguồn, staging và thăm dò canary** nếu gắn UNVALIDATED. Chưa được công nhận dataset cuối hoặc dùng cổng chưa qualified để lọc mẫu. Kiểm lại phạm vi bị ảnh hưởng khi thêm cổng/tầng mới; không đòi hoàn tất test cho mọi tầng tương lai trước MVP.

### 3.1. Ca đúng/sai và cài lỗi vào dữ liệu

Với mỗi cổng đang dùng, đăng ký expected verdict và tiền điều kiện:
- Duplicate phải nhận xoay/dời, đổi điểm bắt đầu vòng đỉnh; có thể bỏ đỉnh thẳng hàng khi lập chữ ký hình học. Không gộp hình gương **chiral không đồng dạng bằng xoay/dời**.
- Ca lấn biên, thiếu mảnh, sai số lượng, đỉnh trùng, family vắt split phải có chứng cứ lỗi cụ thể.
- Lật riêng một mảnh chỉ là ca bắt buộc sai nếu mảnh chiral và hình gương không thể trùng bằng phép xoay/dời; hình đối xứng có thể vẫn hợp lệ.
- Đổi khe thành 1−1e-5 là ca sai **nếu** cặp đích thật sự có khoảng cách ấy sau serialize và các điều kiện khác vẫn đúng; không dùng mọi giá trị dưới 1 làm required-fail.

### 3.2. Mutation testing trên bản sao

Lập danh sách dự kiến 20–50 mutation có chủ đích cho checker/cổng, không coi số lượng này là bằng chứng đủ. Chỉ sửa **bản sao tạm biệt lập**, không ghi đè checker đóng băng hay các gate dùng chấm thật.

Báo killed/survived, equivalent, uncompilable và unreachable kèm lý do. Mutation score = killed / số mutant không tương đương, chạy được và tới được nhánh kiểm liên quan; các nhóm bị loại khỏi mẫu số phải báo riêng. Mutant chưa phân loại không được âm thầm bỏ. Non-equivalent mutant sống thể hiện lỗi chưa xử lý thì gate liên quan chưa đạt; không hứa giết 100% mọi mutant tùy ý hoặc thêm test để giết mutant tương đương.

### 3.3. Biên số thực và oracle phụ

- Kiểm dưới/đúng/trên ngưỡng **1−1e-6**, và quanh 1 mm. Ví dụ khe 1−1e-7 có thể PASS theo hợp đồng hiện tại; không ép FAIL.
- Giá trị kỳ vọng tính trên input/output **sau serialize**, đúng sáu chữ số và schema. Dùng hình chéo/cấu hình hợp lệ nếu cần khoảng cách phát sinh nhỏ hơn bước tọa độ; ghi precision/uncertainty.
- Các ca gần song song, gần thẳng hàng, tọa độ gần 6000, circle tiếp xúc là numerical diagnostic. Audit dung sai vật lý và verdict checker là hai cột riêng.
- Hữu tỉ/adaptive predicates/high precision chỉ làm oracle/audit riêng ở cặp nghi ngờ; phép orient chính xác không tự làm khoảng cách chính xác. Có thể cần căn bậc hai hoặc khoảng sai số. Không thay checker hay sửa score bằng fallback này.

### 3.4. Quan hệ biến hình với tiền điều kiện

| Phép thử | Điều kiện và kỳ vọng |
|---|---|
| Xoay/dời toàn layout | Phải giữ containment trong tấm cố định và mọi điều kiện schema. 180° quanh tâm tấm là đối xứng an toàn; xoay tùy ý có thể vượt biên |
| Lật toàn input + output | Qua trục đối xứng của tấm, áp nhất quán; khác với lật riêng mảnh của input cố định |
| Xoay 90° và đổi L/W | Chỉ unit test checker tổng quát ngoài spec; không đưa vào canonical 6000×1500 |
| Hoán vị placement/set_id/type | Đổi nhãn và mọi tham chiếu nhất quán; cùng verdict/n |
| Thêm đỉnh thẳng hàng | Input và output tương ứng, không trùng đỉnh kề, vẫn ≤256 đỉnh; cùng hình học, nhưng số đỉnh như nv_mean có thể đổi |
| Xoay local input góc φ | Output dùng đỉnh toàn cục có thể giữ nguyên; với pose, θ mới = θ−φ và dịch phù hợp. Không xoay ngược mù quáng đỉnh output toàn cục |
| Thay khe một cặp | Chỉ đòi chuyển verdict nếu vượt ngưỡng GAP−EPSILON sau serialize và không có lỗi khác; δ=1e-5 có thể dùng, ±1e-7 quanh 1 chỉ là diagnostic |
| Cận/đặc trưng | Cận đã chứng minh phải ≥n witness. Không áp “scale lên thì mọi cận không tăng” nếu công thức chưa chứng minh đơn điệu. Tách feature hình học bất biến và feature biểu diễn/hướng/số đỉnh |

Lượng tử hóa có thể đổi nhẹ hình; phải đánh giá sai số và kiểm lại witness. “Không thấy phản ví dụ” chỉ có nghĩa trong campaign đã chạy, không chứng minh checker đúng toàn cục. Lưu seed, số ca, tiền điều kiện bị loại và phản ví dụ.

### 3.5. Differential và tái lập

Đối chiếu checker đóng băng, công cụ khác nếu có quyền sử dụng, và phép đo độc lập. JS website bên thứ ba chỉ chạy khi được phép. Ghi khác biệt schema/contract/tolerance trước; không coi biểu quyết đa số là oracle hay mặc định mọi bất đồng là bug. Bất đồng ảnh hưởng gate đang dùng phải được giải thích hoặc cách ly ca với trạng thái rõ ràng.

Tái tạo input/manifest xác định bằng snapshot/config/seed; log thời gian/runtime tách khỏi phần hash xác định. Hiện là yêu cầu thiết kế, chưa có kết quả rebuild.

## 4. ISA: tách thăm dò và học từ hiệu năng

- Bảng pool BTC/Vinh: khóa đặc trưng, parent/family/split, protocol id và availability mask. Outcome thiếu là **NaN/missing**, không phải 0, thua hay timeout.
- Không ghép các lượt khác source/config/budget/CPU/máy thành một cột thuật toán đồng nhất. Các bộ 40 và 100 ca đã xem có thể chồng nhau; kiểm union theo id/hash, không mặc định 140 ca khác nhau.
- Trước meet chỉ yêu cầu histogram theo tầng. PCA/bản đồ **feature-only** trên pool là thăm dò tùy chọn, ghi rõ không phải ISA đã học từ hiệu năng và không dùng kết quả target solver để chọn locked.
- SIFTED, PILOT có outcome, PYTHIA và mọi scaler/imputer/feature selector được học: **fit chỉ trên dev training**, đánh giá bằng transform/predict đóng băng trên val/locked; không refit bằng heldout. Trong cross-validation, fit lại trong training fold.
- ISA đầy đủ sau 20/12 cần training panel đủ và nhất quán, các outcome cần thiết đầy đủ; không suy đoán outcome thiếu. Dùng complete-case subset thì báo tiêu chí chọn, số lượng và vùng bị mất.
- TRACE chỉ mô tả nơi có đủ quan sát; footprint không bảo đảm solver tốt cho mọi ca mới. CLOISTER là biên mô hình thực nghiệm, không chứng minh ô trống sinh được hình hợp lệ. Phủ đều 2D không thay kiểm đa chiều.
- Ghi package/source/config/version và license. Tài liệu pyInstanceSpace ghi PolyForm Noncommercial 1.0.0; phải kiểm license tại revision định dùng, không mặc định MIT. Không tải dữ liệu team lên MATILDA khi chưa được phép.

## 5. Các tầng dữ liệu dự kiến

| Tầng | Nội dung | Phạm vi/thời điểm |
|---|---|---|
| 1. Nguồn có sẵn | BTC + Vinh, family/manifest/witness/status | MVP, chỉ nhận qua cổng đã qualified |
| 2. Rập tham số | FittedGenes trước, GarmentCodeData/GarmentCode nếu cần | MVP chỉ canary 98; 3.450 ca và sinh hàng loạt sau 20/12 |
| 3. Thay một phần kit | Thay panel/quantity có giới hạn, kiểm lại hình học và quantity | Sau 20/12; lưu tất cả donor/parent và lineage ở mục 7 |
| 4. Tiến hóa tới vùng trống | GA theo đặc trưng trên embedding đã khóa | Sau 20/12; ô 2D trống không chắc khả hiện thực; không thưởng điểm solver mục tiêu |
| 5. Quality-diversity | MAP-Elites/novelty với proxy 10–20s, xác nhận 120s | Sau 20/12, dev/stress thiên lệch riêng; không locked ngẫu nhiên |
| 6. Đối kháng | Tìm ca solver hiện tại yếu | Chỉ dev, ghi vòng tune; không trộn bảng điểm đại diện |
| 7. Biến thể biểu diễn | Xoay/hoán vị/đổi vòng đỉnh, đối xứng hợp lệ | MVP chỉ 60 rotation variant; các phép khác sau 20/12 |
| 8. Known optimum | Cấu tạo có witness và chứng minh cận trùng đạt | Sau 20/12, diagnostic riêng, không xếp hạng chung |

Tầng 7 có thể chuyển **witness khả thi** và chứng minh optimum qua phép tương đương đúng điều kiện rồi kiểm lại. **Không dùng lại nhãn hiệu năng n/WA/runtime hoặc nhãn engine tốt nhất**: phải chạy lại từng representation với cùng budget/seed. Nghiệm tối ưu lý thuyết bất biến không làm heuristic bất biến.

Chỉ lấy ý tưởng stress từ minhkoytech và dpvinh30092005 theo plan; tự sinh lại khi được triển khai, không chép code/JSON không có LICENSE. LLM viết bộ sinh chỉ là hướng sau, không phải MVP.

## 6. Đánh giá dữ liệu sinh sau 20/12

- Hình học: histogram theo tầng, nearest-neighbor, coverage 2D và đa chiều; công bố miền có/không có hỗ trợ.
- Hành vi: portfolio tham chiếu đăng ký trước, budget ngắn và 120s báo riêng; so phân phối với BTC, không buộc mọi tầng cùng thứ hạng hay lọc theo lợi thế của solver mình.
- Độ hữu ích: kiểm giả thuyết từ dev trên val bằng protocol đã khóa. Không dùng locked rồi quay lại sửa generator/sampling; dữ liệu đã dùng quyết định được đánh dấu seen.
- Nhìn bằng mắt: mẫu ngẫu nhiên theo seed/rubric, khoảng 30 ca/tầng là audit mẫu, không chứng minh mọi ca giống rập.

### 6.1. IRT là mở rộng tùy chọn

Chỉ sau 20/12, khi có portfolio và outcome nhất quán đủ dùng. Chọn mô hình phù hợp với dữ liệu: n là rời rạc, WA/utilization ở input cố định cũng là biến đổi rời rạc của n, không tự thành dữ liệu liên tục. Không dựng “fractional kits” để ép dùng mô hình IRT liên tục.

Ước lượng độ khó/độ phân biệt và mọi ngưỡng chỉ trên dev training; ghi portfolio/source/budget, missingness, fit diagnostics và bất định. Không dùng IRT trên locked để chọn ca hoặc ngưỡng. Không có đủ bằng chứng thì báo chưa áp dụng; không chặn MVP.

## 7. Family, donor và chống rò rỉ

- Chia family trước augment; canonical/rotation và mọi con cháu cùng nhóm. Family dựa nguồn và quan hệ hình học/ancestry, **không dựa seed hoặc tên file**.
- Panel replacement/ghép kit phải ghi **toàn bộ parent_ids, donor_panel_ids và donor_family_ids**. Không chỉ ghi family kit nhận.
- Chọn một quy tắc trước sinh: (a) union connected components toàn bộ ancestry trước split; hoặc (b) donor chỉ lấy trong cùng split **và cùng training fold** đã gán. Không lấy panel locked vào dev/train.
- Component nối tới family đã tune/seen thì con cháu không được gọi unseen. Component quá lớn thì báo và hạn chế phép ghép, không bẻ lineage để đạt quota.
- Exclude khỏi locked: union family trong hai PLAN.json 40/100 ca đã dùng, family canary, mọi ca ảnh hưởng thiết kế/tune và các liên hệ donor; kiểm union thay vì khẳng định có đúng 140 family.
- Khóa manifest/quota/source/seed trước bench, cập nhật seen ledger cho phiên bản sau, không sửa bản khóa cũ.

## 8. Benchmark và chi phí

Solver/config phải pin theo source hash: final_tuned.py với rot-mode mrr180 và solver Vinh @56d4b38 (đối chiếu baseline trong plan trước chạy). Mỗi run **120s, 3 logical CPU**, root seeds **42 và 314159** cho ma trận chính. Ghi cả root seed lẫn seed thực sự truyền/khả năng hỗ trợ seed của từng solver, không giả định hai engine có RNG giống nhau.

| Phạm vi | Số lượt | Timed worker-hours | Lý tưởng 6 worker |
|---|---:|---:|---:|
| Cũ: locked 500 ×2 solver ×3 seed | 3.000 | 100 giờ | 16 giờ 40 phút |
| Chốt: locked 300 ×2 ×2 | 1.200 | 40 giờ | 6 giờ 40 phút |
| Locked rotation 24 ×2 ×2 | 96 | 3 giờ 12 phút | 32 phút |
| Toàn MVP (450+60) ×2 ×2 | 2.040 | 68 giờ | 11 giờ 20 phút |

Các hàng có phần chồng nhau, không cộng tất cả. Pilot 40 canonical dev +12 rotated của parent trong 40 ca =208 lượt ở hai seed theo plan. Sáu worker là trần kế hoạch acc1/2/3 ×2 slot, **chưa phải xác nhận capacity**; bỏ acc4. Chạy Kaggle qua orchestrator hiện có sau owner/quota/capacity check. Hai worker cần 34 giờ timed cho toàn MVP. Chưa tính queue/setup/audit/thu artifact; thu và kiểm hash theo checkpoint, không mặc định tuổi thọ session cố định.

GitHub Actions private còn khoảng 250 phút theo ước lượng người dùng, cần kiểm lại; không làm nền tảng bench chính. Không chạy solver nặng trên laptop và không tự cấp máy trong đợt chỉnh tài liệu này.

### 8.1. Metric chính và phụ

- Official: n, WA = sheet_area − n×kit_area, utilization = n×kit_area/sheet_area, cùng invalid/timeout theo harness gốc. Với input cố định, **WA/utilization và n/upper_bound đều là biến đổi rời rạc của n**; không phân biệt hai layout cùng n.
- Không suy “số bộ lẻ” từ một layout có n bộ hoàn chỉnh. Không chạy thêm tối ưu ngoài 120s để tạo metric.
- Nếu run gốc có **certificate khả thi N+1 bộ trên dải dài hơn**, có thể lưu chiều dài ngắn nhất **tìm được**, không gọi ngắn nhất tối ưu. Kiểm certificate riêng về hình/số lượng/khe/containment của dải tương ứng. Nếu dài >6000 thì không tính là nghiệm hợp lệ trên tấm đề.
- Có thể đo sau run, không tối ưu thêm: strip_span_x = max_x−min_x và bounding-box density từ output hợp lệ. Đây là **layout compactness diagnostic**, ưu tiên so khi cùng n; không đổi ranking, không là fractional kits. Nếu n=0/không có layout hoặc không định nghĩa được thì N/A.
- Thiếu metric phụ: N/A + lý do; **không làm fail một run hợp lệ hoặc nghiệm thu MVP**. Ghi cách đo/hash/certificate/timing; các trường “time to first solution” chỉ báo khi có log thật.

### 8.2. Seed/noise và quy tắc suy luận đăng ký trước

Diagnostic riêng: **40 canonical dev** đã chọn trước, root seeds **42, 314159, 271828** cho cả hai solver, 120s/3 CPU. Main locked vẫn hai seed; không tự mở rộng locked. Nếu tái dùng đúng 160 lượt canonical của pilot hai seed, seed thứ ba thêm **80 lượt =2 giờ 40 phút worker**, lý tưởng 6 worker khoảng 26 phút 40 giây; không tái dùng khi source/input/protocol khác.

- Metric chính của so sánh: paired Δn; ΔWA/utilization báo hỗ trợ theo công thức trên, không coi là bằng chứng độc lập. Với mỗi solver/ca báo mean, sample SD và range theo seed; giữ run lỗi theo scoring gốc.
- Đơn vị độc lập là family: lấy mean qua root seeds cho từng ca, rồi mean canonical trong mỗi family với trọng số family bằng nhau; rotation báo riêng và paired với parent.
- CI 95% bằng **paired hierarchical bootstrap**, 10.000 resample, bootstrap seed 20261213: lấy lại family, rồi lấy lại chỉ số root seed chung trong mỗi family, giữ nguyên cặp solver và cặp canonical/rotated. Khóa subset, metric, missingness/scoring và cách gộp trước khi chạy.
- CI trên 0 cho Δn chỉ hỗ trợ lợi thế trung bình trên **tập/protocol đã đo**; CI chạm 0 thì chưa đủ bằng chứng về hướng. Báo effect size và seed variability, không suy mỗi ca đã phân biệt được vì có ba seed.
- Không dùng quy tắc mơ hồ “chênh thuật lớn hơn chênh seed”. Chưa đặt practical-effect/noise margin cho phân loại từng ca thì chỉ báo descriptive/uncertain, không đếm A thắng/B thắng vượt nhiễu. Diagnostic chưa chạy thì ghi pending, không chặn dataset MVP.

### 8.3. Known optimum

Chỉ nơi có chứng minh cận và witness trùng đạt mới ghi optimum. Báo gap và số ca đạt optimum riêng sau 20/12; baseline tốt nhất tìm được không phải optimum. Không dùng tầng này làm thứ hạng tổng đại diện.

## 9. Sản phẩm và trạng thái

**MVP dự kiến:** manifest/split/seen ledger, provenance/license, input/status/witness, min-gap sidecar, 60 rotation variant, canary report 98, histogram và báo cáo gate; protocol/pilot/bench artifacts ghi done/pending/unsupported theo thực tế.

**Đầy đủ dự kiến:** validator/generator/gates và test, ISA metadata/models, các tầng sinh đã qualified, known-optimum proofs, SOURCES.md, DATASET_REPORT.md và VERIFICATION_REPORT.md. Không tạo file rỗng hoặc ghi “đã làm tám tầng” để hoàn tất checklist.

## 10. Nghiệm thu theo giai đoạn

### 10.1. MVP đến 17/12

1. Đúng nguồn/quota/split và giới hạn của mục 0; mọi ca được nhận có input qua spec/parser và lineage/seen-family không rò.
2. Cổng đang dùng qua ca đúng/sai và chiến dịch liên quan; báo mutation groups/score, numerical diagnostics và bất đồng còn lại. Lỗi chưa xử lý ảnh hưởng gate thì gate chưa đạt. Không yêu cầu campaign đầy đủ của các tầng chưa xây.
3. Manifest/hash/status/chứng cứ, min-gap hoặc null + lý do, histogram theo tầng và paired rotation protocol. Không loại ca UNKNOWN chỉ vì baseline thất bại.
4. Canary 98 có PASS/UNSUPPORTED/NEEDS_REVIEW cho unit/panel/seam/quantity; chưa mở rộng 3.450.
5. Protocol 120s/3 CPU/hai seed, source hash và chi phí được khóa. Báo phần đã/chưa chạy; locked, ISA đầy đủ, IRT, known-optimum và metric phụ chưa có không phải điều kiện để nghiệm thu dataset MVP.

### 10.2. Đầy đủ sau 20/12

Thêm từng tầng khi cổng tương ứng qualified; kiểm ancestry qua split/fold, reproducible hashes, giấy phép, đánh giá phân phối/hành vi và diagnostic seed theo lịch đã đăng ký. ISA/IRT chỉ nghiệm thu nếu thực sự triển khai và đủ dữ liệu theo mục 4/6; ghi hạn chế mô hình, không đòi mọi ô có thể sinh hay mọi tầng cùng thắng. Known-optimum có chứng minh riêng. Không thấy phản ví dụ trong test không phải chứng minh đúng cho mọi dữ liệu.

## 11. Quy tắc thực hiện sau khi được giao triển khai

Không sửa checker/solver, không chép nguồn thiếu LICENSE, không đổi seed/budget ngầm. Theo chỉ dẫn hiện tại, build/test/bench chạy trên Actions; máy local chỉ soạn/đồng bộ và thu file. Mỗi giai đoạn báo file đã đổi, phép kiểm đã chạy, kết quả và pending; các commit phục vụ workflow thuộc phạm vi đã được giao triển khai.
