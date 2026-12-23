# Phân tích E2E toàn kho BOLT · Các khoảng trống kỹ thuật, đột phá cấu trúc và khả năng đạt 88–89%

**Phạm vi kiểm toán:** Toàn bộ mã nguồn đóng băng HYBRID V1 (`experiments/hybrid_v1/frozen/`, `build/rust/`, `build/scripts/`), nhánh nghiên cứu `research/hybrid-v3`, lịch sử thử nghiệm (`period`, `pj`, `gf`, `jump`, `bfast`, `v2`, `contact36`, `rust_r1`, `adaptive`), và toàn bộ dữ liệu đo 300 giây trên 1.000 ca BTC (`GEOMETRY.csv`, `FRONTIER.csv`, `rows.jsonl`, `FEASIBILITY.md`, `RESEARCH.md`, `BOLT_300S_TONG_HOP.md`).

[README chính](../../../README.md) · [Báo cáo tổng hợp 300s](BOLT_300S_TONG_HOP.md) · [Kiểm tra khả thi](FEASIBILITY.md) · [Bản đồ nghiên cứu](RESEARCH.md) · [Lịch sử phát triển](../../DEVELOPMENT.md)

---

## Tóm tắt điều hành

Trên 1.000 ca BTC (3 CPU, seed 42, khe nội bộ $\ge 1{,}0001\text{ mm}$, checker gốc), mốc thực chứng cao nhất hiện tại là **HYBRID V1 kéo giãn lịch 300 giây: 19.379 bộ, độ phủ trung bình 83,6138%**, hợp lệ 1.000/1.000 (tăng +143 bộ / +0,5962 điểm % so với bản 120s `time-guard` đạt 83,0177%). Trên toàn bộ 5.100 ca (120s), BOLT đạt 111.786 bộ, phủ 72,5677%, hợp lệ 5.100/5.100.

Kiểm toán end-to-end toàn bộ mã nguồn và dữ liệu dẫn tới **ba kết luận cốt lõi**:

1. **Thực tế toán học của mốc 88–89%:** Khi gộp đồng thời hai yếu tố mà báo cáo trước xét tách rời — **lượng tử hóa số bộ nguyên** (mất ~2,55 điểm %) và **halo khe 1 mm bất khả kháng** (ăn ~2,0–2,2% diện tích tấm) — để đạt **88% / 89% độ phủ raw**, thuật toán cần đạt mật độ xếp **zero-gap (buffered) trung bình ~92,5% / ~93,5%** trên cả 1.000 ca rập lõm. Mức này cao hơn cả SOTA thế giới của Sparrow trên các benchmark rập may chuẩn ESICUP (khe 0 mm, 10–20 phút). Do đó, **85,5%–87,2%** là vùng mục tiêu có cơ sở kỹ thuật mạnh; còn **88–89%** chưa có bằng chứng khả thi và **bắt buộc phải chạy một đợt Oracle Probe (20–30 ca, 20–30 phút/ca)** để đo trần hình học thật trước khi đầu tư lớn.
2. **7 nút cổ chai lớn đang nằm sẵn trong mã đóng băng 300s:** Bản 300s chỉ nhân $2{,}5\times$ các mốc thời gian của V1 120s mà không sửa thuật toán. Nhánh 2B (thắng 287 vs 11) đang bị khóa 4–8 góc rời rạc suốt 169,5 giây dựng ô, suy biến `runs = workers // 2 = 1` thành 1 cỡ ô / 1 seed duy nhất, hủy kho đa dạng ô, hardcode góc `0°` cho ô đầu, và **không bao giờ chuyển dải `n+1` sang bộ nén giải tích Rust (`pace_kernel.py`)**. Đồng thời, `pace_kernel.py` + `kernel.rs` ép co affine 1 nhát ở bước 0 (làm tỉ lệ cứu rơi từ 88% ở 0–0,5% xuống 0% ở >1%), dính lỗi gradient bằng 0 khi mảnh nhỏ bị nuốt trọn, dùng đệm đỉnh tới 1,050 mm, và chạy $O(n^2)$ tranh nhau trên 1 lõi. Trong khi đó, 2A đốt 290 CPU-giây/ca (33% tổng compute) chỉ để đóng góp thêm **11 bộ (+0,0414 điểm %)** trên BTC.
3. **4 đột phá cấu trúc còn thiếu để vượt trần 85%:** Muốn kéo mật độ dải nội bộ từ **84,96% raw (~86,8% zero-gap)** lên **89–91%+ raw**, không thể chỉ tinh chỉnh ô nguyên bộ vách phẳng. Cần triển khai theo thứ tự: (1) Vá 2B + cầu nối **Homotopy L-BFGS-B**, (2) **Coarse-to-Fine toàn tấm có hấp thụ tràn** cho nhóm $n \le 20$, (3) **Dải đồng loại / nhóm tương thích khổ $W = 1.500\text{ mm}$ + Column Generation ILP** cho nhóm nhiều bản sao, và (4) **Biên tuần hoàn `p1`/`p2` thực sự trong engine** kết hợp **Bottleneck Window LNS**.

### Quy ước mức độ bằng chứng trong tài liệu này

| Nhãn | Ý nghĩa |
|---|---|
| **[Đã đo]** | Số liệu trực tiếp từ solver, checker, `rows.jsonl`, `GEOMETRY.csv`, `FRONTIER.csv` đã lưu trong kho. |
| **[Tính lại]** | Phép tính toán học/hình học rút ra từ dữ liệu đã đo, không phải lượt chạy solver mới. |
| **[Mã nguồn]** | Quan sát xác minh trực tiếp theo dòng mã trong `experiments/hybrid_v1/frozen/`, `build/`, hoặc nhánh `research/hybrid-v3`. |
| **[Cận có điều kiện]** | Trần trên lạc quan theo diện tích dưới một giả thiết cụ thể; không khẳng định xếp hình học đạt được. |
| **[Đề xuất chưa đo]** | Kiến trúc hoặc thuật toán đề xuất cho vòng tới; mọi khoảng điểm dự kiến chỉ là định hướng ưu tiên, không cộng vào thành tích hiện tại. |

---

## 1. Giải phẫu toán học và hình học của khoảng cách tới 85% – 88% – 89%

### 1.1. Điểm mù khi gộp đồng thời lượng tử hóa bộ nguyên và halo khe 1 mm

[FEASIBILITY.md](FEASIBILITY.md) đã tính hai đại lượng quan trọng nhưng đặt ở hai mục tách biệt:
- **Lượng tử hóa số bộ nguyên** ([FEASIBILITY.md §1](FEASIBILITY.md), [ceilings.py](ceilings.py)): Trên 1.000 ca BTC, độ phủ hiện tại là $83{,}6138\%$ và kịch bản mỗi ca tăng đúng 1 bộ là $88{,}7546\%$, suy ra diện tích trung bình một bộ là $\bar{w} = 5{,}1408\%$ diện tích tấm **[Đã đo / Tính lại]**. Vì chỉ đếm bộ nguyên, hàm $\lfloor t / w_i \rfloor \cdot w_i$ làm hao hụt trung bình xấp xỉ $\frac{1}{2}\bar{w} \approx 2{,}55\text{ điểm \%}$:
  - Trần 90% raw trên mọi ca $\Rightarrow$ trung bình tối đa chỉ đạt **87,417%** (mất 2,583 pp).
  - Trần 91% raw $\Rightarrow$ **88,460%** (mất 2,540 pp).
  - Trần 92% raw $\Rightarrow$ **89,459%** (mất 2,541 pp).
  - Theo [FEASIBILITY.md §4](FEASIBILITY.md), nếu mọi ca đều đạt cùng một mật độ dải khả dụng $D_{\text{raw}}$ (tận dụng hết 6.000 mm, không thừa hai đầu), để đạt trung bình **85% / 88% / 89%**, cần $D_{\text{raw}}$ lần lượt là **87,44% / 90,63% / 91,49%** **[Tính lại]**.
- **Halo khe 1 mm bất khả kháng** ([GEOMETRY.csv](GEOMETRY.csv), [geometry_audit.py](geometry_audit.py)): Khi nới mỗi đa giác ra ngoài $0{,}5\text{ mm}$ (một nửa khe bắt buộc 1 mm), diện tích bộ tăng từ $A_{\text{kit}}$ lên `expanded_kit`. Kiểm tra trực tiếp các dòng trong `GEOMETRY.csv` cho thấy tỉ số `expanded_kit / orig_kit` nằm trong khoảng **1,016 đến 1,028** (tức khe 1 mm ăn thêm **~1,7%–2,8%** so với diện tích đa giác, tương đương **~1,9%–2,2% tổng diện tích tấm vải** ở mức phủ ~88–90%). Cận diện tích sau khi nới 0,5 mm và làm tròn xuống bộ nguyên chỉ còn **95,89%** **[Tính lại]**.

Khi **gộp đồng thời hai yếu tố trên**, mật độ xếp hình học thực sự (tương đương bài toán **khe 0 mm** trên đa giác đã nới 0,5 mm trong tấm $6.001 \times 1.501\text{ mm}$) cần đạt là:

| Mục tiêu độ phủ TB (Raw) | Thiếu so với V1-300s (83,61%) | Mật độ dải Raw đều cần đạt | Hao hụt halo khe 1 mm (ước tính) | **Mật độ Zero-Gap (Buffered) tương đương** | Đối chiếu thực tế (SOTA ESICUP khe 0 mm) |
|---|---:|---:|---:|---:|---|
| **Mốc hiện tại (V1-300s)** | 0,00 pp | 84,96% *(đã đo)* | ~1,85 pp | **~86,8%** | Thấp hơn trần Sparrow trên rập sạch (~89–91%) |
| **85,0%** | +1,39 pp | 87,44% | ~1,90 pp | **~89,3%** | Nằm trong vùng đạt được của Sparrow/nesting tốt |
| **86,5%** | +2,89 pp | ~89,0% | ~1,95 pp | **~91,0%** | Chạm ngưỡng SOTA Sparrow 20 phút (Trousers/Shirts) |
| **88,0%** | +4,39 pp | 90,63% | ~2,00 pp | **~92,6%** | Vượt SOTA Sparrow thông thường trên rập lõm tổng quát |
| **89,0%** | +5,39 pp | 91,49% | ~2,05 pp | **~93,5%** | Cực kỳ gần hoặc vượt trần hình học ở nhiều ca lõm |

**Hệ quả quan trọng:**
- Nếu mọi ca chỉ tăng tối đa 1 bộ, trung bình toàn tập đạt tối đa **88,7546%** — tức **không thể chạm 89% nếu không tăng $\ge 2$ bộ ở nhiều ca** **[Tính lại]**.
- Ngay ở kịch bản rất lạc quan (không ca nào vượt 93% raw), để đạt 88% cần ít nhất **68 ca vượt 90% raw** (hiện V1-300s chỉ có **2 ca**: `set_000295` 90,87% và `set_000409` 90,19%); để đạt 89% cần ít nhất **253 ca vượt 90% raw** và **103 ca tăng $\ge 2$ bộ** **[Cận có điều kiện, FEASIBILITY.md §1]**.

### 1.2. Bản đồ dư địa từ hình học BTC1000

Tổng hợp các chỉ số đo trực tiếp từ [GEOMETRY.csv](GEOMETRY.csv), [FRONTIER.csv](FRONTIER.csv) và [BOLT_300S_TONG_HOP.md](BOLT_300S_TONG_HOP.md):

1. **Vải trống nằm trong ruột dải, không nằm ở hai đầu:** Trung bình 83,61% là mảnh, **1,59%** là khoảng trống hai đầu, và **14,79%** (chiếm **90,27%** tổng diện tích trống) nằm bên trong dải **[Đã đo]**. Chỉ **3/1.000** ca có đủ diện tích ở hai đầu cho 1 bộ mới; **724/1.000** ca bị chứng minh hình học (bằng đĩa nội tiếp cực đại, bỏ qua cả khe 1 mm) là không thể chèn thêm bộ nếu khóa cứng các mảnh cũ **[Tính lại]**. Mọi chiến lược chỉ vá đuôi hoặc chỉ chèn lỗ mà giữ nguyên bố cục cũ chắc chắn chạm trần dưới 84–86%.
2. **Hai phân khúc mục tiêu có bản chất đối lập:**
   - **Nhóm ít bộ ($\le 15$ bộ — 374 ca, trong đó $\le 10$ bộ có 125 ca):** Độ phủ thấp nhất (**80,52%** và **82,46%**) nhưng giá trị mỗi bộ thêm cực lớn (**+9,55 pp** và **+6,43 pp** cho riêng ca đó). Có **325/374** ca chỉ có $\le 450$ mảnh ở mục tiêu $n+1$ — hoàn toàn nằm trong tầm xử lý toàn tấm không cần chia nhiều ô nếu rút bớt mảnh nhỏ.
   - **Nhóm nhiều bộ (21–30 bộ: 274 ca; $\ge 31$ bộ: 116 ca):** Mật độ nội dải đã 85,37%–86,38%, nhưng có **173 ca** chỉ cần độ phủ $\le 88\%$ là thêm được bộ (riêng nhóm 21–30 có 132 ca). Ở đây số bản sao mỗi loại mảnh rất lớn (thường 20–128 bản sao giống hệt nhau) — cực kỳ thuận lợi cho **xếp dải đồng loại / biên tuần hoàn**.
3. **Cấu trúc đa tỉ lệ cực rõ nét trên BTC:** **978/1.000** ca có tỉ lệ diện tích mảnh lớn nhất / nhỏ nhất $\ge 20\times$. Các mảnh dưới **2%** diện tích bộ chiếm **49,22% số mảnh** nhưng chỉ chiếm **7,59% diện tích**; dưới **3%** chiếm **56,69% số mảnh** nhưng chỉ **12,40% diện tích** **[Tính lại]**.
4. **Độ lõm giải thích 2,1–2,7 điểm % chênh lệch mật độ:** Xuyên suốt cả 5 nhóm số bộ, nhóm 25% lõm nhất có mật độ nội dải thấp hơn nhóm 25% ít lõm nhất từ **2,12 đến 2,74 điểm %** **[Đã đo]**.
5. **Trường hợp điển hình [`set_000000.json`](../../../bench/data/btc/set_000000.json):** Một bộ gồm 12 mảnh thuộc 6 loại:
   - `piece1` (qty 2): thân ống quần thuôn $496 \times 148\text{ mm}$, hai cạnh dài vát nghiêng nhẹ.
   - `piece4` (qty 4): mảnh cong/tay $177 \times 235\text{ mm}$.
   - `piece2` (qty 1): mảnh thân $244 \times 90\text{ mm}$.
   - `piece0` (qty 2, $43 \times 45\text{ mm}$), `piece3` (qty 1, $69 \times 18\text{ mm}$), `piece5` (qty 2, $27 \times 43\text{ mm}$): 5 mảnh nhỏ chiếm 42% số mảnh nhưng rất nhỏ diện tích.
   - Ở mục tiêu $n = 32$ bộ (cần 89,22%, hiện V1-300s đạt 31 bộ = 86,43%), trên tấm có tới **64 bản sao `piece1`** và **128 bản sao `piece4`**. Nếu xếp `piece1` thành dải thuần xoay 0°/180° lồng đầu-đuôi ngang khổ $W = 1.500\text{ mm}$, chiều cao hiệu dụng mỗi hàng chỉ khoảng ~130–135 mm $\Rightarrow$ vừa khít **11 hàng** ngang khổ 1.500 mm (lãng phí biên dọc < 2%), thay vì nhét chung 2 `piece1` + 4 `piece4` vào một ô 1–2 bộ nhỏ hẹp.

---

## 2. Kiểm toán E2E mã nguồn hiện tại: 7 khoảng trống kỹ thuật đang lãng phí 300 giây

### 2.1. Luồng thực thi hiện tại của HYBRID V1 (bản 300s)

```mermaid
flowchart LR
    IN["Input JSON (L=6000, W=1500)"] --> CMP["compare.py (3 CPU, V1 gốc kéo 2.5x)"]
    CMP -->|"1 CPU (982/1000 ca)"| A1["2A · parity_i1.py (C1 tuần tự k=1..4, 150s)"]
    A1 --> A2["2A · C2 profile (pad 0.525mm) + last_c2"]
    A2 --> A3["2A · world2 (hard-cap 22-23s!)"]
    A3 --> A4["2A · multi.py (3 luồng tranh 1 lõi!) -> pace_kernel.py"]
    A4 --> A5["2A · tail.py + extend.py"]
    CMP -->|"2 CPU (982/1000 ca)"| B1["2B · hv_tile.py (known_count=0!)"]
    B1 --> B2["tile_layout.py: runs=2//2=1 -> 1 cỡ k, seed 501, 169.5s"]
    B2 --> B3["aligned_orientations (chỉ 4-8 góc!) + library[k] giữ 1 ô"]
    B3 --> B4["Chain.build (ô đầu cố định 0°, tham lam)"]
    B4 --> B5["run_squeeze (cắt 2 nửa tách rời, expl=1s, reach<=2%)"]
    A5 --> PICK["Chấm lặp 3 lần -> chọn max(n)"]
    B5 --> PICK
```

Đóng góp thực đo trong lượt 300s ([BOLT_300S_TONG_HOP.md §4.1](BOLT_300S_TONG_HOP.md)): **2B đạt 19.368 bộ (83,5724%, thắng riêng 287 ca)**, **2A đạt 19.086 bộ (82,3886%, thắng riêng 11 ca)**, hòa 702 ca. Tức 2A tiêu tốn 1/3 tổng tài nguyên CPU nhưng chỉ thêm **+0,0414 điểm %** trên BTC, còn bản thân 2B lại bị trói bởi nhiều nút cổ chai trong code gốc vốn thiết kế cho 4 vCPU và 120s.

### 2.2. Bảng tổng hợp 7 Gap kỹ thuật xác minh trực tiếp từ mã nguồn

| # | Vị trí mã nguồn | Vấn đề xác minh trực tiếp **[Mã nguồn]** | Tác động thực tế | Hướng khắc phục trực tiếp |
|---|---|---|---|---|
| **G1** | [`tile_layout.py`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py) (`_solve_one`), [`sparrow_layout.py`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/sparrow_layout.py) (`aligned_orientations`) | Toàn bộ pha dựng ô của 2B (chiếm 60% = 169,5s) khóa mọi đa giác vào **4 hoặc 8 góc rời rạc** (`0/90/180/270°` + góc min-rotated-rect). Không bao giờ chạy xoay liên tục trên ô, cũng không lấy góc các cạnh dài xiên của rập. | Các mảnh rập vát cạnh/cong không thể nghiêng $\pm 5^\circ\text{–}20^\circ$ để áp khít biên trong lúc dựng ô; tới khi `run_squeeze` mở xoay liên tục thì chỉ có `exploration_time=1s` nên bị khóa topology cũ. | Dựng ô **2 pha**: Pha 1 rời rạc (thêm góc 2–3 cạnh dài nhất mỗi mảnh) hội tụ nhanh $\rightarrow$ Pha 2 warm-start chính ô đó với **xoay liên tục (`orientations=None`, `poly_simpl_tolerance=None`)**. |
| **G2** | [`tile_layout.py#L283`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py#L283) và đoạn khởi tạo cuối `search_tiles` | `runs = max(1, min(3, workers // 2))` trả về **`1`** khi `workers = 2` (982/1.000 ca BTC). Sau đó `span * 0.6` dồn trọn **169,5 giây** vào **1 cỡ `k` duy nhất** (`round(56/per_set)`) và **1 seed duy nhất (`501`)**. | Trái ngược ngay với docstring dòng 161 của chính tệp (*"mật độ Sparrow dao động ~1%, nhiều lượt ít luồng tốt hơn 1 lượt nhiều luồng"*). Gây ra hồi quy `set_000242` (11 $\to$ 10 bộ) khi tăng từ 120s lên 300s và bỏ lỡ các cỡ `k` là ước số của $n+1$ hoặc cỡ ô lớn hơn (80–120 mảnh). | Bỏ chia `// 2`: chạy **2 tiến trình 1 lõi độc lập** theo lịch anytime nhiều nấc (vd. 30s + 60s + 80s), thử nhiều `k` (gồm ước số của $n_{\text{est}}+1$ và cỡ 70–110 mảnh) + đa seed, giữ cả ô cũ làm mốc không hồi quy. |
| **G3** | [`tile_layout.py#L311`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py#L311) (`offer`), `Chain.build`, `_plans` | (a) `library[k]` ghi đè, chỉ giữ 1 ô có `extent` nhỏ nhất; (b) chọn `main` theo mật độ hộp bao thay vì bước lặp thực `pitch`; (c) `Chain.build` **hardcode `variants = [0]`** cho ô đầu (không bao giờ thử xoay 180° ô đầu); (d) `_plans` chỉ ghép `[main]*reps + (<=2 ô phụ cuối)` theo lối tham lam. | Ô ngắn hơn 10 mm nhưng mép phẳng có thể cho chuỗi 6 ô dài hơn ô mép răng cưa tới 100+ mm. Mất hoàn toàn các chuỗi xen kẽ 2–3 mẫu ô có biên bù nhau. | Giữ **top 3–5 ô có biên khác nhau cho mỗi `k`** (lọc trùng bằng khoảng cách profile L1 như `gap_b.py`), chọn `main` theo bước lặp thực + đầu cuối, thay `Chain.build` bằng **DP chính xác theo `(số bộ, ô cuối, góc 0/180°)`** trên mọi ô đầu. |
| **G4** | [`hv_tile.py`](../../../experiments/hybrid_v1/frozen/hv_tile.py), [`tile_layout.py`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py) (`_split`, `_Group.step`, `run_squeeze`) | (a) `hv_tile.py` gọi `search_tiles` không truyền `known_count` (mặc định `0`); (b) **2B không bao giờ gửi dải `n+1` sang bộ nén giải tích `pace_kernel.py` (`libfast.so`)**, dù `bfast` chứng minh `M` cứu gấp 9× Sparrow C3 (71 vs 8 bộ); (c) `run_squeeze` cắt dải thành **2 nửa cố định không bao giờ giải phóng mối nối giữa**, đặt `exploration_time=1s`, khóa `SQUEEZE_REACH=1.02`, và bỏ cuộc sớm bằng ngoại suy tuyến tính sau vòng 12s đầu. | Toàn bộ 287 ca mà 2B có dải `n+1` tốt hơn 2A không hề được hưởng lợi từ bộ nén L-BFGS-B giải tích, đồng thời dải dư 2,01%–4,5% của 2B bị bỏ qua hoàn toàn. | Thiết lập **Shared Bus** trao đổi `best_valid` và top 3 dải `n+1` từ cả hai nhánh; đưa thẳng dải `n+1` tốt nhất của 2B vào bộ nén giải tích nâng cấp + nén toàn dải/cửa sổ trượt xuyên mối nối. |
| **G5** | [`pace_kernel.py#L60-L95`](../../../experiments/hybrid_v1/frozen/pace_kernel.py#L60-L95), [`kernel.rs#L47-L62`](../../../experiments/m1/native/kernel.rs#L47-L62), [`multi.py#L33-L48`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/multi.py#L33-L48) | (a) `state[:, 0] *= min(1., L / extent)` ép co đột ngột toàn dải về `L` ở bước 0 $\Rightarrow$ gây chồng sâu khi dư $>1\%$; (b) `kernel.rs` tối ưu diện tích giao tuyến tính nên **gradient bằng 0 khi mảnh nhỏ bị nuốt lọt trong mảnh lớn** (được chính unit test `concave_containment` xác nhận); (c) `clearance=1.03, resolution=4` tạo `buffer_radius=0.5251 mm` (**1,050 mm** tại đỉnh); (d) `kernel.rs` duyệt $O(n^2)$ không có spatial pruning; (e) `multi.py` luôn mở 3 luồng dù 2A chỉ có 1 CPU. | Giải thích trực tiếp vì sao trong `bfast/SUMMARY.md`, tỉ lệ cứu của `M` rơi từ **88% (0–0,5%) $\to$ 37% (0,5–1%) $\to$ 0% (1–1,5%) $\to$ 2% (1,5–2%)**, bỏ lỡ phần lớn vùng dư 1–4% (295 ca = +1,41 pp trong `FRONTIER.csv`). | (1) Co dần **Homotopy** từng nấc 0,3–0,5% chiều dài; (2) thêm lực đẩy tâm trơn khi phát hiện bao chứa hoàn toàn; (3) đổi `clearance=1.004, resolution=6` (`buffer_radius=0.5063 mm`, giảm dư đệm 6×); (4) thêm **sweep-and-prune theo `bb[0]`** trong `kernel.rs` (tăng tốc 3–6×); (5) khớp số luồng với affinity thực. |
| **G6** | [`parity_i1.py#L2077`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/parity_i1.py#L2077), [`world2.py#L44`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/world2.py#L44), [`parity.py`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/parity.py) | Trên 982/1.000 ca BTC, 2A nhận 1 CPU, chạy `c1_mode="A"` tuần tự `k=1..4` (`max_pieces=96`, đốt 37,5s cho `k=1`), hard-cap `world2` ở **22–23 giây** dù budget 300s, tắt toàn bộ `gap_{b,e,t,l}`, và dùng `PROFILE_PAD_MM=0.525` (~1,05 mm khe ghép). | Đốt 290 CPU-giây/ca để làm lặp lại đúng mô hình Sparrow khối vách phẳng mà 2B đã làm tốt hơn, chỉ thêm 11/19.379 bộ (+0,0414 pp) trên BTC. | Trên rập BTC, giải phóng lõi 3 này để chạy **mô hình trực giao** (Coarse-to-Fine toàn tấm hoặc Dải đồng loại + ILP). Giữ nguyên nhánh chuyên biệt 2A + `nfpblf` cho các họ NestBench (đĩa, khung U, nhiều đỉnh, `W > L`). |
| **G7** | [`compare.py`](../../../experiments/hybrid_v1/frozen/compare.py), [`time_guard.py`](../../../experiments/hybrid_v1/time_guard.py), nhánh [`research/hybrid-v3`](../../../experiments/hybrid_v1/README.md) | Bản 300s dùng driver V1 gốc: đồng hồ bắt đầu sau import, tự ghi đè file mã nguồn lúc chạy, chấm checker+margin lặp lại 3 lần sau hạn join, không có chấm nền `TileGrader`. Ngoài ra, `WHY_DIFFERENT.md` cho thấy cắt cứng thời gian ở `time-guard` làm mất nhánh `tail`/`extend` (mất 6 bộ ở `lt_nhieu_loai_064`). | Rủi ro quá giờ ở sơ đồ 2.000–3.000 mảnh khi đổi máy chấm, hoặc mất điểm oan ở bước xử lý cuối. | Hợp nhất khung điều phối sạch từ nhánh `research/hybrid-v3` (`bolt.py`, đồng hồ `T0` từ tạo tiến trình, `TileGrader` nền, không chấm lặp file đã xác thực, không tự sửa mã lúc chạy). |

---

## 3. Bài học từ lịch sử thất bại — Ranh giới giữa "đã thử và thua" với "đột phá thực sự"

Kho đã lưu rất đầy đủ các thử nghiệm dừng lại. Bất kỳ ý tưởng nào cho vòng chung kết đều phải chứng minh được **nó khác về bản chất** so với những thất bại sau:

| Thử nghiệm cũ | Kết quả đã đo **[Đã đo]** | Nguyên nhân gốc rễ | Điều kiện bắt buộc cho hướng mới |
|---|---|---|---|
| **5C** (khối lớn, nén lâu) | VAL49 +45, nhưng BTC790 **−73 bộ** | Đổi lịch làm mất nghiệm baseline/control cũ trước khi kịp tạo nghiệm tốt hơn | Mọi pha mới phải chạy song song hoặc sau khi đã ghi atomic nghiệm V1/2B nền (anytime). |
| **period A** / **jump P, PF, PFE** | `period A`: **0/373** nhận; `PFE`: +8 bộ trên 468 lượt (chỉ ở vùng dư $\le 1\%$, rút TB 4,6 mm) | Xuất phát từ khối W vốn đã bị ép phẳng 2 vách, khóa ruột & góc, chỉ dịch tối đa 16 mảnh biên | Biên tuần hoàn phải đặt **ngay lúc tối ưu toàn ô** (cả vị trí, góc và chu kỳ $P$ cùng tự do), không phải hậu xử lý mép khối cũ. |
| **gf G / F / L** | G −5, F −8, L −10 trên 160 × 3 (120s) | Chạy sau khi C1+C2 đã tốn 75s (chỉ còn 42s); G xếp toàn bộ 400–600 mảnh không tách tỉ lệ; F tối ưu bằng SciPy chậm không có sức mạnh GLS; L phá sửa ngẫu nhiên 10.034 lần nhưng không dùng bộ nén liên tục | Toàn tấm chỉ chạy trên **bộ khung lớn đã rút mảnh nhỏ gọn** (giảm ~50% số mảnh); LNS phải nhắm đúng **vùng có `loss` cao nhất** từ `kernel.rs` rồi nối liền bằng Homotopy L-BFGS-B. |
| **V2** (kho khối chung + DP) | Mini310 +10 (CI chứa 0), Hard72 −57 (1 timeout) | Trộn hai nguồn khối nguyên bộ vẫn chịu thuế vách phẳng; tiến trình riêng chạy trễ gây quá giờ | Kho đa dạng phải đi kèm **ô xoay liên tục / dải không nguyên bộ / biên tuần hoàn**, và mọi ứng viên đi qua 1 đồng hồ + `TileGrader` duy nhất. |
| **Contact36** & **`cavity.py`** | Contact36: 36 × 3 **−15 bộ** (0/157 dựng xong trên `LNK_82PCT`, 12/131 trên `DPV_POLYLABEL`) | `Contact36` tự dựng tham lam bằng Python (thay thế hoàn toàn bước khám phá của Sparrow) và thất bại nhị phân nếu thiếu 1 mảnh; `cavity.py` khóa cứng toàn bộ mảnh lớn cũ | **Không thay thế Sparrow bằng dựng tham lam.** Dùng chính Sparrow xếp bộ khung lớn, chèn mảnh nhỏ vào hốc + cho phép phần dư tràn đuôi rồi **mở khóa toàn bộ $n+1$ bộ để nén chung**. |
| **Rust R1** (cửa sổ + định tuyến) | LOSS260 +112, nhưng GUARD64 **−27 bộ** | Tăng CPU nhánh chính từ 1 lên 2 làm yếu nhánh ô 2B trên các ca 2B vốn mạnh (8/9 ca tụt $\ge 2$ bộ là do mất nghiệm ô) | Không lấy bớt tài nguyên của nhánh 2B khi chưa chứng minh không làm sụt nhóm ca 2B đang thắng. |

---

## 4. Phản biện kế hoạch README §10 và 4 Đột phá cấu trúc để tiến xa nhất có thể

README §10 đề xuất 4 trụ cột (`A` tách mảnh lớn/nhỏ có phạt dung lượng hốc, `B` đổi 1–3 mảnh giữa hai ô bù số lượng, `C` dùng chung dải ứng viên + đổi cụm khi kẹt, `D` chia lại CPU theo tiến độ). Kiểm toán mã nguồn cho thấy cần **nâng cấp trực tiếp cả 4 trụ cột** để tháo đúng các nút cổ chai thật:

### Đột phá 1 · Nâng cấp 2B + Cầu nối Homotopy L-BFGS-B (Nền tảng bắt buộc — ROI cao nhất)
1. **Dựng ô 2 pha trong 2B:**
   - Thêm góc theo 2–3 cạnh dài nhất của từng mảnh vào tập góc rời rạc ở Pha 1 (70% thời gian ô).
   - Warm-start Pha 2 (30% thời gian ô) bằng chính `spyrrow` với **xoay liên tục** (`orientations=None`, `poly_simpl_tolerance=None`, `exploration_time` nhỏ + `compression_time` lớn) để các cạnh xiên tự ăn khớp ngay trên ô.
2. **Sửa `runs` và kho đa dạng + DP chính xác:**
   - Khi 2B có 2 lõi, chạy **2 worker 1 lõi song song** theo lịch anytime (vd. đợt 1: 35s cho 2 cỡ `k` quanh ước số của $n_{\text{est}}+1$; đợt 2: 55s cho cỡ lớn 70–110 mảnh & seed mới; đợt 3: ô phụ + làm mịn). Không dồn 169,5s vào 1 lần gọi.
   - Lưu **top 3–5 ô đa dạng biên** cho mỗi `k` (khử trùng bằng khoảng cách profile biên như `gap_b.py`).
   - Thay `Chain.build` bằng **DP đầy đủ theo `(số bộ, ô cuối, góc 0/180°)`**, thử cả `variant = 0` và `variant = 1` ở vị trí đầu tiên, và đánh giá `main` bằng chiều dài thực cho đủ $n+1$ trên tấm 6.000 mm.
3. **Nâng cấp `kernel.rs` + `pace_kernel.py` và nối thẳng vào dải `n+1` của 2B:**
   - **Sweep-and-prune** theo `bb[0]` trong [kernel.rs](../../../experiments/m1/native/kernel.rs) (sắp xếp theo `bb[0]`, dừng vòng trong khi `b.bb[0] >= a.bb[2]`): giảm chi phí tính gradient 3–6× trên 400–800 mảnh.
   - **Chống nuốt trọn (anti-containment):** khi phát hiện diện tích giao xấp xỉ $\min(\text{area}_A, \text{area}_B)$ (mảnh nhỏ nằm lọt trong mảnh lớn), cộng thêm lực đẩy theo vector nối tâm $(c_A - c_B)$ để phá điểm dừng gradient $= 0$.
   - **Giảm phình đệm hình học:** hạ `clearance` từ `1.03` (`resolution=4`, đỉnh `1,050 mm`) xuống `1.004` (`resolution=6`, đỉnh `1,012 mm`, vẫn vượt xa ngưỡng an toàn `1,0001 mm`).
   - **Homotopy Continuation:** thay vì ép `state[:, 0] *= L / extent` trong 1 nhát, co dần $L_{\text{curr}}$ theo từng nấc `0,35%` (`6180 → 6158 → 6136 → ... → 6000`), giải L-BFGS-B về `penalty < 1e-6` ở mỗi nấc. Mở rộng khả năng cứu từ vùng $\le 1\%$ lên **$\le 2{,}5\text{–}3{,}0\%$**, áp dụng trực tiếp trên dải `n+1` tốt nhất từ **cả 2B lẫn 2A**.

### Đột phá 2 · Sửa README §10A thành **Coarse-to-Fine toàn tấm có hấp thụ tràn**
- **Vấn đề của thiết kế cũ trong README §10A:** Phạt dung lượng hốc trong vòng lặp xếp mảnh lớn đòi hỏi viết lại bộ đánh giá bên trong `jagua-rs`; còn chèn cứng mảnh nhỏ vào bộ khung cố định sẽ lặp lại bẫy "thiếu đúng 1 mảnh cuối" của Contact36.
- **Thiết kế 3 bước thực thi được ngay trên Sparrow + `kernel.rs` (ưu tiên cho 374 ca $n \le 15$ và các ca có mảnh lớn ở $n+1 \le 260$):**
  1. **Phân lớp mảnh nhỏ gọn (Compact Guests):** Rút tạm các mảnh có diện tích $< 2{,}5\%$ diện tích bộ **VÀ** tỉ lệ khung bao $\max(w, h)/\min(w, h) < 3{,}5$. Giữ toàn bộ mảnh lớn và mảnh dài/mảnh (slivers) trong bộ khung chính. Ở ca 450 mảnh, bộ khung chỉ còn ~200–230 mảnh.
  2. **Xếp bộ khung toàn tấm (Zero-Seam Skeleton):** Chạy Sparrow trực tiếp trên toàn bộ $(n+1)$ bộ khung lớn trong khổ $W = 1.500\text{ mm}$ (không có ranh giới ô!). Vì nhóm lớn chỉ chiếm ~81% diện tích tấm, dải khung thường co về ~5.500–5.800 mm, tự nhiên để lại **cả hốc nội bộ lẫn khoảng đệm cuối tấm**.
  3. **Chèn hốc EDT/NFP + Tràn đuôi + Nén giải phóng toàn bộ:** Sắp các mảnh nhỏ gọn theo thứ tự diện tích giảm dần (hoặc ít vị trí hợp lệ nhất trước), dùng bản đồ khoảng cách `distance_transform_edt` + kiểm tra khe chính xác để thả vào các hốc bên trong trước; những mảnh không lọt hốc nội bộ được xếp tạm vào khoảng đệm cuối $[w_{\text{skeleton}}, L_{\text{overflow}}]$ (thường tràn 0–2%). Sau đó **mở khóa tất cả $(n+1)$ bộ đầy đủ** và chạy **Sparrow compress xoay liên tục + Homotopy L-BFGS-B** để ép $L_{\text{overflow}} \le 6.000\text{ mm}$.

### Đột phá 3 · Nâng cấp README §10B thành **Dải đồng loại / Nhóm tương thích $W = 1.500$ + Column Generation ILP**
- **Vấn đề của thiết kế cũ trong README §10B:** Chỉ hoán đổi 1–3 mảnh giữa hai ô nguyên bộ không phá được **lượng tử hóa theo bề rộng $W = 1.500\text{ mm}$** và không khai thác được siêu-mật độ (91–94%) khi ghép nhiều bản sao **cùng một loại mảnh lớn**.
- **Thiết kế Column Generation theo băng rập công nghiệp (ưu tiên cho nhóm $n \ge 16$ hoặc loại mảnh có $N \cdot q_i \ge 12$):**
  1. **Sinh kho cột (Columns) không buộc đủ bộ:**
     - *Cột thuần loại (Pure-type bands):* Với mỗi loại mảnh lớn $i$ có tổng số lượng $\ge 12$, dựng băng gồm $c_i$ bản sao vừa khít $W = 1.500\text{ mm}$ bằng **lưới kép 0°/180° (double-lattice)** và/hoặc Sparrow ngắn (5–10s) cho đúng 1 loại mảnh đó (tận dụng tối đa tính khớp đầu-đuôi).
     - *Cột cặp tương thích (Pairwise bands):* Ghép 2 loại mảnh $(i, j)$ có tổng bề rộng $k_1 h_i + k_2 h_j \approx 1.485\text{–}1.498\text{ mm}$ (hoặc cặp lồi–lõm / trái–phải khớp biên) thành dải dày.
     - *Cột nguyên bộ & cột bù:* Lấy trực tiếp các ô tốt nhất từ kho 2B và các ô bù mảnh cho phần thiếu.
  2. **Giải bài toán nguyên (ILP nhỏ bằng `scipy.optimize.milp`):**
     $$\min \sum_c x_c \cdot \text{pitch}_c \quad \text{s.t.} \quad \sum_c x_c \mathbf{a}_c = N \mathbf{q}_{\text{large}}, \quad x_c \in \mathbb{Z}_{\ge 0}$$
     Chạy cho cả $N = n + 1$ và $N = n + 2$ (chỉ tốn vài mili-giây vì số loại mảnh $\le 30$ và số cột $\le 40$).
  3. **Ghép dải + Rải mảnh nhỏ + Nén qua mối nối:** Xếp thứ tự các cột đã chọn bằng DP biên 0°/180° $\rightarrow$ đổ toàn bộ $N \mathbf{q}_{\text{small}}$ mảnh nhỏ vào các hốc xuyên suốt mọi dải + đuôi tấm $\rightarrow$ nén bằng Homotopy L-BFGS-B + Sparrow mở biên.

### Đột phá 4 · Biên tuần hoàn `p1`/`p2` thực sự trong engine + Bottleneck Window LNS
1. **Biên tuần hoàn `p1`/`p2` không vách phẳng:**
   - **Kiểm chứng nhanh (< 1 ngày, ~30 dòng Rust):** Thêm cờ `periodic_mode` (`p1`: ảnh lặp tại $x \pm P$; `p2`: ảnh xoay 180° quanh $(P, W/2)$ — phép xoay hợp lệ, không lật gương) vào chính `kernel.rs`, tối ưu đồng thời $(x_i, y_i, \theta_i, P)$ bằng L-BFGS-B. Nếu rút được bước lặp thực $P$ tối thiểu $\ge 2\%$ sau khi tính cả 2 đầu hữu hạn trên mẫu thử, mới đầu tư vá biên tuần hoàn trực tiếp vào Sparrow Rust (nhóm đã có đầy đủ toolchain vá & biên dịch qua `patch_spyrrow.py` và `U.diff`).
   - Sau khi trải $m$ chu kỳ trên 6.000 mm, luôn chạy một bước **nén phẳng 2 đầu tấm (end-cap flattening)** dài 10–15s để xử lý phần nhô ở biên $x=0$ và $x=6.000$.
2. **Bottleneck Window LNS cho vùng dư 1,5%–5%:**
   - Khi Homotopy L-BFGS-B bị kẹt ở $L_{\text{curr}} > 6.000\text{ mm}$, đọc trực tiếp vector `loss` theo từng mảnh từ `kernel.rs` để xác định **cửa sổ dọc $[x_a, x_b]$ rộng ~30–40% tấm** tập trung tổng va chạm lớn nhất (tự động cắt xuyên qua các mối nối cũ).
   - Khóa toàn bộ mảnh ngoài cửa sổ (hoặc tạo chướng ngại cố định ở hai mép cửa sổ), tháo 30–60 mảnh trong cửa sổ, gọi Sparrow xoay liên tục xếp lại đúng tập mảnh đó trong cửa sổ hẹp hơn $\Delta L$, rồi mở khóa toàn dải chạy tiếp Homotopy L-BFGS-B.

---

## 5. Kiến trúc mục tiêu 300 giây / 3 CPU (Shared-Bus Multi-Paradigm Portfolio)

Thay vì chia cứng 2A (1 CPU) và 2B (2 CPU) chạy hai biến thể gần giống nhau và không nói chuyện với nhau, kiến trúc mới chạy trên nền điều phối sạch của nhánh **`research/hybrid-v3`** (`T0` từ tạo tiến trình, `TileGrader` chấm nền, ghi atomic ngay khi cải thiện, 0 tự vá file lúc chạy):

```mermaid
flowchart TD
    IN["Input JSON -> Phân tích hình học nhanh (<0.2s)"] --> ROUTE{"Định tuyến theo hình học"}
    ROUTE -->|"Đĩa thuần / Chữ nhật / Khung U / >1800 đỉnh / W>L"| SPEC["Nhánh chuyên biệt NestBench (rounds / rectfinal / nfpblf / proxy) + 2B"]
    ROUTE -->|"Rập may tổng quát (BTC & đa số Morph)"| P1["Pha 1 (0 -> 185s): Sinh nghiệm đa mô hình trên 3 CPU"]

    subgraph P1G["Pha 1 · 3 lõi độc lập kết nối Shared Bus"]
        C1["CPU 1: 2B+ (Ô 2 pha rời rạc->liên tục, đa k/ước n+1, kho top-5/k)"]
        C2["CPU 2: 2B+ (Ô cỡ lớn 70-110 mảnh / Biên tuần hoàn p1,p2 + DP biên 0/180°)"]
        C3["CPU 3: Trực giao theo quy mô\n• n_est <= 18: Coarse-to-Fine toàn tấm (Skeleton -> EDT -> Tràn)\n• n_est > 18: Dải đồng loại W=1500 + Column Gen ILP"]
    end

    P1 --> C1 & C2 & C3
    C1 & C2 & C3 --> BUS["Shared Bus (Atomic): best_valid (n) | top-3 dải n+1 khác topology | kho ô & cột"]
    BUS --> P2["Pha 2 (185 -> 285s): Hợp tác toàn bộ 3 CPU nén & sửa n+1 (và n+2)"]
    P2 --> SQ1["Dư <= 2.5%: Homotopy L-BFGS-B (kernel.rs v2, 3 starts trên 3 lõi)"]
    P2 --> SQ2["Dư 1.5% - 5%: Bottleneck Window LNS + Sparrow mở biên + Homotopy L-BFGS-B"]
    SQ1 & SQ2 --> OUT["TileGrader nền -> Finalize trước 292s (0 timeout, margin >= 1.0001 mm)"]
```

**Cơ chế chống hồi quy 120s $\to$ 300s (sửa lỗi `set_000242`, `set_000288`):**
- Pha 1 dùng lịch **anytime phân nấc** (đợt đầu ngắn ~35–45s đã cho nghiệm nền vững và cập nhật `best_valid`, rồi mới mở rộng sang ô lớn hơn / thời gian dài hơn / seed bổ sung). Không bao giờ khóa 170s đầu vào 1 lượt duy nhất.
- Mỗi khi bất kỳ lõi nào tìm thấy $n+1$ hợp lệ, `best_valid` cập nhật ngay trên Shared Bus và tất cả lõi tự động nâng mục tiêu lên $n+2$.

---

## 6. Đánh giá khả năng đạt các mốc điểm (85% · 86–87% · 88–89%)

Bảng dưới đây tách bạch giữa **phần đã có bằng chứng kỹ thuật chắc chắn** và **phần còn phụ thuộc giới hạn hình học chưa biết của BTC1000** (tính từ mốc nền **83,61% ở 300s**, không cộng dồn tuyến tính các ước lượng vì các cơ chế có ca chồng lấn):

| Mốc độ phủ TB trên BTC1000 (300s, 3 CPU) | Mức tăng cần đạt so với 83,61% | Đánh giá khả năng | Thành phần tối thiểu phải thành công | Rủi ro chính |
|---|---:|---|---|---|
| **85,0% – 85,8%** | +1,4 đến +2,2 pp | **Rất cao** | **Đột phá 1** (vá 2B + xoay liên tục trên ô + DP top-K + nối Homotopy `pace_kernel` v2) + một phần **Đột phá 2** (nhóm $\le 15$ bộ). | Hồi quy nhiễu ở một số ca 2B nếu thay đổi lịch quá mạnh (kiểm soát bằng lịch anytime). |
| **86,0% – 87,2%** | +2,4 đến +3,6 pp | **Trung bình – Cao** | Thành công đồng thời **Đột phá 1 + 2 (Coarse-to-Fine toàn tấm) + 3 (Dải đồng loại + ILP)** và **4 (Biên tuần hoàn / Bottleneck LNS)**, đẩy mật độ nội dải raw trung bình lên **~88,5%–89,5%** (~90,5%–91,5% zero-gap). | Thời gian 300s có thể chưa đủ sâu cho cả 3 mô hình trên ca >600 mảnh; chi phí hai đầu tấm làm mòn lợi ích biên tuần hoàn. |
| **87,5% – 88,0%** | +3,9 đến +4,4 pp | **Thấp – Trung bình (cần xác nhận bằng Oracle Probe)** | Đòi hỏi mật độ dải raw **~90,2%–90,6%** (**~92,2%–92,6% zero-gap**) trên phần lớn phân phối BTC, và hàng chục ca vượt 90% raw. | Có thể chạm sát trần hình học thực tế của các bộ rập lõm cao (`concavity > 0.14`). |
| **88,5% – 89,0%** | +4,9 đến +5,4 pp | **Rất thấp / Chưa có cơ sở chứng minh khả thi** | Đòi hỏi mật độ dải raw **~91,5%** (**~93,5% zero-gap**), >200–300 ca vượt 90% raw và >100 ca tăng $\ge 2$ bộ so với V1-300s. | Rất có khả năng **vượt quá nghiệm tối ưu hình học thực tế** của một phần lớn tập BTC khi giữ khe 1 mm và cấm lật gương. |

> **Nhận định cốt lõi:** Mục tiêu chiến lược thông minh nhất là **nhắm chắc mốc 86%–87,5% trên BTC1000 (không tụt trên 4.100 ca NestBench)**, đồng thời dùng **Phase 0 (Oracle Probe)** ngay lập tức để kiểm chứng xem trần thực sự của BTC1000 nằm ở 87%, 88,5% hay 90% — tránh tình huống đốt hàng trăm giờ compute theo đuổi một con số vượt cận hình học.

---

## 7. Lộ trình thực nghiệm và tiêu chuẩn bác bỏ (Phase 0 $\to$ Phase 5)

Giữ nguyên kỷ luật đo lường của kho: **đóng băng V1-300s làm đối chứng**, mọi phép đo đều **paired cùng runner, cùng 3 CPU, 300s tính từ tạo tiến trình, đảo thứ tự, 3 seed (ghi rõ cả seed ngoài và seed nội bộ 2B), giữ nguyên checker gốc và margin $\ge 1{,}0001\text{ mm}$**, bootstrap 10.000 lần theo ca/họ (gộp 3 seed thành 1 cụm).

| Pha | Việc cần làm | Mẫu thử & chi phí | Cổng quyết định (Go / No-Go) |
|---|---|---|---|
| **Phase 0 · Oracle Probe & Telemetry** | (1) Gắn log đầy đủ kho ô 2B (extent, pitch, góc, excess $n+1$ trước/sau nén). (2) Chạy **Oracle Probe** (20–30 phút/ca) trên **25 ca BTC phân tầng** (5 nhóm số bộ × độ lõm cao/thấp) với 4 chiến lược độc lập: ô xoay liên tục, Coarse-to-Fine toàn tấm, Dải đồng loại + ILP, và biên tuần hoàn `kernel.rs`. | 25 ca BTC (~10–12 giờ chạy nền) | **Trả lời câu hỏi sống còn:** Trần trung bình trên 25 ca đạt bao nhiêu %? Bao nhiêu ca vượt 90% raw và tăng $\ge 2$ bộ? Mô hình nào tạo bước nhảy mật độ nội dải lớn nhất ($\ge +2\text{ pp}$)? |
| **Phase 1 · Vá 2B + Homotopy `pace_kernel` v2** | Triển khai trọn bộ **Đột phá 1**: sửa `runs`, dựng ô 2 pha (rời rạc mở rộng góc cạnh $\to$ xoay liên tục), kho top-5 ô/k + DP 0°/180° (cả ô đầu), nối dải `n+1` của 2B sang `kernel.rs` v2 (sweep-and-prune + anti-containment + `clearance=1.004/res=6` + Homotopy). | Pilot 48 ca BTC × 3 seed $\to$ DEV130 (100 BTC + 30 NestBench) × 3 seed | **Go:** 0 timeout, 0 lỗi checker/margin, CI 95% của $\Delta$ phủ $> 0$, **tăng rõ tỉ lệ cứu ở vùng dư 1–2,5%**, không làm sụt P10 và 30 ca NestBench. |
| **Phase 2 · Coarse-to-Fine toàn tấm (CPU 3)** | Triển khai **Đột phá 2** trên lõi 3 (thay 2A trên ca rập có mảnh lớn $n+1 \le 260$), nối thẳng đầu ra vào Shared Bus và Homotopy L-BFGS-B. | 40 ca BTC $n \le 18$ × 3 seed (so trực tiếp với bản thắng Phase 1) | **Go:** Tỉ lệ đặt đủ mảnh nhỏ + hấp thụ tràn thành $n+1$ hợp lệ tạo $\Delta$ phủ dương có ý nghĩa thống kê trên nhóm $\le 18$ bộ (đo riêng cả số ca thành công từ lõi 3). |
| **Phase 3 · Dải đồng loại + Column Gen ILP (CPU 3)** | Triển khai **Đột phá 3** trên lõi 3 cho ca $n \ge 16$ / lặp nhiều bản sao; kiểm tra cả $N = n+1$ và $N = n+2$. | 40 ca BTC $n \ge 16$ × 3 seed (so với Phase 1 và so với khối lớn tự do cùng số mảnh) | **Go:** Số ca đạt $n+1$ hoặc $n+2$ tăng ròng trên nhóm $n \ge 16$; nếu dải đồng loại chỉ đẹp từng đoạn nhưng mất lợi thế sau khi rải mảnh nhỏ và tính mối nối thì dừng. |
| **Phase 4 · Biên tuần hoàn `p1`/`p2` & Bottleneck Window LNS** | (a) Kiểm thử `p1`/`p2` trong `kernel.rs` trước; chỉ vá Sparrow Rust nếu giảm chiều dài hữu hạn đủ $n+1$ rõ rệt sau khi tính 2 đầu tấm. (b) Thử Bottleneck Window LNS ở pha cuối 185–285s cho dải dư 1,5%–5%. | 48 ca phân tầng × 3 seed (so từ cùng trạng thái Shared Bus sau Phase 1–3) | **Go:** Tách riêng đóng góp của từng cơ chế; chỉ giữ cơ chế thực sự tăng số bộ hoàn chỉnh (không giữ cơ chế chỉ rút mm nhưng không qua biên 6.000 mm). |
| **Phase 5 · Tích hợp V3 Orchestrator & Xác nhận toàn tập** | Đóng gói sạch trên khung V3 (`bolt.py` + `TileGrader` nền + định tuyến bảo toàn NestBench), khóa mã/hash, xác nhận trên 100 ca BTC giữ riêng + GUARD64 + kiểm thử toàn bộ 1.000 BTC (300s) và NestBench (120s). | Holdout 100 BTC + GUARD64 $\to$ Full BTC1000 (300s) | **Điều kiện chốt bản chung kết:** 1.000/1.000 hợp lệ đúng hạn ($\le 295\text{ s}$ max wall), 0 hồi quy đuôi thấp nhất, và giữ nguyên hoặc tốt hơn V1 trên tập kiểm thử ngoài BTC. |

---

## Tài liệu đối chiếu trong kho

- Mã nguồn 2B và bản vá `spyrrow`: [`tile_layout.py`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/tile_layout.py), [`sparrow_layout.py`](../../../experiments/hybrid_v1/frozen/vinh/algorithms/sparrow_layout.py), [`hv_tile.py`](../../../experiments/hybrid_v1/frozen/hv_tile.py), [`patch_spyrrow.py`](../../../experiments/hybrid_v1/build/scripts/patch_spyrrow.py).
- Mã nguồn 2A và bộ nén giải tích: [`compare.py`](../../../experiments/hybrid_v1/frozen/compare.py), [`parity_i1.py`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/parity_i1.py), [`world2.py`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/world2.py), [`multi.py`](../../../experiments/hybrid_v1/frozen/solver/parity_i1/multi.py), [`pace_kernel.py`](../../../experiments/hybrid_v1/frozen/pace_kernel.py), [`kernel.rs`](../../../experiments/m1/native/kernel.rs), [`U.diff`](../../../experiments/hybrid_v1/build/rust/U.diff).
- Bằng chứng thực nghiệm lịch sử: [`bfast/SUMMARY.md`](evidence/bfast/SUMMARY.md), [`period/SUMMARY.md`](evidence/period/SUMMARY.md), [`jump/SUMMARY.md`](evidence/jump/SUMMARY.md), [`pj/SUMMARY.md`](evidence/pj/SUMMARY.md), [`gf/SUMMARY.md`](evidence/gf/SUMMARY.md), [`STOP_REPORT.md`](../../../results/hybrid/stability/STOP_REPORT.md), [`contact36/REPORT.md`](../../../results/hybrid/contact36/REPORT.md), [`v2/REPORT.md`](../../../results/hybrid/v2/REPORT.md), [`rust_r1/REPORT.md`](../../../results/hybrid/rust_r1/REPORT.md).
- Kiến trúc điều phối V3 và đối chứng đối thủ: nhánh [`research/hybrid-v3`](https://github.com/lenamkhanhh/ITHackPackingSolver/blob/research/hybrid-v3/experiments/hybrid_v3/README.md) (`COMPETITORS_MEMO.md`, `SOTA_MEMO.md`, `bolt.py`, `nfpblf.py`).
