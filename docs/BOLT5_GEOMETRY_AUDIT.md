# BOLT-5 geometry and cutting-stock audit

The weakest fixed-angle order is 9968 (79.95% across three modes). Its widest back panel is nearly a metre long, and three XL back panels exceed the 1390 mm fabric width by 24.5 mm when aligned by their bounding boxes. An exact two-marker order plan exists with only four sets per marker as a cap. Candidate geometry and execution time deserve attention before increasing the cap globally.

## Official inputs and measured baseline

Inputs are the ten official JSON files under `finals_data/`, excluding the development instance. Dimensions are millimetres. Four-entry columns follow S/M/L/XL. Counts include piece quantity and vertices as supplied. Area is shoelace area multiplied by piece quantity and summed per kit.

| Case | Fabric W | Order | GCD | Pieces per kit | Vertices per kit | Area per kit (m²) |
| --- | --- | --- | --- | --- | --- | --- |
| 228 | 1500 | 245/245/190/130 | 5 | 22/22/22/22 | 382/382/382/382 | 1.0043/1.0620/1.1749/1.3075 |
| 232161 | 1500 | 485/385/265/195 | 5 | 18/18/18/18 | 484/484/484/484 | 0.6105/0.6591/0.7244/0.8041 |
| 282626 | 1500 | 190/190/150/105 | 5 | 22/22/22/22 | 565/565/565/565 | 1.3089/1.3869/1.4819/1.5952 |
| 44720 | 1500 | 160/160/125/85 | 5 | 19/19/19/19 | 674/674/674/674 | 1.5704/1.6676/1.7741/1.9312 |
| 54304 | 1500 | 340/300/215/150 | 5 | 21/21/21/21 | 442/442/442/442 | 0.8353/0.8787/0.9336/0.9895 |
| 9968 | 1390 | 190/240/240/190 | 10 | 20/20/20/20 | 822/822/822/822 | 0.9387/1.0130/1.0896/1.1862 |
| IN51 | 1500 | 170/170/135/95 | 5 | 23/23/23/23 | 670/670/670/670 | 1.4248/1.5408/1.6899/1.8317 |
| PPJ-QJM-002-100CT | 1500 | 240/290/240/195 | 5 | 14/14/14/14 | 349/349/349/349 | 0.8699/0.9148/0.9532/0.9992 |
| V3207-BLUE | 1500 | 200/280/320/280 | 40 | 18/18/18/18 | 492/492/492/492 | 0.7549/0.8082/0.8512/0.8966 |
| Z80252 | 1500 | 370/370/290/200 | 10 | 23/23/23/23 | 480/480/480/480 | 0.6479/0.7262/0.7853/0.8323 |

Baseline source: `finals_core/results/bench_max_gha_10x3x2.json`, arm `theta0`, seeds 0 and 1, four CPUs, 240 s budget. Each mode is the arithmetic mean of its two runs. The last column weights all three modes equally. Bbox fill is total polygon area divided by total axis-aligned bbox area, using one kit per size with quantity weighting. It measures rectangularity and also penalizes tilted or tapered convex shapes.

| Case | Max height / W (%) | Max x-span (mm) | Bbox fill (%) | One way (%) | Bundle (%) | Free 180 (%) | Mean (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 228 | 74.1 | 1013.6 | 66.7 | 78.86 | 83.32 | 84.69 | 82.29 |
| 232161 | 65.8 | 842.0 | 75.6 | 84.07 | 85.62 | 85.96 | 85.21 |
| 282626 | 31.2 | 1061.3 | 80.8 | 87.59 | 88.84 | 89.80 | 88.74 |
| 44720 | 75.0 | 1058.6 | 81.5 | 86.17 | 86.23 | 86.35 | 86.25 |
| 54304 | 54.2 | 512.2 | 76.9 | 86.55 | 86.92 | 87.60 | 87.02 |
| 9968 | 38.9 | 969.8 | 63.0 | 76.62 | 80.82 | 82.41 | 79.95 |
| IN51 | 51.7 | 857.8 | 77.0 | 85.87 | 87.22 | 89.09 | 87.40 |
| PPJ-QJM-002-100CT | 26.9 | 1109.9 | 75.2 | 82.56 | 85.64 | 86.74 | 84.98 |
| V3207-BLUE | 83.5 | 461.5 | 70.0 | 81.73 | 83.33 | 85.08 | 83.38 |
| Z80252 | 27.4 | 541.2 | 82.0 | 88.66 | 89.16 | 90.07 | 89.30 |

The overall mean is 85.33%. Z80252 reached 90.3954% and 282626 reached 89.9587% in seed 1 of free 180. Their two-seed, three-mode means are 89.30% and 88.74%.

## Width pressure and shape fit

The next table compares tallest pieces. Signed margins use W minus the sum of bbox heights, with no clearance. Positive values allow a stack at the same x position inside W. Negative values require staggering or interlocking the outlines. A 180° flip preserves both bbox dimensions.

| Case | Tallest ID and y-span per size (mm) | Margin 2 × L (mm) | Margin S + XL (mm) | Widest size:ID and x-span (mm) |
| --- | --- | --- | --- | --- |
| 228 | WB 851.5, WB 909.2, WB 995.8, WB 1111.3 | -491.6 | -462.7 | XL:BK 1013.6 |
| 232161 | WB 788.3, WB 841.1, WB 907.1, WB 986.4 | -314.3 | -274.6 | S:PS 842.0 |
| 282626 | BKTR 401.8, BKTR 418.8, BKTR 440.6, BKTR 468.0 | +618.9 | +630.1 | XL:WB 1061.3 |
| 44720 | WBIN 904.2, WBIN 959.2, WBIN 1028.1, WBIN 1124.6 | -556.2 | -528.7 | XL:FL 1058.6 |
| 54304 | BKYK1 721.2, BKYK1 747.4, BKYK1 780.2, BKYK1 812.9 | -60.3 | -34.1 | XL:FRVE 512.2 |
| 9968 | WB 409.8, WB 441.8, WB 487.6, WB 540.6 | +414.9 | +439.6 | XL:BK4 969.8 |
| IN51 | BK 607.8, BK 658.9, BK 715.0, BK 776.2 | +70.0 | +115.9 | XL:SLV 857.8 |
| PPJ-QJM-002-100CT | BK1 361.2, BK1 375.2, BK1 389.3, BK1 403.3 | +721.5 | +735.6 | S:PASS 1109.9 |
| V3207-BLUE | LN 1090.3, LN 1144.4, LN 1198.6, LN 1252.7 | -897.1 | -843.0 | XL:BKR 461.5 |
| Z80252 | TST 365.9, TST 380.5, TST 395.2, TST 410.5 | +709.6 | +723.5 | XL:TST 541.2 |

A second diagnostic packs the heights of all pieces from two complete kits into width-W bins. Sort heights descending, place each in the tightest remaining space that fits, then open a bin if necessary. This best-fit heuristic treats every piece as a scalar and ignores its x-span. Waste is total unused width divided by total bin width. Percentages average the distinct pairs equally; the last bin counts even when nearly empty. These values describe width compatibility only.

| Case | Same-size bins SS/MM/LL/XX | Mixed bins SM/SL/SX/ML/MX/LX | Same waste (%) | Mixed waste (%) |
| --- | --- | --- | --- | --- |
| 228 | 6 / 6 / 6 / 7 | 6 / 6 / 6 / 6 / 6 / 7 | 8.5 | 7.1 |
| 232161 | 5 / 5 / 6 / 6 | 5 / 5 / 5 / 5 / 6 / 6 | 11.4 | 8.5 |
| 282626 | 4 / 4 / 5 / 5 | 4 / 4 / 4 / 4 / 5 / 5 | 12.2 | 8.8 |
| 44720 | 7 / 7 / 8 / 8 | 7 / 7 / 8 / 8 / 8 / 8 | 5.2 | 7.1 |
| 54304 | 8 / 8 / 9 / 9 | 8 / 8 / 8 / 8 / 9 / 9 | 7.1 | 5.2 |
| 9968 | 6 / 6 / 7 / 7 | 6 / 6 / 7 / 7 / 7 / 7 | 5.1 | 7.3 |
| IN51 | 7 / 7 / 8 / 8 | 7 / 7 / 8 / 7 / 8 / 8 | 7.2 | 7.0 |
| PPJ-QJM-002-100CT | 3 / 3 / 3 / 3 | 3 / 3 / 3 / 3 / 3 / 3 | 7.5 | 7.5 |
| V3207-BLUE | 7 / 7 / 7 / 8 | 7 / 7 / 7 / 7 / 7 / 8 | 6.5 | 5.5 |
| Z80252 | 5 / 5 / 5 / 6 | 5 / 5 / 5 / 5 / 5 / 6 | 7.4 | 5.9 |

| Case | Top three XL pieces by total area: x-span × y-span (mm), copies | Share of XL kit area (%) |
| --- | --- | --- |
| 9968 | BK4 969.8 x 471.5 (1x) / BK 960.5 x 470.1 (1x) / FRT-DX 934.5 x 370.6 (1x) | 63.5 |
| V3207-BLUE | BKTR 461.0 x 484.5 (1x) / BKR 461.5 x 479.4 (1x) / FRL 458.6 x 361.1 (1x) | 42.0 |
| 228 | BK-DX 1013.6 x 481.4 (1x) / BK 1013.6 x 481.4 (1x) / FRT 973.6 x 365.9 (1x) | 64.0 |
| Z80252 | TST 541.2 x 410.5 (1x) / TSP 539.5 x 375.9 (1x) / TT-DX 528.4 x 271.3 (1x) | 59.0 |
| 282626 | BKTR 1016.3 x 468.0 (1x) / BK 1016.3 x 452.4 (1x) / FR 1025.6 x 348.2 (1x) | 64.0 |

- **9968.** XL BK4 measures 969.8 × 471.5. Three XL copies need 1414.5 mm, while S + L + XL consume about 1296.4 mm and fit with roughly 93.6 mm left. Two L copies also fit. The issue appears at three panels across. The low bbox fill (63.0%) and 63.5% area concentrated in three XL panels make their relative offsets promising to optimize. Mixed kits actually increase average scalar waste from 5.1% to 7.3%, so select specific combinations using measured polygon lengths.
- **V3207-BLUE.** XL LN is 38.1 × 1252.7, leaving only 247.3 mm across that x interval. Even the shortest LN cannot stack with another LN. Its short x-span means it can sit beside a cluster of deeper panels. The top three XL panels account for 42.0% of kit area. Mixed kits reduce mean scalar waste by 1.0 percentage point.
- **228.** XL WB is 43.0 × 1111.3, leaving 388.7 mm. An XL FRT (365.9 mm tall) can share that width interval; an XL BK (481.4 mm) exceeds it by 92.7 mm. Both XL back panels span more than a metre. The gap between one way and free 180 is 5.83 percentage points, consistent with strong orientation dependence.
- **Comparison.** Z80252 and 282626 have 82.0% and 80.8% bbox fill. Three of their tallest XL boxes fit side by side across the width (3 × 410.5 or 3 × 468.0 mm on 1500 mm fabric). These measurements identify plausible sources of loss. Establishing how often a bottleneck actually occurs requires placements for individual benchmark runs.

## Exact order decompositions

A marker is a nonnegative integer vector (S,M,L,XL), multiplied by its positive integer ply count. An order is exact when the sum of these products equals demand in every size. The cap applies to the sum of the four entries on each marker. Distinct markers must have different vectors. A clean plan requires at least three sets on every marker. Multiple spreads may repeat a marker when ply limits apply. This arithmetic audit does not impose a table-length limit or predict the best fabric length.

For a fixed cap and marker count, the objective maximizes the smallest marker set count, then the sum of the distinct marker set counts; ties yield one witness. This objective penalizes tiny leftover markers. It can still select a low-ply marker: total setup cost would call for a different objective. To prove optimality, enumerate all nondecreasing marker set counts up to the cap in that objective order. For each tuple enumerate all positive ply counts whose dot product with the tuple equals total demand. For each size enumerate all bounded nonnegative allocations producing its exact demand at those plies; retain allocations whose four vectors sum to the required marker sizes. The first witness is optimal under the specified objective. For the minimum clean cap repeat in ascending cap order with all set counts at least three.

One marker requires at least sum(order) / gcd(order) sets. The primitive vector repeated gcd(order) times attains this threshold. None fit cap 10 or 14. The last two columns give proven minimum clean caps for exactly two and exactly three distinct markers.

| Case | Minimum 1-marker cap | Primitive vector × plies | Minimum clean 2-marker cap | Minimum clean 3-marker cap |
| --- | --- | --- | --- | --- |
| 228 | 162 | 49/49/38/26 × 5 | 7 | 3 |
| 232161 | 266 | 97/77/53/39 × 5 | 10 | 5 |
| 282626 | 127 | 38/38/30/21 × 5 | 9 | 4 |
| 44720 | 106 | 32/32/25/17 × 5 | 8 | 4 |
| 54304 | 201 | 68/60/43/30 × 5 | 8 | 3 |
| 9968 | 86 | 19/24/24/19 × 10 | 4 | 4 |
| IN51 | 114 | 34/34/27/19 × 5 | 6 | 3 |
| PPJ-QJM-002-100CT | 193 | 48/58/48/39 × 5 | 7 | 4 |
| V3207-BLUE | 27 | 5/7/8/7 × 40 | 6 | 3 |
| Z80252 | 123 | 37/37/29/20 × 10 | 7 | 3 |

### Cap 10

Each term is plies × (S,M,L,XL).

| Case | Best two-marker witness | Best three-marker witness |
| --- | --- | --- |
| 228 | 25×(2,2,5,0) + 65×(3,3,1,2) | 1×(5,5,0,0) + 15×(3,3,4,0) + 65×(3,3,2,2) |
| 232161 | 120×(3,3,2,1) + 25×(5,1,1,3) | 1×(1,0,1,8) + 11×(0,2,2,6) + 121×(4,3,2,1) |
| 282626 | 40×(3,3,2,0) + 35×(2,2,2,3) | 5×(0,8,0,1) + 9×(10,0,0,0) + 50×(2,3,3,2) |
| 44720 | 40×(4,4,1,0) + 17×(0,0,5,5) | 1×(4,4,1,1) + 10×(3,3,4,0) + 42×(3,3,2,2) |
| 54304 | 65×(0,2,2,1) + 85×(4,2,1,1) | 5×(2,6,1,0) + 18×(1,2,3,4) + 78×(4,3,2,1) |
| 9968 | 6×(5,0,0,5) + 80×(2,3,3,2) | 1×(0,0,0,10) + 5×(6,0,0,4) + 80×(2,3,3,2) |
| IN51 | 10×(0,0,5,1) + 85×(2,2,1,1) | 1×(2,2,5,1) + 9×(3,3,4,0) + 47×(3,3,2,2) |
| PPJ-QJM-002-100CT | 45×(1,5,1,0) + 65×(3,1,3,3) | 5×(0,2,0,7) + 12×(0,10,0,0) + 80×(3,2,3,2) |
| V3207-BLUE | 20×(0,4,1,4) + 100×(2,2,3,2) | 1×(0,1,8,1) + 14×(1,0,9,0) + 93×(2,3,2,3) |
| Z80252 | 145×(2,2,2,0) + 40×(2,2,0,5) | 1×(4,4,2,0) + 22×(3,3,4,0) + 100×(3,3,2,2) |

### Cap 14

Each term is plies × (S,M,L,XL).

| Case | Best two-marker witness | Best three-marker witness |
| --- | --- | --- |
| 228 | 50×(4,4,2,2) + 15×(3,3,6,2) | 2×(0,0,4,9) + 7×(0,0,5,9) + 49×(5,5,3,1) |
| 232161 | 120×(3,3,2,1) + 25×(5,1,1,3) | 1×(3,3,1,7) + 6×(7,5,0,2) + 88×(5,4,3,2) |
| 282626 | 15×(1,1,3,7) + 35×(5,5,3,0) | 9×(1,1,0,11) + 1×(1,1,6,6) + 36×(5,5,4,0) |
| 44720 | 15×(4,4,0,4) + 25×(4,4,5,1) | 2×(0,0,1,12) + 5×(1,1,6,6) + 31×(5,5,3,1) |
| 54304 | 35×(2,6,1,3) + 45×(6,2,4,1) | 3×(0,6,3,4) + 1×(0,10,2,2) + 68×(5,4,3,2) |
| 9968 | 4×(4,2,2,4) + 58×(3,4,4,3) | 8×(1,4,4,4) + 2×(13,0,0,1) + 52×(3,4,4,3) |
| IN51 | 41×(4,4,3,1) + 6×(1,1,2,9) | 4×(0,0,0,13) + 3×(0,0,11,3) + 34×(5,5,3,1) |
| PPJ-QJM-002-100CT | 15×(5,1,5,2) + 55×(3,5,3,3) | 1×(0,2,0,11) + 8×(0,6,0,8) + 60×(4,4,4,2) |
| V3207-BLUE | 40×(0,0,6,7) + 40×(5,7,2,0) | 12×(0,1,5,7) + 1×(5,8,0,1) + 65×(3,4,4,3) |
| Z80252 | 50×(2,2,4,4) + 45×(6,6,2,0) | 2×(0,0,4,9) + 12×(0,0,5,9) + 74×(5,5,3,1) |

All ten orders have clean two-marker solutions at cap 10 and clean three-marker solutions at cap 5. Raising the cap from 10 to 14 can enlarge the smallest marker for some orders; 232161 retains the same two-marker optimum. Sample cap per order with a wall-clock budget and retain an incumbent with measured lengths.

## BOLT-5.1 experiment priorities

The following are trial targets in percentage points of efficiency over a matched BOLT-5 control, not measured improvements. ALL is an equal-weight mean across ten orders and three modes. A zero lower bound allows no improvement; budget diverted from the incumbent can cause regressions. Upper endpoints are planning assumptions for modest sub-point recovery, with larger targets where the diagnostic applies. The targets overlap and should be evaluated independently.

| Priority and change | 9968 | V3207-BLUE | 228 | ALL |
| --- | --- | --- | --- | --- |
| 1. Seed candidates using compatible stacks of the largest panels | 0–0.8 | 0–0.3 | 0–0.5 | 0–0.2 |
| 2. Reserve a short repair pass for narrow, tall strips and adjacent panels | 0–0.2 | 0–0.6 | 0–0.5 | 0–0.15 |
| 3. Seed the pricing pool with exact two- and three-marker alternatives | 0–0.3 | 0–0.3 | 0–0.3 | 0–0.1 |

1. Score same- and mixed-size pairs/triples by W clearance and area concentration. Use a short polygon nest to pick offsets, then continue the best candidates. Compare against the same number of random seeds. 9968 offers a direct positive-versus-negative margin test.
2. Detect high y-span, low x-span pieces by dimension ratios for every order. Try side channels at panel endpoints, then repack the affected cluster. Weight repairs by the actual length reduction multiplied by plies. Inspect V3207-BLUE and 228 for a measurable reduction in unused fabric at those endpoints.
3. Screen exact witness ratios at multiple caps using the existing table limits. Nest promising columns, reprice them with measured lengths, and keep any better exact plan. All ten orders already admit clean cap-10 plans, so increasing the cap without geometry evidence has low priority.

Keep base theta at zero. Use the existing per-mode orientation constraints (single direction, one direction per bundle, or independent 0°/180°). For each ablation compare identical seeds, 4 CPUs and 240 s across all 30 case/mode pairs. Record both checker verdicts, paired efficiency differences, wall time and changes in worst-case performance. Publish the paired outcomes before treating a target as a gain.

Computation used Python 3.12.14 from the workspace benchmark environment.
