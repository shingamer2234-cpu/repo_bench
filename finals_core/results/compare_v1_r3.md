## V1 vs R3

V1: tag `demo_fast` / demo_fast / base, git 54755a01. R3: tag `demo_fast_r3` / demo_fast / base, git fc1ab7ff. Delta = R3 - V1; fabric saved = V1 - R3; W/T/L on total fabric, tie = |dF| <= 10 mm; a valid run beats an invalid one.

### eta_all, fabric, W/T/L, time and invalid runs per mode

| scope | valid V1 | valid R3 | invalid V1 | invalid R3 | eta_all V1 % | eta_all R3 % | delta pp | shared | delta pp (shared) | fabric saved m | W | T | L | proc s V1 | proc s R3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 11 | 0 | 0 | 79.30 | 81.32 | +2.02 | 11 | +2.02 | +190.8 | 11 | 0 | 0 | 194.9 | 201.4 |
| bundle_one_way | 11 | 11 | 0 | 0 | 80.97 | 83.32 | +2.36 | 11 | +2.36 | +213.9 | 11 | 0 | 0 | 200.6 | 203.2 |
| free_180 | 11 | 11 | 0 | 0 | 81.77 | 84.87 | +3.10 | 11 | +3.10 | +272.0 | 11 | 0 | 0 | 198.5 | 201.4 |
| ALL | 33 | 33 | 0 | 0 | 80.67 | 83.14 | +2.48 | 33 | +2.48 | +676.7 | 33 | 0 | 0 | 594.0 | 606.1 |

Worst regression: none (no shared valid run uses more fabric).

### W/T/L per case x mode (W/T/L, dF m = R3 - V1; negative dF = less fabric)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | W -15.01 | W -31.94 | W -44.25 |
| 232161 | W -29.31 | W -27.54 | W -27.46 |
| 282626 | W -4.11 | W -11.58 | W -21.34 |
| 44720 | W -12.92 | W -8.11 | W -12.92 |
| 54304 | W -18.43 | W -32.40 | W -19.94 |
| 9968 | W -18.59 | W -36.24 | W -25.27 |
| IN51 | W -21.85 | W -23.16 | W -33.72 |
| PPJ-QJM-002-100CT | W -26.12 | W -14.77 | W -39.89 |
| V3207-BLUE | W -17.45 | W -18.32 | W -27.70 |
| Z80252 | W -25.04 | W -7.81 | W -18.37 |
| dev3-105-pcs | W -1.99 | W -1.98 | W -1.12 |

### Valid plans per case x mode (valid/total plans)

| case | mode | V1 | R3 |
|---|---|---|---|
| 228 | one_way | 9/9 | 5/5 |
| 228 | bundle_one_way | 9/9 | 5/5 |
| 228 | free_180 | 7/7 | 6/6 |
| 232161 | one_way | 10/10 | 5/5 |
| 232161 | bundle_one_way | 9/9 | 6/6 |
| 232161 | free_180 | 9/9 | 6/6 |
| 282626 | one_way | 8/8 | 7/7 |
| 282626 | bundle_one_way | 8/8 | 7/7 |
| 282626 | free_180 | 9/9 | 9/9 |
| 44720 | one_way | 9/9 | 5/5 |
| 44720 | bundle_one_way | 10/10 | 9/9 |
| 44720 | free_180 | 10/10 | 5/5 |
| 54304 | one_way | 9/9 | 7/7 |
| 54304 | bundle_one_way | 10/10 | 6/6 |
| 54304 | free_180 | 9/9 | 8/8 |
| 9968 | one_way | 5/5 | 6/6 |
| 9968 | bundle_one_way | 6/6 | 8/8 |
| 9968 | free_180 | 6/6 | 8/8 |
| IN51 | one_way | 10/10 | 7/7 |
| IN51 | bundle_one_way | 10/10 | 5/5 |
| IN51 | free_180 | 6/6 | 7/7 |
| PPJ-QJM-002-100CT | one_way | 10/10 | 5/5 |
| PPJ-QJM-002-100CT | bundle_one_way | 8/8 | 5/5 |
| PPJ-QJM-002-100CT | free_180 | 7/7 | 6/6 |
| V3207-BLUE | one_way | 6/6 | 8/8 |
| V3207-BLUE | bundle_one_way | 7/7 | 7/7 |
| V3207-BLUE | free_180 | 6/6 | 8/8 |
| Z80252 | one_way | 9/9 | 5/5 |
| Z80252 | bundle_one_way | 10/10 | 7/7 |
| Z80252 | free_180 | 6/6 | 8/8 |
| dev3-105-pcs | one_way | 6/6 | 5/5 |
| dev3-105-pcs | bundle_one_way | 8/8 | 6/6 |
| dev3-105-pcs | free_180 | 7/7 | 8/8 |

### Time per phase (s, summed over the runs whose REPORT.json has the key; `-` = key absent on that side)

| phase | V1 s | R3 s | delta s | runs V1 | runs R3 |
|---|---|---|---|---|---|
| init_s | - | 0.1 | - | 0 | 33 |
| plan_s | 31.1 | 45.5 | +14.5 | 33 | 33 |
| scout_s | - | 217.8 | - | 0 | 33 |
| feedback_s | 150.4 | 25.7 | -124.7 | 31 | 33 |
| polish_s | - | 274.9 | - | 0 | 33 |
| post_milp_s | - | 0.3 | - | 0 | 33 |
| slp_s | 29.7 | 14.8 | -14.8 | 17 | 33 |
| check_s | 22.7 | 21.9 | -0.8 | 33 | 33 |
| write_s | - | 2.2 | - | 0 | 33 |
| total_s | 594.0 | 606.1 | +12.1 | 33 | 33 |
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

R3: 5 case(s):

| case | stricter | freer | eta stricter % | eta freer % | gap pp | extra fabric m |
|---|---|---|---|---|---|---|
| 44720 | one_way | bundle_one_way | 85.36 | 82.88 | -2.48 | +21.14 |
| 44720 | one_way | free_180 | 85.36 | 85.05 | -0.31 | +2.58 |
| dev3-105-pcs | one_way | bundle_one_way | 93.40 | 93.36 | -0.04 | +0.02 |
| dev3-105-pcs | bundle_one_way | free_180 | 93.36 | 91.43 | -1.94 | +0.85 |
| dev3-105-pcs | one_way | free_180 | 93.40 | 91.43 | -1.97 | +0.87 |

### Focus cases (9968, 228, V3207-BLUE)

| case | mode | eta V1 % | eta R3 % | delta pp | fabric V1 m | fabric R3 m | dF m | W/T/L | proc s V1 | proc s R3 | plans V1 | plans R3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | 74.57 | 75.99 | +1.42 | 804.12 | 789.10 | -15.01 | W | 19.1 | 17.9 | 9/9 | 5/5 |
| 228 | bundle_one_way | 76.41 | 79.66 | +3.24 | 784.73 | 752.79 | -31.94 | W | 17.8 | 18.4 | 9/9 | 5/5 |
| 228 | free_180 | 78.30 | 83.11 | +4.80 | 765.79 | 721.54 | -44.25 | W | 19.2 | 19.0 | 7/7 | 6/6 |
| 9968 | one_way | 72.72 | 74.26 | +1.54 | 898.61 | 880.02 | -18.59 | W | 18.7 | 18.0 | 5/5 | 6/6 |
| 9968 | bundle_one_way | 76.01 | 79.35 | +3.34 | 859.74 | 823.51 | -36.24 | W | 18.8 | 17.9 | 6/6 | 8/8 |
| 9968 | free_180 | 78.75 | 81.22 | +2.47 | 829.88 | 804.61 | -25.27 | W | 18.7 | 18.1 | 6/6 | 8/8 |
| V3207-BLUE | one_way | 74.94 | 76.61 | +1.67 | 801.25 | 783.80 | -17.45 | W | 18.6 | 18.4 | 6/6 | 8/8 |
| V3207-BLUE | bundle_one_way | 78.18 | 80.10 | +1.91 | 768.03 | 749.71 | -18.32 | W | 18.7 | 18.3 | 7/7 | 7/7 |
| V3207-BLUE | free_180 | 78.83 | 81.81 | +2.97 | 761.71 | 734.02 | -27.70 | W | 17.6 | 18.2 | 6/6 | 8/8 |
