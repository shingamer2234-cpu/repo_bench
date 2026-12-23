# Phần bổ sung: bản đồ không gian đề (Instance Space Analysis)

**Đồng bộ 13/12/2026; chỉ là thiết kế, chưa chạy ISA.** Bổ sung cho [DATASET_PLAN.md](DATASET_PLAN.md), không đổi MVP đến 17/12 và proposal 20/12. [HANDOFF_DATA_PIPELINE.md](HANDOFF_DATA_PIPELINE.md) là điều phối; histogram theo tầng là yêu cầu MVP, full ISA/IRT là phần sau 20/12.

Mục tiêu: mô tả vùng hình học được lấy mẫu, vùng có bằng chứng solver tốt/yếu, và hướng mở rộng. Không tuyên bố bản đồ phủ hết test ẩn hoặc mỗi ô trống đều tạo được đề hợp lệ.

## 1. ISA và dữ liệu cần có

ISA (Smith-Miles & Muñoz, ACM CSUR 2023) dùng bảng instance × đặc trưng và hiệu năng thuật toán. Các stage có vai trò khác nhau:

| Bước | Vai trò | Quy tắc cho dự án |
|---|---|---|
| PRELIM | Chuẩn hóa, xử lý dữ liệu, định nghĩa outcome/tốt | Fit learned preprocessing chỉ trên dev training; threshold đăng ký trước |
| SIFTED | Chọn feature có liên hệ với hiệu năng | Outcome-aware; không fit trên val/locked |
| PILOT | Chiếu feature và outcome xuống 2D | Outcome-aware; cần training panel nhất quán và dữ liệu đầy đủ theo yêu cầu thư viện |
| CLOISTER | Ước lượng boundary thực nghiệm theo mô hình | Không phải chứng minh mọi tọa độ trong biên có hình học khả thi |
| PYTHIA | Học chọn thuật toán | Fit trong training fold, transform/predict đóng băng trên heldout |
| TRACE | Footprint theo quan sát | Chỉ kết luận trong vùng có hỗ trợ; không bảo đảm mọi ca mới đều tốt |

Đây là phương pháp chuyển giao có tiền lệ trong bin packing/MIP, không phải kết quả ISA của bộ rập này đã được kiểm. Ngưỡng “trong 1% solver tốt nhất” hoặc số feature 5–8 chỉ là **ứng viên thiết kế**, chưa phải cấu hình chốt hay kết quả đã chứng minh.

### 1.1. Outcome thiếu và lịch sử khác protocol

- Pool có 1.000 BTC +1.000 Vinh nhưng chỉ một phần có kết quả từng solver. Missing giữ **NaN/ô trống + availability mask**, không gán 0, timeout, thua, hoặc nhãn bad.
- Mỗi outcome có input/source/config hash, budget/CPU/runner, root seed và seed thực truyền. Kết quả khác budget/máy/config không ghép thành một thuật toán đồng nhất; phải giữ protocol id/cột riêng hoặc chạy lại.
- Hai danh sách 40 và 100 ca từng dùng có thể trùng; kiểm union theo id/hash và family, không cộng thành đúng 140 ca độc lập.
- Training stages cần các feature/outcome còn lại đầy đủ theo hợp đồng công cụ; không suy diễn kết quả chưa chạy. Nếu dùng complete-case subset, báo quy tắc chọn, N/family, nguồn và vùng coverage mất đi. Không dùng selection này để chọn locked theo điểm.
- Exploration có thể không kèm outcome; outcome chưa quan sát loại khỏi metric hiệu năng, không coi là bad.

Theo [README pyInstanceSpace](https://github.com/andremun/pyInstanceSpace) và [metadata format](https://andremun.github.io/pyInstanceSpace/metadata-format.html), training/exploration có yêu cầu khác nhau; phải pin phiên bản và kiểm schema trước dùng, không giả định pipeline huấn luyện xử lý mọi bảng outcome thưa.

### 1.2. Fit/transform và chống leakage

Khóa split/feature schema trước thí nghiệm. Scaler, imputer, chọn feature, phép chiếu học được và algorithm selector chỉ **fit trên dev training**; cross-validation fit lại trong từng training fold. Val/locked chỉ transform/predict bằng mô hình đã đóng băng; không refit SIFTED/PILOT hoặc thay threshold bằng heldout. Mọi donor cũng phải tuân thủ split/fold.

Nếu sau này refit để nghiên cứu phiên bản mới, đánh dấu dữ liệu đã xem và tạo protocol/locked version mới; không báo đó là cùng kết quả inductive cũ.

### 1.3. Công cụ và giấy phép

Có MATLAB andremun/InstanceSpace và Python andremun/pyInstanceSpace. Tài liệu Python đã kiểm ghi cần Python 3.12; metadata/docs footer ghi **PolyForm Noncommercial License 1.0.0**, không mặc định MIT hay “không có license”. Khi triển khai phải đọc LICENSE tại revision/package định pin, xác định điều kiện dùng và môi trường riêng; chưa cài/chạy công cụ ở lần sửa này. Không tải data team lên MATILDA khi chưa được phép.

## 2. Hai loại bản đồ phải ghi nhãn riêng

**Thăm dò feature-only:** PCA hoặc projection chỉ từ đặc trưng hình học có thể vẽ pool BTC/Vinh, không cần outcome. Đây là ảnh thăm dò nguồn/phân phối, không phải ISA hiệu năng và không chứng minh footprint. Nếu fit trên toàn pool, công bố tính chất exploratory/transductive; không dùng làm bằng chứng inductive của selector. Không thay quota/split khóa theo kết quả target solver.

**ISA có hiệu năng:** sau 20/12, khi đủ panel training nhất quán, fit pipeline trên dev rồi project heldout bằng mô hình frozen. Nêu seed/config/package/source và availability. Không refit trên toàn pool để tạo ảnh đẹp rồi dùng ảnh ấy đánh giá chọn thuật trên locked.

Một bản đồ mới cần version mới. Hai điểm gần nhau trong 2D chưa chắc gần trong không gian gốc hoặc cùng độ khó; histogram/coverage đa chiều vẫn cần ở bản đầy đủ.

## 3. Đặc trưng và metric

Dùng lại features.py/bounds.py sau kiểm ý nghĩa: số loại/mảnh, diện tích kit, cận có chứng minh, convexity, elongation, rectfill, shares diện tích, cạnh ngắn/W, nv_mean/nv_max và strip types.

Ứng viên bổ sung, cần định nghĩa/test trước dùng:
- Tỉ lệ type thẳng trục **trong input**, cố ý phụ thuộc representation.
- Tỉ phần diện tích circle, tỉ số diện tích type lớn nhất/nhỏ nhất.
- **Tỉ phần diện tích thiếu so với bao lồi**: (hull_area−area)/area; đây không phải “độ sâu chỗ lõm”. Độ sâu thực hoặc circle lớn nhất trong chỗ lõm cần thuật đo riêng và uncertainty.
- Tổng placement ở cận như proxy kích thước bài; không gọi là số placement khả thi nếu chưa có witness.

Feature hình học có thể SE(2)-invariant; feature hướng và số đỉnh không bất biến với mọi phép augment. Test bất biến theo danh sách đã đăng ký, không theo câu “mọi feature đều bất biến”.

Hiệu năng chính ở fixed input: n, WA=sheet_area−n×kit_area, utilization=n×kit_area/sheet_area. **WA/utilization/n÷upper_bound vẫn là biến đổi rời rạc của n**, không cung cấp độ phân giải liên tục khi hai layout cùng n. Không tạo fractional-kits giả để cấp cho ISA/IRT. Compactness/certificate N+1 chỉ diagnostic theo handoff §8.1; thiếu thì N/A, không chặn MVP.

## 4. Việc trước 17/12

1. Inventory nguồn/seen-family/protocol có sẵn; chuẩn bị schema và histogram cho MVP 450 canonical +60 rotation variant, canary FittedGenes 98 riêng.
2. Kết quả cũ giữ missing mask/protocol id; không coi tổng số dòng là panel hoàn chỉnh. Không hứa tính hình học toàn pool “vài phút” khi chưa đo chi phí.
3. Nếu còn thời gian, vẽ feature-only PCA/bản đồ BTC/Vinh với nhãn **exploratory** và nguồn mẫu. Đây là tùy chọn, không thay histogram/nghiệm thu.
4. Chọn quota và family theo plan trước benchmark; không lấy ISA outcome-aware đã fit cả locked để chọn 450 ca.
5. Giữ pilot/main seeds và protocol 120s/3 CPU; ISA/PYTHIA/IRT chưa có thì ghi pending. Không phải xong pilot/locked là tự đủ panel để huấn luyện ISA.

## 5. Sinh để lấp vùng trống sau 20/12

Hai hướng nghiên cứu tham khảo:
- Smith-Miles & Bowly 2015: tiến hóa hướng điểm đích của không gian đặc trưng.
- Marrero và cộng sự 2025: novelty kết hợp độ phân biệt giữa solver; tốn chạy solver.

Áp dụng dự kiến:
1. Khóa embedding trước tìm kiếm; nếu embedding học từ outcome thì chỉ fit dev training. Fitness theo feature trên mô hình cố định không cần gọi solver mỗi ứng viên, nhưng tạo/kiểm hình học vẫn có chi phí.
2. Bắt đầu từ BTC/FittedGenes có quyền dùng, qua mọi gate. Toán tử thay panel/ghép kit lưu **mọi donor/parent/family**, union ancestry trước split hoặc donor cùng split **và training fold**.
3. Không đòi lấp hết ô 2D; có ô không realizable theo constraint. Báo attempted/rejected/unreachable theo bằng chứng, không sửa split/lineage để lấp quota.
4. Novelty/quality-diversity dùng proxy 10–20s chỉ để chọn dev/stress ứng viên; xác nhận 120s riêng. Không trộn tập tối ưu theo chênh điểm vào locked đại diện.
5. Witness/proven optimum có thể chuyển đúng đối xứng rồi kiểm lại; nhãn n/WA/runtime/seed/best-engine phải **bench lại** trên representation mới.

## 6. Đánh giá và giới hạn

- TRACE footprint là empirical support, không bảo đảm tốt cho mọi instance trong đường bao.
- CLOISTER là model boundary, không là định lý khả thi hình học. 2D coverage không thay đa chiều.
- Không đổi trọng số tổng điểm hay quota sau xem locked để tạo người thắng. Phân tích mới ghi exploratory và cập nhật seen ledger.
- IRT là tùy chọn sau 20/12 khi có outcome/portfolio phù hợp; không áp mô hình liên tục lên n/WA giả liên tục.
- Báo nguồn/cấu hình/cỡ mẫu/missingness/selection bias, kết quả đã/chưa làm; chưa chạy ISA trong bản sửa tài liệu này.

## Nguồn

- Smith-Miles & Muñoz, *Instance Space Analysis for Algorithm Testing: Methodology and Software Tools*, ACM CSUR 2023: https://dl.acm.org/doi/10.1145/3572895
- MATILDA: https://matilda.unimelb.edu.au/matilda/our-methodology
- Bản MATLAB: https://github.com/andremun/InstanceSpace · Bản Python: https://github.com/andremun/pyInstanceSpace · Paper Python: https://arxiv.org/pdf/2501.16646
- Luận văn ISA cho bin packing (MATILDA): https://matilda.unimelb.edu.au/matilda/matildadata/bin_packing/bin_packing.pdf
- Liu, …, Costa, *Instance space analysis for 2D bin packing mathematical models*, EJOR 2024: https://www.sciencedirect.com/science/article/pii/S0377221723009335
- López-Camacho và cộng sự, *Understanding the structure of bin packing problems through principal component analysis*, IJPE 2013: https://www.sciencedirect.com/science/article/abs/pii/S0925527313002053
- Smith-Miles & Bowly, *Generating new test instances by evolving in instance space*, Computers & OR 2015: https://research.monash.edu/en/publications/generating-new-test-instances-by-evolving-in-instance-space/
- Marrero, Segredo, León & Hart, *Synthesising Diverse and Discriminatory Sets of Instances Using Novelty Search in Combinatorial Domains*, Evolutionary Computation 2025: https://direct.mit.edu/evco/article/33/1/55/120931/Synthesising-Diverse-and-Discriminatory-Sets-of
- *Beyond the Hype: Benchmarking LLM-Evolved Heuristics for Bin Packing*, arXiv 2501.11411 (sinh đề "thắng" cho từng heuristic + ISA): https://arxiv.org/html/2501.11411v1
