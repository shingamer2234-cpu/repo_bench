# Research: kiểm chứng data, checker và các cổng (13/12/2026)

**Đây là bản research/design ở mốc trước build. MVP đã triển khai và chạy campaign theo [MVP_EXECUTION.md](MVP_EXECUTION.md).** Phạm vi/nghiệm thu theo [DATASET_PLAN.md](DATASET_PLAN.md), điều phối tại [HANDOFF_DATA_PIPELINE.md](HANDOFF_DATA_PIPELINE.md); phần mở rộng không chặn MVP và không yêu cầu đợi mốc ngày mới làm việc đã đủ phụ thuộc.

Checker có corpus kiểm trước đây, nhưng điều đó không chứng nhận các cổng dataset mới chưa được viết. Cần bổ sung có phạm vi: ca đúng/sai, quan hệ biến hình có tiền điều kiện, mutation trên bản sao, và audit số thực/đối chiếu khi đủ quyền sử dụng.

## 1. Bài học từ các lĩnh vực liên quan

| Nguồn phương pháp | Bài học | Áp dụng và giới hạn |
|---|---|---|
| Metamorphic/oracle problem, Chen 2018; Barr 2015 | Kiểm quan hệ giữa các lần chạy khi thiếu optimum | Phải ghi điều kiện biến đổi; heuristic không bắt buộc cho cùng điểm |
| Differential, McKeeman/Csmith | Nhiều hiện thực giúp tìm bất đồng | Khác schema/tolerance cũng gây bất đồng; không lấy đa số làm chân lý |
| Mutation, Papadakis 2019 | Test có bắt được lỗi có chủ đích trong code? | Tách equivalent/uncompilable/unreachable, không thổi mutation score |
| testlib/Polygon | Tách validator, generator, checker | Chỉ tách trách nhiệm wrapper mới; giữ nguyên cả parse/validate hiện có trong checker đóng băng |
| Certifying algorithms, McConnell và cộng sự 2011 | Kết quả đi cùng chứng cứ dễ kiểm | Witness chứng nhận khả thi; optimum cần thêm cận đã chứng minh |
| Shewchuk 1997; Kettner 2008 | Double có thể sai ở hình gần suy biến; exact/adaptive predicates hữu ích | Predicate hướng chính xác không bảo đảm khoảng cách chính xác; chi phí phụ thuộc phép toán/dữ liệu, không dùng một % overhead chung |
| TFDV/schema, Breck 2019 | Kiểm ràng buộc, drift từng lô | Schema/spec gate và histogram; không ép stress giống BTC |
| Leakage, Kapoor & Narayanan 2023 | Chia không sạch làm kết quả lạc quan | Family/ancestry/donor, seen ledger, split và training fold |
| Benchmark optimization, Bartz-Beielstein và cộng sự | Khóa mục tiêu, tài nguyên, thuật và cách đo | 120s, 3 CPU, protocol/source/seed; không trộn budget khác |
| Datasheets, Gebru và cộng sự | Công bố nguồn, cách tạo, cách dùng, giới hạn | Báo done/pending/unsupported và phạm vi bằng chứng |

## 2. Hợp đồng checker và numerical audit

Checker đóng băng: ../IT_Hackathon_2026_CHECKER_20261210/checker.py, SHA-256 **532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b**. Mã hiện tại: GAP=1, EPSILON=1e-6; điều kiện từ chối ở dòng 208 là **distance < GAP−EPSILON**.

- Khe 1−1e-7 có thể được chấp nhận theo hợp đồng, không phải ca bắt buộc FAIL. Phân biệt “đạt checker” và “khe vật lý ≥1 mm”.
- Kiểm dưới/đúng/trên 1−1e-6; δ=1e-5 có thể dùng để đi rõ qua margin. ±1e-7 quanh 1 mm là numerical diagnostic, không phải nhãn lý tưởng đúng/sai.
- Expected distance phải tính trên tọa độ **đã serialize** với ≤6 chữ số. Nếu khoảng cách cần nhỏ hơn bước tọa độ, dùng hình chéo phù hợp hoặc analytic construction; không ghi tọa độ sai spec.
- Ghi riêng các ca gần song song, gần thẳng hàng, circle tiếp xúc, tọa độ lớn và lượng tử hóa. Verdict khác phải phân tích cả schema/tolerance/độ chính xác.
- Oracle hữu tỉ/high precision/adaptive chỉ là công cụ audit độc lập. Với khoảng cách có căn, phải dùng biểu thức hoặc interval đủ chính xác; không gọi mọi phép đo “exact” chỉ vì tọa độ hữu tỉ.
- Không thêm fallback vào checker gốc, không nới epsilon, không thay score bằng kết quả audit. Nếu audit dùng chung GEOS thì công bố hạn chế độc lập.

Min-gap trong manifest đo từ witness serialized; có pair, hash, phương pháp và uncertainty/version ở sidecar. Không witness/<2 placement thì null + lý do, không đặt 0 giả.

## 3. Quan hệ biến hình và tiền điều kiện

### 3.1. Checker/cổng

| Phép thử | Điều kiện | Kỳ vọng |
|---|---|---|
| Toàn layout xoay/dời | Còn nằm trong tấm cố định, mọi ràng buộc khác giữ nguyên | Cùng verdict/n; xoay tùy ý vượt biên không phải invariant |
| 180° quanh tâm tấm | Biến đổi nhất quán hình/placement | Đối xứng của tấm 6000×1500 |
| Toàn input/output phản xạ | Qua trục đối xứng tấm, áp cho mọi hình | Cùng verdict; không hợp thức hóa lật riêng một mảnh |
| Xoay 90° và đổi L/W | Unit test checker tổng quát | Ngoài spec benchmark chính, không thêm vào canonical |
| Hoán vị placement/set_id/type | Mọi nhãn/tham chiếu cập nhật nhất quán | Cùng verdict/n |
| Thêm đỉnh thẳng hàng | Cả input/output tương ứng, không đỉnh kề trùng, ≤256 đỉnh | Cùng hình học/verdict; feature số đỉnh có thể thay đổi |
| Xoay hình local input góc φ | Tái tham số hóa pose và xử lý dịch đúng | Đỉnh toàn cục output có thể giữ nguyên; θ mới=θ−φ. Không xoay ngược mù quáng output toàn cục |
| Thay khe cặp đích | Vượt ngưỡng 1−1e-6 sau serialize; không lỗi khác | Chuyển verdict theo contract, không theo mọi giá trị <1 |
| Cận trên | Có chứng minh với đúng GAP/spec | Cận ≥n witness; đơn điệu khi scale chỉ test nếu công thức đã chứng minh |
| Feature/signature | Tách feature hình học và feature biểu diễn | SE(2)-invariant khi phù hợp; hướng trục, nv_mean/nv_max không mặc định bất biến trước mọi phép |
| Lật riêng một mảnh | Biết mảnh chiral, mirror không đồng dạng bằng xoay/dời | Ca negative hợp lệ; hình đối xứng có thể vẫn PASS |

Mỗi property có fixture tiền điều kiện, seed, số ca chạy/bị loại, sai số và counterexample. Không tìm thấy phản ví dụ trong campaign **không chứng minh đúng toàn cục**.

### 3.2. Solver: robustness, không phải quan hệ điểm bắt buộc

Input xoay/hoán vị có thể tương đương về optimum nhưng heuristic ra n khác nhau, như r180 từng về 0 ở nhóm xoay chéo. MVP đo 60 rotation variant paired, cùng family/split, không tăng cỡ mẫu canonical.

Có thể chuyển witness khả thi hoặc chứng minh optimum bằng phép tương đương rồi kiểm lại. **Nhãn n/WA/runtime, kết quả theo seed, best-engine/algorithm-selection phải đo lại**, không sao chép từ parent.

## 4. Ca đúng/sai và mutation

Cổng duplicate/family/feasibility/gap phải có ca mẫu đúng/sai riêng trước khi dùng lọc data. Cài lỗi vào data phải bảo đảm lỗi thật: lấn biên, mất mảnh, sai quantity, chiral mirror, khe 1−1e-5 sau serialize, ancestry vắt split. Không coi mọi mirror hoặc mọi khe <1 là FAIL.

Mutation code dự kiến 20–50 phép đổi so sánh/epsilon/điều kiện biên, chạy trên **bản sao tạm biệt lập**; checksum checker gốc phải giữ nguyên. Báo bảng:
- killed/survived cho mutant không tương đương, chạy được, tới được nhánh liên quan;
- equivalent, uncompilable, unreachable kèm lý do, loại khỏi mẫu số và báo riêng;
- chưa phân loại thì pending, không âm thầm bỏ.

Mutation score = killed / mutant đủ điều kiện ở trên. Mutant non-equivalent sống do thiếu phát hiện lỗi thì sửa test/gate liên quan trước khi nhận dữ liệu. Không yêu cầu giết mutant tương đương, không cam kết “gần hết” mà thiếu mẫu số/triage.

## 5. Mốc trước build và thứ tự đề xuất ban đầu

Các số test lịch sử dưới đây lấy từ hồ sơ trước, **không phải kiểm chạy lại trong bản research này**.

| Thành phần | Bằng chứng trước đây | Việc còn phải kiểm |
|---|---|---|
| Checker | Corpus đúng/sai và 86 test được ghi trong hồ sơ | Mutation/numerical/metamorphic campaign có phạm vi; giữ hash |
| Validator | Parser checker đã có | Wrapper/schema dataset, không bỏ kiểm input gốc |
| Generator/gates mới | Mới ở mức plan | Implement/test từng cổng trước khi dùng |
| Chứng cứ | Output/checker của các bench lịch sử | Manifest, cận/proof/status và min-gap sidecar của dataset mới |
| Solver robustness | Có benchmark seed/budget/hash trước | 60 cặp xoay MVP theo protocol mới |
| Tái lập | Yêu cầu thiết kế | Rebuild snapshot/config/seed và đối chiếu input/manifest hash |

**Đến 17/12:** inventory/giấy phép/seen-family; qualify các cổng thực sự dùng để nhận BTC+Vinh/rotation/canary; manifest/histogram/báo cáo ngắn. Inventory, staging và thăm dò canary có thể song song nhưng phải UNVALIDATED cho tới khi qua cổng. Không buộc ISA/IRT hay test mọi tầng tương lai xong mới nhận MVP.

**Sau 20/12:** mở rộng campaign và tái qualify khi thêm loại hình/toán tử/tầng; differential trên witness có đủ quyền sử dụng, dữ liệu sinh và rebuild. Chỉ chạy JS bên thứ ba khi được phép; kiểm license của validator khác trước dùng. Bất đồng phải được giải thích hoặc cách ly ca liên quan, không mặc định mọi checker độc lập với nhau.

Phép kiểm local phải giới hạn tài nguyên và báo thời gian thực tế; chưa benchmark chi phí nên không hứa “vài phút”. Solver nặng chạy Kaggle theo plan. Hiện tại chưa chạy bất kỳ bước triển khai nào.

## Nguồn

- Chen và cộng sự, *Metamorphic Testing: A Review of Challenges and Opportunities*, ACM CSUR 51(1), 2018: https://homes.cs.washington.edu/~rjust/courses/CSE503/2021_02_12-reading2.pdf
- Survey compiler testing / differential testing: https://www.software-lab.org/publications/csur2019_compiler_testing.pdf · Yang và cộng sự (Csmith): http://www-leland.stanford.edu/class/cs343/resources/finding-bugs-compilers-annotated.pdf
- Papadakis và cộng sự, *Mutation Testing Advances: An Analysis and Survey*: https://mutationtesting.uni.lu/survey.pdf · *Are Mutation Scores Correlated with Real Fault Detection?* (ICSE 2018): https://coinse.github.io/publications/pdfs/Papadakis2018hi.pdf
- Polygon/testlib: https://quangloc99.github.io/posts/polygon-codeforces-tutorial/ · Polygon advices: https://docs.google.com/document/d/e/2PACX-1vRhazTXxSdj7JEIC7dp-nOWcUFiY8bXi9lLju-k6vVMKf4IiBmweJoOAMI-ZEZxatXF08I9wMOQpMqC/pub
- McConnell, Mehlhorn, Näher, Schweitzer, *Certifying algorithms*, Computer Science Review 5(2), 2011: https://dl.acm.org/doi/10.1016/j.cosrev.2010.09.009
- Shewchuk, *Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates*, DCG 1997: https://people.eecs.berkeley.edu/~jrs/papers/robustr.pdf
- Kettner và cộng sự, *Classroom Examples of Robustness Problems in Geometric Computations*, CGTA 2008: https://dccg.upc.edu/wp-content/uploads/2020/07/DAG-classroomExamplesNonrobustness.pdf
- Breck và cộng sự, *Data Validation for Machine Learning*, MLSys 2019: https://proceedings.mlsys.org/paper_files/paper/2019/file/928f1160e52192e3e0017fb63ab65391-Paper.pdf
- Kapoor & Narayanan, *Leakage and the reproducibility crisis in machine-learning-based science*, Patterns 2023: https://www.cell.com/patterns/fulltext/S2666-3899(23)00159-9
- Bartz-Beielstein và cộng sự, *Benchmarking in Optimization: Best Practice and Open Issues*: https://arxiv.org/abs/2007.03488
- Gebru và cộng sự, *Datasheets for Datasets*, CACM 2021: https://cacm.acm.org/research/datasheets-for-datasets/
