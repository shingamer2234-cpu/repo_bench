# Hướng dẫn Triển khai & Chạy BOLT-5 trên Server Linux B200 (Multi-Core)

Runbook thực chiến cho vòng Chung kết (Finals) và benchmark 30 case trên server Linux nhiều nhân CPU (16 / 32 / 64 / 128+ vCPU).

> **Lưu ý kiến trúc:** Engine tối ưu BOLT-5 (`spyrrow` + HiGHS MILP + Rust `libfast_v2.so` + SLP) chạy thuần trên **CPU multi-core** (không cần GPU). Trong `finals_core/optimizer.py`, mỗi slot Sparrow dùng **2 threads** (`slots = workers // 2`), nên máy chủ B200 có nhiều nhân CPU sẽ cho tốc độ khám phá phương án và nén sơ đồ vượt trội so với GitHub Actions 4 vCPU.

---

## 1. Cài đặt môi trường & Build Rust Kernel `libfast_v2.so`

### 1.1. Clone hoặc cập nhật nhánh `finals-bolt5`

```bash
# Nếu chưa clone repo:
git clone -b finals-bolt5 https://github.com/shingamer2234-cpu/repo_bench.git finals_bolt5
cd finals_bolt5

# Nếu đã có repo trên máy B200:
cd finals_bolt5
git fetch --all
git checkout finals-bolt5
git pull --ff-only
```

### 1.2. Tạo virtualenv Python 3.12 & cài thư viện

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.lock.txt
# Cài bản spyrrow 0.10.0 patched AVX2 SIMD (tăng tốc jagua-rs + mở khóa đảo chiều bàn 180°)
python -m pip install --force-reinstall --no-deps wheels/spyrrow-0.10.0-cp312-cp312-manylinux_2_34_x86_64.whl
```

### 1.3. Build native Rust kernel `finals_core/nesting/libfast_v2.so`

*(Nếu chưa có `rustc`, cài nhanh bằng `curl https://sh.rustup.rs -sSf | sh -s -- -y && source ~/.cargo/env`.)*

```bash
# Chạy unit test kernel Rust trước
rustc --edition=2021 --test -O finals_core/nesting/kernel_v2.rs -o /tmp/test_kernel_v2
/tmp/test_kernel_v2

# Build thư viện tối ưu theo CPU của server B200 (-C target-cpu=native)
rustc --edition=2021 -O -C target-cpu=native --crate-type cdylib \
  finals_core/nesting/kernel_v2.rs -o finals_core/nesting/libfast_v2.so

# Kiểm tra nhanh CPU + thư viện Python + libfast_v2.so
nproc
ls -lh finals_core/nesting/libfast_v2.so
python -c "import os, ctypes, spyrrow, shapely, scipy; ctypes.CDLL(os.path.abspath('finals_core/nesting/libfast_v2.so')); print('READY | CPUs:', os.cpu_count(), '| scipy:', scipy.__version__)"
```

*(Ghi chú: `tools/run_b200_bench.py` cũng tự động build `libfast_v2.so` nếu phát hiện `rustc` và file `.so` chưa tồn tại hoặc cũ hơn `kernel_v2.rs`.)*

---

## 2. Chạy Full Benchmark 30 Case (10 bộ đề × 3 chế độ) & So sánh với `bolt-core` (85.33%)

Script `tools/run_b200_bench.py` tự động chia CPU (`8–16` nhân/job, làm tròn chẵn để khớp `slots = workers // 2`), chạy song song 30 job (`10 datasets × [one_way, bundle_one_way, free_180]`), kiểm tra **cả Strict checker lẫn Official 0.01mm checker**, xuất `bench_b200_results.json` và tự động gọi `tools/compare_vs_bolt_core.py` để tạo `summary_b200.md`.

### 2.1. Xem trước kế hoạch chia CPU (`--dry-run`)

```bash
python tools/run_b200_bench.py --benchmark --time-budget 240 --dry-run
```

### 2.2. Chạy Benchmark theo LUẬT CHUNG KẾT MỚI (`W <= 1450 mm`, `max_plies = 80`, `max_table_len = 8000 mm`)

```bash
python tools/run_b200_bench.py \
  --benchmark \
  --profile max \
  --time-budget 240 \
  --max-width 1450 \
  --max-plies 80 \
  --max-table-len 8000 \
  --out-dir results_b200_w1450_p80_t8m_240s
```

### 2.3. Chạy Benchmark chuẩn 240s (luật gốc `W=1500 mm`, không giới hạn bàn/lớp — so sánh trực tiếp với `bolt-core` 85.33%)

```bash
python tools/run_b200_bench.py \
  --benchmark \
  --profile max \
  --time-budget 240 \
  --out-dir results_b200_240s
```

### 2.4. Chạy Benchmark sâu 300s (đẩy tối đa hiệu suất trước giờ thi)

```bash
python tools/run_b200_bench.py \
  --benchmark \
  --profile max \
  --time-budget 300 \
  --out-dir results_b200_300s
```

### 2.4. Tuỳ chỉnh chia nhân thủ công (ví dụ máy 64 nhân: 5 job × 12 nhân = 60 nhân) hoặc chạy tiếp (`--resume`)

```bash
python tools/run_b200_bench.py \
  --benchmark \
  --profile max \
  --time-budget 240 \
  --parallel-cases 5 \
  --workers-per-case 12 \
  --out-dir results_b200_240s \
  --resume
```

### 2.5. Xem báo cáo so sánh `summary_b200.md` vs `bolt-core` (85.33%)

```bash
cat results_b200_240s/summary_b200.md
```

Các mục cần kiểm tra trong `summary_b200.md`:
- **Validity:** Strict `30/30` và Official 0.01mm `30/30`, `Plans >= 3: 30/30`.
- **Headline η (%) vs `bolt-core` (`theta0` avg 85.33%):** `Δ η (pp)` dương, `Saved (m)` dương, tỷ số `W / T / L`.
- **Freer-Mode Monotonicity:** 0 inversions (`one_way <= bundle_one_way <= free_180`).

---

## 3. Chạy Đề Ẩn Trong Lúc Chấm Chung Kết (Single-Order Competition Mode)

Trong lúc thi thật (chạy 1 đơn hàng ẩn từ BTC), dùng chế độ `--input` để dồn toàn bộ sức mạnh CPU vào **1 đơn hàng duy nhất** (mặc định tối đa `32` threads = `16` slot Sparrow song song cho mỗi seed).

### 3.1. Chạy chuẩn 1 đơn hàng ẩn (khuyên dùng `--multi-seed 2` trên máy >= 32 nhân)

Khi bật `--multi-seed 2` (ví dụ máy 64 nhân → 2 seed chạy song song × 32 nhân/seed = 16 slot Sparrow/seed), script sẽ chấm **cả Strict và Official 0.01mm checker** trên từng seed, tự chọn phương án **hợp lệ tuyệt đối và tốn ít vải nhất**, copy ra `OUT.json` + `REPORT.json`, và in bảng tóm tắt đủ **8 KPI**.

```bash
python tools/run_b200_bench.py \
  --input /path/to/hidden_order.json \
  --mode free_180 \
  --profile max \
  --time-budget 240 \
  --multi-seed 2 \
  --out-dir finals_submit/hidden_free180
```

*(Thay `--mode` thành `one_way`, `bundle_one_way`, hoặc `free_180` đúng theo yêu cầu của BGK.)*

### 3.2. Chạy đề ẩn theo luật Chung kết mới (`W <= 1450 mm`, `max_plies = 80`, `max_table_len = 8000 mm`) & Custom Angles

```bash
python tools/run_b200_bench.py \
  --input /path/to/hidden_order.json \
  --mode free_180 \
  --profile max \
  --time-budget 240 \
  --max-width 1450 \
  --max-plies 80 \
  --max-table-len 8000 \
  --multi-seed 2 \
  --out-dir finals_submit/hidden_w1450_p80_t8m
```

*(Nếu BGK cho thêm `--max-sets` hoặc `--custom-angles '{"M:BODY": 0, "L:SLEEVE": 180}'`, chỉ cần nối thêm vào lệnh trên; `--custom-angles` nhận chuỗi JSON hoặc đường dẫn tới file `.json`.)*

### 3.3. Kiểm tra lại độc lập bằng `finals_core.checker` trước khi nộp file `OUT.json`

```bash
# Kiểm tra Strict (sai số 0, chồng lấn <= 1e-6 mm^2)
python -m finals_core.checker /path/to/hidden_order.json finals_submit/hidden_free180/OUT.json \
  --mode free_180

# Kiểm tra Official (dung sai đề bài 0.01 mm)
python -m finals_core.checker /path/to/hidden_order.json finals_submit/hidden_free180/OUT.json \
  --mode free_180 --official
```

---

## 4. Bảng tham khảo phân bổ nhân CPU (Auto-Partition)

| Tổng CPU Server | Full Benchmark (30 jobs) | Thời gian ước tính (240s/job) | Single-Order (`--multi-seed 1`) | Single-Order (`--multi-seed 2`) |
| ---: | :--- | :---: | :--- | :--- |
| **16 cores** | 2 parallel × 8w (4 slots/job) | ~60 phút | 1 × 16w (8 slots) | 2 × 8w (4 slots/seed) |
| **32 cores** | 4 parallel × 8w (4 slots/job) | ~32 phút | 1 × 32w (16 slots) | 2 × 16w (8 slots/seed) |
| **64 cores** | 8 parallel × 8w (4 slots/job) | ~16 phút | 1 × 32w (16 slots) | 2 × 32w (16 slots/seed) |
| **96 cores** | 12 parallel × 8w (4 slots/job) | ~12 phút | 1 × 32w (16 slots) | 2 × 32w (16 slots/seed) |
| **128 cores** | 16 parallel × 8w (4 slots/job) | ~8 phút | 1 × 32w (16 slots) | 2 × 32w (16 slots/seed) |

> **Mẹo thực chiến:** Nếu máy có 64–128 nhân và muốn mỗi case trong benchmark có hẳn `12` nhân (6 slot Sparrow) thay vì `8` nhân để đẩy `η%` cao hơn nữa, chỉ cần thêm `--workers-per-case 12` (máy 64 nhân sẽ chạy 5 job song song × 12 nhân; máy 128 nhân chạy 10 job song song × 12 nhân).
