# G-PORTABLE Verification Summary (`g/portable` vs `main fd8f502`)

- **Nhánh / commit đo**: `g/portable` tại commit `7eac58e` (đối chiếu với `main` tại `fd8f502`).
- **Nguồn binary portable**: dùng lại artifact đã kiểm hash từ build run [`49605705908`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49605705908) (`codex/parallel-1` `build.sh` / `build.yml`), xuất và xác minh SHA-256 qua run [`49612392340`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49612392340). Chi tiết nguồn & lệnh build xem [`solver/parity_i1/bin/BUILD.md`](../../solver/parity_i1/bin/BUILD.md).
- **Unit test trên Linux (`pytest -v solver/ checker/`)**: **102/102 PASSED** trong `13.52 s`, `sha256sum -c SHA256SUMS` OK, `sparrow_i1 --help` OK ([run `49615466393`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49615466393), log tại [`pytest.txt`](pytest.txt)).
- **Trạng thái các cổng**:
  - **4 container (`ubuntu:20.04`, `ubuntu:22.04`, `ubuntu:24.04`, `debian:12`)**: **ĐẠT** — `16/16` lượt hợp lệ (`valid=true`, `margin_ok=true` ≥ `1.0001 mm`, `rc=0`), `sparrow_ok=true` `16/16`, `0` lỗi `ldd` trên cả 3 binary, `0/12` ca BTC rơi về shelf (`source` toàn bộ là `c2_blocks` hoặc `c3_i1d`), `unplaceable` thoát nhanh `n=0` trong `0.11–0.16 s`.
  - **So cặp 30 ca BTC790 không khóa đầu tiên (Ubuntu 24.04, 3 CPU, seed 42, budget 120 s)**: **ĐẠT** — tổng `portable = 565` vs `main = 567`, **Δ = `-2`** (ngưỡng ≥ `−2`, W/T/L = `2/24/4`), `30/30` hợp lệ, `sparrow_ok=true` `30/30`, wall max **`103.43 s`** (ngưỡng ≤ `110 s`).
  - **`pytest solver/ checker/`**: **ĐẠT** — `102/102` passed.

## 1. Đối chiếu ABI & SHA-256

| Binary | `main` (`fd8f502`) | `g/portable` (`7eac58e`) | SHA-256 mới |
| --- | --- | --- | --- |
| `solver/parity_i1/bin/sparrow_i1` | `GLIBC_2.34` (dynamic) | musl `static-pie`, 0 `NEEDED` | `f7cfebb1668366abbaf4b2650261445e07d7ca65adefe37a899375e9101688d7` |
| `solver/PS_WARM/bin/rebuilt_irregular` | `GLIBC_2.38`, `GLIBCXX_3.4.32`, `CXXABI_1.3.13` | `GLIBC_2.25`, không cần `libstdc++`/`libgcc_s` động | `f92b744b7a6ca4dd0574fc410ff025d911ba0e7c68003b36205709f34b33e0f4` |
| `solver/PS_WARM/bin/warm_runner` | `GLIBC_2.38`, `GLIBCXX_3.4.32`, `CXXABI_1.3.13` | `GLIBC_2.25`, không cần `libstdc++`/`libgcc_s` động | `cbdde1da43b46bec5591a72a09fda885ae1695722fe63c19190b5367861b8f5c` |

Chi tiết `sha256sum`, `file`, `readelf -d`, `objdump -T` xem [`abi.txt`](abi.txt).

## 2. Link các lượt chạy Actions

- **Build portable gốc (`codex/parallel-1`)**: [`49605705908`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49605705908) (`lenamkhanhh/geo-sweeps`)
- **Xuất & xác minh SHA-256 binary**: [`49612392340`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49612392340) (`lenamkhanhh/geo-sweeps`)
- **`pytest solver/ checker/` & ABI**: [`49615466393`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49615466393) (`lenamkhanhh/geo-sweeps`)
- **4 container + `paired30` (phân tán 6 repo, tối đa ≤ 5 job song song/acc)**:
  - `lenamkhanhh/geo-sweeps`: [`49614775881`](https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49614775881) (`ubuntu:20.04`, `ubuntu:22.04`, `b00–b01`)
  - `wibulord2k7/geo-sweeps`: [`49614783919`](https://github.com/wibulord2k7/geo-sweeps/actions/runs/49614783919) (`ubuntu:24.04`, `debian:12`, `b02–b03`)
  - `KenGieth/geo-sweeps`: [`49614795169`](https://github.com/KenGieth/geo-sweeps/actions/runs/49614795169) (`b04–b06`)
  - `thegayaic-cpu/geo-sweeps`: [`49614803426`](https://github.com/thegayaic-cpu/geo-sweeps/actions/runs/49614803426) (`b07–b09`)
  - `lenamkhanh070820072-cloud/geo-sweeps`: [`49614814730`](https://github.com/lenamkhanh070820072-cloud/geo-sweeps/actions/runs/49614814730) (`b10–b12`)
  - `user07080403-lab/geo-sweeps`: [`49614823850`](https://github.com/user07080403-lab/geo-sweeps/actions/runs/49614823850) (`b13–b14`)

## 3. Kiểm tương thích trên 4 container (3 ca BTC không khóa + `unplaceable`)

Dữ liệu chi tiết: [`container_rows.jsonl`](container_rows.jsonl) (16 dòng; Python 3.12, `requirements.lock.txt`, 3 CPU, seed 42, budget 120 s).

| Container | glibc | Ca | `n` / `U` | Hợp lệ & margin | `sparrow_ok` | `source` | Wall (s) | Lỗi `ldd` (3 bin) |
| --- | --- | --- | ---: | --- | --- | --- | ---: | ---: |
| `ubuntu:20.04` | `glibc 2.31` | `set_000000` | 31 / 35 | OK | `true` | `c3_i1d` | 100.98 | 0 |
| `ubuntu:20.04` | `glibc 2.31` | `set_000001` | 23 / 28 | OK | `true` | `c2_blocks` | 101.25 | 0 |
| `ubuntu:20.04` | `glibc 2.31` | `set_000003` | 16 / 20 | OK | `true` | `c2_blocks` | 101.53 | 0 |
| `ubuntu:20.04` | `glibc 2.31` | `unplaceable` | 0 / 2 | OK | `true` | `unplaceable_fast_exit` | 0.11 | 0 |
| `ubuntu:22.04` | `glibc 2.35` | `set_000000` | 31 / 35 | OK | `true` | `c3_i1d` | 101.63 | 0 |
| `ubuntu:22.04` | `glibc 2.35` | `set_000001` | 23 / 28 | OK | `true` | `c2_blocks` | 101.14 | 0 |
| `ubuntu:22.04` | `glibc 2.35` | `set_000003` | 17 / 20 | OK | `true` | `c3_i1d` | 101.77 | 0 |
| `ubuntu:22.04` | `glibc 2.35` | `unplaceable` | 0 / 2 | OK | `true` | `unplaceable_fast_exit` | 0.12 | 0 |
| `ubuntu:24.04` | `glibc 2.39` | `set_000000` | 31 / 35 | OK | `true` | `c2_blocks` | 97.64 | 0 |
| `ubuntu:24.04` | `glibc 2.39` | `set_000001` | 23 / 28 | OK | `true` | `c2_blocks` | 101.63 | 0 |
| `ubuntu:24.04` | `glibc 2.39` | `set_000003` | 16 / 20 | OK | `true` | `c2_blocks` | 101.76 | 0 |
| `ubuntu:24.04` | `glibc 2.39` | `unplaceable` | 0 / 2 | OK | `true` | `unplaceable_fast_exit` | 0.12 | 0 |
| `debian:12` | `glibc 2.36` | `set_000000` | 30 / 35 | OK | `true` | `c2_blocks` | 100.85 | 0 |
| `debian:12` | `glibc 2.36` | `set_000001` | 23 / 28 | OK | `true` | `c2_blocks` | 101.09 | 0 |
| `debian:12` | `glibc 2.36` | `set_000003` | 17 / 20 | OK | `true` | `c3_i1d` | 101.79 | 0 |
| `debian:12` | `glibc 2.36` | `unplaceable` | 0 / 2 | OK | `true` | `unplaceable_fast_exit` | 0.16 | 0 |

## 4. So cặp 30 ca BTC790 không khóa đầu tiên trên Ubuntu 24.04

Dữ liệu chi tiết: [`paired30_rows.jsonl`](paired30_rows.jsonl) (60 dòng; cùng runner cho từng cặp, đổi thứ tự luân phiên `portable`/`main`, Python 3.12, `requirements.lock.txt`, 3 CPU, seed 42, budget 120 s).

| Bản | Tổng bộ (`n`) | Độ phủ TB | Hợp lệ (`valid` & margin ≥ 1,0001 mm) | Crash | Timeout | Wall p50 (s) | Wall max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `main` (`fd8f502`) | **567** | 81.81% | 30/30 | 0 | 0 | 99.00 | 102.44 |
| `g/portable` (`7eac58e`) | **565** | 81.63% | 30/30 | 0 | 0 | 98.73 | 103.43 |

- **Δ ghép cặp (`portable − main`)**: **`-2` bộ** (Thắng/Hòa/Thua = `2/24/4`, mọi ca chênh lệch nằm trong `±1` bộ). **Cổng (Δ ≥ −2, 30/30 hợp lệ, wall max ≤ 110 s): ĐẠT**.

| # | Case | `U` | `main` `n` | `portable` `n` | Δ | `main` wall (s) | `portable` wall (s) | `portable` source | `sparrow_ok` |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | `set_000000` | 35 | 31 | 30 | -1 | 97.66 | 101.24 | `c2_blocks` | `true` |
| 2 | `set_000001` | 28 | 23 | 23 | +0 | 101.57 | 101.85 | `c2_blocks` | `true` |
| 3 | `set_000003` | 20 | 16 | 16 | +0 | 101.91 | 102.30 | `c2_blocks` | `true` |
| 4 | `set_000005` | 26 | 22 | 23 | +1 | 101.21 | 101.98 | `c3_i1d` | `true` |
| 5 | `set_000006` | 20 | 16 | 16 | +0 | 98.77 | 98.22 | `c2_blocks` | `true` |
| 6 | `set_000007` | 18 | 15 | 15 | +0 | 98.95 | 98.42 | `c2_blocks` | `true` |
| 7 | `set_000009` | 31 | 26 | 27 | +1 | 101.94 | 98.22 | `c2_blocks` | `true` |
| 8 | `set_000010` | 26 | 22 | 22 | +0 | 102.14 | 101.19 | `c2_blocks` | `true` |
| 9 | `set_000011` | 11 | 9 | 9 | +0 | 97.55 | 97.74 | `c2_blocks` | `true` |
| 10 | `set_000013` | 33 | 29 | 28 | -1 | 102.04 | 101.62 | `c2_blocks` | `true` |
| 11 | `set_000014` | 24 | 21 | 20 | -1 | 97.98 | 101.25 | `c2_blocks` | `true` |
| 12 | `set_000015` | 12 | 10 | 10 | +0 | 97.57 | 97.71 | `c2_blocks` | `true` |
| 13 | `set_000018` | 19 | 15 | 15 | +0 | 102.44 | 101.64 | `c2_blocks` | `true` |
| 14 | `set_000020` | 42 | 35 | 34 | -1 | 101.10 | 103.43 | `c2_blocks` | `true` |
| 15 | `set_000021` | 24 | 20 | 20 | +0 | 98.44 | 98.69 | `c2_blocks` | `true` |
| 16 | `set_000023` | 28 | 24 | 24 | +0 | 98.26 | 98.32 | `c2_blocks` | `true` |
| 17 | `set_000024` | 12 | 10 | 10 | +0 | 101.42 | 101.70 | `c2_blocks` | `true` |
| 18 | `set_000025` | 17 | 14 | 14 | +0 | 97.75 | 98.12 | `c2_blocks` | `true` |
| 19 | `set_000026` | 33 | 29 | 29 | +0 | 101.54 | 97.59 | `c2_blocks` | `true` |
| 20 | `set_000027` | 15 | 13 | 13 | +0 | 97.55 | 97.83 | `c2_blocks` | `true` |
| 21 | `set_000030` | 14 | 12 | 12 | +0 | 97.35 | 97.61 | `c2_blocks` | `true` |
| 22 | `set_000031` | 17 | 15 | 15 | +0 | 97.55 | 97.83 | `c2_blocks` | `true` |
| 23 | `set_000032` | 20 | 17 | 17 | +0 | 97.44 | 97.48 | `c2_blocks` | `true` |
| 24 | `set_000033` | 9 | 8 | 8 | +0 | 97.35 | 97.54 | `c2_blocks` | `true` |
| 25 | `set_000034` | 22 | 19 | 19 | +0 | 99.35 | 98.77 | `c2_blocks` | `true` |
| 26 | `set_000035` | 18 | 15 | 15 | +0 | 99.06 | 99.31 | `c2_blocks` | `true` |
| 27 | `set_000036` | 28 | 24 | 24 | +0 | 99.09 | 99.24 | `c2_blocks` | `true` |
| 28 | `set_000037` | 34 | 27 | 27 | +0 | 101.17 | 101.33 | `c2_blocks` | `true` |
| 29 | `set_000038` | 17 | 15 | 15 | +0 | 98.71 | 98.00 | `c2_blocks` | `true` |
| 30 | `set_000039` | 19 | 15 | 15 | +0 | 101.47 | 101.77 | `c2_blocks` | `true` |
