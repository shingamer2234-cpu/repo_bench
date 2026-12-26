# Analysis of the V1 sweeps (R2-I)

Read-only analysis of commit `54755a01` (V1). Sources: `bench_demo_fast` (demo_fast, 20 s per case, unconstrained limits) and
`bench_demo_fast__stress` (max_plies 50, max_sets 6, max_table_len 8000): 11 cases x 3 modes x 2 sweeps = 66 runs, from each
`<case>__<mode>.report.json` (best-plan markers, all plans, `engine.layouts`, `timings`). No solver was run.
Reproduce the tables: `analyze.py` / `tables.py` (scratch scripts, not committed; they only read the report files).
PNGs of the dominant markers: `finals_core/results/png_v1/` (made with `python -m finals_core.tools.render`).

Definitions. `eta` of a run = fabric-weighted mean of its marker efficiencies. **Dominant** markers = the largest-fabric marker
plus every marker with >= 30 % of the fabric. **Remainder** = the others. **Low-ply** = a marker with < 20 plies.
"Nest" = one spyrrow layout of one ratio (`engine.layouts`, source `engine`, valid). eta_all values are recomputed from the
reports and match the sweep tables (80.67 / 81.42 %).

## 1. Summary

| | one_way | bundle_one_way | free_180 | all |
|---|---:|---:|---:|---:|
| V1 demo eta_all % | 79.30 | 80.97 | 81.77 | 80.67 |
| V1 stress eta_all % (max_sets 6) | 79.67 | 81.43 | 83.26 | 81.42 |
| stress - demo, pp | +0.37 | +0.46 | +1.49 | +0.75 |
| evidence ceiling: dominant markers lifted to the best V1 nest of the same case and mode, demo / stress (base without dev3: demo 79.25 / 80.92 / 81.73 / 80.62, stress 79.65 / 81.42 / 83.27 / 81.42) | 79.86 / 79.90 | 81.97 / 81.71 | 83.09 / 83.34 | 81.62 / 81.62 |
| dominant markers lifted to 83 % / 85 % in every mode (demo) | 82.42 / 83.70 | 83.11 / 84.32 | 83.38 / 84.49 | 82.97 / 84.17 |
| same, targets shifted by the observed mode gap (free 83/85, bundle 82.2/84.2, one_way 80.5/82.5) (demo) | 81.25 / 82.14 | 82.72 / 83.83 | 83.38 / 84.49 | 82.44 / 83.48 |

(The ceiling row excludes dev3-105-pcs, which has no headroom (88.98 %); the 83/85 % rows include it unchanged. The mode shift lowers the free-level targets by the V1 eta_all gap between the modes: 0.8 pp for bundle, 2.5 pp for one_way. Demo ceiling: +1.0 pp, stress ceiling: +0.2 pp.)

Main findings:

1. The loss is in the dominant markers, not in the remainder. Dominant markers carry 82 % of the fabric in demo (69 % in stress)
   and run at 72.7-89.0 %. Remainder markers cost only 74.8 m of 22 684 m (0.33 % of F, about 0.27 pp of eta_all).
2. A V1 nest of one marker takes about 2-4 s (13.5 real nests per run in 9-11.5 s of initial nesting with 3 in parallel, 20 s total), while
   SA-3 measured 82.4-82.8 % on 228 free_180 with 8-15 s. The best V1 nest of 228 free_180 is 81.4 %. That ~1.4 pp is the time effect.
3. Smaller sets-per-marker (stress) helped free_180 in 10 of 11 cases (+1.49 pp eta_all) but hurt dev3 (-6.4 to -8.4 pp: its best marker needs 9-10 sets).
4. The "freer mode is lower" cases are partly plan structure (leftover single-size markers), partly nest quality: bundle_one_way nests are
   worse than the plain one_way nest of the SAME ratio in 20 % of the compared ratio pairs, free_180 worse than bundle in 29 %, although
   one_way <= bundle <= free in feasible set.

## 2. Best plan per case x mode (demo)

Each marker: ratio, plies, length (m), efficiency, share of the run's fabric. Sorted by fabric.

| case | mode | eta % | markers (ratio, plies, L m, eff %, share %) |
|---|---|---:|---|
| 228 | one | 74.57 | S3-M3-L2-XL2 x65 9.84m 75.6% 80%; L4 x15 4.47m 70.1% 8%; M4 x12 3.96m 71.5% 6%; S4 x12 3.83m 70.0% 6%; S2-M2 x1 4.11m 67.0% 1% |
| 228 | bun | 76.41 | S3-M3-L2-XL2 x65 9.70m 76.7% 80%; L4 x13 4.18m 75.0% 7%; M7 x7 6.41m 77.3% 6%; S7 x7 6.17m 76.0% 5%; M1-L4 x1 6.16m 62.3% 1%; S1-L4 x1 5.93m 64.2% 1% |
| 228 | free | 78.30 | S3-M3-L2-XL2 x50 9.51m 78.2% 62%; S3-M3-L3-XL1 x25 9.35m 78.7% 31%; S2-M4-L3-XL1 x5 9.29m 79.6% 6%; S10 x1 10.11m 66.2% 1% |
| 232161 | one | 78.59 | S1-M2-L1-XL1 x192 2.91m 79.1% 73%; S10 x29 5.23m 77.8% 20%; L4 x18 2.53m 76.5% 6%; S3-L1 x1 2.92m 58.3% 0%; M1-XL3 x1 2.79m 73.3% 0% |
| 232161 | bun | 80.01 | S1-M2-L1-XL1 x190 2.88m 80.0% 73%; S4-L1 x70 2.64m 80.0% 25%; S3-M1-L1-XL1 x5 3.40m 78.9% 2% |
| 232161 | free | 80.41 | S1-M2-L1-XL1 x135 2.86m 80.6% 52%; S10 x29 5.11m 79.6% 20%; S3-M4-XL3 x20 5.70m 80.5% 15%; L5 x26 2.99m 80.8% 10%; M7 x5 3.81m 80.7% 3% |
| 282626 | one | 83.97 | S2-M2-L2-XL1 x65 7.85m 84.5% 71%; S3-M3-L1-XL2 x20 10.29m 82.7% 29% |
| 282626 | bun | 85.25 | S3-M3-L2-XL2 x46 11.14m 85.2% 73%; S2-M2-L2 x22 6.52m 85.4% 20%; S1-M1-L2-XL2 x6 6.96m 84.8% 6%; S2-M2-L2-XL1 x1 7.81m 85.0% 1% |
| 282626 | free | 84.74 | S3-M2-L2-XL1 x33 8.82m 85.2% 41%; S3-M3-L2-XL2 x25 11.17m 85.0% 39%; S1-M4-L3-XL2 x10 11.57m 83.5% 16%; S3-M4-L2-XL1 x2 11.00m 85.0% 3%; M1 x1 1.59m 58.2% 0% |
| 44720 | one | 83.82 | S2-M3-L2-XL1 x40 10.80m 84.1% 60%; S4-M2-L2-XL2 x20 13.58m 83.6% 38%; L5-XL5 x1 15.59m 79.2% 2% |
| 44720 | bun | 81.96 | S3-M3-L3-XL1 x35 13.73m 82.4% 65%; S4-M2-L2-XL2 x10 13.87m 81.9% 19%; S3-M1-XL6 x5 15.12m 79.2% 10%; M10 x3 13.45m 82.6% 5% |
| 44720 | free | 83.52 | S2-M3-L3-XL2 x39 13.68m 84.5% 74%; S9 x6 12.03m 78.3% 10%; S3-M3-L2-XL2 x3 13.60m 84.0% 6%; M10 x3 13.07m 85.1% 5%; S9-XL1 x1 14.15m 75.7% 2%; S9-M1 x1 13.90m 75.8% 2%; S1-M3-L2 x1 7.94m 85.0% 1% |
| 54304 | one | 81.92 | S3-M4-L2-XL1 x75 7.21m 82.0% 74%; S10 x10 6.90m 80.7% 9%; S1-XL9 x8 7.88m 82.4% 9%; L10 x6 7.57m 82.2% 6%; S4-L3-XL2 x1 6.79m 79.7% 1%; S3-L2-XL1 x1 4.45m 80.4% 1% |
| 54304 | bun | 80.82 | S10 x33 6.90m 80.7% 31%; M10 x29 7.26m 80.7% 28%; L10 x21 7.70m 80.8% 22%; XL10 x15 8.07m 81.8% 16%; M6-L4 x1 7.40m 81.2% 1%; S8-M1 x1 6.83m 73.8% 1%; S2-M3-L1 x1 4.49m 77.8% 1% |
| 54304 | free | 82.80 | S4-M3-L2-XL1 x85 7.11m 82.8% 84%; XL10 x6 7.82m 84.4% 6%; L10 x3 7.63m 81.6% 3%; M10 x3 7.15m 81.9% 3%; M2-L2-XL1 x5 3.77m 81.6% 3%; M5-L5 x1 7.32m 82.5% 1% |
| 9968 | one | 72.72 | S1-M1-L1-XL1 x140 4.09m 74.3% 64%; S1-M2-L2-XL1 x50 6.51m 69.9% 36% |
| 9968 | bun | 76.01 | S3-M2-L2-XL3 x52 10.04m 75.8% 61%; S1-M4-L4-XL1 x34 9.93m 76.3% 39% |
| 9968 | free | 78.75 | S1-M1-L1-XL1 x140 3.88m 78.3% 66%; S1-M2-L2-XL1 x50 5.72m 79.6% 34% |
| IN51 | one | 81.86 | S2-M2-L1-XL1 x70 7.67m 82.2% 73%; S2-M3-L3-XL2 x10 13.26m 81.5% 18%; S2-L7-XL1 x5 13.78m 79.9% 9% |
| IN51 | bun | 83.07 | S2-M2-L1-XL1 x49 7.58m 83.2% 51%; S3-M3-L2-XL2 x19 12.77m 83.2% 33%; S2-M3-L3-XL2 x4 13.00m 83.1% 7%; L9 x4 12.18m 83.3% 7%; S7-M3 x1 12.69m 76.7% 2% |
| IN51 | free | 83.43 | S3-M3-L2-XL2 x36 12.54m 84.7% 62%; S3-M3-L3-XL1 x19 12.87m 81.8% 34%; S2-M3-L3-XL2 x1 14.26m 75.8% 2%; S3-M2-L3-XL2 x1 14.01m 76.6% 2% |
| PPJ-QJM-002-100CT | one | 77.66 | S4-M1-L4-XL1 x49 7.87m 77.9% 50%; M3-XL2 x73 4.04m 78.3% 38%; S4-M2-L4 x11 8.18m 74.3% 12% |
| PPJ-QJM-002-100CT | bun | 81.98 | S2-M3-L3-XL2 x80 7.56m 82.4% 83%; S6-M3-XL1 x6 7.63m 78.3% 6%; S4-M2-XL4 x6 7.58m 81.8% 6%; S4-M4-XL1 x5 6.83m 79.4% 5% |
| PPJ-QJM-002-100CT | free | 81.14 | S3-M3-L2-XL2 x70 7.58m 81.5% 72%; S2-M3-L2-XL2 x15 6.96m 80.4% 14%; M3-L6-XL1 x9 7.83m 80.6% 10%; M2-L4-XL4 x4 8.09m 79.4% 4% |
| V3207-BLUE | one | 74.94 | S2-M3-L2-XL3 x84 7.30m 76.0% 77%; M1-L3 x20 3.19m 70.3% 8%; S3-M1-L4-XL2 x8 7.30m 75.6% 7%; L3-XL1 x12 3.40m 67.6% 5%; S1-L3 x8 3.14m 70.3% 3% |
| V3207-BLUE | bun | 78.18 | S1-M1-L2-XL1 x120 3.57m 77.7% 56%; S1-M2-L1-XL2 x80 4.25m 78.8% 44% |
| V3207-BLUE | free | 78.83 | S2-M2-L3-XL2 x80 6.29m 79.2% 66%; S1-M3-L2-XL3 x40 6.45m 78.2% 34% |
| Z80252 | one | 84.60 | S3-M3-L2-XL2 x78 5.79m 84.7% 64%; S3-M3-L3-XL1 x44 5.77m 84.5% 36%; S2-M2-L1 x2 2.82m 83.6% 1% |
| Z80252 | bun | 86.93 | S2-M2-L1-XL1 x185 3.34m 87.2% 89%; L10 x10 6.15m 85.1% 9%; L2-XL8 x1 6.86m 80.0% 1%; L3-XL7 x1 6.68m 81.6% 1% |
| Z80252 | free | 86.15 | S3-M3-L2-XL2 x78 5.69m 86.1% 64%; S3-M3-L3-XL1 x44 5.65m 86.3% 36%; S4-M4-L2 x1 5.87m 80.2% 1% |
| dev3-105-pcs | one | 88.98 | M10 x6 4.02m 88.9% 57%; M9 x5 3.61m 89.0% 43% |
| dev3-105-pcs | bun | 88.98 | M10 x6 4.02m 88.9% 57%; M9 x5 3.61m 89.0% 43% |
| dev3-105-pcs | free | 88.99 | M10 x6 4.02m 88.9% 57%; M9 x5 3.61m 89.0% 43% |

### Stress sweep (same table)

| case | mode | eta % | markers (ratio, plies, L m, eff %, share %) |
|---|---|---:|---|
| 228 | one | 74.31 | S1-M1-L1-XL1 x129 4.01m 75.6% 64%; M5 x22 4.88m 72.5% 13%; S6 x19 5.60m 71.7% 13%; L6 x10 6.57m 71.6% 8%; S2-M2-L1-XL1 x1 5.97m 73.9% 1%; M4 x1 3.95m 71.7% 0% |
| 228 | bun | 78.83 | S2-M2-L1-XL1 x120 5.55m 79.4% 88%; L4 x16 4.17m 75.2% 9%; S1-M2-L2-XL1 x2 5.81m 77.8% 2%; S3-M1-L1-XL1 x1 5.76m 75.9% 1%; L1-XL3 x1 5.48m 62.0% 1%; XL4 x1 4.84m 72.0% 1% |
| 228 | free | 81.13 | S2-M2-L1-XL1 x121 5.41m 81.5% 89%; L5 x11 4.98m 78.6% 7%; S1-M1-L2-XL1 x3 4.82m 79.2% 2%; L4-XL1 x2 5.19m 77.2% 1%; XL4 x1 4.65m 75.0% 1% |
| 232161 | one | 79.30 | S1-M2-L1-XL1 x188 2.88m 80.1% 72%; S5 x41 2.69m 75.8% 15%; S3-L3 x23 3.36m 79.4% 10%; S3-M1-L1-XL1 x7 3.44m 78.0% 3%; S2-M2-L1 x1 2.81m 77.4% 0% |
| 232161 | bun | 81.45 | S2-M2-L1-XL1 x190 3.32m 81.7% 86%; S5 x19 2.51m 81.2% 6%; L5 x14 3.09m 78.0% 6%; S2-M1-L1-XL1 x5 2.80m 81.2% 2% |
| 232161 | free | 81.18 | S1-M2-L1-XL1 x125 2.82m 81.8% 48%; S1-M3-L2 x45 3.33m 80.8% 20%; S3-L1-XL2 x35 3.39m 81.8% 16%; S5 x42 2.58m 79.0% 15%; L5 x3 2.94m 82.1% 1% |
| 282626 | one | 84.95 | S2-M2-L1-XL1 x92 6.62m 85.3% 86%; L6 x7 7.22m 82.1% 7%; S1-M1-L2-XL2 x6 7.01m 84.2% 6%; L4-XL1 x1 6.18m 81.1% 1% |
| 282626 | bun | 84.91 | S2-M1-L2-XL1 x75 6.73m 84.9% 71%; M5 x23 5.39m 85.8% 18%; S3-XL3 x10 6.93m 83.8% 10%; S5 x2 5.30m 82.4% 1% |
| 282626 | free | 85.40 | S2-M2-L1-XL1 x55 6.60m 85.5% 52%; S1-M2-L2-XL1 x25 6.76m 85.2% 24%; S2-M1-L1-XL1 x25 5.49m 85.9% 20%; S1-M1-L4 x5 6.92m 83.0% 5% |
| 44720 | one | 84.69 | S1-M1-L2-XL1 x62 6.79m 85.5% 59%; M5 x19 6.52m 85.2% 17%; S5 x19 6.35m 82.4% 17%; XL3 x7 4.77m 80.9% 5%; S2-M2-L1 x1 6.49m 84.8% 1%; S1-M1-XL2 x1 5.99m 79.0% 1% |
| 44720 | bun | 83.99 | S3-M1-L1 x50 6.44m 84.4% 45%; L3-XL2 x25 7.29m 84.0% 25%; M5 x22 6.67m 83.4% 20%; S1-XL4 x8 7.43m 83.4% 8%; S2-XL3 x1 7.34m 81.2% 1% |
| 44720 | free | 85.23 | S2-M2-L1 x73 6.45m 85.3% 67%; L2-XL3 x26 7.29m 85.4% 27%; S2-M2-XL1 x7 6.65m 84.3% 7% |
| 54304 | one | 82.23 | S2-M2-L1-XL1 x150 4.33m 82.4% 89%; L5 x13 3.83m 81.3% 7%; S5 x8 3.53m 78.9% 4% |
| 54304 | bun | 80.06 | M6 x50 4.43m 79.4% 30%; S5 x62 3.52m 79.2% 29%; L5 x43 3.85m 80.9% 22%; S1-XL5 x30 4.73m 81.6% 19% |
| 54304 | free | 84.59 | S2-M2-L1-XL1 x150 4.20m 84.9% 89%; L1 x65 0.76m 82.0% 7%; S5 x8 3.37m 82.6% 4% |
| 9968 | one | 73.77 | S1-M1-L1-XL1 x189 4.10m 74.3% 87%; L6 x8 6.72m 70.0% 6%; M5 x10 5.11m 71.4% 6%; S1-M1-L3-XL1 x1 6.91m 66.7% 1% |
| 9968 | bun | 76.19 | L6 x40 6.22m 75.7% 29%; M6 x40 5.85m 74.7% 27%; XL5 x38 5.59m 76.3% 25%; S6 x31 5.13m 79.0% 19%; S4 x1 3.53m 76.6% 0% |
| 9968 | free | 79.90 | S1-M2-L2-XL1 x96 5.67m 80.4% 67%; S2-M1-L1-XL2 x46 5.79m 79.0% 33%; S1-M1-L1-XL1 x2 3.81m 79.7% 1% |
| IN51 | one | 80.84 | S2-M3-L1 x40 7.55m 80.9% 40%; S1-M1-XL3 x25 6.96m 81.0% 23%; S1-M1-L3 x25 6.63m 80.8% 22%; S2-L1-XL1 x20 5.27m 80.6% 14% |
| IN51 | bun | 83.44 | S2-M2-L2 x65 7.43m 83.5% 67%; XL5 x19 7.35m 83.0% 19%; M5 x8 6.16m 83.4% 7%; S5 x8 5.67m 83.8% 6%; L5 x1 6.86m 82.2% 1% |
| IN51 | free | 86.58 | S2-M2-L1-XL1 x85 7.26m 86.8% 88%; L5 x9 6.65m 84.7% 9%; L1-XL4 x2 7.04m 85.3% 2%; L3-XL2 x1 6.84m 85.1% 1% |
| PPJ-QJM-002-100CT | one | 77.55 | S1-M2-L1-XL1 x145 3.97m 78.1% 75%; S3-L2-XL1 x25 4.79m 76.8% 16%; S1-L4-XL1 x10 5.14m 73.7% 7%; S2-L1-XL3 x5 5.04m 75.2% 3% |
| PPJ-QJM-002-100CT | bun | 80.71 | S2-L2-XL2 x97 4.59m 82.0% 60%; M5 x49 3.82m 79.8% 25%; S2-M3-L1 x11 4.38m 82.8% 6%; S1-M1-L4 x7 5.20m 71.8% 5%; S4-M1-L1 x4 4.91m 72.6% 3%; S1-M1-L3-XL1 x1 5.15m 73.1% 1% |
| PPJ-QJM-002-100CT | free | 81.50 | S1-M2-L1-XL1 x145 3.79m 81.9% 75%; S3-L2-XL1 x25 4.56m 80.6% 16%; S1-L3-XL2 x10 4.80m 79.5% 7%; S2-L3-XL1 x5 4.67m 80.0% 3% |
| V3207-BLUE | one | 75.85 | S1-M1-L2-XL2 x60 4.46m 75.7% 34%; S1-M2-L2-XL1 x60 4.36m 76.0% 33%; M2-L2-XL2 x40 4.47m 76.2% 23%; S4-M1-XL1 x20 4.19m 75.2% 11% |
| V3207-BLUE | bun | 78.35 | L5 x64 3.66m 77.6% 31%; XL5 x56 3.80m 78.7% 28%; M6 x46 4.08m 79.3% 24%; S5 x40 3.21m 78.3% 17%; M1 x4 0.89m 60.5% 0% |
| V3207-BLUE | free | 80.24 | S1-M2-L1-XL2 x140 4.17m 80.3% 78%; L4 x45 2.83m 80.2% 17%; S4 x15 2.51m 80.2% 5% |
| Z80252 | one | 85.22 | S2-M1-L2-XL1 x68 3.47m 85.0% 33%; S2-M1-L1-XL1 x80 2.85m 85.2% 32%; S1-M3-L1 x74 2.82m 85.4% 30%; XL4 x13 2.60m 85.4% 5% |
| Z80252 | bun | 87.56 | S2-M2-L1-XL1 x185 3.29m 88.4% 89%; L5-XL1 x15 3.97m 80.0% 9%; L6 x5 3.69m 85.2% 3% |
| Z80252 | free | 87.84 | S2-M2-L1-XL1 x185 3.31m 88.0% 89%; L5-XL1 x15 3.65m 86.9% 8%; L6 x5 3.73m 84.3% 3% |
| dev3-105-pcs | one | 82.58 | M6 x16 2.58m 83.0% 91%; M5 x1 2.30m 77.8% 5%; M4 x1 1.82m 78.5% 4% |
| dev3-105-pcs | bun | 82.53 | M6 x16 2.58m 83.0% 91%; M5 x1 2.30m 77.8% 5%; M4 x1 1.86m 76.8% 4% |
| dev3-105-pcs | free | 80.58 | M6 x16 2.65m 80.9% 91%; M5 x1 2.30m 77.8% 5%; M4 x1 1.84m 77.6% 4% |

## 3. Dominant marker vs remainder (demo)

`excess fabric rest` = sum over remainder markers of fabric x (1 - eff / dominant eff): the fabric that would be saved if the
remainder ran at the dominant efficiency. `low-ply` = the part from markers with < 20 plies.

| case | mode | eta % | n markers | dominant (n_sets, plies) | dom share % | dom eff % | rest share % | rest eff % | low-ply rest share % | excess fabric rest m | of which low-ply m |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 228 | one | 74.57 | 5 | 10s/65p | 80 | 75.6 | 20 | 70.4 | 20 | 11.4 | 11.4 |
| 228 | bun | 76.41 | 6 | 10s/65p | 80 | 76.7 | 20 | 75.0 | 20 | 3.4 | 3.4 |
| 228 | free | 78.30 | 4 | 10s/50p, 10s/25p | 93 | 78.4 | 7 | 77.2 | 7 | 0.9 | 0.9 |
| 232161 | one | 78.59 | 5 | 5s/192p | 73 | 79.1 | 27 | 77.1 | 7 | 5.1 | 2.5 |
| 232161 | bun | 80.01 | 3 | 5s/190p | 73 | 80.0 | 27 | 79.9 | 2 | 0.3 | 0.2 |
| 232161 | free | 80.41 | 5 | 5s/135p | 52 | 80.6 | 48 | 80.2 | 3 | 1.9 | -0.0 |
| 282626 | one | 83.97 | 2 | 7s/65p | 71 | 84.5 | 29 | 82.7 | 0 | 4.4 | 0.0 |
| 282626 | bun | 85.25 | 4 | 10s/46p | 73 | 85.2 | 27 | 85.2 | 7 | -0.0 | 0.3 |
| 282626 | free | 84.74 | 5 | 8s/33p, 10s/25p | 80 | 85.1 | 20 | 83.4 | 20 | 2.7 | 2.7 |
| 44720 | one | 83.82 | 3 | 8s/40p, 10s/20p | 98 | 83.9 | 2 | 79.2 | 2 | 0.9 | 0.9 |
| 44720 | bun | 81.96 | 4 | 10s/35p | 65 | 82.4 | 35 | 81.2 | 35 | 3.6 | 3.6 |
| 44720 | free | 83.52 | 7 | 10s/39p | 74 | 84.5 | 26 | 80.8 | 26 | 8.1 | 8.1 |
| 54304 | one | 81.92 | 6 | 10s/75p | 74 | 82.0 | 26 | 81.6 | 26 | 1.1 | 1.1 |
| 54304 | bun | 80.82 | 7 | 10s/33p | 31 | 80.7 | 69 | 80.9 | 19 | -1.3 | -1.0 |
| 54304 | free | 82.80 | 6 | 10s/85p | 84 | 82.8 | 16 | 82.8 | 16 | -0.0 | -0.0 |
| 9968 | one | 72.72 | 2 | 4s/140p, 6s/50p | 100 | 72.7 | 0 | - | 0 | 0.0 | 0.0 |
| 9968 | bun | 76.01 | 2 | 10s/52p, 10s/34p | 100 | 76.0 | 0 | - | 0 | 0.0 | 0.0 |
| 9968 | free | 78.75 | 2 | 4s/140p, 6s/50p | 100 | 78.7 | 0 | - | 0 | 0.0 | 0.0 |
| IN51 | one | 81.86 | 3 | 6s/70p | 73 | 82.2 | 27 | 80.9 | 27 | 3.1 | 3.1 |
| IN51 | bun | 83.07 | 5 | 6s/49p, 10s/19p | 84 | 83.2 | 16 | 82.5 | 16 | 1.0 | 1.0 |
| IN51 | free | 83.43 | 4 | 10s/36p, 10s/19p | 96 | 83.7 | 4 | 76.2 | 4 | 2.5 | 2.5 |
| PPJ-QJM-002-100CT | one | 77.66 | 3 | 10s/49p, 5s/73p | 88 | 78.1 | 12 | 74.3 | 12 | 4.3 | 4.3 |
| PPJ-QJM-002-100CT | bun | 81.98 | 4 | 10s/80p | 83 | 82.4 | 17 | 79.9 | 17 | 3.9 | 3.9 |
| PPJ-QJM-002-100CT | free | 81.14 | 4 | 10s/70p | 72 | 81.5 | 28 | 80.3 | 28 | 2.9 | 2.9 |
| V3207-BLUE | one | 74.94 | 5 | 10s/84p | 77 | 76.0 | 23 | 71.4 | 16 | 11.6 | 6.8 |
| V3207-BLUE | bun | 78.18 | 2 | 5s/120p, 6s/80p | 100 | 78.2 | 0 | - | 0 | 0.0 | 0.0 |
| V3207-BLUE | free | 78.83 | 2 | 9s/80p, 9s/40p | 100 | 78.8 | 0 | - | 0 | 0.0 | 0.0 |
| Z80252 | one | 84.60 | 3 | 10s/78p, 10s/44p | 99 | 84.6 | 1 | 83.6 | 1 | 0.1 | 0.1 |
| Z80252 | bun | 86.93 | 4 | 6s/185p | 89 | 87.2 | 11 | 84.4 | 11 | 2.5 | 2.5 |
| Z80252 | free | 86.15 | 3 | 10s/78p, 10s/44p | 99 | 86.2 | 1 | 80.2 | 1 | 0.4 | 0.4 |
| dev3-105-pcs | one | 88.98 | 2 | 10s/6p, 9s/5p | 100 | 89.0 | 0 | - | 0 | 0.0 | 0.0 |
| dev3-105-pcs | bun | 88.98 | 2 | 10s/6p, 9s/5p | 100 | 89.0 | 0 | - | 0 | 0.0 | 0.0 |
| dev3-105-pcs | free | 88.99 | 2 | 10s/6p, 9s/5p | 100 | 89.0 | 0 | - | 0 | 0.0 | 0.0 |

totals demo: F 22684 m, remainder fabric 3994 m (17.6 %), low-ply (<20) remainder fabric 2533 m (11.2 %), excess vs dominant eff 74.8 m (0.33 % of F), low-ply part 61.6 m

Stress totals (same computation): see the last line of the table below.

totals stress: F 22473 m, remainder fabric 6958 m (31.0 %), low-ply (<20) remainder fabric 2164 m (9.6 %), excess vs dominant eff 73.8 m (0.33 % of F), low-ply part 67.7 m

Fabric lost in low-ply remainder markers: 2 533 m of fabric (11.2 %) are in markers with < 20 plies in demo, but the excess over the
dominant efficiency is only 61.6 m (0.27 % of F). Per run the low-ply penalty on eta (share x efficiency gap to the big markers) is 0.14-0.28 pp on
average (demo) and 0.11-0.28 pp (stress), 1.31 pp at worst. The remainder is a small, real loss. Extra: if the remainder of the plan with the best
dominant marker had the dominant's efficiency (best of every run's plans):

potential if the remainder (non-dominant) markers of the best-dominant plan had the dominant's efficiency (any plan of the run)

| sweep | mode | eta_all now | eta_all repaired | gain pp |
| demo | one | 79.30 | 79.90 | +0.60 |
| demo | bun | 80.97 | 81.25 | +0.29 |
| demo | free | 81.77 | 82.56 | +0.79 |
| stress | one | 79.67 | 80.17 | +0.51 |
| stress | bun | 81.43 | 81.88 | +0.45 |
| stress | free | 83.26 | 83.55 | +0.30 |

## 4. Potential of the dominant markers

`pot @T` = eta of the run if every dominant marker with eff < T reached T (fabric x eff / T), nothing else changed. Demo sweep.

| case | mode | eta % | pot @83 | pot @85 | gain @84 pp | dominant eff % |
|---|---|---:|---:|---:|---:|---:|
| 228 | one | 74.57 | 80.22 | 81.72 | +6.40 | 75.6 |
| 228 | bun | 76.41 | 81.33 | 82.87 | +5.69 | 76.7 |
| 228 | free | 78.30 | 82.55 | 84.38 | +5.16 | 78.4 |
| 232161 | one | 78.59 | 81.38 | 82.79 | +3.50 | 79.1 |
| 232161 | bun | 80.01 | 82.15 | 83.57 | +2.86 | 80.0 |
| 232161 | free | 80.41 | 81.63 | 82.62 | +1.71 | 80.6 |
| 282626 | one | 83.97 | 83.97 | 84.33 | +0.00 | 84.5 |
| 282626 | bun | 85.25 | 85.25 | 85.25 | +0.00 | 85.2 |
| 282626 | free | 84.74 | 84.74 | 84.76 | +0.00 | 85.1 |
| 44720 | one | 83.82 | 83.82 | 84.87 | +0.14 | 83.9 |
| 44720 | bun | 81.96 | 82.37 | 83.66 | +1.06 | 82.4 |
| 44720 | free | 83.52 | 83.52 | 83.91 | +0.00 | 84.5 |
| 54304 | one | 81.92 | 82.63 | 84.09 | +1.44 | 82.0 |
| 54304 | bun | 80.82 | 81.52 | 82.11 | +0.99 | 80.7 |
| 54304 | free | 82.80 | 82.97 | 84.63 | +1.01 | 82.8 |
| 9968 | one | 72.72 | 83.00 | 85.00 | +11.28 | 72.7 |
| 9968 | bun | 76.01 | 83.00 | 85.00 | +7.99 | 76.0 |
| 9968 | free | 78.75 | 83.00 | 85.00 | +5.25 | 78.7 |
| IN51 | one | 81.86 | 82.43 | 83.86 | +1.29 | 82.2 |
| IN51 | bun | 83.07 | 83.07 | 84.60 | +0.69 | 83.2 |
| IN51 | free | 83.43 | 83.82 | 84.65 | +0.73 | 83.7 |
| PPJ-QJM-002-100CT | one | 77.66 | 81.93 | 83.66 | +5.14 | 78.1 |
| PPJ-QJM-002-100CT | bun | 81.98 | 82.46 | 84.10 | +1.30 | 82.4 |
| PPJ-QJM-002-100CT | free | 81.14 | 82.23 | 83.64 | +1.80 | 81.5 |
| V3207-BLUE | one | 74.94 | 80.08 | 81.52 | +5.86 | 76.0 |
| V3207-BLUE | bun | 78.18 | 83.00 | 85.00 | +5.82 | 78.2 |
| V3207-BLUE | free | 78.83 | 83.00 | 85.00 | +5.17 | 78.8 |
| Z80252 | one | 84.60 | 84.60 | 84.99 | +0.00 | 84.6 |
| Z80252 | bun | 86.93 | 86.93 | 86.93 | +0.00 | 87.2 |
| Z80252 | free | 86.15 | 86.15 | 86.15 | +0.00 | 86.2 |
| dev3-105-pcs | one | 88.98 | 88.98 | 88.98 | +0.00 | 89.0 |
| dev3-105-pcs | bun | 88.98 | 88.98 | 88.98 | +0.00 | 89.0 |
| dev3-105-pcs | free | 88.99 | 88.99 | 88.99 | +0.00 | 89.0 |

Per mode (T = 83 / 85 flat, then T shifted by the mode gap), demo and stress:

demo sweep:

| mode | eta_all now % | dominant fabric share % | @83 all modes | @85 all modes | shifted: free 83, bundle 82.2, one_way 80.5 | shifted: free 85, bundle 84.2, one_way 82.5 |
|---|---:|---:|---:|---:|---:|---:|
| one | 79.30 | 84 | 82.42 | 83.70 | 81.25 | 82.14 |
| bun | 80.97 | 78 | 83.11 | 84.32 | 82.72 | 83.83 |
| free | 81.77 | 85 | 83.38 | 84.49 | 83.38 | 84.49 |

ALL now 80.67  mode-shifted 83: 82.44  85: 83.48
ALL all-modes same T: 83: 82.97  85: 84.17

stress sweep:

| mode | eta_all now % | dominant fabric share % | @83 all modes | @85 all modes | shifted: free 83, bundle 82.2, one_way 80.5 | shifted: free 85, bundle 84.2, one_way 82.5 |
|---|---:|---:|---:|---:|---:|---:|
| one | 79.67 | 71 | 82.18 | 83.15 | 81.14 | 81.94 |
| bun | 81.43 | 59 | 82.41 | 83.17 | 82.16 | 82.84 |
| free | 83.26 | 78 | 84.10 | 84.90 | 84.10 | 84.90 |

ALL now 81.42  mode-shifted 83: 82.45  85: 83.21
ALL all-modes same T: 83: 82.89  85: 83.73

Two cautions on the 83-85 % target. (a) It is measured on 228 free_180 (4-8 sets, 8-15 s). V1 never produced such a nest on 9968, V3207-BLUE
(best nest seen: 80.2 and 80.1 %) or 228 (81.4 %), so for those cases the target is unproven; the "evidence ceiling" column below is the
safe number. (b) Cases already above T do not move (282626, Z80252, dev3, 44720 free/one_way), so the potential sits in 228 (+5), 9968 (+5 to +11),
V3207 (+5), 232161 (+2 to +3.5) and PPJ one_way (+5).

evidence-based ceiling: dominant markers lifted to the best engine nest (>= 4 sets, both sweeps) seen for the same case and mode

| case | mode | eta demo | eta stress | best nest eta seen | demo dominant eff | pot eta demo | pot eta stress |
|---|---|---:|---:|---:|---:|---:|---:|
| 228 | one | 74.57 | 74.31 | 75.6 | 75.6 | 74.57 | 74.35 |
| 228 | bun | 76.41 | 78.83 | 79.2 | 76.7 | 78.38 | 78.83 |
| 228 | free | 78.30 | 81.13 | 81.4 | 78.4 | 81.06 | 81.13 |
| 232161 | one | 78.59 | 79.30 | 79.3 | 79.1 | 78.76 | 79.30 |
| 232161 | bun | 80.01 | 81.45 | 81.5 | 80.0 | 81.06 | 81.45 |
| 232161 | free | 80.41 | 81.18 | 81.4 | 80.6 | 80.79 | 81.18 |
| 282626 | one | 83.97 | 84.95 | 85.2 | 84.5 | 84.44 | 84.95 |
| 282626 | bun | 85.25 | 84.91 | 85.6 | 85.2 | 85.48 | 85.39 |
| 282626 | free | 84.74 | 85.40 | 85.9 | 85.1 | 85.37 | 85.57 |
| 44720 | one | 83.82 | 84.69 | 85.4 | 83.9 | 85.31 | 84.69 |
| 44720 | bun | 81.96 | 83.99 | 84.4 | 82.4 | 83.26 | 83.99 |
| 44720 | free | 83.52 | 85.23 | 85.3 | 84.5 | 84.15 | 85.28 |
| 54304 | one | 81.92 | 82.23 | 84.3 | 82.0 | 83.58 | 83.87 |
| 54304 | bun | 80.82 | 80.06 | 81.8 | 80.7 | 81.16 | 80.78 |
| 54304 | free | 82.80 | 84.59 | 84.8 | 82.8 | 84.49 | 84.59 |
| 9968 | one | 72.72 | 73.77 | 74.1 | 72.7 | 74.24 | 73.77 |
| 9968 | bun | 76.01 | 76.19 | 78.8 | 76.0 | 78.80 | 77.08 |
| 9968 | free | 78.75 | 79.90 | 80.2 | 78.7 | 80.24 | 80.32 |
| IN51 | one | 81.86 | 80.84 | 82.2 | 82.2 | 81.86 | 81.38 |
| IN51 | bun | 83.07 | 83.44 | 83.6 | 83.2 | 83.40 | 83.46 |
| IN51 | free | 83.43 | 86.58 | 86.6 | 83.7 | 86.16 | 86.58 |
| PPJ-QJM-002-100CT | one | 77.66 | 77.55 | 78.1 | 78.1 | 77.76 | 77.55 |
| PPJ-QJM-002-100CT | bun | 81.98 | 80.71 | 82.3 | 82.4 | 81.98 | 80.85 |
| PPJ-QJM-002-100CT | free | 81.14 | 81.50 | 81.8 | 81.5 | 81.41 | 81.50 |
| V3207-BLUE | one | 74.94 | 75.85 | 76.2 | 76.0 | 75.03 | 76.07 |
| V3207-BLUE | bun | 78.18 | 78.35 | 79.2 | 78.2 | 79.24 | 78.86 |
| V3207-BLUE | free | 78.83 | 80.24 | 80.1 | 78.8 | 80.11 | 80.24 |
| Z80252 | one | 84.60 | 85.22 | 85.4 | 84.6 | 85.40 | 85.42 |
| Z80252 | bun | 86.93 | 87.56 | 88.3 | 87.2 | 87.91 | 87.56 |
| Z80252 | free | 86.15 | 87.84 | 88.0 | 86.2 | 87.89 | 87.84 |

ceiling demo one_way: now 79.25 -> 79.86
ceiling demo bundle_one_way: now 80.92 -> 81.97
ceiling demo free_180: now 81.73 -> 83.09
ceiling demo ALL: now 80.62 -> 81.62
ceiling stress one_way: now 79.65 -> 79.90
ceiling stress bundle_one_way: now 81.42 -> 81.71
ceiling stress free_180: now 83.27 -> 83.34
ceiling stress ALL: now 81.42 -> 81.62

## 5. Why a freer mode got a LOWER result

Mode inclusion: every one_way layout is valid in bundle_one_way and in free_180; every bundle layout is valid in free_180. So a freer mode can lose
only through (1) plan structure (which ratios and how many markers), or (2) a worse nest of the same ratio in the same time. For (2) we have the
same ratio nested in several modes: free - bundle = +1.12 pp on average (n = 120 ratio/sweep pairs, sd 2.37, free lower in 29 %), bundle - one_way = +1.91 pp (sd 2.52, bundle
lower in 20 %), free - one_way = +3.03 pp. The same ratio and mode nested in demo and in stress differs by sd 0.91 pp (n = 69, max 4.5), so a
repeatable gap of 1.5 pp or more is real, 0.3-0.5 pp is noise.

Decomposition of the demo gaps: eta = eff of the markers with >= 20 plies - low-ply penalty (share of low-ply fabric x efficiency gap). Both difference columns are A minus B (positive = the higher run is better in that part); the last columns give the main marker of each run.

| case | A (higher) | B (lower) | d eta | d eff of plies>=20 markers | d low-ply penalty | A: K of main marker, plies | B: K, plies | A / B markers |
|---|---|---|---:|---:|---:|---|---|---|
| 282626 | bun 85.25 | free 84.74 | +0.51 | +0.22 | +0.28 | 10, 46 | 8, 33 | 4 / 5 |
| 44720 | one 83.82 | free 83.52 | +0.30 | -0.54 | +0.84 | 8, 40 | 10, 39 | 3 / 7 |
| 44720 | free 83.52 | bun 81.96 | +1.56 | +2.10 | -0.54 | 10, 39 | 10, 35 | 7 / 4 |
| 44720 | one 83.82 | bun 81.96 | +1.86 | +1.56 | +0.30 | 8, 40 | 10, 35 | 3 / 4 |
| PPJ-QJM-002-100CT | bun 81.98 | free 81.14 | +0.84 | +0.95 | -0.11 | 10, 80 | 10, 70 | 4 / 4 |
| Z80252 | bun 86.93 | free 86.15 | +0.78 | +1.04 | -0.26 | 6, 185 | 10, 78 | 4 / 3 |
| 54304 | one 81.92 | bun 80.82 | +1.09 | +1.31 | -0.22 | 10, 75 | 10, 33 | 6 / 7 |
| 54304 | free 82.80 | bun 80.82 | +1.97 | +2.07 | -0.10 | 10, 85 | 10, 33 | 6 / 7 |

all 33 runs: share of fabric in markers with < 20 plies and their penalty (pp of eta)
demo one mean low-ply fabric share 19.1 %, mean penalty 0.26 pp, max penalty 1.08 pp
demo bun mean low-ply fabric share 23.6 %, mean penalty 0.14 pp, max penalty 0.44 pp
demo free mean low-ply fabric share 21.7 %, mean penalty 0.28 pp, max penalty 1.31 pp
stress one mean low-ply fabric share 19.9 %, mean penalty 0.28 pp, max penalty 0.86 pp
stress bun mean low-ply fabric share 18.9 %, mean penalty 0.25 pp, max penalty 0.81 pp
stress free mean low-ply fabric share 15.1 %, mean penalty 0.11 pp, max penalty 0.36 pp

| case, gap | what the data say | verdict |
|---|---|---|
| 282626 bundle 85.25 > free 84.74 (+0.51) | The main ratio S3-M3-L2-XL2 nests at 85.2 (bundle) and 85.0 (free): equal. The free plan (min_markers+fb1) has 5 markers, three of them tiny (10, 2 and 1 plies; M1x1 at 58.2 %); the bundle plan has 4 markers with a 22-ply S2-M2-L2 at 85.4. 0.28 pp from the small markers, 0.22 pp from the big ones. Stress: free 85.40 > bundle 84.91. | plan structure + noise |
| 44720 one_way 83.82 > free 83.52 (+0.30) | The free big markers are better (+0.54 pp), but the free plan has 7 markers: S9x6 (78.3 %), 1-ply S9-XL1 (75.7 %), 1-ply S9-M1 (75.8 %), M10x3. Low-ply penalty 0.84 pp. Stress: free 85.23 > one_way 84.69. | plan structure (leftover single-size S9 markers) |
| 44720 one_way 83.82 > bundle 81.96 (+1.86) and free > bundle (+1.56) | Same ratio, same time: S3-M3-L2-XL2 one_way 82.6, bundle 76.2, free 84.0; S3-M3-L3-XL1 one_way 83.8, bundle 82.4. The bundle split of the nest is worse than plain one_way. Same in stress (bundle 83.99 < one_way 84.69; L5 bundle 80.4 vs free 82.0). | nest quality of the bundle split, repeatable |
| PPJ bundle 81.98 > free 81.14 (+0.84) | Free nests lose to bundle at the same ratio in most pairs, in both sweeps: M3-XL2 78.0 vs 81.0, XL5 79.8 vs 81.3, S2-M3-L3-XL2 79.7 vs 82.3, M10 78.1 vs 80.4, S2-M3-L2-XL2 80.2 vs 81.5 (bundle better by 1.3-3.0 pp). The 0/180 freedom does not pay for these pieces, and the bigger search space converges slower in 2-4 s. Stress: free 81.50 > bundle 80.71 (the bundle plan had 6 markers, 40 % of the fabric outside the dominant one). | nest quality (search cost of free), mostly repeatable |
| Z80252 bundle 86.93 > free 86.15 (+0.78) | Bundle's plan uses S2-M2-L1-XL1 (6 sets, 185 plies), nested 87.2 in bundle and 85.9 in free (demo) but 88.0 in free (stress). Free's plan chose 10-set ratios (86.1-86.3). Stress: free 87.84 > bundle 87.56. | noise in one nest + plan choice by the surrogate |
| 54304 one_way 81.92 > bundle 80.82 (+1.09) | Bundle's best plan is four single-size 10-set markers (S10x33, M10x29, L10x21, XL10x15, each 80.7-81.8 %), because its mixed nests are poor: S4-M3-L2-XL1 bundle 78.6 vs one_way 80.9 (free 82.8), S1-M2-L1-XL1 78.0 vs 80.3. Stress: bundle 80.06 vs one_way 82.23 (same pattern). | nest quality of the bundle split, repeatable; the plan then falls back to single-size markers |

Result: two of the six are plan structure (low-ply leftover markers), two are repeatable nest-quality losses of the bundle split against plain one_way
(44720, 54304), one is a repeatable cost of the free search (PPJ), one is noise (Z80252). The nest-quality cases show up as a 1-2 pp loss of the dominant marker, the
structure cases as 0.3-0.8 pp from remainder markers.

Adopting stricter-mode layouts (a one_way layout in a bundle run, a bundle layout in a free run) on the FINAL markers would give only +0.07 to +0.16 pp eta_all
(5 of 43-50 markers per run improve), because the plan selection already avoids the worst nests:

cross-mode adoption: replace a marker's length by the shortest engine nest of the same ratio in a STRICTER mode (one_way layout is valid in bundle and free; bundle layout is valid in free), same sweep

| sweep | mode | eta_all now | eta_all with adoption | gain pp | markers improved |
| demo | one | 79.30 | 79.30 | +0.00 | 0/39 |
| demo | bun | 80.97 | 81.12 | +0.16 | 5/43 |
| demo | free | 81.77 | 81.84 | +0.07 | 5/44 |
| stress | one | 79.67 | 79.67 | +0.00 | 0/47 |
| stress | bun | 81.43 | 81.49 | +0.07 | 4/50 |
| stress | free | 83.26 | 83.33 | +0.07 | 5/40 |

## 6. Stress run (max_sets 6) against demo (unconstrained)

| case | mode | eta demo | eta stress | d eta | dom K demo -> stress | dom eff demo -> stress | n markers demo -> stress |
|---|---|---:|---:|---:|---|---|---|
| 228 | one | 74.57 | 74.31 | -0.26 | 10 -> 4 | 75.6 -> 75.6 | 5 -> 6 |
| 228 | bun | 76.41 | 78.83 | +2.41 | 10 -> 6 | 76.7 -> 79.4 | 6 -> 6 |
| 228 | free | 78.30 | 81.13 | +2.82 | 10/10 -> 6 | 78.4 -> 81.5 | 4 -> 5 |
| 232161 | one | 78.59 | 79.30 | +0.71 | 5 -> 5 | 79.1 -> 80.1 | 5 -> 5 |
| 232161 | bun | 80.01 | 81.45 | +1.44 | 5 -> 6 | 80.0 -> 81.7 | 3 -> 4 |
| 232161 | free | 80.41 | 81.18 | +0.77 | 5 -> 5 | 80.6 -> 81.8 | 5 -> 5 |
| 282626 | one | 83.97 | 84.95 | +0.98 | 7 -> 6 | 84.5 -> 85.3 | 2 -> 4 |
| 282626 | bun | 85.25 | 84.91 | -0.34 | 10 -> 6 | 85.2 -> 84.9 | 4 -> 4 |
| 282626 | free | 84.74 | 85.40 | +0.66 | 8/10 -> 6 | 85.1 -> 85.5 | 5 -> 4 |
| 44720 | one | 83.82 | 84.69 | +0.86 | 8/10 -> 5 | 83.9 -> 85.5 | 3 -> 6 |
| 44720 | bun | 81.96 | 83.99 | +2.03 | 10 -> 5 | 82.4 -> 84.4 | 4 -> 5 |
| 44720 | free | 83.52 | 85.23 | +1.71 | 10 -> 5 | 84.5 -> 85.3 | 7 -> 3 |
| 54304 | one | 81.92 | 82.23 | +0.31 | 10 -> 6 | 82.0 -> 82.4 | 6 -> 3 |
| 54304 | bun | 80.82 | 80.06 | -0.76 | 10 -> 6 | 80.7 -> 79.4 | 7 -> 4 |
| 54304 | free | 82.80 | 84.59 | +1.80 | 10 -> 6 | 82.8 -> 84.9 | 6 -> 3 |
| 9968 | one | 72.72 | 73.77 | +1.05 | 4/6 -> 4 | 72.7 -> 74.3 | 2 -> 4 |
| 9968 | bun | 76.01 | 76.19 | +0.18 | 10/10 -> 6 | 76.0 -> 75.7 | 2 -> 5 |
| 9968 | free | 78.75 | 79.90 | +1.16 | 4/6 -> 6/6 | 78.7 -> 79.9 | 2 -> 3 |
| IN51 | one | 81.86 | 80.84 | -1.02 | 6 -> 6 | 82.2 -> 80.9 | 3 -> 4 |
| IN51 | bun | 83.07 | 83.44 | +0.36 | 6/10 -> 6 | 83.2 -> 83.5 | 5 -> 5 |
| IN51 | free | 83.43 | 86.58 | +3.15 | 10/10 -> 6 | 83.7 -> 86.8 | 4 -> 4 |
| PPJ-QJM-002-100CT | one | 77.66 | 77.55 | -0.11 | 10/5 -> 5 | 78.1 -> 78.1 | 3 -> 4 |
| PPJ-QJM-002-100CT | bun | 81.98 | 80.71 | -1.27 | 10 -> 6 | 82.4 -> 82.0 | 4 -> 6 |
| PPJ-QJM-002-100CT | free | 81.14 | 81.50 | +0.36 | 10 -> 5 | 81.5 -> 81.9 | 4 -> 4 |
| V3207-BLUE | one | 74.94 | 75.85 | +0.90 | 10 -> 6/6 | 76.0 -> 75.8 | 5 -> 4 |
| V3207-BLUE | bun | 78.18 | 78.35 | +0.17 | 5/6 -> 5 | 78.2 -> 77.6 | 2 -> 5 |
| V3207-BLUE | free | 78.83 | 80.24 | +1.41 | 9/9 -> 6 | 78.8 -> 80.3 | 2 -> 3 |
| Z80252 | one | 84.60 | 85.22 | +0.62 | 10/10 -> 6/5 | 84.6 -> 85.1 | 3 -> 4 |
| Z80252 | bun | 86.93 | 87.56 | +0.63 | 6 -> 6 | 87.2 -> 88.4 | 4 -> 3 |
| Z80252 | free | 86.15 | 87.84 | +1.69 | 10/10 -> 6 | 86.2 -> 88.0 | 3 -> 3 |
| dev3-105-pcs | one | 88.98 | 82.58 | -6.40 | 10/9 -> 6 | 89.0 -> 83.0 | 2 -> 3 |
| dev3-105-pcs | bun | 88.98 | 82.53 | -6.45 | 10/9 -> 6 | 89.0 -> 83.0 | 2 -> 3 |
| dev3-105-pcs | free | 88.99 | 80.58 | -8.41 | 10/9 -> 6 | 89.0 -> 80.9 | 2 -> 3 |

mean d eta one_way: -0.22 pp, better in 7/11
mean d eta bundle_one_way: -0.15 pp, better in 7/11
mean d eta free_180: +0.65 pp, better in 10/11

The unweighted means above include dev3 (-6.4 to -8.4 pp); eta_all weights by area. Stress is +0.75 pp overall (+1.49 free_180, +0.46 bundle, +0.37 one_way), better in 10/11 free_180 cases and 7/11 for the other two modes. It is worse for
dev3-105-pcs (-6.4 to -8.4 pp; the case holds only 0.19 % of the order area, so eta_all barely moves), so a hard 6-set cap is a bad default for it.

Why smaller sets win (what the data show and what they do not). Mean nest efficiency by sets per marker (engine nests, all cases except dev3, both sweeps):

engine nests (valid, source=engine), mean eta % by total sets in the marker and mode

| sets | free_180 | bundle | one_way |
|---|---|---|---|
| 1-1 | 76.3 (n=4) | - | 75.8 (n=2) |
| 2-2 | - | - | - |
| 3-4 | 78.0 (n=16) | 76.1 (n=20) | 74.9 (n=30) |
| 5-6 | 81.2 (n=146) | 79.7 (n=155) | 77.7 (n=158) |
| 7-8 | 80.9 (n=9) | 80.2 (n=5) | 78.7 (n=6) |
| 9-10 | 80.9 (n=96) | 80.1 (n=88) | 78.9 (n=96) |

per case free_180: mean eta of nests with 3-4 / 5-6 / 9-10 sets

| case | 3-4 sets mean (n) | 5-6 mean (n) | 9-10 mean (n) |
|---|---|---|---|
| 228 | 75.0 (1) | 78.3 (14) | 78.1 (6) |
| 232161 | 75.5 (2) | 79.2 (16) | 79.4 (10) |
| 282626 | 79.4 (2) | 83.1 (16) | 83.7 (11) |
| 44720 | 75.5 (1) | 83.2 (19) | 83.2 (7) |
| 54304 | 82.2 (1) | 81.4 (17) | 81.2 (16) |
| 9968 | 76.4 (5) | 77.6 (7) | 77.2 (5) |
| IN51 | 83.4 (1) | 84.6 (11) | 82.9 (8) |
| PPJ-QJM-002-100CT | 79.2 (1) | 79.0 (22) | 79.3 (17) |
| V3207-BLUE | 80.1 (2) | 78.5 (11) | 78.1 (8) |
| Z80252 | - | 85.9 (13) | 85.3 (8) |

At equal time a 5-6-set nest is only 0.3 pp better than a 9-10-set nest in free_180 (81.2 vs 80.9) and 0.2-0.6 pp lower in 3 of 10 cases (232161, 282626, PPJ); 44720 is equal. So the +1.5 pp of
free_180 is not only the "smaller nest converges better" effect. In stress the best plan used SLP in 32 of 33 runs (demo: 16 of 33), the second feedback round `fb2` and more
distinct ratios of mixed sizes got a real nest: the stress dominant markers are +1.6 pp better on average in free_180 (without dev3) (228 78.4 -> 81.5, IN51 83.7 -> 86.8, 54304 82.8 -> 84.9, Z80252 86.2 -> 88.0). Part of the gain is therefore best-of-more-candidates and
SLP and re-nest (+0.04 to +0.25 pp on the final dominant markers: final marker eff minus eff of its first nest), part is a shorter, cheaper marker. The two effects are not separated by these data; the ablation `K` x `time` in R2-H / R2-G should separate them.

Markers with <= 4 sets are poor: single-size and mixed 4-set markers in any plan average 73.9 / 68.4 % (free_180, n = 29 / 32), 1-set markers 62.6 %, while 5-6 sets give 80.5 % and 9-10 sets 80.7 %. In the best plans, markers with <= 4 sets carry 0.7-19 % of the fabric (mostly the 4-set dominant markers of 9968), and their excess over the dominant efficiency is only 0.02-0.33 % of F: selection already removes the poor ones, at the price of fewer usable plan candidates.

Nest availability: per run about 13 nests are really nested (12.4-13.9); of the ratio columns the planner generated, 53-120 per mode (summed over the 11 cases) only have a shelf estimate (`shelf (no time left)`),
and the MILP chooses with the surrogate for those. SLP (`+slp`) gains only 0.12-0.15 pp on a whole plan (n = 48); feedback (`+fbN`) gains +0.98 pp on a plan on average (n = 203, -11.0 to +11.5).

## 7. Focus cases

Dominant marker of each: `png_v1/<case>_<mode>_<sweep>_m1.png` (all are marker 1). Blue = S, green = M, orange = L, pink = XL; hatched = rotated by 180 degrees.

### 9968 (W = 1390, 20 large pieces per set, 94 vertices max, set area 0.94-1.19 m2)

| run | eta % | markers |
|---|---:|---|
| one_way demo | 72.72 | S1-M1-L1-XL1 x140 74.3 % (4.093 m), + one 6-set marker x50 |
| bundle demo | 76.01 | 2 markers, 10-set ratios |
| free demo | 78.75 | S1-M1-L1-XL1 x140 78.3 % (3.885 m, 4 sets), S1-M2-L2-XL1 x50 79.6 % (5.72 m, 6 sets) |
| free stress | 79.90 | 3 markers, 4-6 sets |

- The largest mode effect of all cases. Same ratio S1-M2-L2-XL1 nested: one_way 69.8, bundle 73.4, free 79.5 (stress 72.0 / 75.2 / 80.2). The PNGs (`9968_free_180_demo_m1.png`, `9968_one_way_demo_m1.png`) show why: the big pieces are long, curved panels and about half of them are hatched
  (rotated); the tapered panels of the 180-degree neighbours fill each other's wedges. In the one_way marker (`9968_one_way_demo_m1.png`, 74.3 %) all panels point the same way, so each wedge leaves a triangular gap.
- All fabric (100 %) is in 2-3 big markers with 140-190 plies: there is no remainder loss, all of the 78.75 % is nest quality. Every V1 nest of 9968 stays at <= 80.2 %, so the 83-85 % target is not proven; the safe potential is +1.2 pp (stress free, 79.9 %) to +1.5 pp (best nest 80.2 %).
- 4-set marker 78.1-79.3 vs 6-set 79.5-80.2: a longer marker (6 sets, 5.7 m) beats the 4-set one by ~1.2 pp in free, so 9968 wants 6 sets, not 10 (10 sets 75.3-78.8).

### 228 (W = 1500, 22 pieces per set with many small ones, 68 vertices max)

- Demo free 78.30 (S3-M3-L2-XL2 x50 78.2 %, S3-M3-L3-XL1 x25 78.7 %, 4 markers, 10 sets); stress free 81.13 (6 sets, 5 markers), best nest of V1 81.4 (S2-M2-L1-XL1, stress). SA-3 measured 82.8 % (4 sets, 8 s) and 82.4 % (8 sets, 15 s).
- `228_free_180_demo_m1.png`: 10 sets in 9.5 m (78.2 %), many small pieces; wasted area is spread between the small pieces (not a few big holes). More search time is the main lever here, 10-set nests reach 78.2 % in V1's 2-4 s.
- The plan structure is the second loss: the plan with the best dominant marker (S1-M2-L1-XL1 x122, 5 sets, 80.5 %, plan `high_eff_ratio+fb1`) scored only 77.26 %, because 27 % of its fabric sits in five remainder markers, three of them 4-set markers at 62.0-64.0 % (S2-L2x11, S1-L3x8, L3-XL1x7). With the remainder at 78 % this plan would reach 79.9 % (+1.6 pp over the chosen 78.30 %).
- Gap to the 83 % level: +4.3 pp (demo free), +1.9 pp (stress free).

### V3207-BLUE (18 pieces per set, 75 vertices max, order 200/280/320/280, gcd 40)

- Demo free 78.83 (S2-M2-L3-XL2 x80 79.2 % 6.29 m, + one x40), stress free 80.24; one_way 74.94 with 5 markers; bundle 78.18.
- `V3207-BLUE_free_180_demo_m1.png`: many concave pieces with notches; the white area is distributed in notch-sized holes, each too small for another piece. Rotation helps less than in 9968 (free - one_way is 3.9 pp here, 6.0 pp in 9968; bundle 78.2 is equal to free 78.3 at S1-M2-L1-XL2).
- one_way demo lost 11.6 m (1.5 %) in remainder markers (5 markers, 23 % of the fabric at 71.4 %), the biggest remainder loss of any run: plan structure, not nesting.
- Best nest seen 80.1, so 83 % is not proven for it either; safe potential +1.3 pp (stress free 80.24).

## 8. Top 5 levers for round 2 (eta_all, relative to V1 demo 80.67 % / stress 81.42 %; the levers overlap, do not add them)

| # | lever | evidence | size |
|---|---|---|---|
| 1 | More nest time on the dominant markers (polish/race 8-15 s on the 1-2 heaviest markers instead of 2-4 s each for ~13 nests) | SA-3: 82.4-82.8 % at 8-15 s on 228 vs best V1 nest 81.4 %; dominant markers carry 82 % of the fabric; lifting them to the best V1 nest of their case/mode gives 81.62 % (demo). Lifted to 83 / 85 %: 82.4-83.0 / 83.5-84.2 | +1.0 pp sure, +1.8 to +3.5 pp if 83-85 % holds for all cases (unproven for 9968, V3207, 228) |
| 2 | Adaptive K: 5-6 sets for most cases (not a global cap), up to 10 where short markers lose (dev3); stress with max_sets 6 | stress - demo = +0.75 pp (free_180 +1.49, 10/11 better); dev3 -6.4 to -8.4 pp under the 6-set cap; nests of <= 4 sets average 68-74 % | +0.7 to +1.5 pp (free_180), overlaps with lever 1 (part of it is best-of-more-candidates) |
| 3 | Remainder repair: `plan_measured_only` with real lengths, no 1-4-set remainder markers, cover leftovers with measured 5-6-set ratios | remainder = 17.6 % of the fabric (demo); excess 74.8 m = 0.33 % of F; if remainders ran at the dominant efficiency: +0.29 to +0.79 pp (demo), +0.30 to +0.51 pp (stress); 228's best-dominant plan loses 1.6 pp to its remainders | +0.3 to +0.8 pp |
| 4 | Bundle and free search quality: nest `bundle_one_way` with a one_way candidate plus the phase variants and keep the best; give free_180 more time than bundle (free loses to bundle at the same ratio in 29 % of pairs, bundle loses to one_way in 20 %) | fixed-ratio data: free - bundle +1.12 pp, bundle - one_way +1.91 pp (sd 2.4-2.5); 44720 and 54304 bundle 2-6 pp below one_way at the same ratio, repeatable in stress; bundle eta_all is 0.8 pp under free | up to +0.8 pp on the bundle third = +0.27 pp overall; adoption on final markers alone only +0.07-0.16 pp |
| 5 | Always finish with SLP + feedback on the final plan | best plan used SLP in 16/33 (demo) vs 32/33 (stress); SLP gives +0.12 to +0.15 pp per plan (+0.04 to +0.25 pp on dominant markers with re-nest), feedback +0.98 pp per plan on average (-11 to +11.5) | +0.1 to +0.25 pp |

Not a lever: low-ply remainder markers alone (0.1-0.3 pp penalty on average, 1.3 pp worst case); the mode itself (one_way costs 2.5 pp against free_180 by physics; the statement fixes the mode per dataset).

## 9. Limits of this analysis

- Marker efficiencies come from the reports; efficiency of nests from `engine.layouts` lengths before SLP and the shelf estimates were excluded. Nest times per marker are not in the reports (about 2-4 s is derived from 13.5 nests, 3 in parallel, 8.9-11.5 s of initial nesting).
- One seed per run, `workers` 12 with 3 parallel nests (4 threads each), PyPI spyrrow 0.10.0. The noise estimates (sd 0.91 pp same ratio and mode between sweeps; sd 2.4 between modes) come from these 66 runs only.
- "Dominant" uses a 30 % fabric-share threshold; the potential rows depend on it (a stricter threshold lowers them).
- The 83-85 % target and the SA-3 numbers are taken from the brief and from `docs/CLAUDE_FINALS_COP_NESTING_E2E.md`; they were not re-measured here.


