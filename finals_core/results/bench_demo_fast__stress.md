# Bench `demo_fast` / preset `stress` / profile `demo_fast`

git d1193a07, seed 0, options `{}`, limits `{"max_plies": 50, "max_sets": 6, "max_table_len": 8000.0}`, jobs 1, started 2026-12-26 12:16:22

| scope | cases | invalid | timeouts | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 79.67 | 80.12 | 73.77 | 9968/one_way | 7657.16 | 187.31 | 18.76 |
| bundle_one_way | 11 | 0 | 0 | 81.43 | 81.64 | 76.19 | 9968/bundle_one_way | 7491.13 | 190.53 | 18.74 |
| free_180 | 11 | 0 | 0 | 83.26 | 83.11 | 79.90 | 9968/free_180 | 7324.92 | 193.83 | 18.75 |
| ALL | 33 | 0 | 0 | 81.42 | 81.62 | 73.77 | 9968/one_way | 22473.21 | 571.67 | 18.76 |

| case | mode | valid | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes |  | 6 | 8 | 806.98 | 74.31 | 17.84 | 18.60 | high_eff_ratio+fb2+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 228 | bundle_one_way | yes |  | 6 | 8 | 760.71 | 78.83 | 17.73 | 18.46 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 228 | free_180 | yes |  | 5 | 7 | 739.13 | 81.13 | 18.11 | 18.93 | high_eff_ratio+fb2+slp | 12 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | one_way | yes |  | 5 | 8 | 755.45 | 79.30 | 18.72 | 19.56 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | bundle_one_way | yes |  | 4 | 7 | 735.45 | 81.45 | 18.10 | 18.90 | min_markers+fb1+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| 232161 | free_180 | yes |  | 5 | 7 | 737.90 | 81.18 | 18.72 | 19.51 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | one_way | yes |  | 4 | 5 | 707.88 | 84.95 | 18.64 | 19.41 | min_markers+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | bundle_one_way | yes |  | 4 | 5 | 708.22 | 84.91 | 17.61 | 18.47 | min_markers+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 282626 | free_180 | yes |  | 4 | 5 | 704.12 | 85.40 | 18.75 | 19.56 | max_synergy_long+fb1+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | one_way | yes |  | 6 | 7 | 711.65 | 84.69 | 17.81 | 18.62 | high_eff_ratio+fb2+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | bundle_one_way | yes |  | 5 | 5 | 717.57 | 83.99 | 17.64 | 18.40 | high_eff_ratio+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 44720 | free_180 | yes |  | 3 | 4 | 707.08 | 85.23 | 17.92 | 18.65 | min_markers+fb2+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | one_way | yes |  | 3 | 5 | 727.07 | 82.23 | 15.08 | 15.78 | min_markers+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | bundle_one_way | yes |  | 4 | 5 | 746.73 | 80.06 | 18.07 | 18.88 | high_eff_ratio+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| 54304 | free_180 | yes |  | 3 | 6 | 706.72 | 84.59 | 18.54 | 19.28 | min_markers+fb2+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | one_way | yes |  | 4 | 7 | 885.84 | 73.77 | 17.68 | 18.59 | high_eff_ratio+fb2+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | bundle_one_way | yes |  | 5 | 5 | 857.77 | 76.19 | 18.72 | 19.51 | single_size_baseline+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| 9968 | free_180 | yes |  | 3 | 4 | 817.84 | 79.90 | 18.69 | 19.43 | max_synergy_long+fb1+slp | 6 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | one_way | yes |  | 4 | 4 | 747.39 | 80.84 | 17.75 | 18.61 | high_eff_ratio+fb2+slp | 13 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | bundle_one_way | yes |  | 5 | 6 | 724.12 | 83.44 | 18.74 | 19.51 | high_eff_ratio+fb1+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| IN51 | free_180 | yes |  | 4 | 5 | 697.88 | 86.58 | 18.73 | 19.50 | high_eff_ratio+fb1+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | one_way | yes |  | 4 | 6 | 771.71 | 77.55 | 17.81 | 18.56 | max_synergy_long+fb2 | 11 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes |  | 6 | 7 | 741.51 | 80.71 | 18.08 | 18.80 | high_eff_ratio+fb1+slp | 10 | plies=50 / sets=6 / table_len=8000.0 |
| PPJ-QJM-002-100CT | free_180 | yes |  | 4 | 6 | 734.29 | 81.50 | 18.68 | 19.35 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | one_way | yes |  | 4 | 6 | 791.70 | 75.85 | 18.76 | 19.59 | max_synergy_long+fb1+slp | 11 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | bundle_one_way | yes |  | 5 | 7 | 766.40 | 78.35 | 17.79 | 18.62 | single_size_baseline+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| V3207-BLUE | free_180 | yes |  | 3 | 5 | 748.36 | 80.24 | 17.46 | 18.22 | high_eff_ratio+fb2+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | one_way | yes |  | 4 | 7 | 706.11 | 85.22 | 17.61 | 18.42 | high_eff_ratio+fb2+slp | 12 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | bundle_one_way | yes |  | 3 | 6 | 687.21 | 87.56 | 18.70 | 19.43 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| Z80252 | free_180 | yes |  | 3 | 6 | 685.08 | 87.84 | 18.02 | 18.81 | min_markers+fb1+slp | 9 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | one_way | yes |  | 3 | 3 | 45.41 | 82.58 | 9.60 | 10.18 | high_eff_ratio+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | bundle_one_way | yes |  | 3 | 3 | 45.44 | 82.53 | 9.35 | 9.90 | high_eff_ratio+slp | 7 | plies=50 / sets=6 / table_len=8000.0 |
| dev3-105-pcs | free_180 | yes |  | 3 | 3 | 46.54 | 80.58 | 10.21 | 10.77 | high_eff_ratio+slp | 8 | plies=50 / sets=6 / table_len=8000.0 |
