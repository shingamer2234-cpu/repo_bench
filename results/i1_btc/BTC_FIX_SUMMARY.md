# BTC 1000 Timefix Summary: `parity_i1` (hạn C3 103 s / hoàn thiện 107 s) vs `default` (`solver/solve.py`)

Pairing: same runner, seed 42, 3 CPU, hard budget 120 s, unchanged checker + margin ≥ 1.0001 mm | Bootstrap: 10,000 resamples, seed 0.

## Bước 1: 790 ca BTC không khóa (đối chiếu với lượt trước `2c4db71`)

| Lượt / Phương pháp | Tổng bộ | Độ phủ TB | Δ vs `default` | CI 95% bootstrap | W / T / L (thua nhất) | Hợp lệ & Margin | Wall p50 / p99 / max |
|---|---:|---:|---:|---|---|---:|---:|
| `2c4db71` `default` | 14,635 | 80.30% | 0 | — | — | 790/790 | 90.4s / 91.8s / 92.61s |
| `2c4db71` `parity_i1` (trước sửa giờ) | 14,793 | 81.13% | +158 | [+130.0, +186.0] | 190/565/35 (-2) | 790/790 | 102.1s / 107.3s / 110.76s |
| **Timefix** `default` | 14,637 | 80.30% | 0 | — | — | 790/790 | 90.3s / 91.8s / 92.32s |
| **Timefix** `parity_i1` (103s/107s) | **14,794** | **81.13%** | **+157** | **[+129.0, +185.0]** | 188/569/33 (-2, `set_000313`) | 790/790 | **99.0s / 103.0s / 103.44s** |

- **Cổng sang Bước 2 (Δ > 0, CI_low > 0, 100% hợp lệ & margin, mọi ca wall ≤ 110 s):** **PASS** (Δ=+157, CI_low=+129.0, valid=790/790, wall_max=103.44s).

## Bước 2: 210 ca BTC thuộc tập khóa (chạy đúng 1 lần, không phân tích từng ca)

| Phương pháp | Số ca | Tổng bộ | Độ phủ TB | Δ vs `default` | CI 95% bootstrap | W / T / L | Hợp lệ & Margin | Wall p50 / p99 / max |
|---|---:|---:|---:|---:|---|---|---:|---:|
| `default` (`solver/solve.py`) | 210 | 3,978 | 80.56% | 0 | — | — | 210/210 | 90.4s / 91.5s / 92.24s |
| `parity_i1` (103s/107s) | 210 | **4,018** | **81.29%** | **+40** | [+28.0, +53.0] | 41/166/3 | 210/210 | 99.1s / 103.0s / 103.87s |

## Tổng hợp đủ 1000 ca BTC (790 không khóa + 210 khóa)

| Phương pháp | Số ca | Tổng bộ | Độ phủ TB | Δ vs `default` cùng lượt | Δ vs số cũ (18.606 / 80,32%) | Hợp lệ & Margin | Wall p50 / p99 / max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `default` cũ (tham chiếu) | 1000 | 18,606 | 80.32% | — | 0 (0.00 pp) | — | — |
| `default` (`solver/solve.py`, cùng lượt) | 1000 | 18,615 | 80.36% | 0 | +9 (+0.04 pp) | 1000/1000 | 90.4s / 91.8s / 92.32s |
| `parity_i1` (103s/107s) | 1000 | **18,812** | **81.17%** | **+197** | **+206 (+0.85 pp)** | **1000/1000** | **99.0s / 103.1s / 103.87s** |

- **1000 ca ghép cặp (`parity_i1 − default`):** Δ tổng **+197** (TB `+0.1970` bộ/ca) | CI 95% bootstrap: **[+166.0, +228.0]** (TB/ca `[+0.1660, +0.2280]`) | W / T / L: **229 / 735 / 36**.
