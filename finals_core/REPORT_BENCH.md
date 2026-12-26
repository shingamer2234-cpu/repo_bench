<!-- BENCH:HEADER:BEGIN (hand-written, kept by the generator) -->
# REPORT_BENCH: Gate 1 / Gate 2 benchmark

Phần viết tay (generator giữ nguyên mọi thứ giữa 2 dấu HEADER).

### Vòng 3 (26/12/2026, R3 `fc1ab7ff`): dồn thời gian + warm start

| Bản | eta_all % | one_way | bundle | free_180 | so với V1 |
|---|---:|---:|---:|---:|---|
| V1 `54755a01` | 80.6653 | 79.30 | 80.97 | 81.77 | - |
| V2 `5c968d3c` | 81.3641 | 79.71 | 81.79 | 82.64 | +0.70 pp, 27W/0T/6L |
| R3 `fc1ab7ff` | **83.1447** | 81.32 | 83.32 | 84.87 | +2.48 pp, 33W/0T/0L, 676.7 m |

R3 so với V2: +1.78 pp, 29W/2T/2L, tiết kiệm 480.7 m; 33/33 hợp lệ (strict). Lý do: V2 cho marker nặng nhất (~2/3 vải)
chỉ 1 s scout + 2 s race; R3 polish mọi marker của plan dẫn đầu song song 3 slot tới hết cửa sổ (~8 s), warm-start từ
layout scout (spyrrow `initial_solution`). Knob spyrrow: không có gì thắng mặc định (`finals_core/results/knobs_r3.md`).
Chi tiết: `docs/CLAUDE_FINALS_R3.md`; so sánh: `finals_core/results/compare_v2_r3.md`, `compare_v1_r3.md`.

### Trạng thái (26/12/2026 12:20, bản push tạm để nhận xét)

| Mục | Trạng thái |
|---|---|
| Lõi `finals_core/` (checker, COP MILP, spyrrow, dự phòng, khóa mảnh, SLP, pipeline, benchmark) | xong, `pytest finals_core/tests -q`: 236 qua, 10 bỏ qua (test chậm) |
| **Cổng 1: 33 ca `demo_fast`** | **33/33 hợp lệ (checker nghiêm + official), `eta_all` 80,67 %, tổng 594 s** |
| Thử giới hạn (`max_plies` 50, `max_sets` 6, `max_table_len` 8000) | đang chạy (3/33 xong lúc 12:17, đều hợp lệ) |
| Ablation (`sep005`, `bundle_balanced`/`phase`, `single_size`, `no_feedback`, `no_slp`) | chưa chạy |
| Profile `deep` (90 s/ca) | chưa chạy |

| Chế độ | ca | hợp lệ | `eta_all` % | TB % | thấp nhất % |
|---|---:|---:|---:|---:|---|
| `one_way` | 11 | 11 | 79,30 | 80,33 | 72,72 (9968) |
| `bundle_one_way` | 11 | 11 | 80,97 | 81,78 | 76,01 (9968) |
| `free_180` | 11 | 11 | 81,77 | 82,46 | 78,30 (228) |
| **Tất cả** | 33 | 33 | **80,67** | 81,52 | 72,72 |

Máy: laptop 6 nhân / 12 luồng, PyPI `spyrrow 0.10.0`, khe giác 0,02 mm, 1 ca chạy một lúc, mỗi ca dùng mọi luồng.
Giới hạn đề xuất tự động (không nhập tay): 100 lớp, 10 bộ/sơ đồ, bàn 7–17 m tùy mã hàng.

### Điểm nghẽn cho vòng 2 (đo được)

1. Sơ đồ lớn (10 bộ, ~200 mảnh) chỉ được giác 4–8 s trong `demo_fast` nên đạt ~78 %; sơ đồ 4 bộ giác 10 s đạt 83–84 %
   (SA-3). Cần: chọn số bộ tối đa theo ngân sách thời gian, ít sơ đồ khác nhau hơn để mỗi sơ đồ có nhiều thời gian hơn.
2. Ước lượng hiệu suất của planner gần như phẳng (82–83 %), nên lần lập đầu chọn sơ đồ dài; chỉ vòng lặp lại
   (feedback) mới sửa. Cần học đường cong hiệu suất theo (số bộ, thời gian) từ số giác thật.
3. 9968 (khổ 1390) thấp nhất ở mọi chế độ; `one_way` thấp hơn `free_180` 1,7–7 điểm %.
4. `bundle_one_way`: cách chia bộ 0°/180° lệch tới 4,6 điểm % (SA-3); pipeline mới dùng cách chia mặc định.

### Lệnh tái tạo

- Cổng 1: `python -m finals_core.benchmark --profile demo_fast --tag demo_fast --jobs 1` (sau đó `--profile deep --tag deep`).
- Thử giới hạn: `python -m finals_core.benchmark --profile demo_fast --tag demo_fast --ablation stress --jobs 1`.
- Ablation: `python -m finals_core.benchmark --profile demo_fast --ablation all`.
- Báo cáo: `python -m finals_core.benchmark report --inputs finals_core/results/bench_*.json`.
- Một ca: `python -m finals_core.pipeline finals_data/228.json --mode free_180 --profile demo_fast --out OUT.json --report REPORT.json`.
<!-- BENCH:HEADER:END -->

<!-- BENCH:GENERATED:BEGIN (rewritten by `python -m finals_core.benchmark report`) -->
## Gate 1: `demo_fast` (demo_fast)

33/33 runs valid (11 cases x 3 modes), 0 invalid, 0 timeouts. Strict + official checker, re-graded by the harness. git 54755a01, seed 0, started 2026-12-26 12:04:55, complete=True.

| case | mode | valid | status | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes | - |  | 5 | 5 | 804.12 | 74.57 | 19.09 | 19.90 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=11500.0 |
| 228 | bundle_one_way | yes | - |  | 6 | 6 | 784.73 | 76.41 | 17.82 | 18.70 | high_eff_ratio+fb1+slp | 9 | plies=100 / sets=10 / table_len=11500.0 |
| 228 | free_180 | yes | - |  | 4 | 4 | 765.79 | 78.30 | 19.21 | 19.99 | max_synergy_long+fb1 | 7 | plies=100 / sets=10 / table_len=11000.0 |
| 232161 | one_way | yes | - |  | 5 | 6 | 762.23 | 78.59 | 19.01 | 20.00 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=7000.0 |
| 232161 | bundle_one_way | yes | - |  | 3 | 4 | 748.73 | 80.01 | 18.73 | 19.65 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=7000.0 |
| 232161 | free_180 | yes | - |  | 5 | 6 | 744.94 | 80.41 | 17.67 | 18.52 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=7000.0 |
| 282626 | one_way | yes | - |  | 2 | 2 | 716.14 | 83.97 | 18.43 | 19.29 | min_markers | 8 | plies=100 / sets=10 / table_len=14000.0 |
| 282626 | bundle_one_way | yes | - |  | 4 | 4 | 705.37 | 85.25 | 17.73 | 18.60 | high_eff_ratio+fb1+slp | 8 | plies=100 / sets=10 / table_len=13500.0 |
| 282626 | free_180 | yes | - |  | 5 | 5 | 709.60 | 84.74 | 19.35 | 20.30 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=13500.0 |
| 44720 | one_way | yes | - |  | 3 | 3 | 718.97 | 83.82 | 19.01 | 19.97 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=17000.0 |
| 44720 | bundle_one_way | yes | - |  | 4 | 4 | 735.30 | 81.96 | 19.14 | 20.21 | max_synergy_long+fb1 | 10 | plies=100 / sets=10 / table_len=16500.0 |
| 44720 | free_180 | yes | - |  | 7 | 7 | 721.55 | 83.52 | 20.26 | 21.35 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=16500.0 |
| 54304 | one_way | yes | - |  | 6 | 6 | 729.82 | 81.92 | 17.56 | 18.52 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=9000.0 |
| 54304 | bundle_one_way | yes | - |  | 7 | 7 | 739.70 | 80.82 | 18.12 | 19.01 | high_eff_ratio+fb1+slp | 10 | plies=100 / sets=10 / table_len=8500.0 |
| 54304 | free_180 | yes | - |  | 6 | 6 | 722.08 | 82.80 | 17.90 | 18.80 | high_eff_ratio+fb1+slp | 9 | plies=100 / sets=10 / table_len=8500.0 |
| 9968 | one_way | yes | - |  | 2 | 3 | 898.61 | 72.72 | 18.67 | 19.36 | balanced_factory+slp | 5 | plies=100 / sets=10 / table_len=11500.0 |
| 9968 | bundle_one_way | yes | - |  | 2 | 2 | 859.74 | 76.01 | 18.80 | 19.51 | max_synergy_long+slp | 6 | plies=100 / sets=10 / table_len=11000.0 |
| 9968 | free_180 | yes | - |  | 2 | 3 | 829.88 | 78.75 | 18.74 | 19.45 | balanced_factory+slp | 6 | plies=100 / sets=10 / table_len=11000.0 |
| IN51 | one_way | yes | - |  | 3 | 3 | 738.08 | 81.86 | 19.04 | 20.00 | min_markers+fb1 | 10 | plies=100 / sets=10 / table_len=16000.0 |
| IN51 | bundle_one_way | yes | - |  | 5 | 5 | 727.30 | 83.07 | 18.89 | 19.92 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=15500.0 |
| IN51 | free_180 | yes | - |  | 4 | 4 | 724.21 | 83.43 | 17.82 | 18.68 | high_eff_ratio+slp | 6 | plies=100 / sets=10 / table_len=15500.0 |
| PPJ-QJM-002-100CT | one_way | yes | - |  | 3 | 3 | 770.60 | 77.66 | 18.50 | 19.31 | min_markers+fb1+slp | 10 | plies=100 / sets=10 / table_len=9000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes | - |  | 4 | 4 | 730.01 | 81.98 | 17.92 | 18.72 | min_markers+fb1+slp | 8 | plies=100 / sets=10 / table_len=8500.0 |
| PPJ-QJM-002-100CT | free_180 | yes | - |  | 4 | 4 | 737.57 | 81.14 | 17.67 | 18.44 | max_synergy_long+fb1+slp | 7 | plies=100 / sets=10 / table_len=8500.0 |
| V3207-BLUE | one_way | yes | - |  | 5 | 5 | 801.25 | 74.94 | 18.62 | 19.30 | high_eff_ratio+fb1 | 6 | plies=100 / sets=10 / table_len=8000.0 |
| V3207-BLUE | bundle_one_way | yes | - |  | 2 | 3 | 768.03 | 78.18 | 18.68 | 19.38 | balanced_factory+slp | 7 | plies=100 / sets=10 / table_len=8000.0 |
| V3207-BLUE | free_180 | yes | - |  | 2 | 2 | 761.71 | 78.83 | 17.65 | 18.28 | min_markers+slp | 6 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | one_way | yes | - |  | 3 | 3 | 711.26 | 84.60 | 17.96 | 18.84 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | bundle_one_way | yes | - |  | 4 | 5 | 692.22 | 86.93 | 20.78 | 21.77 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | free_180 | yes | - |  | 3 | 3 | 698.48 | 86.15 | 18.75 | 19.48 | high_eff_ratio+slp | 6 | plies=100 / sets=10 / table_len=7000.0 |
| dev3-105-pcs | one_way | yes | - |  | 2 | 2 | 42.14 | 88.98 | 8.98 | 9.58 | max_synergy_long+slp | 6 | plies=100 / sets=10 / table_len=5000.0 |
| dev3-105-pcs | bundle_one_way | yes | - |  | 2 | 2 | 42.14 | 88.98 | 13.98 | 14.57 | max_synergy_long+slp | 8 | plies=100 / sets=10 / table_len=5000.0 |
| dev3-105-pcs | free_180 | yes | - |  | 2 | 2 | 42.14 | 88.99 | 13.47 | 14.09 | max_synergy_long | 7 | plies=100 / sets=10 / table_len=4500.0 |

### Order efficiency per case (eta %), `demo_fast` (demo_fast)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | 74.57 | 76.41 | 78.30 |
| 232161 | 78.59 | 80.01 | 80.41 |
| 282626 | 83.97 | 85.25 | 84.74 |
| 44720 | 83.82 | 81.96 | 83.52 |
| 54304 | 81.92 | 80.82 | 82.80 |
| 9968 | 72.72 | 76.01 | 78.75 |
| IN51 | 81.86 | 83.07 | 83.43 |
| PPJ-QJM-002-100CT | 77.66 | 81.98 | 81.14 |
| V3207-BLUE | 74.94 | 78.18 | 78.83 |
| Z80252 | 84.60 | 86.93 | 86.15 |
| dev3-105-pcs | 88.98 | 88.98 | 88.99 |

### eta_all per mode and overall, `demo_fast` (demo_fast)

eta_all = sum of order areas / sum of (W x fabric), valid runs only (statement section 7).

| scope | cases | invalid | timeouts | infeasible | unknown | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 0 | 0 | 79.30 | 80.33 | 72.72 | 9968/one_way | 7693.22 | 194.89 | 19.09 |
| bundle_one_way | 11 | 0 | 0 | 0 | 0 | 80.97 | 81.78 | 76.01 | 9968/bundle_one_way | 7533.27 | 200.59 | 20.78 |
| free_180 | 11 | 0 | 0 | 0 | 0 | 81.77 | 82.46 | 78.30 | 228/free_180 | 7457.96 | 198.49 | 20.26 |
| ALL | 33 | 0 | 0 | 0 | 0 | 80.67 | 81.52 | 72.72 | 9968/one_way | 22684.46 | 593.98 | 20.78 |

### Total processing time, `demo_fast` (demo_fast)

| scope | total proc s | total proc min | max per case s |
|---|---|---|---|
| one_way | 194.89 | 3.25 | 19.09 |
| bundle_one_way | 200.59 | 3.34 | 20.78 |
| free_180 | 198.49 | 3.31 | 20.26 |
| ALL | 593.98 | 9.90 | 20.78 |

### Limit stress, `demo_fast` (demo_fast)

Limits {"max_plies": 50, "max_sets": 6, "max_table_len": 8000.0}: 33/33 valid, 0 invalid.

| case | mode | valid | status | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes | - |  | 6 | 8 | 806.98 | 74.31 | 17.84 | 18.60 | high_eff_ratio+fb2+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 228 | bundle_one_way | yes | - |  | 6 | 8 | 760.71 | 78.83 | 17.73 | 18.46 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 228 | free_180 | yes | - |  | 5 | 7 | 739.13 | 81.13 | 18.11 | 18.93 | high_eff_ratio+fb2+slp | 12 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | one_way | yes | - |  | 5 | 8 | 755.45 | 79.30 | 18.72 | 19.56 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | bundle_one_way | yes | - |  | 4 | 7 | 735.45 | 81.45 | 18.10 | 18.90 | min_markers+fb1+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | free_180 | yes | - |  | 5 | 7 | 737.90 | 81.18 | 18.72 | 19.51 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | one_way | yes | - |  | 4 | 5 | 707.88 | 84.95 | 18.64 | 19.41 | min_markers+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | bundle_one_way | yes | - |  | 4 | 5 | 708.22 | 84.91 | 17.61 | 18.47 | min_markers+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | free_180 | yes | - |  | 4 | 5 | 704.12 | 85.40 | 18.75 | 19.56 | max_synergy_long+fb1+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | one_way | yes | - |  | 6 | 7 | 711.65 | 84.69 | 17.81 | 18.62 | high_eff_ratio+fb2+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | bundle_one_way | yes | - |  | 5 | 5 | 717.57 | 83.99 | 17.64 | 18.40 | high_eff_ratio+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | free_180 | yes | - |  | 3 | 4 | 707.08 | 85.23 | 17.92 | 18.65 | min_markers+fb2+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | one_way | yes | - |  | 3 | 5 | 727.07 | 82.23 | 15.08 | 15.78 | min_markers+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | bundle_one_way | yes | - |  | 4 | 5 | 746.73 | 80.06 | 18.07 | 18.88 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | free_180 | yes | - |  | 3 | 6 | 706.72 | 84.59 | 18.54 | 19.28 | min_markers+fb2+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | one_way | yes | - |  | 4 | 7 | 885.84 | 73.77 | 17.68 | 18.59 | high_eff_ratio+fb2+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | bundle_one_way | yes | - |  | 5 | 5 | 857.77 | 76.19 | 18.72 | 19.51 | single_size_baseline+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | free_180 | yes | - |  | 3 | 4 | 817.84 | 79.90 | 18.69 | 19.43 | max_synergy_long+fb1+slp | 6 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | one_way | yes | - |  | 4 | 4 | 747.39 | 80.84 | 17.75 | 18.61 | high_eff_ratio+fb2+slp | 13 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | bundle_one_way | yes | - |  | 5 | 6 | 724.12 | 83.44 | 18.74 | 19.51 | high_eff_ratio+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | free_180 | yes | - |  | 4 | 5 | 697.88 | 86.58 | 18.73 | 19.50 | high_eff_ratio+fb1+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | one_way | yes | - |  | 4 | 6 | 771.71 | 77.55 | 17.81 | 18.56 | max_synergy_long+fb2 | 11 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes | - |  | 6 | 7 | 741.51 | 80.71 | 18.08 | 18.80 | high_eff_ratio+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | free_180 | yes | - |  | 4 | 6 | 734.29 | 81.50 | 18.68 | 19.35 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | one_way | yes | - |  | 4 | 6 | 791.70 | 75.85 | 18.76 | 19.59 | max_synergy_long+fb1+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | bundle_one_way | yes | - |  | 5 | 7 | 766.40 | 78.35 | 17.79 | 18.62 | single_size_baseline+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | free_180 | yes | - |  | 3 | 5 | 748.36 | 80.24 | 17.46 | 18.22 | high_eff_ratio+fb2+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | one_way | yes | - |  | 4 | 7 | 706.11 | 85.22 | 17.61 | 18.42 | high_eff_ratio+fb2+slp | 12 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | bundle_one_way | yes | - |  | 3 | 6 | 687.21 | 87.56 | 18.70 | 19.43 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | free_180 | yes | - |  | 3 | 6 | 685.08 | 87.84 | 18.02 | 18.81 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | one_way | yes | - |  | 3 | 3 | 45.41 | 82.58 | 9.60 | 10.18 | high_eff_ratio+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | bundle_one_way | yes | - |  | 3 | 3 | 45.44 | 82.53 | 9.35 | 9.90 | high_eff_ratio+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | free_180 | yes | - |  | 3 | 3 | 46.54 | 80.58 | 10.21 | 10.77 | high_eff_ratio+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |

### Ablations vs base, `demo_fast` (demo_fast)

| preset | shared runs | eta_all base % | eta_all preset % | delta pp | delta fabric m | delta proc s | invalid base | invalid preset |
|---|---|---|---|---|---|---|---|---|
| stress | 33 | 80.67 | 81.42 | 0.76 | -211.25 | -22.29 | 0 | 0 |

`stress`: delta eta (pp) per case

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | -0.26 | +2.41 | +2.82 |
| 232161 | +0.71 | +1.44 | +0.77 |
| 282626 | +0.98 | -0.34 | +0.66 |
| 44720 | +0.86 | +2.02 | +1.71 |
| 54304 | +0.31 | -0.76 | +1.80 |
| 9968 | +1.05 | +0.18 | +1.16 |
| IN51 | -1.02 | +0.36 | +3.15 |
| PPJ-QJM-002-100CT | -0.11 | -1.27 | +0.36 |
| V3207-BLUE | +0.90 | +0.17 | +1.41 |
| Z80252 | +0.62 | +0.63 | +1.69 |
| dev3-105-pcs | -6.40 | -6.45 | -8.41 |

### Top bottlenecks, `demo_fast` (demo_fast)

Lowest-eta cases:

| case | mode | eta % | fabric m | markers | best strategy |
|---|---|---|---|---|---|
| 9968 | one_way | 72.72 | 898.61 | 2 | balanced_factory+slp |
| 228 | one_way | 74.57 | 804.12 | 5 | high_eff_ratio+fb1 |
| V3207-BLUE | one_way | 74.94 | 801.25 | 5 | high_eff_ratio+fb1 |
| 9968 | bundle_one_way | 76.01 | 859.74 | 2 | max_synergy_long+slp |
| 228 | bundle_one_way | 76.41 | 784.73 | 6 | high_eff_ratio+fb1+slp |

Markers wasting the most fabric (waste m = fabric m x (1 - eta)):

| case | mode | marker | ratio | plies | length m | eta % | waste m |
|---|---|---|---|---|---|---|---|
| 228 | one_way | 1 | L2-M3-S3-XL2 | 65 | 9.84 | 75.65 | 155.73 |
| 9968 | one_way | 1 | L1-M1-S1-XL1 | 140 | 4.09 | 74.30 | 147.29 |
| V3207-BLUE | one_way | 1 | L2-M3-S2-XL3 | 84 | 7.30 | 76.04 | 146.89 |
| 228 | bundle_one_way | 1 | L2-M3-S3-XL2 | 65 | 9.70 | 76.75 | 146.55 |
| 9968 | bundle_one_way | 1 | L2-M2-S3-XL3 | 52 | 10.04 | 75.82 | 126.24 |
| 9968 | free_180 | 1 | L1-M1-S1-XL1 | 140 | 3.88 | 78.29 | 118.08 |
| 232161 | one_way | 1 | L1-M2-S1-XL1 | 192 | 2.91 | 79.12 | 116.78 |
| 232161 | bundle_one_way | 1 | L1-M2-S1-XL1 | 190 | 2.88 | 80.04 | 109.22 |
| PPJ-QJM-002-100CT | bundle_one_way | 1 | L3-M3-S2-XL2 | 80 | 7.56 | 82.42 | 106.31 |
| V3207-BLUE | free_180 | 1 | L3-M2-S2-XL2 | 80 | 6.29 | 79.15 | 104.96 |

Longest runs:

| case | mode | processing s | wall s | timeout | valid |
|---|---|---|---|---|---|
| Z80252 | bundle_one_way | 20.78 | 21.77 | False | True |
| 44720 | free_180 | 20.26 | 21.35 | False | True |
| 282626 | free_180 | 19.35 | 20.30 | False | True |
| 228 | free_180 | 19.21 | 19.99 | False | True |
| 44720 | bundle_one_way | 19.14 | 20.21 | False | True |

## Gate 1: `demo_fast_r3` (demo_fast)

33/33 runs valid (11 cases x 3 modes), 0 invalid, 0 timeouts. Strict + official checker, re-graded by the harness. git fc1ab7ff, seed 0, started 2026-12-26 13:55:57, complete=True.

| case | mode | valid | status | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes | OK |  | 5 | 5 | 789.10 | 75.99 | 17.88 | 18.41 | measured_only+post | 5 | plies=100 / sets=7 / table_len=8500.0 |
| 228 | bundle_one_way | yes | OK |  | 3 | 3 | 752.79 | 79.66 | 18.44 | 18.97 | measured_only+post | 5 | plies=100 / sets=7 / table_len=8500.0 |
| 228 | free_180 | yes | OK |  | 5 | 6 | 721.54 | 83.11 | 18.95 | 19.50 | measured_only+post+slp | 6 | plies=100 / sets=7 / table_len=8000.0 |
| 232161 | one_way | yes | OK |  | 5 | 6 | 732.91 | 81.73 | 19.09 | 19.62 | min_markers+fb+slp | 5 | plies=100 / sets=8 / table_len=5500.0 |
| 232161 | bundle_one_way | yes | OK |  | 6 | 7 | 721.18 | 83.06 | 18.83 | 19.37 | measured_only+post | 6 | plies=100 / sets=8 / table_len=5500.0 |
| 232161 | free_180 | yes | OK |  | 5 | 5 | 717.48 | 83.49 | 19.16 | 19.75 | measured_only+post | 6 | plies=100 / sets=8 / table_len=5500.0 |
| 282626 | one_way | yes | OK |  | 3 | 3 | 712.03 | 84.45 | 18.41 | 19.25 | measured_only+slp | 7 | plies=100 / sets=7 / table_len=9500.0 |
| 282626 | bundle_one_way | yes | OK |  | 5 | 5 | 693.79 | 86.67 | 18.54 | 19.15 | measured_only+post | 7 | plies=100 / sets=7 / table_len=9000.0 |
| 282626 | free_180 | yes | OK |  | 3 | 3 | 688.26 | 87.37 | 18.17 | 18.70 | min_markers+fb | 9 | plies=100 / sets=7 / table_len=9000.0 |
| 44720 | one_way | yes | OK |  | 4 | 4 | 706.05 | 85.36 | 18.28 | 18.84 | min_markers | 5 | plies=100 / sets=7 / table_len=11500.0 |
| 44720 | bundle_one_way | yes | OK |  | 5 | 5 | 727.19 | 82.88 | 18.61 | 19.20 | measured_only+post | 9 | plies=100 / sets=7 / table_len=11000.0 |
| 44720 | free_180 | yes | OK |  | 3 | 3 | 708.63 | 85.05 | 17.94 | 18.46 | min_markers+fb | 5 | plies=100 / sets=7 / table_len=11000.0 |
| 54304 | one_way | yes | OK |  | 5 | 5 | 711.39 | 84.04 | 18.55 | 19.12 | measured_only+post+slp | 7 | plies=100 / sets=7 / table_len=6000.0 |
| 54304 | bundle_one_way | yes | OK |  | 3 | 3 | 707.30 | 84.53 | 18.98 | 19.50 | high_eff_ratio+fb+slp | 6 | plies=100 / sets=7 / table_len=6000.0 |
| 54304 | free_180 | yes | OK |  | 3 | 4 | 702.14 | 85.15 | 18.31 | 18.84 | measured_only+slp | 8 | plies=100 / sets=7 / table_len=6000.0 |
| 9968 | one_way | yes | OK |  | 3 | 3 | 880.02 | 74.26 | 17.98 | 18.46 | balanced_factory | 6 | plies=100 / sets=6 / table_len=7500.0 |
| 9968 | bundle_one_way | yes | OK |  | 2 | 3 | 823.51 | 79.35 | 17.86 | 18.37 | min_markers+fb+slp | 8 | plies=100 / sets=6 / table_len=7500.0 |
| 9968 | free_180 | yes | OK |  | 3 | 3 | 804.61 | 81.22 | 18.09 | 18.59 | high_eff_ratio+slp | 8 | plies=100 / sets=6 / table_len=7000.0 |
| IN51 | one_way | yes | OK |  | 4 | 4 | 716.24 | 84.36 | 18.29 | 18.78 | measured_only+post+slp | 7 | plies=100 / sets=6 / table_len=9500.0 |
| IN51 | bundle_one_way | yes | OK |  | 3 | 3 | 704.13 | 85.81 | 17.82 | 18.31 | min_markers | 5 | plies=100 / sets=6 / table_len=9500.0 |
| IN51 | free_180 | yes | OK |  | 4 | 4 | 690.50 | 87.50 | 18.14 | 18.66 | balanced_factory+slp | 7 | plies=100 / sets=6 / table_len=9000.0 |
| PPJ-QJM-002-100CT | one_way | yes | OK |  | 4 | 4 | 744.48 | 80.39 | 18.30 | 18.81 | high_eff_ratio+fb+slp | 5 | plies=100 / sets=8 / table_len=7000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes | OK |  | 6 | 6 | 715.24 | 83.67 | 18.25 | 18.75 | measured_only+slp | 5 | plies=100 / sets=8 / table_len=7000.0 |
| PPJ-QJM-002-100CT | free_180 | yes | OK |  | 2 | 3 | 697.68 | 85.78 | 18.21 | 18.72 | measured_only+post | 6 | plies=100 / sets=8 / table_len=7000.0 |
| V3207-BLUE | one_way | yes | OK |  | 3 | 3 | 783.80 | 76.61 | 18.42 | 18.95 | min_markers+fb | 8 | plies=100 / sets=8 / table_len=6500.0 |
| V3207-BLUE | bundle_one_way | yes | OK |  | 3 | 3 | 749.71 | 80.10 | 18.34 | 18.89 | min_markers+fb+slp | 7 | plies=100 / sets=8 / table_len=6500.0 |
| V3207-BLUE | free_180 | yes | OK |  | 3 | 4 | 734.02 | 81.81 | 18.20 | 18.73 | balanced_factory+fb | 8 | plies=100 / sets=8 / table_len=6500.0 |
| Z80252 | one_way | yes | OK |  | 3 | 4 | 686.22 | 87.69 | 18.08 | 18.60 | balanced_factory+slp | 5 | plies=100 / sets=6 / table_len=4500.0 |
| Z80252 | bundle_one_way | yes | OK |  | 4 | 5 | 684.41 | 87.92 | 18.83 | 19.38 | min_markers+fb | 7 | plies=100 / sets=6 / table_len=4500.0 |
| Z80252 | free_180 | yes | OK |  | 4 | 4 | 680.11 | 88.48 | 19.17 | 19.73 | measured_only | 8 | plies=100 / sets=6 / table_len=4000.0 |
| dev3-105-pcs | one_way | yes | OK |  | 1 | 1 | 40.15 | 93.40 | 18.17 | 18.66 | max_synergy_long | 5 | plies=100 / sets=16 / table_len=6500.0 |
| dev3-105-pcs | bundle_one_way | yes | OK |  | 1 | 1 | 40.16 | 93.36 | 18.76 | 19.24 | max_synergy_long | 6 | plies=100 / sets=16 / table_len=6500.0 |
| dev3-105-pcs | free_180 | yes | OK |  | 2 | 2 | 41.01 | 91.43 | 17.03 | 17.52 | measured_only+slp | 8 | plies=100 / sets=16 / table_len=6500.0 |

### Order efficiency per case (eta %), `demo_fast_r3` (demo_fast)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | 75.99 | 79.66 | 83.11 |
| 232161 | 81.73 | 83.06 | 83.49 |
| 282626 | 84.45 | 86.67 | 87.37 |
| 44720 | 85.36 | 82.88 | 85.05 |
| 54304 | 84.04 | 84.53 | 85.15 |
| 9968 | 74.26 | 79.35 | 81.22 |
| IN51 | 84.36 | 85.81 | 87.50 |
| PPJ-QJM-002-100CT | 80.39 | 83.67 | 85.78 |
| V3207-BLUE | 76.61 | 80.10 | 81.81 |
| Z80252 | 87.69 | 87.92 | 88.48 |
| dev3-105-pcs | 93.40 | 93.36 | 91.43 |

### eta_all per mode and overall, `demo_fast_r3` (demo_fast)

eta_all = sum of order areas / sum of (W x fabric), valid runs only (statement section 7).

| scope | cases | invalid | timeouts | infeasible | unknown | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 0 | 0 | 81.32 | 82.57 | 74.26 | 9968/one_way | 7502.39 | 201.45 | 19.09 |
| bundle_one_way | 11 | 0 | 0 | 0 | 0 | 83.32 | 84.27 | 79.35 | 9968/bundle_one_way | 7319.42 | 203.25 | 18.98 |
| free_180 | 11 | 0 | 0 | 0 | 0 | 84.87 | 85.49 | 81.22 | 9968/free_180 | 7185.99 | 201.36 | 19.17 |
| ALL | 33 | 0 | 0 | 0 | 0 | 83.14 | 84.11 | 74.26 | 9968/one_way | 22007.80 | 606.07 | 19.17 |

### Total processing time, `demo_fast_r3` (demo_fast)

| scope | total proc s | total proc min | max per case s |
|---|---|---|---|
| one_way | 201.45 | 3.36 | 19.09 |
| bundle_one_way | 203.25 | 3.39 | 18.98 |
| free_180 | 201.36 | 3.36 | 19.17 |
| ALL | 606.07 | 10.10 | 19.17 |

### Top bottlenecks, `demo_fast_r3` (demo_fast)

Lowest-eta cases:

| case | mode | eta % | fabric m | markers | best strategy |
|---|---|---|---|---|---|
| 9968 | one_way | 74.26 | 880.02 | 3 | balanced_factory |
| 228 | one_way | 75.99 | 789.10 | 5 | measured_only+post |
| V3207-BLUE | one_way | 76.61 | 783.80 | 3 | min_markers+fb |
| 9968 | bundle_one_way | 79.35 | 823.51 | 2 | min_markers+fb+slp |
| 228 | bundle_one_way | 79.66 | 752.79 | 3 | measured_only+post |

Markers wasting the most fabric (waste m = fabric m x (1 - eta)):

| case | mode | marker | ratio | plies | length m | eta % | waste m |
|---|---|---|---|---|---|---|---|
| 228 | one_way | 1 | L2-M2-S2-XL1 | 94 | 6.78 | 76.54 | 149.61 |
| 9968 | bundle_one_way | 1 | L1-M1-S1-XL1 | 190 | 3.81 | 79.82 | 146.12 |
| 228 | free_180 | 1 | L1-M2-S2-XL1 | 121 | 5.27 | 83.66 | 104.23 |
| V3207-BLUE | one_way | 1 | L2-M1-S1-XL2 | 100 | 4.38 | 77.07 | 100.33 |
| 232161 | one_way | 1 | L2-M2-S3-XL1 | 130 | 4.37 | 82.36 | 100.26 |
| V3207-BLUE | bundle_one_way | 1 | L3-M2-S1-XL2 | 90 | 5.55 | 80.67 | 96.61 |
| 232161 | bundle_one_way | 1 | L2-M2-S3-XL1 | 132 | 4.33 | 83.20 | 95.96 |
| 9968 | one_way | 1 | L1-M1-S1-XL1 | 90 | 4.05 | 75.06 | 90.96 |
| 228 | bundle_one_way | 1 | L2-M2-S2-XL1 | 70 | 6.46 | 80.35 | 88.91 |
| V3207-BLUE | free_180 | 1 | L1-M2-S1-XL2 | 120 | 4.04 | 82.69 | 83.98 |

Longest runs:

| case | mode | processing s | wall s | timeout | valid |
|---|---|---|---|---|---|
| Z80252 | free_180 | 19.17 | 19.73 | False | True |
| 232161 | free_180 | 19.16 | 19.75 | False | True |
| 232161 | one_way | 19.09 | 19.62 | False | True |
| 54304 | bundle_one_way | 18.98 | 19.50 | False | True |
| 228 | free_180 | 18.95 | 19.50 | False | True |

## Gate 1: `demo_fast_v2` (demo_fast)

33/33 runs valid (11 cases x 3 modes), 0 invalid, 0 timeouts. Strict + official checker, re-graded by the harness. git 5c968d3c, seed 0, started 2026-12-26 13:13:57, complete=True.

| case | mode | valid | status | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes | OK |  | 4 | 4 | 797.14 | 75.22 | 17.23 | 17.77 | high_eff_ratio+fb+slp | 9 | plies=100 / sets=7 / table_len=8500.0 |
| 228 | bundle_one_way | yes | OK |  | 4 | 4 | 774.79 | 77.39 | 18.26 | 18.82 | measured_only+slp | 6 | plies=100 / sets=7 / table_len=8500.0 |
| 228 | free_180 | yes | OK |  | 4 | 4 | 754.04 | 79.52 | 17.67 | 18.30 | measured_only+post+slp | 7 | plies=100 / sets=7 / table_len=8000.0 |
| 232161 | one_way | yes | OK |  | 4 | 4 | 755.00 | 79.34 | 18.57 | 19.14 | high_eff_ratio+fb+slp | 9 | plies=100 / sets=8 / table_len=5500.0 |
| 232161 | bundle_one_way | yes | OK |  | 5 | 6 | 750.21 | 79.85 | 17.92 | 18.44 | measured_only+post+slp | 10 | plies=100 / sets=8 / table_len=5500.0 |
| 232161 | free_180 | yes | OK |  | 6 | 6 | 739.62 | 80.99 | 17.77 | 18.29 | measured_only+post+slp | 10 | plies=100 / sets=8 / table_len=5500.0 |
| 282626 | one_way | yes | OK |  | 4 | 4 | 725.52 | 82.88 | 18.65 | 19.21 | measured_only+post+slp | 11 | plies=100 / sets=7 / table_len=9500.0 |
| 282626 | bundle_one_way | yes | OK |  | 5 | 5 | 714.69 | 84.14 | 18.17 | 18.69 | measured_only+post+slp | 12 | plies=100 / sets=7 / table_len=9000.0 |
| 282626 | free_180 | yes | OK |  | 3 | 3 | 709.01 | 84.81 | 18.05 | 18.58 | measured_only+post+slp | 11 | plies=100 / sets=7 / table_len=9000.0 |
| 44720 | one_way | yes | OK |  | 6 | 6 | 717.14 | 84.04 | 17.84 | 18.38 | measured_only+post+slp | 10 | plies=100 / sets=7 / table_len=11500.0 |
| 44720 | bundle_one_way | yes | OK |  | 5 | 5 | 710.07 | 84.87 | 17.75 | 18.31 | measured_only+post+slp | 12 | plies=100 / sets=7 / table_len=11000.0 |
| 44720 | free_180 | yes | OK |  | 4 | 4 | 708.09 | 85.11 | 17.60 | 18.14 | measured_only+post+slp | 10 | plies=100 / sets=7 / table_len=11000.0 |
| 54304 | one_way | yes | OK |  | 3 | 4 | 736.28 | 81.20 | 16.81 | 17.40 | measured_only+post+slp | 10 | plies=100 / sets=7 / table_len=6000.0 |
| 54304 | bundle_one_way | yes | OK |  | 5 | 6 | 734.09 | 81.44 | 18.09 | 18.66 | measured_only+post+slp | 8 | plies=100 / sets=7 / table_len=6000.0 |
| 54304 | free_180 | yes | OK |  | 5 | 6 | 727.46 | 82.18 | 17.53 | 18.09 | measured_only+post+slp | 10 | plies=100 / sets=7 / table_len=6000.0 |
| 9968 | one_way | yes | OK |  | 3 | 4 | 897.11 | 72.84 | 18.06 | 18.58 | high_eff_ratio+fb+slp | 9 | plies=100 / sets=6 / table_len=7500.0 |
| 9968 | bundle_one_way | yes | OK |  | 2 | 3 | 834.81 | 78.28 | 17.45 | 17.98 | min_markers+slp | 7 | plies=100 / sets=6 / table_len=7500.0 |
| 9968 | free_180 | yes | OK |  | 3 | 3 | 818.66 | 79.82 | 18.33 | 18.87 | high_eff_ratio+slp | 8 | plies=100 / sets=6 / table_len=7000.0 |
| IN51 | one_way | yes | OK |  | 4 | 4 | 732.84 | 82.45 | 18.61 | 19.14 | high_eff_ratio+fb+slp | 9 | plies=100 / sets=6 / table_len=9500.0 |
| IN51 | bundle_one_way | yes | OK |  | 3 | 3 | 707.86 | 85.36 | 18.04 | 18.57 | measured_only+slp | 7 | plies=100 / sets=6 / table_len=9500.0 |
| IN51 | free_180 | yes | OK |  | 2 | 2 | 710.83 | 85.00 | 18.31 | 18.85 | min_markers+fb+slp | 10 | plies=100 / sets=6 / table_len=9000.0 |
| PPJ-QJM-002-100CT | one_way | yes | OK |  | 5 | 5 | 760.62 | 78.68 | 18.36 | 18.90 | high_eff_ratio+fb+slp | 8 | plies=100 / sets=8 / table_len=7000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes | OK |  | 6 | 6 | 719.01 | 83.23 | 17.52 | 18.03 | measured_only+post+slp | 10 | plies=100 / sets=8 / table_len=7000.0 |
| PPJ-QJM-002-100CT | free_180 | yes | OK |  | 6 | 6 | 729.60 | 82.02 | 17.67 | 18.20 | measured_only+post+slp | 8 | plies=100 / sets=8 / table_len=7000.0 |
| V3207-BLUE | one_way | yes | OK |  | 5 | 5 | 786.65 | 76.33 | 17.85 | 18.37 | measured_only+post+slp | 12 | plies=100 / sets=8 / table_len=6500.0 |
| V3207-BLUE | bundle_one_way | yes | OK |  | 4 | 4 | 778.84 | 77.10 | 17.40 | 17.93 | measured_only+post+slp | 8 | plies=100 / sets=8 / table_len=6500.0 |
| V3207-BLUE | free_180 | yes | OK |  | 3 | 4 | 751.23 | 79.93 | 17.62 | 18.20 | balanced_factory+fb+slp | 10 | plies=100 / sets=8 / table_len=6500.0 |
| Z80252 | one_way | yes | OK |  | 4 | 5 | 705.20 | 85.33 | 18.48 | 19.02 | measured_only+post+slp | 10 | plies=100 / sets=6 / table_len=4500.0 |
| Z80252 | bundle_one_way | yes | OK |  | 4 | 5 | 691.71 | 87.00 | 18.28 | 18.82 | measured_only+post+slp | 7 | plies=100 / sets=6 / table_len=4500.0 |
| Z80252 | free_180 | yes | OK |  | 4 | 6 | 689.09 | 87.33 | 18.55 | 19.11 | measured_only+post+slp | 10 | plies=100 / sets=6 / table_len=4000.0 |
| dev3-105-pcs | one_way | yes | OK |  | 1 | 1 | 40.15 | 93.40 | 16.10 | 16.64 | max_synergy_long+slp | 6 | plies=100 / sets=16 / table_len=6500.0 |
| dev3-105-pcs | bundle_one_way | yes | OK |  | 1 | 1 | 40.15 | 93.38 | 17.34 | 17.86 | max_synergy_long | 6 | plies=100 / sets=16 / table_len=6500.0 |
| dev3-105-pcs | free_180 | yes | OK |  | 2 | 2 | 41.03 | 91.40 | 14.29 | 14.81 | measured_only+slp | 8 | plies=100 / sets=16 / table_len=6500.0 |

### Order efficiency per case (eta %), `demo_fast_v2` (demo_fast)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | 75.22 | 77.39 | 79.52 |
| 232161 | 79.34 | 79.85 | 80.99 |
| 282626 | 82.88 | 84.14 | 84.81 |
| 44720 | 84.04 | 84.87 | 85.11 |
| 54304 | 81.20 | 81.44 | 82.18 |
| 9968 | 72.84 | 78.28 | 79.82 |
| IN51 | 82.45 | 85.36 | 85.00 |
| PPJ-QJM-002-100CT | 78.68 | 83.23 | 82.02 |
| V3207-BLUE | 76.33 | 77.10 | 79.93 |
| Z80252 | 85.33 | 87.00 | 87.33 |
| dev3-105-pcs | 93.40 | 93.38 | 91.40 |

### eta_all per mode and overall, `demo_fast_v2` (demo_fast)

eta_all = sum of order areas / sum of (W x fabric), valid runs only (statement section 7).

| scope | cases | invalid | timeouts | infeasible | unknown | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 0 | 0 | 79.71 | 81.07 | 72.84 | 9968/one_way | 7653.63 | 196.56 | 18.65 |
| bundle_one_way | 11 | 0 | 0 | 0 | 0 | 81.79 | 82.91 | 77.10 | V3207-BLUE/bundle_one_way | 7456.22 | 196.22 | 18.28 |
| free_180 | 11 | 0 | 0 | 0 | 0 | 82.64 | 83.47 | 79.52 | 228/free_180 | 7378.66 | 193.39 | 18.55 |
| ALL | 33 | 0 | 0 | 0 | 0 | 81.36 | 82.48 | 72.84 | 9968/one_way | 22488.51 | 586.17 | 18.65 |

### Total processing time, `demo_fast_v2` (demo_fast)

| scope | total proc s | total proc min | max per case s |
|---|---|---|---|
| one_way | 196.56 | 3.28 | 18.65 |
| bundle_one_way | 196.22 | 3.27 | 18.28 |
| free_180 | 193.39 | 3.22 | 18.55 |
| ALL | 586.17 | 9.77 | 18.65 |

### Top bottlenecks, `demo_fast_v2` (demo_fast)

Lowest-eta cases:

| case | mode | eta % | fabric m | markers | best strategy |
|---|---|---|---|---|---|
| 9968 | one_way | 72.84 | 897.11 | 3 | high_eff_ratio+fb+slp |
| 228 | one_way | 75.22 | 797.14 | 4 | high_eff_ratio+fb+slp |
| V3207-BLUE | one_way | 76.33 | 786.65 | 5 | measured_only+post+slp |
| V3207-BLUE | bundle_one_way | 77.10 | 778.84 | 4 | measured_only+post+slp |
| 228 | bundle_one_way | 77.39 | 774.79 | 4 | measured_only+slp |

Markers wasting the most fabric (waste m = fabric m x (1 - eta)):

| case | mode | marker | ratio | plies | length m | eta % | waste m |
|---|---|---|---|---|---|---|---|
| 228 | one_way | 1 | L2-M2-S2-XL1 | 95 | 6.88 | 75.53 | 159.81 |
| 9968 | bundle_one_way | 1 | L1-M1-S1-XL1 | 190 | 3.86 | 78.76 | 155.88 |
| 9968 | one_way | 1 | L1-M1-S1-XL1 | 140 | 4.13 | 73.69 | 152.06 |
| V3207-BLUE | one_way | 1 | M3-S2-XL3 | 93 | 5.75 | 76.84 | 123.81 |
| 232161 | bundle_one_way | 1 | L2-M2-S3-XL1 | 132 | 4.51 | 79.86 | 119.88 |
| 228 | bundle_one_way | 1 | L2-M2-S2-XL1 | 80 | 6.64 | 78.20 | 115.85 |
| V3207-BLUE | bundle_one_way | 1 | L3-M2-S1-XL2 | 84 | 5.74 | 77.96 | 106.33 |
| PPJ-QJM-002-100CT | one_way | 1 | L1-M3-S2-XL2 | 84 | 6.21 | 79.78 | 105.55 |
| V3207-BLUE | free_180 | 1 | L1-M2-S1-XL2 | 120 | 4.13 | 80.95 | 94.40 |
| IN51 | free_180 | 1 | L1-M2-S2-XL1 | 85 | 7.41 | 85.07 | 93.99 |

Longest runs:

| case | mode | processing s | wall s | timeout | valid |
|---|---|---|---|---|---|
| 282626 | one_way | 18.65 | 19.21 | False | True |
| IN51 | one_way | 18.61 | 19.14 | False | True |
| 232161 | one_way | 18.57 | 19.14 | False | True |
| Z80252 | free_180 | 18.55 | 19.11 | False | True |
| Z80252 | one_way | 18.48 | 19.02 | False | True |

## Provenance

| file | tag | profile | preset | runs | invalid | git | complete |
|---|---|---|---|---|---|---|---|
| bench_demo_fast.json | demo_fast | demo_fast | base | 33 | 0 | 54755a01 | True |
| bench_demo_fast__stress.json | demo_fast | demo_fast | stress | 33 | 0 | d1193a07 | True |
| bench_demo_fast_r3.json | demo_fast_r3 | demo_fast | base | 33 | 0 | fc1ab7ff | True |
| bench_demo_fast_v2.json | demo_fast_v2 | demo_fast | base | 33 | 0 | 5c968d3c | True |

<!-- BENCH:GENERATED:END -->
