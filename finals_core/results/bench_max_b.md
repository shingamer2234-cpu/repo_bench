# Bench `max_b` / preset `base` / profile `max`

git e0bd6cae, seed 0, options `{}`, limits `{"max_plies": null, "max_sets": null, "max_table_len": null}`, jobs 1, started 2026-12-26 13:47:02

| scope | cases | invalid | timeouts | eta_all % | mean eta % | min eta % | min at | fabric m | total proc s | max proc s |
|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 1 | 0 | 0 | 80.74 | 80.74 | 80.74 | 228/one_way | 742.70 | 232.51 | 232.51 |
| bundle_one_way | 1 | 0 | 0 | 83.53 | 83.53 | 83.53 | 228/bundle_one_way | 717.90 | 229.20 | 229.20 |
| free_180 | 1 | 0 | 0 | 85.13 | 85.13 | 85.13 | 228/free_180 | 704.34 | 233.99 | 233.99 |
| ALL | 3 | 0 | 0 | 83.09 | 83.13 | 80.74 | 228/one_way | 2164.95 | 695.71 | 233.99 |

| case | mode | valid | violations | markers | spreads | fabric m | eta % | proc s | wall s | best strategy | plans | proposed limits (plies / sets / len) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | yes |  | 6 | 7 | 742.70 | 80.74 | 232.51 | 234.52 | max_efficiency+slp | 5 | plies=61 / sets=7 / table_len=6930.0 |
| 228 | bundle_one_way | yes |  | 5 | 6 | 717.90 | 83.53 | 229.20 | 233.90 | max_efficiency+slp | 5 | plies=65 / sets=7 / table_len=6460.0 |
| 228 | free_180 | yes |  | 6 | 7 | 704.34 | 85.13 | 233.99 | 236.19 | max_efficiency+slp | 5 | plies=95 / sets=7 / table_len=7120.0 |
