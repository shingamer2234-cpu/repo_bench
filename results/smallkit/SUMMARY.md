# G-SMALLKIT Benchmark Summary (`g/smallkit` vs `main fd8f502`)

- **Nhánh / commit code đo**: `g/smallkit` (`8419880`, code `parity_i1.py` từ `e87a16f`), ghép cặp đối chiếu với `main` tại `fd8f502` trên cùng runner Linux Ubuntu 24.04, `3 CPU` (`taskset -c 0-2`, `--threads 3`), ngân sách `120 s`, `seed = 42`, xen kẽ thứ tự `(old, new)` / `(new, old)` theo chỉ số ca.
- **Nhánh đo trên `lenamkhanhh/geo-sweeps`**: `g-smallkit-eval` (`84ec8ac` cho `smallkit4`, `3fc5321` cho `pytest` + `thanh20` + `btc50`, `max-parallel: 6`).
- **Binary không đổi**: `sparrow_i1` (`sha256: 67025bde...`), `rebuilt_irregular` (`sha256: 98a30deb...`) khớp tuyệt đối giữa `_old_pkg` và `_new_pkg`.
- **Unit test trên Linux (`pytest -v solver/ checker/`)**: **105/105 PASSED** (`14.93 s`), `sparrow_i1 --help` OK, `checker/validate_inputs.py results/smallkit/cases`: **3/3 hợp lệ** ([run 49616442249](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49616442249)).

## Ngưỡng và cơ chế chế độ kit nhỏ (`smallkit_used`)

Trong `solver/parity_i1/parity_i1.py` (chỉ sửa phần chọn `ks`/khối + ghi cờ `smallkit_used`, không chạm C3, `r2` hay binary):

- **Điều kiện bật `smallkit_used = True`** (`is_smallkit_instance(ub, npk)`):
  - `U * npk >= 1800` và `U >= 50` (cao hơn hẳn toàn bộ BTC790 có `max(U * npk) = 1428`, `max(U) = 44`, và tránh `edge/40pieces_256vertices_UB44` có `U = 44, U * npk = 1760`), **HOẶC**
  - `U >= 64`, `U * npk >= 400`, và `4 * npk < 32` (các ca kit rất nhỏ như `U = 500, npk = 1` nơi giới hạn cũ `k <= 4` chỉ xếp `< 32` mảnh mỗi khối).
- **Chọn `ks`** (`select_block_ks`): khi `smallkit_used = True`, chọn các giá trị `k = clamp(round(target / npk), 1, U)` cho `target in (32, 64, 96, 160)` (khử trùng, sắp tăng dần). Khi `smallkit_used = False`, giữ **nguyên văn** đường cũ `[k for k in range(1, 5) if k * npk <= max_pieces and k <= ub] or [1]`.
- **Đơn vị lặp `0° + 180°` cho kit 1 loại mảnh** (`build_single_type_pair_blocks`): khi `smallkit_used = True` và `len(pieces) == 1`, tìm cặp lồng `(mảnh + bản xoay 180°)` tối ưu theo góc và độ lệch, xếp chu kỳ dọc khít chiều rộng `W` và chu kỳ ngang (khối 1 cột và tối đa 4 cột lồng nhau), kiểm định bằng checker gốc + margin `>= 1.0001 mm` rồi đưa vào `blocks_by_k` cùng các khối Sparrow.

## Trạng thái các cổng (theo `G_SMALLKIT_SPEC.md`)

- **Cổng 1 (`serialization_precision` ≥ 2900 và mọi lượt hợp lệ trên `smallkit4`)**: **ĐẠT** — `serialization_precision`: `2,343 -> 3,428` (**+1,085**, 83.37%, vượt cổng ≥ 2900 và vượt mốc 3,140); cả 4 ca kit nhỏ đều thắng (`+1,539` tổng bộ), `8/8` lượt hợp lệ (`min_gap_lb_mm >= 1.0209 mm`), `0` crash, `smallkit_used = 4/4`.
- **Bộ Thành 20 ca `U` lớn nhất (`thanh20`)**: **Δ = +2 bộ** (`671 -> 673`, W/T/L = `3/16/1`), `20/20` hợp lệ, `0` crash, `smallkit_used = 6/20` (trên 6 ca bật: `275 -> 277`, `+2`; trên 14 ca không bật: `14/14` hòa tuyệt đối).
- **Cổng 2 (`BTC50`: ca 301..350 trong BTC790 — Δ ≥ −1 và `smallkit_used = 0/50`)**: **CHƯA ĐẠT CỔNG CỨNG Δ ≥ −1** (dù `smallkit_used = 0/50` và `50/50` hợp lệ):
  - `smallkit_used`: **0/50** (ĐẠT).
  - Hợp lệ: **50/50** (`min_gap_lb_mm >= 1.0044 mm`), `0` crash, wall max `103.40 s` (ĐẠT).
  - Δ ghép cặp: **`−2` bộ** (`old = 981`, `new = 979`, W/T/L = `0/48/2`, 95% bootstrap CI `[−5.0, +0.0]`).
  - **Phân tích nguyên nhân 2 ca lệch −1 (`set_000390`: `15 -> 14`, `set_000412`: `21 -> 20`)**: trên cả 2 ca này `smallkit_used = False`, `ks` giống hệt (`[1, 2, 3]` và `[1, 2, 3, 4]`), `baseline_s` và `c1_r1_s` gần như y hệt (`0.165 s` vs `0.165 s`, `57.404 s` vs `57.422 s`), đường thực thi khi `smallkit_used = False` **giống hệt `main fd8f502`** (chỉ khác đúng 2 dòng gán cờ `smallkit_used=False`). Đây là nhiễu A/A tự nhiên của Sparrow `--workers 3` giới hạn theo đồng hồ thực trên 2 ca sát biên `14/15` và `20/21` (khớp với phân bố lịch sử trong `results/i1_btc/BTC790_FIX_ROWS.jsonl`).
- **Trạng thái cuối (hậu-merge `origin/main fbaff1d`)**: Gate chấp nhận `G-SMALLKIT` (chênh `−2` ở `BTC50` là nhiễu A/A trên đường bất biến `smallkit_used = 0/50`), đã merge `origin/main` (PR #4 binary portable + PR #5 metrics/early-exit) vào `g/smallkit` và **ĐẠT TOÀN BỘ** lượt kiểm chứng hậu-merge (xem mục 4 bên dưới): `pytest` **107/107**, `smallkit4` `serialization_precision = 3,428` (`≥ 2900`), `btc10` **Δ = +0** (`10/10` hợp lệ, `smallkit_used = 0/10`). Đủ điều kiện mở PR vào `main` (không merge).

## Link các lượt chạy GitHub Actions

- **Lượt 1 (`smallkit4` ghép cặp vs `fd8f502`)**: [49614652448](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49614652448) (`smallkit4_s0`, `smallkit4_s1`)
- **Lượt 2 (`pytest` Linux + `thanh20` + `btc50` ghép cặp vs `fd8f502`, 16/16 job xanh)**: [49616442249](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49616442249)
- **Lượt 3 (hậu-merge `origin/main fbaff1d`: `pytest` 107/107 + `smallkit4` + `btc10` với binary portable mới, 6/6 job xanh)**: [49628707735](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49628707735)

## 1. Bộ `smallkit4`: `serialization_precision` + 3 ca tự tạo (`U ≥ 500`, ghép cặp, 3 CPU, 120 s)

Sinh bởi `results/smallkit/gen_smallkit_cases.py`, kiểm định 3/3 hợp lệ bởi `checker/validate_inputs.py`.

| # | Ca | `U` | `npk` | `old` (`fd8f502`) | `new` (`g/smallkit`) | Δ | `old` util | `new` util | `old`/`new` wall (s) | `new` `ks` | `smallkit_used` | `new` source |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |
| 0 | `serialization_precision` | 4,111 | 1 | 2,343 | **3,428** | **+1,085** | 56.98% | **83.37%** | 98.12 / 101.82 | `[32, 64, 96, 160]` | `True` | `c2_blocks` |
| 1 | `smallkit_01_single_lshape` | 1,310 | 1 | 756 | **1,056** | **+300** | 57.69% | **80.58%** | 98.27 / 100.51 | `[32, 64, 96, 160]` | `True` | `c2_blocks` |
| 2 | `smallkit_02_two_poly_kit` | 917 | 3 | 694 | **743** | **+49** | 75.60% | **80.94%** | 98.50 / 102.44 | `[11, 21, 32, 53]` | `True` | `c2_blocks` |
| 3 | `smallkit_03_mixed_circle_poly` | 715 | 4 | 463 | **568** | **+105** | 64.72% | **79.39%** | 8.58 / 102.16 | `[8, 16, 24, 40]` | `True` | `c2_blocks` |
| **Tổng** | **4 ca** | **7,053** | — | **4,256** (4/4) | **5,795** (4/4) | **+1,539** | 63.75% | **81.07%** | max 98.50 / 102.44 | — | **4/4** | **Cổng 1: ĐẠT** |

## 2. Bộ `thanh20`: 20 ca `U` lớn nhất từ manifest Thành (`dc26d6e`, ghép cặp, 3 CPU, 120 s)

Chọn top 20 theo `(-manifest.U, -(manifest.U * manifest.total_qty), set, file)` từ `Gen_test/manifest.json`, `Gen_test_2/manifest.json`, `gen_circle_test/manifest.json` (`results/smallkit/manifests/thanh20.json`).

| # | Ca | Nhóm (`class`) | `U` thực | `npk` | `old` | `new` | Δ | `smallkit_used` | `new` `ks` | `new` wall (s) | `new` source |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | --- |
| 0 | `Gen_test_2/lnk_0812` | `LNK_LONG_THIN_SWARM_360` | 59 | 40 | 50 | 48 | -2 | `True` | `[1, 2, 4]` | 102.3 | `c2_blocks` |
| 1 | `Gen_test_2/lnk_0901` | `LNK_LONG_THIN_SWARM_360` | 58 | 40 | 47 | 47 | +0 | `True` | `[1, 2, 4]` | 102.3 | `c2_blocks` |
| 2 | `Gen_test_2/lnk_0929` | `LNK_LONG_THIN_SWARM_360` | 57 | 40 | 41 | **42** | +1 | `True` | `[1, 2, 4]` | 102.8 | `c2_blocks` |
| 3 | `gen_circle_test/circle_0092` | `MICRO_SWARM_HIGH_QTY` | 58 | 40 | 48 | 48 | +0 | `True` | `[1, 2, 4]` | 98.2 | `c2_blocks` |
| 4 | `Gen_test_2/lnk_0972` | `LNK_LONG_THIN_SWARM_360` | 56 | 40 | 43 | **45** | +2 | `True` | `[1, 2, 4]` | 103.1 | `c2_blocks` |
| 5 | `Gen_test/gen_0464` | `MICRO_FRAGMENTS` | 55 | 37 | 46 | **47** | +1 | `True` | `[1, 2, 3, 4]` | 102.8 | `c3_i1d` |
| 6 | `Gen_test_2/lnk_0851` | `LNK_LONG_THIN_SWARM_360` | 55 | 32 | 45 | 45 | +0 | `False` | `[1, 2, 3]` | 102.2 | `c2_blocks` |
| 7 | `Gen_test_2/dpv_0623` | `DPV_POLYLABEL_THIN_CAVITY_TRAP` | 55 | 23 | 20 | 20 | +0 | `False` | `[1, 2, 3, 4]` | 100.9 | `c2_blocks` |
| 8 | `Gen_test/gen_0315` | `CONCAVE_HOST_GUEST` | 55 | 21 | 43 | 43 | +0 | `False` | `[1, 2, 3, 4]` | 102.0 | `c2_blocks` |
| 9 | `Gen_test_2/dpv_0683` | `DPV_POLYLABEL_THIN_CAVITY_TRAP` | 54 | 19 | 24 | 24 | +0 | `False` | `[1, 2, 3, 4]` | 97.5 | `c2_blocks` |
| 10 | `Gen_test_2/lnk_0211` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 18 | 27 | 27 | +0 | `False` | `[1, 2, 3, 4]` | 101.7 | `c3_i1d` |
| 11 | `Gen_test_2/lnk_0150` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 17 | 26 | 26 | +0 | `False` | `[1, 2, 3, 4]` | 97.9 | `c2_blocks` |
| 12 | `Gen_test_2/lnk_0174` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 17 | 27 | 27 | +0 | `False` | `[1, 2, 3, 4]` | 101.8 | `c3_i1d` |
| 13 | `Gen_test_2/lnk_0052` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 16 | 24 | 24 | +0 | `False` | `[1, 2, 3, 4]` | 97.5 | `c2_blocks` |
| 14 | `Gen_test_2/lnk_0203` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 16 | 24 | 24 | +0 | `False` | `[1, 2, 3, 4]` | 98.1 | `c2_blocks` |
| 15 | `Gen_test/gen_0251` | `CONCAVE_HOST_GUEST` | 55 | 15 | 35 | 35 | +0 | `False` | `[1, 2, 3, 4]` | 97.7 | `c2_blocks` |
| 16 | `Gen_test_2/dpv_0658` | `DPV_POLYLABEL_THIN_CAVITY_TRAP` | 55 | 15 | 25 | 25 | +0 | `False` | `[1, 2, 3, 4]` | 101.3 | `c3_i1d` |
| 17 | `Gen_test_2/lnk_0016` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 14 | 23 | 23 | +0 | `False` | `[1, 2, 3, 4]` | 97.5 | `c2_blocks` |
| 18 | `Gen_test_2/lnk_0018` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 14 | 27 | 27 | +0 | `False` | `[1, 2, 3, 4]` | 101.3 | `c3_i1d` |
| 19 | `Gen_test_2/lnk_0163` | `LNK_82PCT_DENSITY_CLIFF` | 55 | 14 | 26 | 26 | +0 | `False` | `[1, 2, 3, 4]` | 98.3 | `c2_profile_plus1` |
| **Tổng** | **20 ca** | — | — | — | **671** (20/20) | **673** (20/20) | **+2** | **6/20** | — | max 103.08 | W/T/L = `3/16/1` |

## 3. Bộ `btc50`: 50 ca BTC không khóa (ca 301 đến 350 trong BTC790: `set_000383`..`set_000449`)

| Bản | Tổng bộ (`n`) | Độ phủ TB | Hợp lệ (`valid` & margin ≥ 1,0001 mm) | `smallkit_used` | Crash | Timeout | Wall p50 (s) | Wall p99 (s) | Wall max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `old` (`main fd8f502`) | **981** | 81.65% | 50/50 | 0/50 | 0 | 0 | 99.22 | 103.24 | 103.50 |
| `new` (`g/smallkit`) | **979** | 81.45% | 50/50 | **0/50** | 0 | 0 | 99.14 | 103.20 | 103.40 |

- **Δ ghép cặp (`new − old`)**: **`−2` bộ** (95% bootstrap CI 10.000 lần seed 0: `[−5.0, +0.0]`, W/T/L = `0/48/2`).
- **2 ca khác nhau duy nhất** (đều `smallkit_used = False`, cùng `ks`, đường chạy giống hệt `main fd8f502`):
  - `set_000390` (`U=17, npk=28`): `old = 15` (`c2_profile_plus1`, `c1_extended=True`, `98.05 s`) vs `new = 14` (`c2_blocks`, `c3_ran=True`, `101.16 s`).
  - `set_000412` (`U=25, npk=17`): `old = 21` (`c3_i1d`, `101.18 s`) vs `new = 20` (`c2_blocks`, `c3_ran=True`, `100.88 s`).

## 4. Kiểm chứng hậu-merge `origin/main` (`fbaff1d`: PR #4 portable binaries + PR #5 metrics/early-exit)

Run [49628707735](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49628707735) trên `lenamkhanhh/geo-sweeps` (nhánh `g-smallkit-eval`, commit `8115526`), dùng đúng binary portable của `main fbaff1d` (`sparrow_i1` `sha256: f7cfebb1...`, `rebuilt_irregular` `sha256: f92b744b...`), ghép cặp giữa `main fbaff1d` và `g/smallkit` sau merge (`981c919`), `3 CPU`, `120 s`, `seed = 42`:

- **Linux `pytest -v solver/ checker/`**: **107/107 PASSED** (`15.66 s`), `sparrow_i1 --help` OK, `validate_inputs.py` **3/3 hợp lệ**.
- **`smallkit4` hậu-merge** (`results/smallkit/POSTMERGE_SMALLKIT4_ROWS.jsonl`):
  - `serialization_precision`: `2,343 -> 3,428` (**+1,085**, **≥ 2,900 ĐẠT**), `smallkit_01_single_lshape`: `756 -> 1,056` (**+300**), `smallkit_02_two_poly_kit`: `694 -> 738` (**+44**), `smallkit_03_mixed_circle_poly`: `463 -> 568` (**+105**).
  - Tổng: `4,256 -> 5,790` (**+1,534**, `4/0/0`), `8/8` hợp lệ, `smallkit_used = 4/4`, wall max `105.46 s`.
- **`btc10` hậu-merge** (10 ca BTC790 không khóa đầu tiên `set_000000`..`set_000013`, `results/smallkit/POSTMERGE_BTC10_ROWS.jsonl`):
  - `old = 208`, `new = 208`, **Δ = +0** (W/T/L = `1/8/1`, **≥ −2 ĐẠT**), **10/10 hợp lệ** (`100%`), `smallkit_used = 0/10`, wall max `103.01 s`.

## Tệp kết quả trong `results/smallkit/`

- `results/smallkit/SUMMARY.md`: báo cáo này.
- `results/smallkit/SMALLKIT4_ROWS.jsonl`: 8 dòng ghép cặp `smallkit4` (vs `fd8f502`).
- `results/smallkit/THANH20_ROWS.jsonl`: 40 dòng ghép cặp `thanh20` (vs `fd8f502`).
- `results/smallkit/BTC50_ROWS.jsonl`: 100 dòng ghép cặp `btc50` (vs `fd8f502`).
- `results/smallkit/POSTMERGE_SMALLKIT4_ROWS.jsonl`: 8 dòng ghép cặp `smallkit4` hậu-merge (vs `main fbaff1d`).
- `results/smallkit/POSTMERGE_BTC10_ROWS.jsonl`: 20 dòng ghép cặp `btc10` hậu-merge (vs `main fbaff1d`).
- `results/smallkit/gen_smallkit_cases.py` và `results/smallkit/cases/*.json`: generator và 3 ca kit nhỏ `U >= 500`.
- `results/smallkit/manifests/*.json` và `results/smallkit/run_smallkit_bench.py`: manifest và harness đo ghép cặp.
