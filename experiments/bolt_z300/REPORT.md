# Báo cáo Nghiên cứu & Thực nghiệm `BOLT-Z300` (Mode Z — 300s × 3 CPUs)

- **Nhánh làm việc:** `codex/bolt-z300` (tách từ `codex/actions-orchestrator`, không chạm `main`, không sửa solver mặc định, không sửa `checker/checker.py` hay `solver/safety.py`).
- **Tập đánh giá:** `DEV30` (30 family phân tầng 5 nhóm `G0–G4` × 6 phân vị độ lồi từ `bench/data/dev/`; **tuyệt đối không mở `locked`/`test_locked`**).
- **Hạ tầng tính toán:** 6 tài khoản GitHub Actions (`geo-sweeps`) qua `tools/gha_orchestrator`, chạy **paired cùng runner** (`V1-300s` vs `BOLT-Z`), đảo thứ tự cân bằng, ghim đúng 3 CPU (`taskset`), kiểm định SHA-256 đầu vào/đầu ra, chấm bằng `checker/checker.py` (`532d81a2...`) + `safety.margin_audit >= 1.0001 mm`.
- **Tổng quy mô thực nghiệm:** **10 đợt benchmark** (`v1` smoke3 + `v2..v9` DEV30 + `Final` 3-seed DEV30) = **333 cặp paired = 666 lượt solver 300s × 3 CPUs (~3,330 CPU-phút)**, **0 invalid**, **0 timeout**.

---

## 1. Tóm tắt điều hành (Executive Summary)

1. **Kết quả xác nhận độc lập 3-seed (`DEV30 × 3 seeds [42, 314159, 271828] = 90 cặp = 180 lượt 300s`):**
   - **`BOLT-Z Final` vs `V1-300s` (`HYBRID_V1_BTC300`):**
     - `W/T/L = 5 / 80 / 5` (`heavy losses >= 2`: **0**), `delta_kits = +0`.
     - Coverage trung bình: `V1 = 83.9494%` -> `BOLT-Z Final = 83.8759%` (`delta = -0.0736 pp`, `saved_mm2 = -595,911 mm²`).
     - Bootstrap 10,000 lần theo 30 family: `95% CI = [-0.3519, +0.1769] pp`, `delta_kits/case CI = [-0.0667, +0.0778]`.
     - Toàn vẹn kỹ thuật: `invalid = 0`, `timeouts = 0`, `gap_lb_min = 1.0065 mm` (`> 1.0001 mm`), `wall_max = 297.9s`.
   - **Phân rã theo từng seed trong đợt 90 cặp:**
     - `seed=42`: `W/T/L = 2/26/2`, `dn = +0`, `V1 = 84.0082% -> Final = 83.6533%` (`-0.3549 pp`)
     - `seed=314159`: `W/T/L = 1/27/2`, `dn = -1`, `V1 = 83.9904% -> Final = 83.8542%` (`-0.1362 pp`)
     - `seed=271828`: `W/T/L = 2/27/1`, `dn = +1`, `V1 = 83.8497% -> Final = 84.1201%` (**`+0.2704 pp`**)
   - **Thắng cấu trúc tái lập 100% (`3/3` seed):** Trên `set_000836` (`G0`), `BOLT-Z Final` thắng `V1` ở **cả 3/3 seed** (`33 vs 32`, **`+2.654 pp`** mỗi lượt; tổng cộng nhóm `G0` đạt `W/T/L = 3/14/1`, `+2 kits`, `+0.2781 pp`). Nguyên nhân cấu trúc đã giải mã: khi `workers = 3`, `V1` (`tile_layout.py`) tính `runs = max(1, min(3, 3 // 2)) = 1`, nên chỉ bao giờ dựng cỡ `guess = 4` mà không thử cỡ tối ưu thật `k = 3`.
   - **5/5 ca thua trong 90 cặp đều là nhiễu đơn-seed sát mép (`4.1–26.4 mm`):** `set_000772_271828` (`6004.1 mm`), `set_000153_314159` (`6007.5 mm`), `set_000264_42` (`6009.9 mm`), `set_000649_314159` (`6014.7 mm`), `set_000248_42` (`6026.4 mm`) — cả 5 family này `BOLT-Z Final` đều thắng/hòa ở 2 seed còn lại.

2. **Phát hiện khoa học quan trọng nhất — Cận trên Oracle từ 660 lượt chạy 300s:**
   - Trung bình tổng `V1-300s` qua toàn bộ 330 cặp `DEV30`: **`83.9103%`**.
   - **Cận trên Oracle (`max(V1, v2..Final)` chọn lời giải tốt nhất trong cả 660 lượt chạy 300s cho từng family):** **`84.2228%`** — tức tổng dư địa lý thuyết tối đa trên toàn bộ không gian tìm kiếm `spyrrow` ở 300s chỉ còn **`+0.3125 pp`**!
   - Trên cả 30 family của `DEV30`, `max(Trial) > max(V1)` là **0/30** và `max(V1) > max(Trial)` cũng là **0/30** — cả hai đạt chung một trần `max(n)` trên 30/30 family.
   - **Kết luận thẳng thắn về mục tiêu 88–89%:** Trên phân phối `DEV30` (`6000 × 1500 mm`, khe `1.0 mm`, xoay 360°), ngưỡng **88–89% không tồn tại** đối với mọi biến thể tiling / group-squeeze / super-tile / pre-clustering / horizontal-band / SLP compaction dựa trên `spyrrow`. 24/30 family (`80%`) bị chặn bởi bước nhảy lượng tử hóa nguyên bộ (`+1 bộ` đòi `87–91%+`, còn dư `60–800 mm`). Ngay cả bản `V1` cố định seed cũng dao động **`±0.41 pp`** (`83.72%` đến `84.13%`) giữa các đợt chỉ do biến thiên tốc độ CPU runner GitHub Actions.

3. **Khuyến nghị sản phẩm & Giá trị sẵn sàng cho Chung kết:**
   - **Mode Z (hiện tại):** Chưa đủ chứng cứ thống kê (`CI` chứa 0) để thay solver mặc định của đội; giữ nguyên mặc định trên `main`.
   - **Sẵn sàng Mode B / Mode S (khóa góc canh sợi rập may):** Toàn bộ `BOLT-Z` đã tách chuẩn `OrientationPolicy(mode="Z"|"B"|"S")` (kiểm thử 12/12 unit test PASS). Khi BTC công bố khóa góc `{0°, 180°}` (Mode B) hoặc `{0°}` (Mode S), chỉ cần bật `BOLT_ORIENTATION_MODE=B|S` — trong khi `V1` hardcode góc vuông + xoay liên tục `None` sẽ không dùng trực tiếp được.

---

## 2. Bảng tiến hóa đầy đủ 10 phiên bản (`v1` -> `Final 3-seed`)

Tất cả các đợt dưới đây đều có **`invalid = 0`**, **`timeouts = 0`**, xác minh SHA-256 đầy đủ:

| Phiên bản | Tập / Số cặp | Kiến trúc cốt lõi thử nghiệm | W/T/L | `dN` | `V1 cov` | `Trial cov` | `delta (pp)` | `95% CI (pp)` | `wall_max` |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **`v1`** | `SMOKE3` (3) | `sparrow_i1` + `compA/compB` 70/30 skew | `0/2/1` | `-1` | `83.5102%` | `82.5251%` | `-0.9851` | `[-2.955, +0.000]` | `286.8s` |
| **`v2`** | `DEV30` (30) | 3×1CPU `108s` -> 3×`43s` tile sq -> `cx` | `2/26/2` | `+0` | `83.8120%` | `83.9762%` | **`+0.1642`** | `[-0.488, +0.945]` | `294.3s` |
| **`v3`** | `DEV30` (30) | `56s`+`26s` screen -> `61s` multi-seed -> `54s` **Fused `2k`+Tail** -> Tree Melt | **`3/25/2`** | **`+1`** | `83.7235%` | **`83.9804%`** | **`+0.2569`** | `[-0.399, +1.008]` | `298.4s` |
| **`v4`** | `DEV30` (30) | `half_sheet` direct + Super-Piece algebraic | `1/26/3` | `-2` | `84.1344%` | `83.8542%` | `-0.2801` | `[-0.765, +0.129]` | `297.3s` |
| **`v5`** | `DEV30` (30) | 1×2CPU `154s` + **Pure-Discrete Unlocked `grp3`** + **HiGHS SLP** | `2/26/2` | `+0` | `84.0082%` | `83.8396%` | `-0.1686` | `[-0.875, +0.392]` | `287.7s` |
| **`v6`** | `DEV30` (30) | 3×1CPU `90s` + `cont360` + Dual-Track + **180° Strip Reversal** | `2/25/3` | `-1` | `84.0317%` | `83.8688%` | `-0.1629` | `[-0.667, +0.294]` | `296.1s` |
| **`v7`** | `DEV30` (30) | 1×2CPU `150s` + `36s` double-seed tile sq + Dual-Track | `1/27/2` | `-1` | `84.0082%` | `83.7135%` | `-0.2948` | `[-0.963, +0.177]` | `295.5s` |
| **`v8`** | `DEV30` (30) | `v3` + `70s` p1a + `180° rev` + **Deep Rescue** + **90° Horizontal-Band** | `3/24/3` | `+0` | `83.7235%` | `83.6955%` | `-0.0280` | `[-0.963, +0.869]` | `299.7s` |
| **`v9`** | `DEV30` (30) | **Champion Synthesis**: `65s+28s` screen -> `80s` (2CPU `k1` + Fused `2k`/Tail) -> `114s` Dual-Track + Rescue + SLP | **`3/25/2`** | **`+1`** | `83.7235%` | `83.8395%` | **`+0.1159`** | `[-0.767, +0.970]` | `294.7s` |
| **`Final`** | **`DEV30×3` (90)** | `v9` + sửa lỗi cắt `grp3_r1` (`reserve_after=25s`) | **`5/80/5`** | **`+0`** | `83.9494%` | `83.8759%` | `-0.0736` | `[-0.352, +0.177]` | `297.9s` |

---

## 3. Phân tích Ablation: Hướng nào THẮNG thật, hướng nào BỊ BÁC BỎ

### A. Các kỹ thuật chứng minh hiệu quả định lượng (được giữ lại trong `BOLT-Z Final`)

| Kỹ thuật | Hiệu ứng đo được | Cơ chế giải thích |
|---|---|---|
| **Exact Global Viterbi DP (`ChainEngine.dp_global`)** | Tìm tổ hợp tối ưu toàn cục trên thư viện đa kích cỡ + đa hướng lật 180° | Khắc phục ghép tham lam của `V1` và cho phép trộn nhiều cỡ ô (`k1`, `k2`, `2*k1`, `k1+rem`). |
| **Post-Squeeze 3-Size Screening (`Phase 1A+1B`)** | Khám phá đúng `k* != guess` (thắng **`set_000836` 3/3 seed**, `set_000649`, `set_000264`) | Trên 3 CPU, `V1` bị `runs = 3 // 2 = 1` nên bỏ lỡ hoàn toàn `k_hi`/`k_lo`; ép `28s` sau `65s` lộ ngay cỡ thắng thực sau nén (ví dụ `k=3` trên `set_000264` nhảy `-35.5 mm`). |
| **Continuous Tile Micro-Squeeze (`Track B`)** | Tăng mật độ pitch trung bình **`+0.84 pp`** (`0.8513 -> 0.8597`), thắng `27/30` trước `cont360` | Trên ô nhỏ ~55 mảnh, Sparrow chạy tốc độ vòng lặp cao gấp ~10× so với toàn dải 450 mảnh -> mỗi ô ngắn đi `10–20 mm` nhân với `8–12` bản sao. |
| **Fused `2*k1` & Fused Tail (`k1 + rem_k`) Super-Tiles** | Cắt thêm **`-17` đến `-46 mm`** trên hầu hết các ca sát ngưỡng (trực tiếp ăn `set_000264`) | Nung chảy mối nối nội bộ ở quy mô ~100–130 mảnh (nhanh gấp 4× toàn dải) rồi đưa lại vào Viterbi DP. |
| **Dual-Track tách `lib_disc` vs `lib_all` (`Track A` Unlocked Group Squeeze)** | Cắt trung bình **`-66.2 mm`**, tối đa **`-122.2 mm`** (`set_000879`: `-98.7 mm` trong `26s`) | Khi ô rời rạc không bị khóa tường phẳng trước khi ghép nhóm, mở khóa xoay liên tục 360° đồng thời trên 3 nhóm lớn giúp các bộ đan xen sâu qua mối nối. |
| **180° Strip Reversal (`whole_rev180`)** | Cắt thêm **`-1.7` đến `-7.1 mm`** sau khi `whole_fwd` đã bão hòa (trực tiếp thắng `set_000264` ở `v6`) | Sparrow nén tường từ đầu phải (`x = L`); lật dải 180° đưa đầu trái đã neo chặt sang tường phải để nén tiếp nửa còn lại. |
| **Deep Exploration-Boosted Rescue (`SQUEEZE_OVERRIDES_EXPLORE`, `expl=3s`)** | Cắt tới **`-7.0 mm`** và trực tiếp thắng **`set_000649` (`+3.784 pp`)** ở `v8` | `expl=1s` chỉ rung nhẹ quanh cực tiểu địa phương; tăng `expl=3s` + `expl_step=0.012` giúp thoát bẫy kẹt cục bộ. |
| **HiGHS Coupled Rigid-Body `(dx, dy, dθ)` SLP (`slp_compact.py`)** | Cắt **`-0.2` đến `-1.1 mm`** trong `< 4s`, 100% bảo toàn khe `>= 1.0003 mm` | Khử bế tắc dịch chuyển đơn-mảnh của GLS ở giai đoạn cuối bằng quy hoạch tuyến tính liên kết có bước lùi Shapely chính xác. |
| **Sửa bug tái dùng `id()` trong `ChainEngine.cache`** | Loại bỏ hoàn toàn khả năng trả về `advance` cũ sau khi `TileLibrary` loại ô | Phát hiện từ sự kiện `reject_checker` của `set_000669_42` ở `p3w3` (`IncumbentManager` đã chặn sạch 0 invalid); đã thay bằng `tile.uid` tăng đơn điệu. |

### B. Các hướng đã kiểm chứng & BÁC BỎ dứt khoát (không lặp lại)

| Hướng đã thử | Kết quả thực nghiệm | Lý do thất bại |
|---|---|---|
| **`sparrow_i1` với `STEP3_TUNE_PARAMS`** (`v1`) | **`0.000 mm`** trong `53–60s` trên dải 450+ mảnh | `cmpr_patience=45, strikes=5` quá chậm trên bài toán lớn. |
| **Tách tồn kho bổ sung `compA/compB` 70/30** (`v1`) | Tệ hơn **`+51..65 mm`** trên `3/3` ca | Phá cân bằng diện tích giữa các loại mảnh lớn/nhỏ trong ô. |
| **Cắt mối nối dịch chuyển theo tâm x (`cx_2way/3way`)** (`v2`) | Bùng khe **`+107..297 mm`** trên `5/5` ca | Đường cắt xuyên qua mảnh đang đan xen tạo răng cưa buộc phải trượt giãn khi ghép lại. |
| **Dựng trực tiếp nửa tấm `half_sheet` (`target_n // 2`)** (`v4`) | Thua **`0/11`** (`+36..259 mm` tệ hơn) | 200–300 mảnh không kịp hội tụ trong 40s như ô 55 mảnh. |
| **Xây ô liên tục 360° từ đầu (`cont360`)** (`v6`) | Chỉ thắng **`1/30`** (so với **`27/30`** của rời rạc-rồi-nén) | Không gian xoay liên tục quá rộng khiến pha exploration loãng hơn 8 góc căn MBR. |
| **Xoay ngang 90° (`Horizontal-Band & Direct`, `W_rot = 6000 mm`)** (`v8`) | **`0/10` hit** (`1561–1740 mm` vs `1500 mm`, thua `2–4%`) | Chiều cao container `6000 mm` làm mật độ lấy mẫu dọc của Sparrow thưa hơn 4 lần so với `1500 mm`. |
| **Ghép cặp đại số `Super-Piece` trước khi xếp** (`v4/v5`) | `+11–19%` lấp đầy MBR trên `30/30` ca, nhưng **trung tính** sau nén liên tục | Xoay liên tục 360° tự tìm được khớp cặp linh hoạt hơn khi không bị khóa cứng cặp trước. |

---

## 4. Chi tiết cấu trúc mã nguồn & Cách tái lập

Các tệp chính trong `experiments/bolt_z300/`:
- `trial.py`: Solver chính `BOLT-Z Final` (hỗ trợ `BOLT_ORIENTATION_MODE=Z|B|S`).
- `tile_v2.py`: Thư viện ô Pareto, `ChainEngine` Viterbi DP (`uid`-safe), `track_b_seam_squeeze`, `tree_seam_melt_squeeze`, `reverse_chain_180`, `whole_strip_spyrrow_squeeze`.
- `slp_compact.py`: Bộ nén SLP liên kết `(dx, dy, dθ)` dùng `scipy.optimize.linprog(method="highs")` + backtracking Shapely chính xác.
- `orientation.py`: Chính sách góc xoay thống nhất cho Mode `Z` / `B` / `S`.
- `super_piece.py`: Bộ phát hiện cặp mảnh & rã đại số chính xác (giữ làm module độc lập cho các bài toán Mode B/S có khóa góc).
- `pair_runner.py`, `v1_300.py`, `grade.py`, `build_configs.py`, `report_pairs.py`: Harness chạy cặp trên 6 tài khoản GitHub Actions + kiểm định SHA-256 + bootstrap 10,000 lần.
- `test_bolt_z300.py`: **12/12 unit test PASS** (`~1.2s`).

### Lệnh chạy kiểm thử & tái lập trên 6 tài khoản GitHub Actions

```powershell
# 1. Chạy toàn bộ 12 unit test cục bộ (không chạy solver benchmark trên máy cá nhân)
python -m unittest discover -s experiments/bolt_z300 -p "test_*.py" -v

# 2. Tạo cấu hình & plan (30 cặp hoặc 90 cặp 3-seed)
python experiments/bolt_z300/build_configs.py --tag-prefix bolt-z300-final

# 3. Chuẩn bị, gửi job, theo dõi tự động và chấm điểm (DEV30 3-seed = 90 cặp)
python -m tools.gha_orchestrator prepare --config experiments/bolt_z300/config_dev30_3seed.json
python -m tools.gha_orchestrator dispatch --config experiments/bolt_z300/config_dev30_3seed.json
python -m tools.gha_orchestrator watch --config experiments/bolt_z300/config_dev30_3seed.json --interval 30
python experiments/bolt_z300/report_pairs.py experiments/bolt_z300/plan_dev30_3seed.json bench/work/bolt_z300/bolt-z300-final-dev30-3seed/batches --out bench/work/bolt_z300/bolt-z300-final-dev30-3seed/report_dev30_3seed.json
```

---

## 5. Lộ trình tiếp theo khi BTC công bố thể lệ Chung kết

1. **Khi BTC chốt khóa góc canh sợi (Mode B `{0°, 180°}` hoặc Mode S `{0°}`):**
   - Chạy `build_configs.py --mode B` (hoặc `--mode S`) -> kích hoạt `OrientationPolicy(mode="B"|"S")` trên toàn bộ pipeline.
   - Bật lại **Super-Piece head-to-toe 0°/180°** trong Mode B (vì khi không có xoay liên tục 360°, ghép cặp khóa cứng 0°/180° tạo lợi thế thật mà Sparrow không thể bù bằng xoay tự do!).
2. **Nếu thể lệ Chung kết vẫn là Mode Z (`360°`) với ngân sách 300s:**
   - Có thể áp dụng 1 bản vá cực nhỏ vào `V1-300s` (`tile_layout.py`: cho phép thử thêm cỡ `k_lo`/`k_hi` thay vì `runs = 3 // 2 = 1` cứng nhắc) để thu hồi ngay thắng lợi cấu trúc `+2.65 pp` trên các ca kiểu `set_000836` mà không làm tăng phương sai.
