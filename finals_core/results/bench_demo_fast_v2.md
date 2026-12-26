# Bench `demo_fast_v2` / preset `base` / profile `demo_fast`

git 5c968d3c, seed 0, options `{}`, limits `{"max_plies": null, "max_sets": null, "max_table_len": null}`, jobs 1, started 2026-12-26 13:13:57

| scope | cases | invalid | timeouts | infeasible | unknown | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 0 | 0 | 79.71 | 81.07 | 72.84 | 9968/one_way | 7653.63 | 196.56 | 18.65 |
| bundle_one_way | 11 | 0 | 0 | 0 | 0 | 81.79 | 82.91 | 77.10 | V3207-BLUE/bundle_one_way | 7456.22 | 196.22 | 18.28 |
| free_180 | 11 | 0 | 0 | 0 | 0 | 82.64 | 83.47 | 79.52 | 228/free_180 | 7378.66 | 193.39 | 18.55 |
| ALL | 33 | 0 | 0 | 0 | 0 | 81.36 | 82.48 | 72.84 | 9968/one_way | 22488.51 | 586.17 | 18.65 |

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
