## V1 vs V2

V1: tag `demo_fast` / demo_fast / base, git 54755a01. V2: tag `demo_fast_v2` / demo_fast / base, git 5c968d3c. Delta = V2 - V1; fabric saved = V1 - V2; W/T/L on total fabric, tie = |dF| <= 10 mm; a valid run beats an invalid one.

### eta_all, fabric, W/T/L, time and invalid runs per mode

| scope | valid V1 | valid V2 | invalid V1 | invalid V2 | eta_all V1 % | eta_all V2 % | delta pp | shared | delta pp (shared) | fabric saved m | W | T | L | proc s V1 | proc s V2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 11 | 0 | 0 | 79.30 | 79.71 | +0.41 | 11 | +0.41 | +39.6 | 9 | 0 | 2 | 194.9 | 196.6 |
| bundle_one_way | 11 | 11 | 0 | 0 | 80.97 | 81.79 | +0.82 | 11 | +0.82 | +77.1 | 8 | 0 | 3 | 200.6 | 196.2 |
| free_180 | 11 | 11 | 0 | 0 | 81.77 | 82.64 | +0.88 | 11 | +0.88 | +79.3 | 10 | 0 | 1 | 198.5 | 193.4 |
| ALL | 33 | 33 | 0 | 0 | 80.67 | 81.36 | +0.70 | 33 | +0.70 | +195.9 | 27 | 0 | 6 | 594.0 | 586.2 |

Worst regression: `V3207-BLUE` / bundle_one_way: +10.81 m fabric, -1.08 pp eta.

### W/T/L per case x mode (W/T/L, dF m = V2 - V1; negative dF = less fabric)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | W -6.97 | W -9.95 | W -11.75 |
| 232161 | W -7.23 | L +1.48 | W -5.33 |
| 282626 | L +9.37 | L +9.32 | W -0.59 |
| 44720 | W -1.83 | W -25.23 | W -13.46 |
| 54304 | L +6.46 | W -5.61 | L +5.38 |
| 9968 | W -1.50 | W -24.94 | W -11.22 |
| IN51 | W -5.25 | W -19.44 | W -13.38 |
| PPJ-QJM-002-100CT | W -9.98 | W -11.00 | W -7.97 |
| V3207-BLUE | W -14.60 | L +10.81 | W -10.48 |
| Z80252 | W -6.06 | W -0.51 | W -9.40 |
| dev3-105-pcs | W -2.00 | W -1.99 | W -1.11 |

### Valid plans per case x mode (valid/total plans)

| case | mode | V1 | V2 |
|---|---|---|---|
| 228 | one_way | 9/9 | 9/9 |
| 228 | bundle_one_way | 9/9 | 6/6 |
| 228 | free_180 | 7/7 | 7/7 |
| 232161 | one_way | 10/10 | 9/9 |
| 232161 | bundle_one_way | 9/9 | 10/10 |
| 232161 | free_180 | 9/9 | 10/10 |
| 282626 | one_way | 8/8 | 11/11 |
| 282626 | bundle_one_way | 8/8 | 12/12 |
| 282626 | free_180 | 9/9 | 11/11 |
| 44720 | one_way | 9/9 | 10/10 |
| 44720 | bundle_one_way | 10/10 | 12/12 |
| 44720 | free_180 | 10/10 | 10/10 |
| 54304 | one_way | 9/9 | 10/10 |
| 54304 | bundle_one_way | 10/10 | 8/8 |
| 54304 | free_180 | 9/9 | 10/10 |
| 9968 | one_way | 5/5 | 9/9 |
| 9968 | bundle_one_way | 6/6 | 7/7 |
| 9968 | free_180 | 6/6 | 8/8 |
| IN51 | one_way | 10/10 | 9/9 |
| IN51 | bundle_one_way | 10/10 | 7/7 |
| IN51 | free_180 | 6/6 | 10/10 |
| PPJ-QJM-002-100CT | one_way | 10/10 | 8/8 |
| PPJ-QJM-002-100CT | bundle_one_way | 8/8 | 10/10 |
| PPJ-QJM-002-100CT | free_180 | 7/7 | 8/8 |
| V3207-BLUE | one_way | 6/6 | 12/12 |
| V3207-BLUE | bundle_one_way | 7/7 | 8/8 |
| V3207-BLUE | free_180 | 6/6 | 10/10 |
| Z80252 | one_way | 9/9 | 10/10 |
| Z80252 | bundle_one_way | 10/10 | 7/7 |
| Z80252 | free_180 | 6/6 | 10/10 |
| dev3-105-pcs | one_way | 6/6 | 6/6 |
| dev3-105-pcs | bundle_one_way | 8/8 | 6/6 |
| dev3-105-pcs | free_180 | 7/7 | 8/8 |

### Time per phase (s, summed over the runs whose REPORT.json has the key; `-` = key absent on that side)

| phase | V1 s | V2 s | delta s | runs V1 | runs V2 |
|---|---|---|---|---|---|
| init_s | - | 0.1 | - | 0 | 33 |
| plan_s | 31.1 | 45.4 | +14.4 | 33 | 33 |
| scout_s | - | 275.7 | - | 0 | 33 |
| feedback_s | 150.4 | 27.5 | -122.9 | 31 | 33 |
| polish_s | - | 111.8 | - | 0 | 33 |
| post_milp_s | - | 0.3 | - | 0 | 33 |
| slp_s | 29.7 | 90.9 | +61.2 | 17 | 33 |
| check_s | 22.7 | 27.9 | +5.1 | 33 | 33 |
| write_s | - | 2.5 | - | 0 | 33 |
| total_s | 594.0 | 586.2 | -7.8 | 33 | 33 |
| nest_feedback1_s | 112.4 | - | - | 30 | 0 |
| nest_initial_s | 358.5 | - | - | 33 | 0 |

### A freer mode LOWER than a stricter one (both valid)

V1: 6 case(s):

| case | stricter | freer | eta stricter % | eta freer % | gap pp | extra fabric m |
|---|---|---|---|---|---|---|
| 282626 | bundle_one_way | free_180 | 85.25 | 84.74 | -0.51 | +4.23 |
| 44720 | one_way | bundle_one_way | 83.82 | 81.96 | -1.86 | +16.33 |
| 44720 | one_way | free_180 | 83.82 | 83.52 | -0.30 | +2.58 |
| 54304 | one_way | bundle_one_way | 81.92 | 80.82 | -1.09 | +9.88 |
| PPJ-QJM-002-100CT | bundle_one_way | free_180 | 81.98 | 81.14 | -0.84 | +7.55 |
| Z80252 | bundle_one_way | free_180 | 86.93 | 86.15 | -0.78 | +6.26 |

V2: 5 case(s):

| case | stricter | freer | eta stricter % | eta freer % | gap pp | extra fabric m |
|---|---|---|---|---|---|---|
| IN51 | bundle_one_way | free_180 | 85.36 | 85.00 | -0.36 | +2.97 |
| PPJ-QJM-002-100CT | bundle_one_way | free_180 | 83.23 | 82.02 | -1.21 | +10.59 |
| dev3-105-pcs | one_way | bundle_one_way | 93.40 | 93.38 | -0.02 | +0.01 |
| dev3-105-pcs | bundle_one_way | free_180 | 93.38 | 91.40 | -1.98 | +0.87 |
| dev3-105-pcs | one_way | free_180 | 93.40 | 91.40 | -2.00 | +0.88 |

### Focus cases (9968, 228, V3207-BLUE)

| case | mode | eta V1 % | eta V2 % | delta pp | fabric V1 m | fabric V2 m | dF m | W/T/L | proc s V1 | proc s V2 | plans V1 | plans V2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | 74.57 | 75.22 | +0.65 | 804.12 | 797.14 | -6.97 | W | 19.1 | 17.2 | 9/9 | 9/9 |
| 228 | bundle_one_way | 76.41 | 77.39 | +0.98 | 784.73 | 774.79 | -9.95 | W | 17.8 | 18.3 | 9/9 | 6/6 |
| 228 | free_180 | 78.30 | 79.52 | +1.22 | 765.79 | 754.04 | -11.75 | W | 19.2 | 17.7 | 7/7 | 7/7 |
| 9968 | one_way | 72.72 | 72.84 | +0.12 | 898.61 | 897.11 | -1.50 | W | 18.7 | 18.1 | 5/5 | 9/9 |
| 9968 | bundle_one_way | 76.01 | 78.28 | +2.27 | 859.74 | 834.81 | -24.94 | W | 18.8 | 17.4 | 6/6 | 7/7 |
| 9968 | free_180 | 78.75 | 79.82 | +1.08 | 829.88 | 818.66 | -11.22 | W | 18.7 | 18.3 | 6/6 | 8/8 |
| V3207-BLUE | one_way | 74.94 | 76.33 | +1.39 | 801.25 | 786.65 | -14.60 | W | 18.6 | 17.9 | 6/6 | 12/12 |
| V3207-BLUE | bundle_one_way | 78.18 | 77.10 | -1.08 | 768.03 | 778.84 | +10.81 | L | 18.7 | 17.4 | 7/7 | 8/8 |
| V3207-BLUE | free_180 | 78.83 | 79.93 | +1.10 | 761.71 | 751.23 | -10.48 | W | 17.6 | 17.6 | 6/6 | 10/10 |
