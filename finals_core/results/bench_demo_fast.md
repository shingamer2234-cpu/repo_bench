# Bench `demo_fast` / preset `base` / profile `demo_fast`

git 54755a01, seed 0, options `{}`, limits `{"max_plies": null, "max_sets": null, "max_table_len": null}`, jobs 1, started 2026-12-26 12:04:55

| scope | cases | invalid | timeouts | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 0 | 0 | 79.30 | 80.33 | 72.72 | 9968/one_way | 7693.22 | 194.89 | 19.09 |
| bundle_one_way | 11 | 0 | 0 | 80.97 | 81.78 | 76.01 | 9968/bundle_one_way | 7533.27 | 200.59 | 20.78 |
| free_180 | 11 | 0 | 0 | 81.77 | 82.46 | 78.30 | 228/free_180 | 7457.96 | 198.49 | 20.26 |
| ALL | 33 | 0 | 0 | 80.67 | 81.52 | 72.72 | 9968/one_way | 22684.46 | 593.98 | 20.78 |

| case | mode | valid | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes |  | 5 | 5 | 804.12 | 74.57 | 19.09 | 19.90 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=11500.0 |
| 228 | bundle_one_way | yes |  | 6 | 6 | 784.73 | 76.41 | 17.82 | 18.70 | high_eff_ratio+fb1+slp | 9 | plies=100 / sets=10 / table_len=11500.0 |
| 228 | free_180 | yes |  | 4 | 4 | 765.79 | 78.30 | 19.21 | 19.99 | max_synergy_long+fb1 | 7 | plies=100 / sets=10 / table_len=11000.0 |
| 232161 | one_way | yes |  | 5 | 6 | 762.23 | 78.59 | 19.01 | 20.00 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=7000.0 |
| 232161 | bundle_one_way | yes |  | 3 | 4 | 748.73 | 80.01 | 18.73 | 19.65 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=7000.0 |
| 232161 | free_180 | yes |  | 5 | 6 | 744.94 | 80.41 | 17.67 | 18.52 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=7000.0 |
| 282626 | one_way | yes |  | 2 | 2 | 716.14 | 83.97 | 18.43 | 19.29 | min_markers | 8 | plies=100 / sets=10 / table_len=14000.0 |
| 282626 | bundle_one_way | yes |  | 4 | 4 | 705.37 | 85.25 | 17.73 | 18.60 | high_eff_ratio+fb1+slp | 8 | plies=100 / sets=10 / table_len=13500.0 |
| 282626 | free_180 | yes |  | 5 | 5 | 709.60 | 84.74 | 19.35 | 20.30 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=13500.0 |
| 44720 | one_way | yes |  | 3 | 3 | 718.97 | 83.82 | 19.01 | 19.97 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=17000.0 |
| 44720 | bundle_one_way | yes |  | 4 | 4 | 735.30 | 81.96 | 19.14 | 20.21 | max_synergy_long+fb1 | 10 | plies=100 / sets=10 / table_len=16500.0 |
| 44720 | free_180 | yes |  | 7 | 7 | 721.55 | 83.52 | 20.26 | 21.35 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=16500.0 |
| 54304 | one_way | yes |  | 6 | 6 | 729.82 | 81.92 | 17.56 | 18.52 | high_eff_ratio+fb1 | 9 | plies=100 / sets=10 / table_len=9000.0 |
| 54304 | bundle_one_way | yes |  | 7 | 7 | 739.70 | 80.82 | 18.12 | 19.01 | high_eff_ratio+fb1+slp | 10 | plies=100 / sets=10 / table_len=8500.0 |
| 54304 | free_180 | yes |  | 6 | 6 | 722.08 | 82.80 | 17.90 | 18.80 | high_eff_ratio+fb1+slp | 9 | plies=100 / sets=10 / table_len=8500.0 |
| 9968 | one_way | yes |  | 2 | 3 | 898.61 | 72.72 | 18.67 | 19.36 | balanced_factory+slp | 5 | plies=100 / sets=10 / table_len=11500.0 |
| 9968 | bundle_one_way | yes |  | 2 | 2 | 859.74 | 76.01 | 18.80 | 19.51 | max_synergy_long+slp | 6 | plies=100 / sets=10 / table_len=11000.0 |
| 9968 | free_180 | yes |  | 2 | 3 | 829.88 | 78.75 | 18.74 | 19.45 | balanced_factory+slp | 6 | plies=100 / sets=10 / table_len=11000.0 |
| IN51 | one_way | yes |  | 3 | 3 | 738.08 | 81.86 | 19.04 | 20.00 | min_markers+fb1 | 10 | plies=100 / sets=10 / table_len=16000.0 |
| IN51 | bundle_one_way | yes |  | 5 | 5 | 727.30 | 83.07 | 18.89 | 19.92 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=15500.0 |
| IN51 | free_180 | yes |  | 4 | 4 | 724.21 | 83.43 | 17.82 | 18.68 | high_eff_ratio+slp | 6 | plies=100 / sets=10 / table_len=15500.0 |
| PPJ-QJM-002-100CT | one_way | yes |  | 3 | 3 | 770.60 | 77.66 | 18.50 | 19.31 | min_markers+fb1+slp | 10 | plies=100 / sets=10 / table_len=9000.0 |
| PPJ-QJM-002-100CT | bundle_one_way | yes |  | 4 | 4 | 730.01 | 81.98 | 17.92 | 18.72 | min_markers+fb1+slp | 8 | plies=100 / sets=10 / table_len=8500.0 |
| PPJ-QJM-002-100CT | free_180 | yes |  | 4 | 4 | 737.57 | 81.14 | 17.67 | 18.44 | max_synergy_long+fb1+slp | 7 | plies=100 / sets=10 / table_len=8500.0 |
| V3207-BLUE | one_way | yes |  | 5 | 5 | 801.25 | 74.94 | 18.62 | 19.30 | high_eff_ratio+fb1 | 6 | plies=100 / sets=10 / table_len=8000.0 |
| V3207-BLUE | bundle_one_way | yes |  | 2 | 3 | 768.03 | 78.18 | 18.68 | 19.38 | balanced_factory+slp | 7 | plies=100 / sets=10 / table_len=8000.0 |
| V3207-BLUE | free_180 | yes |  | 2 | 2 | 761.71 | 78.83 | 17.65 | 18.28 | min_markers+slp | 6 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | one_way | yes |  | 3 | 3 | 711.26 | 84.60 | 17.96 | 18.84 | min_markers+fb1 | 9 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | bundle_one_way | yes |  | 4 | 5 | 692.22 | 86.93 | 20.78 | 21.77 | high_eff_ratio+fb1 | 10 | plies=100 / sets=10 / table_len=7500.0 |
| Z80252 | free_180 | yes |  | 3 | 3 | 698.48 | 86.15 | 18.75 | 19.48 | high_eff_ratio+slp | 6 | plies=100 / sets=10 / table_len=7000.0 |
| dev3-105-pcs | one_way | yes |  | 2 | 2 | 42.14 | 88.98 | 8.98 | 9.58 | max_synergy_long+slp | 6 | plies=100 / sets=10 / table_len=5000.0 |
| dev3-105-pcs | bundle_one_way | yes |  | 2 | 2 | 42.14 | 88.98 | 13.98 | 14.57 | max_synergy_long+slp | 8 | plies=100 / sets=10 / table_len=5000.0 |
| dev3-105-pcs | free_180 | yes |  | 2 | 2 | 42.14 | 88.99 | 13.47 | 14.09 | max_synergy_long | 7 | plies=100 / sets=10 / table_len=4500.0 |
