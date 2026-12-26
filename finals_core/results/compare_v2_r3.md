## V2 vs R3

V2: tag `demo_fast_v2` / demo_fast / base, git 5c968d3c. R3: tag `demo_fast_r3` / demo_fast / base, git fc1ab7ff. Delta = R3 - V2; fabric saved = V2 - R3; W/T/L on total fabric, tie = |dF| <= 10 mm; a valid run beats an invalid one.

### eta_all, fabric, W/T/L, time and invalid runs per mode

| scope | valid V2 | valid R3 | invalid V2 | invalid R3 | eta_all V2 % | eta_all R3 % | delta pp | shared | delta pp (shared) | fabric saved m | W | T | L | proc s V2 | proc s R3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| one_way | 11 | 11 | 0 | 0 | 79.71 | 81.32 | +1.61 | 11 | +1.61 | +151.2 | 10 | 1 | 0 | 196.6 | 201.4 |
| bundle_one_way | 11 | 11 | 0 | 0 | 81.79 | 83.32 | +1.53 | 11 | +1.53 | +136.8 | 9 | 1 | 1 | 196.2 | 203.2 |
| free_180 | 11 | 11 | 0 | 0 | 82.64 | 84.87 | +2.22 | 11 | +2.22 | +192.7 | 10 | 0 | 1 | 193.4 | 201.4 |
| ALL | 33 | 33 | 0 | 0 | 81.36 | 83.14 | +1.78 | 33 | +1.78 | +480.7 | 29 | 2 | 2 | 586.2 | 606.1 |

Worst regression: `44720` / bundle_one_way: +17.12 m fabric, -2.00 pp eta.

### W/T/L per case x mode (W/T/L, dF m = R3 - V2; negative dF = less fabric)

| case | one_way | bundle_one_way | free_180 |
|---|---|---|---|
| 228 | W -8.04 | W -22.00 | W -32.50 |
| 232161 | W -22.08 | W -29.02 | W -22.13 |
| 282626 | W -13.48 | W -20.90 | W -20.75 |
| 44720 | W -11.09 | L +17.12 | L +0.54 |
| 54304 | W -24.89 | W -26.78 | W -25.32 |
| 9968 | W -17.09 | W -11.30 | W -14.05 |
| IN51 | W -16.60 | W -3.73 | W -20.34 |
| PPJ-QJM-002-100CT | W -16.14 | W -3.77 | W -31.92 |
| V3207-BLUE | W -2.85 | W -29.13 | W -17.21 |
| Z80252 | W -18.98 | W -7.30 | W -8.97 |
| dev3-105-pcs | T +0.00 | T +0.01 | W -0.01 |

### Valid plans per case x mode (valid/total plans)

| case | mode | V2 | R3 |
|---|---|---|---|
| 228 | one_way | 9/9 | 5/5 |
| 228 | bundle_one_way | 6/6 | 5/5 |
| 228 | free_180 | 7/7 | 6/6 |
| 232161 | one_way | 9/9 | 5/5 |
| 232161 | bundle_one_way | 10/10 | 6/6 |
| 232161 | free_180 | 10/10 | 6/6 |
| 282626 | one_way | 11/11 | 7/7 |
| 282626 | bundle_one_way | 12/12 | 7/7 |
| 282626 | free_180 | 11/11 | 9/9 |
| 44720 | one_way | 10/10 | 5/5 |
| 44720 | bundle_one_way | 12/12 | 9/9 |
| 44720 | free_180 | 10/10 | 5/5 |
| 54304 | one_way | 10/10 | 7/7 |
| 54304 | bundle_one_way | 8/8 | 6/6 |
| 54304 | free_180 | 10/10 | 8/8 |
| 9968 | one_way | 9/9 | 6/6 |
| 9968 | bundle_one_way | 7/7 | 8/8 |
| 9968 | free_180 | 8/8 | 8/8 |
| IN51 | one_way | 9/9 | 7/7 |
| IN51 | bundle_one_way | 7/7 | 5/5 |
| IN51 | free_180 | 10/10 | 7/7 |
| PPJ-QJM-002-100CT | one_way | 8/8 | 5/5 |
| PPJ-QJM-002-100CT | bundle_one_way | 10/10 | 5/5 |
| PPJ-QJM-002-100CT | free_180 | 8/8 | 6/6 |
| V3207-BLUE | one_way | 12/12 | 8/8 |
| V3207-BLUE | bundle_one_way | 8/8 | 7/7 |
| V3207-BLUE | free_180 | 10/10 | 8/8 |
| Z80252 | one_way | 10/10 | 5/5 |
| Z80252 | bundle_one_way | 7/7 | 7/7 |
| Z80252 | free_180 | 10/10 | 8/8 |
| dev3-105-pcs | one_way | 6/6 | 5/5 |
| dev3-105-pcs | bundle_one_way | 6/6 | 6/6 |
| dev3-105-pcs | free_180 | 8/8 | 8/8 |

### Time per phase (s, summed over the runs whose REPORT.json has the key; `-` = key absent on that side)

| phase | V2 s | R3 s | delta s | runs V2 | runs R3 |
|---|---|---|---|---|---|
| init_s | 0.1 | 0.1 | -0.0 | 33 | 33 |
| plan_s | 45.4 | 45.5 | +0.1 | 33 | 33 |
| scout_s | 275.7 | 217.8 | -57.8 | 33 | 33 |
| feedback_s | 27.5 | 25.7 | -1.8 | 33 | 33 |
| polish_s | 111.8 | 274.9 | +163.1 | 33 | 33 |
| post_milp_s | 0.3 | 0.3 | +0.0 | 33 | 33 |
| slp_s | 90.9 | 14.8 | -76.1 | 33 | 33 |
| check_s | 27.9 | 21.9 | -5.9 | 33 | 33 |
| write_s | 2.5 | 2.2 | -0.3 | 33 | 33 |
| total_s | 586.2 | 606.1 | +19.9 | 33 | 33 |

### A freer mode LOWER than a stricter one (both valid)

V2: 5 case(s):

| case | stricter | freer | eta stricter % | eta freer % | gap pp | extra fabric m |
|---|---|---|---|---|---|---|
| IN51 | bundle_one_way | free_180 | 85.36 | 85.00 | -0.36 | +2.97 |
| PPJ-QJM-002-100CT | bundle_one_way | free_180 | 83.23 | 82.02 | -1.21 | +10.59 |
| dev3-105-pcs | one_way | bundle_one_way | 93.40 | 93.38 | -0.02 | +0.01 |
| dev3-105-pcs | bundle_one_way | free_180 | 93.38 | 91.40 | -1.98 | +0.87 |
| dev3-105-pcs | one_way | free_180 | 93.40 | 91.40 | -2.00 | +0.88 |

R3: 5 case(s):

| case | stricter | freer | eta stricter % | eta freer % | gap pp | extra fabric m |
|---|---|---|---|---|---|---|
| 44720 | one_way | bundle_one_way | 85.36 | 82.88 | -2.48 | +21.14 |
| 44720 | one_way | free_180 | 85.36 | 85.05 | -0.31 | +2.58 |
| dev3-105-pcs | one_way | bundle_one_way | 93.40 | 93.36 | -0.04 | +0.02 |
| dev3-105-pcs | bundle_one_way | free_180 | 93.36 | 91.43 | -1.94 | +0.85 |
| dev3-105-pcs | one_way | free_180 | 93.40 | 91.43 | -1.97 | +0.87 |

### Focus cases (9968, 228, V3207-BLUE)

| case | mode | eta V2 % | eta R3 % | delta pp | fabric V2 m | fabric R3 m | dF m | W/T/L | proc s V2 | proc s R3 | plans V2 | plans R3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 228 | one_way | 75.22 | 75.99 | +0.77 | 797.14 | 789.10 | -8.04 | W | 17.2 | 17.9 | 9/9 | 5/5 |
| 228 | bundle_one_way | 77.39 | 79.66 | +2.26 | 774.79 | 752.79 | -22.00 | W | 18.3 | 18.4 | 6/6 | 5/5 |
| 228 | free_180 | 79.52 | 83.11 | +3.58 | 754.04 | 721.54 | -32.50 | W | 17.7 | 19.0 | 7/7 | 6/6 |
| 9968 | one_way | 72.84 | 74.26 | +1.41 | 897.11 | 880.02 | -17.09 | W | 18.1 | 18.0 | 9/9 | 6/6 |
| 9968 | bundle_one_way | 78.28 | 79.35 | +1.07 | 834.81 | 823.51 | -11.30 | W | 17.4 | 17.9 | 7/7 | 8/8 |
| 9968 | free_180 | 79.82 | 81.22 | +1.39 | 818.66 | 804.61 | -14.05 | W | 18.3 | 18.1 | 8/8 | 8/8 |
| V3207-BLUE | one_way | 76.33 | 76.61 | +0.28 | 786.65 | 783.80 | -2.85 | W | 17.9 | 18.4 | 12/12 | 8/8 |
| V3207-BLUE | bundle_one_way | 77.10 | 80.10 | +3.00 | 778.84 | 749.71 | -29.13 | W | 17.4 | 18.3 | 8/8 | 7/7 |
| V3207-BLUE | free_180 | 79.93 | 81.81 | +1.87 | 751.23 | 734.02 | -17.21 | W | 17.6 | 18.2 | 10/10 | 8/8 |
