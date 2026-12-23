# Kết quả đo G-METRICS & Luật thoát sớm (`early_exit_v2`)

## Cấu hình đo

- **Tập đo**: 200 ca BTC không khóa — ca thứ 101 đến 300 trong danh sách BTC790 (`set_000133` đến `set_000382`, không trùng 100 ca đầu của ROBUST1, không dùng `test_locked`).
- **Thiết lập**: ghép cặp cùng runner Ubuntu 24.04 trên GitHub Actions, 3 CPU pinned, ngân sách 120 s, seed 42, xoay thứ tự `pos % 3` cho 3 cấu hình:
  - **A**: mặc định (không cờ), kèm metrics;
  - **B**: `--early-exit-excess 0.02`;
  - **C**: `--early-exit-excess 0.01`.
- **Kiểm tra unit test Linux (`pytest solver/ checker/`)**: `104 passed in 13.54s` ([run 49613981275](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49613981275)).
- **Kiểm tra metrics stdout / `metrics.json`**: `stdout_json_ok=600/600`, `metrics_json_ok=600/600`, `stdout_matches_metrics=600/600`.

### Link các lượt chạy Actions (tối đa 6 job/acc)

- `lenamkhanhh/geo-sweeps` (slots `[1, 2, 3, 4, 5]`): [49613157786](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49613157786)
- `lenamkhanhh/geo-sweeps` (slots `[0]`): [49613981275](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49613981275)
- `wibulord2k7/geo-sweeps` (slots `[0, 1, 2, 3, 4, 5]`): [49613164560](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49613164560)
- `KenGieth/geo-sweeps` (slots `[0, 1, 2, 3, 4, 5]`): [49613173170](https://github.com/KenGieth/geo-sweeps/actions/runs/49613173170)
- `thegayaic-cpu/geo-sweeps` (slots `[0, 1, 2, 3, 4, 5]`): [49613180512](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49613180512)
- `lenamkhanh070820072-cloud/geo-sweeps` (slots `[0, 1, 2, 3, 4, 5]`): [49613190357](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49613190357)
- `user07080403-lab/geo-sweeps` (slots `[0, 1, 2, 3, 4, 5]`): [49613197546](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49613197546)

## 1. Tổng hợp A / B / C trên 200 ca BTC ghép cặp

| Cấu hình | Tổng bộ (`n`) | Δ so với A (95% CI bootstrap 10k, seed 0) | Thắng / Hòa / Thua | Độ phủ TB | Hợp lệ | Crash / Timeout | Thoát sớm | Wall TB (s) | Wall p50 (s) | Wall p99 (s) | Wall max (s) |
| --- | ---: | --- | :---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| A (mặc định) | **3,872** | — | — | 81.09% | 200/200 | 0 / 0 | 0/200 | 99.61 | 99.09 | 103.01 | 103.25 |
| B (`0.02`) | **3,873** | **+1** (`[-4.00, +6.00]`) | 4 / 193 / 3 | 81.08% | 200/200 | 0 / 0 | 123/200 | 75.77 | 60.51 | 102.84 | 103.16 |
| C (`0.01`) | **3,876** | **+4** (`[+0.00, +9.00]`) | 5 / 194 / 1 | 81.16% | 200/200 | 0 / 0 | 164/200 | 67.14 | 59.54 | 102.71 | 102.96 |

- **B − A**: Δ = `+1` bộ, 95% CI `[-4.00, +6.00]`, Thắng/Hòa/Thua = `4/193/3`, chênh lệch wall TB = `-23.85 s` (trung vị `-38.29 s`).
- **C − A**: Δ = `+4` bộ, 95% CI `[+0.00, +9.00]`, Thắng/Hòa/Thua = `5/194/1`, chênh lệch wall TB = `-32.47 s` (trung vị `-38.78 s`).

## 2. Bảng theo `excess_n1_after_c2r1` từ metrics của A (200 ca)

| Khoảng excess sau C2 vòng 1 | Số ca | Nhánh `c3` / `r2` / `none` | Số ca r2/C3 thêm được bộ | Tổng bộ thêm |
| --- | ---: | :---: | ---: | ---: |
| ≤ 0,5% | 17 | 17 / 0 / 0 | 5 | 5 |
| 0,5–1% | 21 | 21 / 0 / 0 | 0 | 0 |
| 1–2% | 44 | 44 / 0 / 0 | 1 | 1 |
| > 2% | 118 | 0 / 118 / 0 | 0 | 0 |
| **Tổng** | **200** | **82 / 118 / 0** | **6** | **6** |

## 3. Các ca chênh lệch số bộ giữa B/C và A

### `B − A` (7 ca khác 0)

| `case_id` | `n_A` | `n_B` | Δ | `n_after_c2r1` (A) | `excess_n1_after_c2r1` (A) | `next_branch` (A) | Wall A (s) | Wall B (s) |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `set_000134` | 26 | 27 | +1 | 26 | 0.741% | `c3` | 102.41 | 60.90 |
| `set_000138` | 23 | 22 | -1 | 22 | 0.017% | `c3` | 103.25 | 102.40 |
| `set_000169` | 35 | 36 | +1 | 35 | 0.484% | `c3` | 102.67 | 61.01 |
| `set_000191` | 16 | 15 | -1 | 15 | 1.076% | `c3` | 102.52 | 101.93 |
| `set_000220` | 10 | 9 | -1 | 9 | 0.196% | `c3` | 101.35 | 101.14 |
| `set_000281` | 13 | 14 | +1 | 13 | 1.036% | `c3` | 102.03 | 102.08 |
| `set_000326` | 35 | 36 | +1 | 35 | 0.958% | `c3` | 101.83 | 102.74 |

### `C − A` (6 ca khác 0)

| `case_id` | `n_A` | `n_C` | Δ | `n_after_c2r1` (A) | `excess_n1_after_c2r1` (A) | `next_branch` (A) | Wall A (s) | Wall C (s) |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `set_000140` | 11 | 12 | +1 | 11 | 0.461% | `c3` | 101.94 | 60.44 |
| `set_000191` | 16 | 15 | -1 | 15 | 1.076% | `c3` | 102.52 | 59.52 |
| `set_000231` | 20 | 21 | +1 | 20 | 0.188% | `c3` | 101.33 | 101.62 |
| `set_000326` | 35 | 36 | +1 | 35 | 0.958% | `c3` | 101.83 | 102.71 |
| `set_000329` | 35 | 36 | +1 | 35 | 0.236% | `c3` | 102.15 | 102.83 |
| `set_000352` | 36 | 37 | +1 | 36 | 0.266% | `c3` | 101.78 | 61.20 |
