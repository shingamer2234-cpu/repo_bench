# I1 / I2 Summary

## 1. Phần A — I2 (nén nhảy thẳng tới đích trên 30 dải `prep` T1)

| Biến thể | Số ca | `fits` (excess ≤ 1%) | Tổng `fits` | Hợp lệ | Wall TB / Max |
|---|---:|---:|---:|---:|---:|
| I2 (35s, sep=1.005) | 30 | 0/19 | 0/30 | 0/30 (0.0%) | 30.5s / 34.1s |
| V2p-s1005 (T1c, 35s) | 30 | 3/19 | 3/30 | 24/30 (80.0%) | 33.2s / 33.5s |
| V2p-60 (T1b, 60s) | 30 | 5/19 | 5/30 | 28/30 (93.3%) | 58.2s / 58.5s |

- **Quyết định Phần A:** Không đưa I2 vào I1 (0/19 valid `fits`, chỉ 3/30 ca đạt `final_loss = 0` trong Sparrow; dưới cổng ≥ 8/19 và ≥ 95% hợp lệ). Dùng **V2p-s1005** cho `I1d`.

## 2. REF33 × 3 seed (42, 43, 44): `parity_i1` vs `control90` vs `minh` (700)

| Phương pháp | Seed 42 | Seed 43 | Seed 44 | Trung bình 3 seed | Δ vs `control90` | Δ vs `minh` (700) |
|---|---:|---:|---:|---:|---:|---:|
| `parity_i1` | 687 | 689 | 689 | **688.33** | +3.33 | -11.67 |
| `control90` | 685 | 687 | 683 | **685.00** | 0.00 | -15.00 |
| `minh:3` (lưu sẵn, seed 42) | 700 | — | — | **700.00** | +15.00 | 0.00 |

## 3. Thắng / Hòa / Thua so với `minh:3` theo từng seed (REF33)

| Phương pháp | Seed | Tổng bộ | Δ vs `minh` | W / T / L vs `minh` | Ca thua nhất | W / T / L vs `control90` |
|---|---:|---:|---:|---|---:|---|
| `parity_i1` | 42 | 687 | -13 | 2 / 16 / 15 | -1 | 4 / 27 / 2 |
| `parity_i1` | 43 | 689 | -11 | 1 / 20 / 12 | -1 | 3 / 29 / 1 |
| `parity_i1` | 44 | 689 | -11 | 2 / 18 / 13 | -1 | 7 / 25 / 1 |
| `control90` | 42 | 685 | -15 | 0 / 20 / 13 | -2 | — |
| `control90` | 43 | 687 | -13 | 0 / 21 / 12 | -2 | — |
| `control90` | 44 | 683 | -17 | 1 / 15 / 17 | -2 | — |

## 4. DEV40 (seed 42, ghép cặp cùng runner)

| Phương pháp | Số ca | Tổng bộ | Δ vs `control90` | W / T / L | Min / Max Δ | Hợp lệ & Margin | Wall TB / Max |
|---|---:|---:|---:|---|---|---:|---:|
| `parity_i1` | 40 | 995 | +8 | 5 / 33 / 2 | -1 / +6 | 40/40 | 95.6s / 109.8s |
| `control90` | 40 | 987 | +0 | — | — | 40/40 | 88.1s / 100.2s |

## 5. Ablation (REF33, seed 42 — tắt riêng từng cờ)

| Cấu hình | Tổng bộ | Δ vs `parity_i1` full | Đóng góp cờ (full − tắt) | W / T / L vs full | Hợp lệ & Margin | Wall TB / Max |
|---|---:|---:|---:|---|---:|---:|
| `parity_i1` (full) | 687 | 0 | — | — | 33/33 | 103.3s / 107.2s |
| `no_i1a` (tắt STEP3) | 687 | +0 | I1a: +0 | 3 / 27 / 3 | 33/33 | 103.3s / 107.6s |
| `no_i1b` (tắt pad block) | 689 | +2 | I1b: -2 | 4 / 27 / 2 | 33/33 | 102.6s / 107.6s |
| `no_i1d` (tắt V2p-s1005) | 687 | +0 | I1d: +0 | 0 / 33 / 0 | 33/33 | 100.9s / 104.9s |

## 6. Wall max, tỉ lệ hợp lệ & margin

| Tập chạy | Số lượt | Hợp lệ | Margin ≥ 1.0001 mm | Wall TB | Wall Max | Trần 110s |
|---|---:|---:|---:|---:|---:|---|
| REF33 × 3 seed (`parity_i1`) | 99 | 99/99 (100.0%) | 99/99 (100.0%) | 103.2s | 107.16s | ĐẠT |
| REF33 × 3 seed (`control90`) | 99 | 99/99 (100.0%) | 99/99 (100.0%) | 95.0s | 98.83s | ĐẠT |
| DEV40 (`parity_i1`) | 40 | 40/40 (100.0%) | 40/40 (100.0%) | 95.6s | 109.84s | ĐẠT |
| DEV40 (`control90`) | 40 | 40/40 (100.0%) | 40/40 (100.0%) | 88.1s | 100.17s | ĐẠT |
| Ablation REF33 (`no_i1a/b/d`) | 99 | 99/99 (100.0%) | 99/99 (100.0%) | 102.3s | 107.63s | ĐẠT |

## 7. Kết luận cổng (đã khóa trước khi chạy)

- Trung bình REF33 × 3 seed ≥ 690: **688.33** (KHÔNG ĐẠT)
- 100% hợp lệ và margin ≥ 1,0001 mm: **139/139** (ĐẠT)
- Wall ≤ 110 s: max **109.84 s** (ĐẠT)
- DEV40 không giảm so với `control90` chạy cùng lượt: **995 vs 987 (+8)** (ĐẠT)
- **Kết luận cuối:** **FAIL**.
