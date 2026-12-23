# Hybrid-BSZ 300s (BOLT + Chế độ Hướng Vải B/S/Z + Tối ưu 300s cho Chung kết)

Bản nâng cấp sạch trên nền `experiments/hybrid_v1/` (giữ nguyên 100% thư mục `experiments/hybrid_v1/frozen/` — vượt 81/81 SHA-256), kết hợp hai mục tiêu Chung kết:

1. **Hỗ trợ đầy đủ 3 chế độ hướng vải cấp bộ (`B`, `S`, `Z`)** + góc gốc từng mảnh (`XOAY` / `base_angle`) trên toàn bộ 5 lớp thuật toán và bộ kiểm chứng độc lập.
2. **Kiến trúc Hai Pha cho ngân sách 300 giây (`--profile 300s`)** nhằm đẩy độ phủ BTC-1000 từ nền `83,02%` (120s) / `83,61%` (V1 300s) lên vùng mục tiêu **`85% – 86%+`**.

## Kiến trúc 300s Hai Pha (tương thích cả `Z`, `B`, `S`)

- **Pha 1 (`0s -> 135s`, chạy song song 2A + 2B):**
  - **Nhánh 2B (`tile_layout.py`, `profile="300s"`):**
    - Bỏ giới hạn `runs = workers // 2` -> chạy song song **2 cỡ ô khác nhau** (`ITEMS_PER_TILE = 84`, tăng từ `56`) kèm ứng viên xoay liên tục trong chế độ `Z`.
    - Siết khe đệm an toàn (`SEAM 1.020 -> 1.008`, `SEPARATION 1.022 -> 1.012`, `SQUEEZE_SEPARATION 1.015 -> 1.006`, `HEIGHT_TRIM 0.03 -> 0.01`) để thu hồi vùng `1,002–1,021 mm` bị bỏ phí ở V1.
    - Nới ngưỡng nén `SQUEEZE_REACH 1.02 -> 1.045`, tăng vòng nén lên `18s` và chỉ dừng khi 2 vòng liên tiếp không tiến triển.
    - Liên tục xuất dải ứng viên `(n_best + 1)` ngắn nhất ra `.n1_cand.json`.
  - **Nhánh 2A (`parity_i1.py` + `world2.py` + `pace_kernel.py`):**
    - Gỡ khóa 22s của `world2` lên `55s` và nới cửa sổ `excess` lên `8%`.
    - Siết khe `pace_kernel.py` (L-BFGS-B) từ `clearance=1.03, resolution=4` (khe thực ~`1,050 mm`) xuống **`clearance=1.008, quad_segs=8`** (khe thực ~`1,013 mm`), vẫn khóa cứng `gradient[:, 2] = 0` cho `B`/`S`.
    - Xuất ứng viên `(n_best + 1)` ra `.n1_cand.json`.
- **Pha 2 (`135s -> 295s`, TRUYỀN ĐUỐC dồn toàn bộ 3 CPU — `src/phase2_search.py`):**
  - **Tầng 2.1 — Nén ấm toàn tấm bỏ mọi đường nối + Gap Annealing (`1.005 -> 1.0025 mm`)** trên 3 CPU từ dải `(n_best + 1)` ngắn nhất giữa 2B và 2A.
  - **Tầng 2.2 — L-BFGS-B khe chặt (`1.008 mm`) + Basin Hopping** (kích Sparrow 7–9s ↔ L-BFGS-B, tối đa 3 nhịp) khi độ dư `≤ 3,5%`.
  - **Tầng 2.3 — Nén thẳng toàn tấm không qua khối (`Whole-Sheet Cold Continuous Sparrow`, 3 CPU)** cho mọi ca có `(n_best + 1) × số_mảnh/bộ ≤ 480` (chiếm **> 550 / 1.000 ca BTC**, nơi mỗi `+1 bộ` tăng trung bình `+5,5%` đến `+7,9%` độ phủ!).
  - **Tầng 2.4 — Lặp ô 3 CPU sâu (`deep_tile_3cpu`)** cho ca đông mảnh (`> 480` mảnh).
  - Nếu lọt `n_best + 1` sớm -> lập tức lưu nghiệm (đã qua `bsz_checker` + `margin >= 1,0001 mm`) và quay lại săn **`n_best + 2`**!

## Cách chạy & Đánh giá trên BTC-1000

### 1. Kiểm tra toàn vẹn & chạy unit test (Windows hoặc Linux)

```bash
python experiments/hybrid_bsz/run_bsz.py --verify-only
pytest -v experiments/hybrid_bsz/tests/test_bsz.py
python experiments/hybrid_bsz/eval_btc.py splits
```

### 2. Cài runtime `spyrrow` vá & chạy thử trên Linux (Ubuntu 24.04, Python 3.12, 3 CPU)

```bash
# Cài wheel spyrrow vá 1 lần duy nhất
python experiments/hybrid_bsz/run_bsz.py --prepare-runtime

# Giải 1 ca BTC ở 300s (chế độ Z, B, hoặc S)
python experiments/hybrid_bsz/run_bsz.py \
  --input bench/data/btc/set_000000.json \
  --output out_300s.json \
  --mode Z --budget 300 --profile 300s --seed 42
```

### 3. Đánh giá phân tầng (`dev50` -> `dev100` -> `btc1000`)

```bash
# Chạy nhanh 50 ca đại diện (có thể chia shard song song trên nhiều máy)
python experiments/hybrid_bsz/eval_btc.py run \
  --suite dev50 --shard 1/5 --mode Z --budget 300 --profile 300s \
  --out-dir results/bsz_300s_dev50/s1 --resume

# Tổng hợp báo cáo đối chứng từng ca so với guard1000 (120s: 83.0177%)
python experiments/hybrid_bsz/eval_btc.py report \
  results/bsz_300s_dev50/*/rows.jsonl \
  --out-md results/bsz_300s_dev50/REPORT.md \
  --out-json results/bsz_300s_dev50/summary.json
```

Hoặc kích hoạt trực tiếp GitHub Actions workflow `.github/workflows/bsz-300s-bench.yml` (chọn `suite=dev50` / `dev100` / `btc1000`, `mode=Z|B|S`, `budget=300`, `profile=300s`, `shards=10|20|100`) để chạy song song trên `ubuntu-24.04` và tự động xuất bảng đối chứng kèm khoảng tin cậy 95%.
