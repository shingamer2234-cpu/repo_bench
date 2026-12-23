# Handoff cho Thành: sinh bộ test chuẩn (15/12/2026)

File này tổng hợp những gì team đã đo và nghiên cứu, liên quan tới việc sinh test, để bộ test mới vừa **đúng đề** vừa **khó đúng chỗ**. Chi tiết gốc nằm ở các link cuối file.

## 1. Luật đầu vào theo đề chính thức

Nguồn: [đề thi 02/12/2026](https://drive.google.com/file/d/1njmnKPSuhtUYkZwaulVTtCOkXdtalkSG/view), mục Giới hạn, Dữ liệu và Cam kết về dữ liệu đầu vào. Mọi test phải thỏa hết:

| Ràng buộc | Giá trị theo đề |
|---|---|
| Tấm vải | `L = 6000`, `W = 1500`, số nguyên (mm) |
| Số loại mảnh mỗi bộ | 1–30 |
| Tổng số mảnh mỗi bộ (tổng `quantity`) | **≤ 40** |
| Đa giác | 3–256 đỉnh, đa giác đơn, không lỗ, diện tích > 0, **ngược chiều kim đồng hồ** |
| Đỉnh | hai đỉnh liên tiếp không trùng; được phép thẳng hàng; tọa độ số thực **tối đa 6 chữ số thập phân** |
| Hình tròn | `radius` là **số nguyên ≥ 1**, dùng thay cho `vertices`, không có cả hai |
| `id` | chuỗi, không trùng trong file; ảnh gương là loại riêng |
| `quantity` | số nguyên dương |
| Khóa JSON | chỉ có `L`, `W`, `pieces`; mỗi mảnh chỉ có `id`, `quantity`, `vertices` hoặc `radius` |

Thêm một yêu cầu của team: mỗi test phải có **chứng nhận xếp được ít nhất 1 bộ** với khe ≥ 1,05 mm. Validator của Thành đã có phần này, nhớ giữ lại.

## 2. Bộ `Gen_test_2` hiện tại: 881/2000 hợp lệ

Chạy `python checker/validate_inputs.py <thư mục>` (script ở mục 6):

| Lỗi | Số file | Sửa |
|---|---:|---|
| Bán kính hình tròn không nguyên, ví dụ `dpv_0500` có 13.193 | **1091** | làm tròn `radius` thành số nguyên ≥ 1, rồi **chứng nhận lại** xếp được 1 bộ, vì bán kính tăng có thể làm bộ không còn vừa |
| Hơn 40 mảnh mỗi bộ (nhóm LONG_THIN_SWARM) | **28** | chặn tổng `quantity` ≤ 40 ngay trong generator |

- Cả 3222/3223 hình tròn đều có bán kính thực. Tức **mọi test có hình tròn đều sai đề**.
- Phần hợp lệ còn lại: không trùng file nào, mảnh nào cũng vừa tấm.
- Phân bố của phần hợp lệ: 3–20 loại mảnh, 5–40 mảnh mỗi bộ, tới 248 đỉnh, cận diện tích U từ 7 đến 55.
- `overfit_validator.py` cần thêm 2 kiểm tra trên. Cách chắc nhất là gọi luôn `checker/validate_inputs.py`, vì nó dùng đúng hàm parse của checker team.

## 3. Dữ liệu BTC trông như thế nào (để biết test mới khác ở đâu)

Số liệu đo trên 1000 file train của BTC:

| Đặc trưng | BTC train |
|---|---|
| Loại mảnh / bộ | 6–16, trung vị 12 |
| Mảnh / bộ | 9–40, trung vị 25 |
| Số đỉnh lớn nhất / mảnh | 52–96 |
| Hình tròn | 0 file |
| Cận diện tích U = ⌊L·W / diện tích bộ⌋ | 6–44, trung vị 21; một bộ chiếm khoảng 4,8% tấm |
| Mảnh lớn nhất | bề rộng nhỏ nhất qua mọi góc ≤ 248,6 mm |
| Mảnh 4 đỉnh | có ở 834/1000 file |

Đề có câu: "Các file đầu vào khác dùng **khác đường viền hoặc khác khoảng giá trị**". Vậy test ẩn có thể có hình tròn, tới 256 đỉnh, ít loại mảnh, U lớn hơn. Bộ của Thành phủ đúng các vùng này, cần giữ.

## 4. Những gì làm các solver yếu (đã đo, nên có trong bộ test)

| Kiểu test | Bằng chứng | Nguồn |
|---|---|---|
| **Ca nhiều bộ** (U lớn, mảnh nhỏ, tới hàng nghìn bộ) | Solver mặc định đứng ở 2343 bộ do nhảy mục tiêu lên 0,82·U rồi chỉ lùi 1 bộ mỗi lần; minh được 3140 | `docs/reports/MANY_KITS_DIAG.md` |
| **Bộ chỉ 1 loại mảnh** | Mình 84, minh 89 | `docs/reports/EDGE_VS_MINH.md` |
| **Đa giác lõm 256 đỉnh, 40 mảnh/bộ** | Minh ra 0 bộ ở 120 s (14 bộ ở 20 s) | như trên |
| **Hình tròn bán kính nguyên** (một cỡ và nhiều cỡ, trộn với mảnh lõm) | BTC train không có, nhưng đề cho phép | đề |
| **Khe sát 1 mm** (mảnh khớp nhau với khe 1,00x mm) | Sparrow đơn giản hóa và phình hình nên thấy chồng lấn giả; nén mất 10–14 s chỉ để gỡ | `results/t1c/T1C_SUMMARY.md` (nhánh `exp/parity`) |
| **Mảnh sát mép tấm** | Chạm mép là hợp lệ, nhưng engine thu dải vào sep/2 nên coi là đâm ra ngoài | `results/t1b/T1B_SUMMARY.md` (nhánh `exp/parity`) |
| **Góc không chia hết 90°** | Solver chỉ thử góc k·90° bị kém | nhóm DPV_NON_90 của Thành |
| **Mảnh dài mảnh, đỉnh thẳng hàng** | Dễ lộ lỗi thẳng hàng và lỗi số học | đề cho phép thẳng hàng |
| **Tọa độ đủ 6 chữ số thập phân** | Kiểm đọc/ghi số và sai số | đề |

Có hai kiểu **không cần sinh**: tấm khác 6000×1500 (đề cố định L, W), và mảnh không vừa tấm. Nếu muốn có ca "không xếp được bộ nào" để kiểm output rỗng, chỉ cần một vài file và đặt riêng một nhóm.

## 5. Đề xuất cách sinh để bộ test "chuẩn"

1. **Pha trộn có chủ đích**, mỗi nhóm có nhãn trong manifest. Ví dụ:
   - khoảng 40% giống BTC (đường viền rập thật, 6–16 loại, 9–40 mảnh);
   - khoảng 40% nhóm khó ở mục 4;
   - khoảng 20% biên và ứng suất.

   Không để một nhóm khó chiếm quá nửa, vì bench sẽ lệch khỏi đề.
2. **Đừng thiết kế theo chi tiết bên trong một solver cụ thể.** Bộ hiện tại đặt tên theo `lnk`/`dpv` và nhắm vào code nội bộ của từng solver. Như vậy dễ "khó giả": khó với một solver nhưng không đại diện cho test ẩn. Nên mô tả theo **đặc trưng hình học** (U, số đỉnh, hình tròn, độ lõm, số loại), rồi đo độ khó bằng nhiều solver (của Thành, của Vinh, của team mình).
3. **Mỗi file đi kèm trong `manifest.jsonl`**:
   - `id`, `class`, `seed`, tham số sinh;
   - `sha256` của input;
   - các feature: `types`, `pieces`, `max_vertices`, `circles`, `U`, `kit_area`;
   - chứng nhận khả thi: witness 1 bộ và khe nhỏ nhất của witness.
4. **Chia sẵn dev / val / locked** theo nhóm và seed. Tập locked không được dùng để chỉnh solver; team đã giữ quy trình này cho 300 ca.
5. **Cổng trước khi push:**
   - `checker/validate_inputs.py` báo 100% hợp lệ và 0 trùng;
   - witness 1 bộ qua checker gốc.

## 6. Công cụ kiểm có sẵn

`checker/validate_inputs.py` (repo này) dùng đúng hàm `parse_instance` của checker team, cộng thêm các kiểm:
- mảnh vừa tấm ở ít nhất một góc;
- diện tích bộ không lớn hơn tấm;
- tối đa 6 chữ số thập phân;
- khóa JSON lạ;
- file trùng nhau.

```bash
python checker/validate_inputs.py Gen_test_2 --csv report.csv
```

Mã thoát 0 nghĩa là sạch. Kết quả trên 1000 file BTC train: 1000/1000 hợp lệ. Trên `Gen_test_2`: 881/2000 hợp lệ.

## 7. Tài liệu đã có của team về data (đọc thêm nếu cần)

| File | Nội dung |
|---|---|
| `docs/research/IT_Hackathon_2026_DATASET_20261213/DATASET_PLAN.md` | kế hoạch bộ data, nguồn, tầng, mốc thời gian |
| `docs/research/IT_Hackathon_2026_DATASET_20261213/HANDOFF_DATA_PIPELINE.md` | kiến trúc validator / generator / checker / cổng, kèm ca đúng và sai cho từng cổng |
| `docs/research/IT_Hackathon_2026_DATASET_20261213/AUGMENT_RESEARCH.md` | 6 họ phương pháp sinh và augment: theo miền, mô hình sinh, tiến hóa theo feature, quality-diversity, LLM, đối xứng |
| `docs/research/IT_Hackathon_2026_DATASET_20261213/VERIFICATION_RESEARCH.md` | kiểm chứng data: metamorphic, differential, chứng nhận khả thi, chống rò rỉ giữa các tập |
| `bench/splits/DATASET_REPORT.md`, `bench/splits/manifest.jsonl` | bộ data MVP của team: 510 ca (300 BTC, 150 của Vinh, cộng xoay), các họ `lt_*`, chia dev/val/locked, witness khả thi |
| `checker/SPEC.md` | đặc tả checker của team |

Có thắc mắc gì thì hỏi Khánh. Bộ mới xong thì báo để team chạy bench của solver mình trên đó.
