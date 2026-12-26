# Bench `demo_fast_r3` / preset `base` / profile `demo_fast`

git fc1ab7ff, seed 0, options `{}`, limits `{"max_plies": null, "max_sets": null, "max_table_len": null}`, jobs 1, started 2026-12-26 13:55:57

| scope | cases | invalid | timeouts | infeasible | unknown | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 0 | 0 | 81.32 | 82.57 | 74.26 | 9968/one_way | 7502.39 | 201.45 | 19.09 |
| bundle_one_way | 11 | 0 | 0 | 0 | 0 | 83.32 | 84.27 | 79.35 | 9968/bundle_one_way | 7319.42 | 203.25 | 18.98 |
| free_180 | 11 | 0 | 0 | 0 | 0 | 84.87 | 85.49 | 81.22 | 9968/free_180 | 7185.99 | 201.36 | 19.17 |
| ALL | 33 | 0 | 0 | 0 | 0 | 83.14 | 84.11 | 74.26 | 9968/one_way | 22007.80 | 606.07 | 19.17 |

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
