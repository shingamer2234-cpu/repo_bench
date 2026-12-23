# Switch Default Smoke Verification (`parity_i1` as `solver/solve.py`)

- Actions run: https://github.com/lenamkhanhh/geo-sweeps/actions/runs/49568733619
- Binary SHA256 (`solver/parity_i1/bin/sparrow_i1`): `67025bde09db35f4be84a6823d105ee9b0cc61cf535ab230a814fa8fda8d840c`
- `pytest solver/ checker/` (repo root): `92 passed in 2.55s (solver/: 6 passed, checker/: 86 passed)`
- `solver/solve_legacy.py` smoke (`edge/circles.json`, 10 s): PASS (checker valid)

## 1. Smoke 10 ca BTC không khóa (`python solver/solve.py`, budget 120 s, seed 42, 3 CPU)

> Lưu ý: `set_000002`, `set_000004`, `set_000008` thuộc `test_locked`, nên chọn 10 ca BTC đầu tiên không khóa trong `btc.json` (`set_000000`..`set_000013`) để đối chiếu với `BTC790_FIX_ROWS.jsonl` (`db30f6c`).

| Ca | `n` (smoke `solve.py`) | `n` (`BTC790_FIX`) | Δ | Hợp lệ | Margin ≥ 1,0001 mm | Wall (s) |
|---|---:|---:|---:|---|---|---:|
| `set_000000` | 31 | 31 | +0 | OK | OK | 97.65 |
| `set_000001` | 23 | 23 | +0 | OK | OK | 101.75 |
| `set_000003` | 16 | 16 | +0 | OK | OK | 101.98 |
| `set_000005` | 22 | 22 | +0 | OK | OK | 101.00 |
| `set_000006` | 16 | 16 | +0 | OK | OK | 96.96 |
| `set_000007` | 15 | 15 | +0 | OK | OK | 97.80 |
| `set_000009` | 26 | 27 | -1 | OK | OK | 101.37 |
| `set_000010` | 22 | 22 | +0 | OK | OK | 99.19 |
| `set_000011` | 9 | 9 | +0 | OK | OK | 97.72 |
| `set_000013` | 29 | 29 | +0 | OK | OK | 97.88 |
| **Tổng / Tóm tắt** | **209** | **210** | **-1** | **10/10** | **10/10** | **max 101.98 s** |

## 2. Smoke 11 ca edge (`python solver/solve.py --budget 20 --seed 42`)

| Ca edge | CPUs | `n` | Hợp lệ | Margin ≥ 1,0001 mm | Exit | Wall (s) |
|---|---:|---:|---|---|---:|---:|
| `40pieces_256vertices_UB44` | 3 | 12 | OK | OK | 0 | 2.77 |
| `circles` | 3 | 28 | OK | OK | 0 | 0.33 |
| `dimensions_W_gt_L` | 3 | 40 | OK | OK | 0 | 0.32 |
| `early_atomic_kill115` | 3 | 540 | OK | OK | 0 | 0.53 |
| `many_circles` | 3 | 20 | OK | OK | 0 | 0.30 |
| `one_core` | 1 | 540 | OK | OK | 0 | 0.68 |
| `one_piece_type` | 3 | 84 | OK | OK | 0 | 0.35 |
| `serialization_precision` | 3 | 2343 | OK | OK | 0 | 3.33 |
| `two_cores_noAVX2_branch` | 2 | 540 | OK | OK | 0 | 1.26 |
| `unplaceable` | 3 | 0 | OK | OK | 0 | 1.58 |
| `very_narrow` | 3 | 110 | OK | OK | 0 | 0.37 |

- **Tổng kết smoke:** BTC 10/10 PASS (mọi ca hợp lệ, margin OK, wall ≤ 110 s, |Δ| ≤ 1); Edge 11/11 PASS (0 crash, 100% hợp lệ).
