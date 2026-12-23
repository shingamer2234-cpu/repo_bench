# BTC 1000 Benchmark Summary: `parity_i1` vs `default` (`solver/solve.py`)

Pairing: same runner, seed 42, 3 CPU, hard budget 120 s, unchanged checker + margin ≥ 1.0001 mm | Bootstrap: 10,000 resamples, seed 0.

## Bước 1: 790 ca BTC không khóa

| Phương pháp | Số ca | Tổng bộ | Độ phủ TB | Hợp lệ & Margin | Wall TB / Max |
|---|---:|---:|---:|---:|---:|
| `default` (`solver/solve.py`) | 790 | 14,635 | 80.30% | 790/790 (100.00%) | 90.5s / 92.61s |
| `parity_i1` (mọi cờ bật) | 790 | **14,793** | **81.13%** | 790/790 (100.00%) | 103.1s / 110.76s |

- **Δ tổng bộ (`parity_i1 − default`):** **+158** (TB `+0.2000` bộ/ca)
- **CI 95% bootstrap (10.000 lần, seed 0):** tổng **[+130.0, +186.0]** (TB/ca `[+0.1646, +0.2354]`)
- **Thắng / Hòa / Thua:** **190 / 565 / 35** | Ca thua nặng nhất: **-2** (`set_000313`) | Ca thắng lớn nhất: **+2** (`set_000202`)
- **Cổng sang Bước 2 (Δ > 0, CI_low > 0, 100% hợp lệ, wall ≤ 110 s):** **FAIL** (Δ=+158, CI_low=+130.0, valid=790/790, wall_max=110.76s).
  - Chi tiết `wall > 110 s`: **789/790 ca ≤ 108,34 s**; duy nhất **1 ca** (`set_000749`, `wall = 110.761 s`, gồm `c3_s = 47.378 s` + `final_s = 3.028 s` sau khi `c3_i1d` cải thiện nghiệm ngay sát `work_deadline = 106 s`) vượt trần 110 s **0,761 s** (vẫn dưới trần cứng 120 s). Dừng ở Mốc 1 theo đúng cổng đã khóa, không chạy Bước 2 (210 ca locked).
