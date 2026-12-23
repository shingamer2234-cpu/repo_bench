# ROBUST1 Benchmark Summary (`robust1` vs `main 40777b4`)

- **Nhánh / commit code đo**: `robust1` tại commit `221ec4e` (đối chiếu với `main` tại `40777b4`).
- **Overlay `geo-sweeps` (`source_ref`)**: `c9c123a`.
- **Unit test trên Linux (`pytest solver/ checker/`)**: **102/102 PASSED**, `sparrow_i1 --help` OK ([run 49606379943](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49606379943)).
- **Trạng thái 3 cổng**:
  - **Cổng 1 (10 ca Thành lỗi)**: **ĐẠT** — `new = 101` bộ (ngưỡng ≥ 82), `10/10` hợp lệ, wall max `102.59 s`.
  - **Cổng 2 (11 ca Edge ở 120 s, 3 CPU + 1 CPU)**: **ĐẠT** — `3 CPU: 11/11`, `1 CPU: 11/11`, `0` crash, wall max `106.35 s` (≤ 110 s), `unplaceable`: `0.12 s` / `0.16 s` (< 5 s), `dimensions_W_gt_L`: `40 -> 40` (3 CPU) / `40` (1 CPU).
  - **Cổng 3 (100 ca BTC790 đầu tiên ghép cặp)**: **ĐẠT** — Δ = `+3` bộ (ngưỡng ≥ −2), `100/100` hợp lệ, wall max `103.02 s` (≤ 110 s).

## Link các lượt chạy Actions

- `pytest` (Linux): [49606379943](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49606379943)
- **Lượt 1 (`thanh10`, ghép cặp)**: [49605420687](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49605420687)
- **Lượt 2 (`edge3` 3 CPU ghép cặp + `edge1` 1 CPU)**: [49606403356](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49606403356), [49606427671](https://github.com/KenGieth/geo-sweeps/actions/runs/49606427671)
- **Lượt 3 (`btc100`, 6 repo ghép cặp)**: [49606452521](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49606452521), [49606478778](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49606478778), [49606508911](https://github.com/KenGieth/geo-sweeps/actions/runs/49606508911), [49606531324](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49606531324), [49606558045](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49606558045), [49606579719](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49606579719)
- **Lượt 4 (`thanh100`, 6 repo bản mới)**: [49608425906](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49608425906), [49608450697](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49608450697), [49608477012](https://github.com/KenGieth/geo-sweeps/actions/runs/49608477012), [49608501175](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49608501175), [49608524792](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49608524792), [49608548685](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49608548685)

## 1. Lượt đo 1: 10 ca Thành lỗi (ghép cặp, 3 CPU, 120 s)

| # | Nhóm | File | `U` | `old` (`40777b4`) | `new` (`robust1`) | Δ | `old` wall (s) | `new` wall (s) | `new` source | `c1_reject_reasons` |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 12 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0327.json` | 17 | 7 | **10** | +3 | 60.23 | 99.54 | `c2_blocks` | `sparrow_error_rc_-2:3, sparrow_timeout:4` |
| 13 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0341.json` | 18 | 6 | **11** | +5 | 60.25 | 102.59 | `c3_i1d` | `sparrow_timeout:4` |
| 14 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0372.json` | 19 | 7 | **10** | +3 | 60.37 | 85.16 | `c2_blocks` | `budget_too_small:1, sparrow_timeout:4` |
| 15 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0450.json` | 27 | 8 | **15** | +7 | 60.30 | 84.34 | `c2_blocks` | `budget_too_small:1, sparrow_timeout:4` |
| 16 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0462.json` | 14 | 5 | **8** | +3 | 60.26 | 84.46 | `c2_blocks` | `budget_too_small:1, sparrow_timeout:4` |
| 17 | `DPV_OUTWARD_SIMPLIFY_SERRATION` | `dpv_0497.json` | 12 | 5 | **7** | +2 | 60.30 | 84.76 | `c2_blocks` | `budget_too_small:1, sparrow_timeout:4` |
| 30 | `LNK_DIRECT_TRIG_HIGH_VERTEX` | `lnk_0314.json` | 18 | 9 | **12** | +3 | 60.29 | 102.38 | `c2_blocks` | `sparrow_timeout:4` |
| 33 | `LNK_DIRECT_TRIG_HIGH_VERTEX` | `lnk_0430.json` | 15 | 7 | **7** | +0 | 60.40 | 100.83 | `baseline` | `sparrow_timeout:4` |
| 34 | `LNK_DIRECT_TRIG_HIGH_VERTEX` | `lnk_0457.json` | 13 | 7 | **8** | +1 | 60.39 | 85.37 | `c2_blocks` | `budget_too_small:1, sparrow_timeout:4` |
| 35 | `LNK_DIRECT_TRIG_HIGH_VERTEX` | `lnk_0482.json` | 18 | 11 | **13** | +2 | 60.32 | 85.62 | `c2_profile_plus1` | `budget_too_small:1, sparrow_timeout:4` |
| **Tổng** | **10 ca** | — | **171** | **72** (10/10) | **101** (10/10) | **+29** | max 60.40 | max 102.59 | — | **Cổng 1: ĐẠT** |

### Phân bố `c1_reject_reasons` trên 10 ca lỗi

| Lý do bị loại | Số lượt (C1 thường: r1 + r2) | Số lượt (C1 proxy) | Ghi chú |
| --- | ---: | ---: | --- |
| `budget_too_small` | 6 | 0 | Các slot k còn lại của C1 r2 sau khi proxy đã dùng phần lớn ngân sách (< 4 s) |
| `sparrow_error_rc_-2` | 3 | 2 | Sparrow nhận SIGINT ở r2 (3 lượt trên dpv_0327) hoặc proxy (2 lượt trên lnk_0430) và thoát trước khi xuất JSON |
| `sparrow_timeout` | 40 | 0 | 40/40 lượt C1 vòng 1 (10 ca × 4 khối k=1..4): Sparrow khởi tạo/tối ưu trên đa giác răng cưa/nhiều đỉnh vượt mốc SIGINT+kill của slot ~15 s |

- **Kết quả cứu**: 9/10 ca được **proxy an toàn (A2)** dựng thành công khối hợp lệ (đã kiểm lại bằng hình gốc qua checker + margin ≥ 1,0001 mm) rồi đi tiếp C2/C3 (`+29` bộ tổng). Ca còn lại (`lnk_0430`) chạy **fallback legacy (A3)** đủ 18,9 s và dừng gọn ở 100,83 s.

## 2. Lượt đo 2: Bộ Edge 11 ca ở 120 s (3 CPU ghép cặp + 1 CPU)

| File | `old` 3 CPU (`n`, wall) | `new` 3 CPU (`n`, wall, `w`) | `new` 1 CPU (`n`, wall, `w`) | Hợp lệ (3C / 1C) | `new` source / ghi chú |
| --- | --- | --- | --- | --- | --- |
| `40pieces_256vertices_UB44.json` | 12 (59.92s) | 12 (106.35s, w=3) | 12 (104.27s, w=1) | OK / OK | `baseline` |
| `circles.json` | 28 (97.40s) | 28 (97.41s, w=3) | 28 (96.95s, w=1) | OK / OK | `baseline` |
| `dimensions_W_gt_L.json` | 40 (96.52s) | 40 (96.72s, w=3) | 40 (96.65s, w=1) | OK / OK | `baseline` (swap W>L) |
| `early_atomic_kill115.json` | 540 (97.30s) | 540 (97.28s, w=3) | 540 (96.80s, w=1) | OK / OK | `baseline` |
| `many_circles.json` | 20 (97.13s) | 20 (97.11s, w=3) | 20 (97.00s, w=1) | OK / OK | `baseline` |
| `one_core.json` | 540 (97.49s) | 540 (97.48s, w=3) | 540 (97.28s, w=1) | OK / OK | `baseline` |
| `one_piece_type.json` | 84 (96.68s) | 84 (96.73s, w=3) | 84 (96.82s, w=1) | OK / OK | `baseline` |
| `serialization_precision.json` | 2343 (97.94s) | 2343 (97.89s, w=3) | 2343 (98.09s, w=1) | OK / OK | `baseline` |
| `two_cores_noAVX2_branch.json` | 540 (97.20s) | 540 (97.31s, w=3) | 540 (97.98s, w=1) | OK / OK | `baseline` |
| `unplaceable.json` | 0 (12.03s) | 0 (0.12s, w=3) | 0 (0.16s, w=1) | OK / OK | `unplaceable_fast_exit` |
| `very_narrow.json` | 110 (100.63s) | 110 (100.69s, w=3) | 110 (100.60s, w=1) | OK / OK | `baseline` |

- **Cổng 2: ĐẠT** — 3 CPU: `11/11` hợp lệ, 0 crash, wall max `106.35 s`; 1 CPU: `11/11` hợp lệ, 0 crash, wall max `104.27 s` (tự nhận đúng `workers=1` trên 11/11 ca); `unplaceable.json`: `0.12 s` (3 CPU) và `0.16 s` (1 CPU) (giảm từ `12.03 s`); `dimensions_W_gt_L.json`: `40 -> 40` (3 CPU) / `40` (1 CPU).

## 3. Lượt đo 3: 100 ca BTC không khóa đầu tiên (BTC790, ghép cặp 3 CPU, 120 s)

| Bản | Tổng bộ (`n`) | Độ phủ TB | Hợp lệ (`valid` & margin ≥ 1,0001 mm) | Crash | Timeout | Wall p50 (s) | Wall p99 (s) | Wall max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `old` (`main 40777b4`) | **1,900** | 81.31% | 100/100 | 0 | 0 | 98.91 | 102.72 | 103.04 |
| `new` (`robust1 221ec4e`) | **1,903** | 81.40% | 100/100 | 0 | 0 | 98.81 | 102.81 | 103.02 |

- **Δ ghép cặp (`new − old`)**: **`+3` bộ** (95% bootstrap CI 10.000 lần seed 0: `[+0.0, +7.0]`, Thắng/Hòa/Thua = `3/97/0`). **Cổng 3 (Δ ≥ −2, 100/100 hợp lệ, wall max ≤ 110 s): ĐẠT**.

## 4. Lượt đo 4: Thanh100 đầy đủ (100 ca, bản `new`, so với `default` cũ ở `bench/thanh100`)

| Bản | Tổng bộ (`n`) | Độ phủ TB | Hợp lệ | Crash | Timeout | Ca `< 50%` | Wall p50 (s) | Wall p99 (s) | Wall max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `old` (`main`, `bench/thanh100`) | **1,639** | 66.10% | 100/100 | 0 | 0 | 19 | 98.14 | 102.48 | 103.18 |
| `new` (`robust1 221ec4e`) | **1,674** | 67.90% | 100/100 | 0 | 0 | 11 | 98.16 | 103.21 | 104.73 |

- **So với `default` cũ**: **`+35` bộ** (`+1.80 pp` độ phủ TB; Thắng/Hòa/Thua = `18/77/5`; so với `legacy` = `1,358` bộ là **`+316` bộ**). Số ca độ phủ `< 50%` giảm từ `19` xuống **`11`**.

### Chi tiết 21 nhóm trên Thanh100 (`new` vs `old` default)

| Set | Nhóm (`class`) | Số ca | `old` tổng bộ | `new` tổng bộ | Δ | `old` độ phủ TB | `new` độ phủ TB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Gen_test` | `ANTI_SOLVER_TRAPS` | 5 | 122 | **124** | +2 | 71.57% | 72.65% |
| `Gen_test` | `CONCAVE_HOST_GUEST` | 5 | 130 | **130** | +0 | 69.78% | 69.93% |
| `Gen_test` | `HIGH_VERTEX_CURVED` | 5 | 36 | **36** | +0 | 76.91% | 76.91% |
| `Gen_test` | `LONG_THIN_SLIVERS_INTERLOCK` | 5 | 43 | **43** | +0 | 71.84% | 71.84% |
| `Gen_test` | `MICRO_FRAGMENTS` | 5 | 145 | **145** | +0 | 86.31% | 86.31% |
| `Gen_test` | `MULTI_SCALE_CIRCLES` | 5 | 54 | **54** | +0 | 78.38% | 78.38% |
| `Gen_test` | `OBLIQUE_TILTED_NON_ORTHO` | 5 | 82 | **81** | -1 | 71.82% | 71.25% |
| `Gen_test` | `WEIRD_STAR_ORGANIC_HYBRID` | 5 | 55 | **55** | +0 | 66.04% | 66.04% |
| `Gen_test_2` | `DPV_MANY_TYPES_NFP_EXPLOSION` | 8 | 139 | **140** | +1 | 61.30% | 61.68% |
| `Gen_test_2` | `DPV_NON_90_ANGLE_TRAP` | 6 | 101 | **101** | +0 | 66.89% | 66.89% |
| `Gen_test_2` | `DPV_OUTWARD_SIMPLIFY_SERRATION` | 6 | 38 | **62** | +24 | 35.27% | 56.33% |
| `Gen_test_2` | `DPV_POLYLABEL_THIN_CAVITY_TRAP` | 6 | 77 | **77** | +0 | 43.55% | 43.55% |
| `Gen_test_2` | `LNK_82PCT_DENSITY_CLIFF` | 6 | 128 | **129** | +1 | 43.61% | 43.95% |
| `Gen_test_2` | `LNK_DIRECT_TRIG_HIGH_VERTEX` | 6 | 50 | **58** | +8 | 57.42% | 65.37% |
| `Gen_test_2` | `LNK_LONG_THIN_SWARM_360` | 6 | 159 | **159** | +0 | 75.85% | 75.85% |
| `Gen_test_2` | `LNK_MULTI_SCALE_CIRCLES_CONCAVE` | 6 | 87 | **88** | +1 | 68.76% | 69.13% |
| `gen_circle_test` | `BIMODAL_LARGE_TINY` | 2 | 14 | **14** | +0 | 78.00% | 78.00% |
| `gen_circle_test` | `MICRO_SWARM_HIGH_QTY` | 2 | 75 | **75** | +0 | 81.87% | 81.87% |
| `gen_circle_test` | `MULTI_SCALE_APOLLONIAN` | 2 | 46 | **46** | +0 | 85.00% | 85.00% |
| `gen_circle_test` | `NEAR_W_GAP_TRAPS` | 2 | 25 | **24** | -1 | 82.36% | 80.08% |
| `gen_circle_test` | `UNIFORM_HEX_PACKING` | 2 | 33 | **33** | +0 | 77.11% | 77.11% |
