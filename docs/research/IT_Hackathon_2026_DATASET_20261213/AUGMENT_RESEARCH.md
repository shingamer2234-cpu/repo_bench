# Research: sinh và augment đề cho bài xếp rập (13/12/2026)

**Bản research/design sau review. MVP hiện đã build BTC + stress Vinh, 60 rotation variant và canary 98; xem [MVP_EXECUTION.md](MVP_EXECUTION.md).** Những hướng GA/novelty/model sinh dưới đây vẫn là dự kiến. Đi cùng [DATASET_PLAN.md](DATASET_PLAN.md), [HANDOFF_DATA_PIPELINE.md](HANDOFF_DATA_PIPELINE.md), [ISA_ADDENDUM.md](ISA_ADDENDUM.md) và [VERIFICATION_RESEARCH.md](VERIFICATION_RESEARCH.md).

Các nguồn dưới đây gợi ý phương pháp từ MILP/TSP/knapsack/bin packing và rập tham số. Đây không phải sweep đủ để kết luận “chưa ai làm”, “đầu tiên” hoặc đã xác lập SOTA cho nesting của cuộc thi này.

## 1. Sáu họ phương pháp tham khảo

| Họ | Đại diện | Cách áp dự kiến và giới hạn |
|---|---|---|
| A. Bộ sinh theo miền | GarmentCode/GarmentCodeData; bộ sinh tham số như CP-SynC-XL | Tận dụng cấu trúc rập may. Cấu tạo có quy tắc **không tự bảo đảm** đúng spec 30 type/40 mảnh, units, seam allowance, polygon và precision của đề |
| B. Mô hình sinh học từ data | G2MILP, DIG-MILP, ACM-MILP, MILP-FBGen, MILP-StuDio | Mask-and-generate giữ một phần cấu trúc. Chưa có bằng chứng lợi ích trên rập ở đây; cần training data và bench riêng |
| C. Tiến hóa theo feature | Smith-Miles & Bowly 2015 | Đi tới điểm đích trên embedding đã khóa; không gọi solver mỗi ứng viên nếu fitness thuần feature. Kiểm hình học vẫn tốn chi phí, ô trống chưa chắc realizable |
| D. Quality-diversity | MAP-Elites cho TSP; novelty cho knapsack/bin packing | Tìm đa dạng và chênh solver; kết quả thiên lệch theo mục tiêu tìm kiếm, tách dev/stress |
| E. LLM viết bộ sinh/đối kháng | MILP-Evolve, ACEvo/EALG | Hướng tùy chọn, chưa chạy tại đây; cần license/provenance, kiểm code và diversity, không đưa thẳng vào locked |
| F. Augment đối xứng | POMO, Sym-NCO | Ý tưởng tái biểu diễn/đối xứng phải chứng minh đúng với hình chữ nhật và schema bài mình; không sao chép mọi đối xứng hình vuông |

GenBench-MILP nhấn mạnh đánh giá cả hành vi solver và ích lợi tác vụ sau, không chỉ feature similarity. Kết quả trên MILP không tự chứng minh một cách sinh tốt nhất cho rập; cần thực nghiệm riêng sau khi data/QA sẵn sàng.

## 2. Ưu tiên cho dự án

1. Tận dụng data có sẵn trước: BTC + stress Vinh cho MVP, FittedGenes **98 canary**; ưu tiên nguồn rập có provenance thay vì sinh polygon tùy ý.
2. Kiểm cổng và chia family trước augment. Trước meet dùng histogram theo tầng, không buộc full ISA.
3. Sau 20/12, mở FittedGenes 3.450 khi canary đạt, rồi mới cân nhắc GarmentCodeData/GarmentCode.
4. Tiến hóa/novelty/ML sinh chỉ là hướng thử tiếp có quota, cost, QA và dataset version riêng; chưa có kết quả chứng minh thắng.

## 3. Các tầng và thời điểm

| Tầng | Cách làm | Phạm vi |
|---|---|---|
| 1. Nguồn có sẵn | BTC + Vinh, provenance/family/manifest | MVP: 450 canonical, split 100/50/300; Vinh riêng stress |
| 2. Rập tham số | FittedGenes trước; nguồn/bộ sinh rập khác nếu cần | MVP chỉ canary 98, không benchmark; hàng loạt sau 20/12 |
| 3. Thay một phần kit | Thay panel thật cùng vai trò/cỡ, quantity hợp spec | Sau 20/12, lưu tất cả donor và ancestry, không chỉ kit nhận |
| 4. Lấp vùng feature trống | GA trên embedding frozen, kiểm lại từng đề | Sau 20/12, báo vùng không sinh được; không dùng locked outcome chọn đề |
| 5. Quality-diversity | Novelty/MAP-Elites với proxy 10–20s, kiểm 120s | Dev/stress có nhãn thiên lệch, sau 20/12 |
| 6. Đối kháng | Tìm ca solver mình yếu rồi sửa thuật | Dev và seen ledger, không vào bảng điểm đại diện |
| 7. Biến thể biểu diễn | Xoay/hoán vị/đổi vòng đỉnh/đối xứng hợp lệ | MVP chỉ 60 rotation variant; còn lại sau 20/12 |
| 8. Known optimum | Witness và cận chứng minh trùng đạt | Diagnostic riêng sau 20/12, không tổng hạng |

LLM viết thêm họ bộ sinh chỉ xét sau các tầng cơ bản đã qualified. Không ghi tầng “đã xong” khi mới có plan.

### 3.1. Nhãn có thể chuyển và nhãn phải đo lại

- Bài toán tương đương không có nghĩa heuristic bất biến. r180 từng cho 0 bộ trên input xoay chéo, nên representation là yếu tố thực nghiệm.
- Có thể chuyển **witness khả thi** qua phép tương đương đúng điều kiện rồi kiểm lại output serialized; proven optimum chỉ chuyển khi chứng minh cả hai chiều và điều kiện spec giữ nguyên.
- **Không dùng lại n/WA/runtime theo run/seed hoặc nhãn best-engine/algorithm-selection** từ canonical. Bench lại representation mới trên cùng protocol/seed, kể cả optimum lý thuyết không đổi.
- Biến thể giữ cùng family/split/fold, không tăng số family hay cỡ mẫu độc lập. Train model sau này cũng phải giữ lineage và ý nghĩa nhãn.
- MVP: 60 parent khác family, 30 BTC +30 Vinh, variant split 24/12/24; half common45°/half independent angles theo plan. Báo paired với canonical và không cộng vào 450.

### 3.2. Donor lineage cho thay panel/ghép kit

Manifest ghi parent_ids, donor_panel_ids, donor_family_ids và chuỗi phép/seed/hash. **Seed và tên file không phải family identity.**

Chọn trước một cách:
- Union mọi quan hệ ancestry/donor thành connected components **trước split**, hoặc
- Chỉ lấy donor trong cùng split **và cùng training fold** đã gán.

Không kéo panel locked vào dev/train. Một donor/family đã tune/seen làm mọi con cháu liên quan không còn unseen. Component quá lớn thì giảm ghép và báo coverage; không cắt lineage để đủ quota. Không dựng family mới chỉ theo kit nhận để che donor.

### 3.3. Cổng dùng trước khi nhận data

- Validator đúng spec/schema, giữ đường parse/validation của checker gốc.
- Generator xác định theo snapshot/config/seed; bản build tương lai phải tái lập hash.
- FEASIBLE có witness qua checker; PROVEN_ZERO có proof; còn lại UNKNOWN. Baseline fail không thành infeasible.
- Ca đúng/sai, mutation **bản sao**, metamorphic có tiền điều kiện theo VERIFICATION_RESEARCH.md; không mặc định mọi mirror sai hay mọi khe <1 bị reject.
- Gap contract là distance <1−1e-6 thì reject; audit khe vật lý ghi riêng. Xoay local input không đòi xoay ngược global output; toàn layout phải giữ containment.
- Chữ ký/ancestry/seen-family qua split/fold; metric representation có thể thay đổi.
- Differential khi đủ quyền dùng, phân xử bằng contract và đo độc lập, không majority vote.

Inventory/staging/canary exploration có thể song song nhưng UNVALIDATED; cổng chưa qualified chưa được lọc dataset final. “Không thấy counterexample” chỉ trong test campaign, không là bằng chứng đúng toàn cục.

## 4. Đánh giá đề sinh sau 20/12

- **Phân phối:** histogram theo nguồn/tầng, nearest-neighbor, coverage đa chiều. 2D map là hỗ trợ, không chứng minh mọi ô hợp lệ hay phủ đủ feature space.
- **Hành vi:** portfolio tham chiếu/config/budget đã khóa; short-budget proxy tách 120s. Không buộc mọi tầng cho cùng thứ hạng hay lọc chỉ vì solver mình thua.
- **Metric:** n/WA/utilization và n/cận ở input cố định vẫn rời rạc theo n, không gọi liên tục. Compactness hoặc certificate N+1 nếu có theo handoff §8.1; N/A không chặn MVP.
- **Noise:** dùng diagnostic 40 dev/3 root seeds và family-paired bootstrap theo handoff §8.2. Không kết luận từng ca phân biệt A/B chỉ từ ba seed.
- **Ích lợi:** giả thuyết/hyperparameter chọn ở dev kiểm trên val. Locked đã xem để thay generator/model trở thành seen; không vừa tune vừa gọi untouched.
- **ISA/IRT:** học preprocessing/feature selection/projection/selector chỉ dev training; missing outcome là NaN + mask, không 0. Complete-case panel phải công bố bias/coverage. IRT tùy chọn sau 20/12, cần dữ liệu/mô hình phù hợp.

## 5. Lịch và nghiệm thu

**Đến 17/12:** BTC + stress Vinh 450 canonical, 60 rotation variant, manifest/family/status/min-gap/histogram; FittedGenes canary 98 kiểm unit/panel/seam/quantity. Chưa sinh hàng loạt hoặc thêm scale/quantity/circle từ nguồn mới. Feature-only PCA thăm dò tùy chọn, không bắt buộc full ISA.

**Sau 20/12:** ưu tiên mở nguồn FittedGenes; rồi thí điểm từng tầng 3/4 sau khi gate tương ứng qualified và lineage rõ; tầng 5/6 cần Kaggle, full ISA/IRT/LLM theo mức cần. Không tự mở rộng ma trận bench hoặc thay thời hạn MVP.

Chỉ lấy **ý tưởng**, tự hiện thực stress sau khi được giao build: minhkoytech scripts/stress_inputs.py và dpvinh30092005 docs/data-report.md theo snapshots trong plan; không copy code/JSON không LICENSE. Cực đoan/cấu tạo lát lưới tách stress, không gọi rập đại diện.

## 6. Giới hạn và trạng thái

Chưa chạy GarmentCode, mô hình sinh, GA, MAP-Elites, ISA hay IRT trong lần chỉnh này. Chưa có chứng cứ phương pháp sinh nào thắng ổn định trên contest này. Nguồn tham khảo không thay cho giấy phép/kiểm toán/bench. Các tầng dự kiến cần báo done/pending/unsupported khi thực thi, không tuyên bố đã đủ coverage chỉ từ sơ đồ.

## Nguồn

- GarmentCode, ACM TOG 2023: https://arxiv.org/abs/2306.03642 · code: https://github.com/maria-korosteleva/GarmentCode
- G2MILP, NeurIPS 2023: https://proceedings.neurips.cc/paper_files/paper/2023/hash/5297e56ac65ba2bfa70ee9fc4818c042-Abstract-Conference.html
- GenBench-MILP: https://arxiv.org/abs/2505.24779 · MILP-StuDio: https://arxiv.org/pdf/2410.22806
- MILP-Evolve (Towards Foundation Models for MILP), ICLR 2025: https://arxiv.org/pdf/2410.08288 · https://github.com/microsoft/MILP-Evolve
- ACEvo / EALG: https://arxiv.org/pdf/2506.02594
- LLM-Based Instance Model Generation via Code Synthesis: https://dl.acm.org/doi/10.1145/3822455.3830320
- CP-SynC-XL (Formalize, Don't Optimize): https://arxiv.org/html/2605.12421v1
- Bossek & Neumann, Exploring the Feature Space of TSP Instances Using Quality Diversity: https://arxiv.org/pdf/2202.02077
- Marrero và cộng sự, Evolutionary Computation 2025: https://direct.mit.edu/evco/article/33/1/55/120931/Synthesising-Diverse-and-Discriminatory-Sets-of
- Smith-Miles & Bowly 2015: https://research.monash.edu/en/publications/generating-new-test-instances-by-evolving-in-instance-space/
- Sym-NCO, NeurIPS 2022: https://arxiv.org/abs/2205.13209
