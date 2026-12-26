# xcheck v1: independent validator vs the stored checker (round 2, agent r2j-xcheck)

Tool: `python -m finals_core.tools.xcheck INPUT OUTPUT --mode M [--max-plies N --max-sets N --max-table-len MM --custom-angles F --official]`
(prints a JSON verdict, exit 0 when `strict_ok`). Sweep mode: `python -m finals_core.tools.xcheck --sweep finals_core/results/bench_demo_fast.json --json-out X.json`.
Code: `finals_core/tools/xcheck.py` (imports neither `checker.py` nor `schema.py`, no shapely). Tests: `finals_core/tests/test_xcheck.py` (23 tests, about 5 s).

## Method (what is independent)

| part | xcheck | checker.py |
|---|---|---|
| numbers | json Decimal text -> exact integers (units of 10^-6 mm) | floats / numpy |
| rigid 0/180 | exact deviation from the best constant T (integers), same vertex order, no mirror; diagnoses mirror, 90 degrees, shifted or reversed order | least squares in floats |
| overlap decision | bbox sweep, edge pruning with a rigorous float margin, exact integer segment predicates, exact sub-edge location (inside / outside / on boundary, same-side coincident edges). Any interior intersection fails strict | shapely intersection area > 1e-6 mm^2 (strict) |
| 0.01 mm tolerance | penetration estimate (largest distance to the other boundary among vertices, centroid and sub-edge samples inside the other piece) | buffer(-tol/2) area test |
| rest | bounds, modes incl. bundle coherence per (marker_id, set_id) and custom angles, complete sets, exact order, limits, efficiency | same rules |

`strict_ok` = no violation of any size (touching allowed). `official_ok` = every violation is inside the 0.01 mm tolerance.

## Result: 66 / 66 agree (verdicts and order efficiency)

All 33 V1 outputs (demo_fast) and all 33 stress outputs (max_plies 50, max_sets 6, max_table_len 8000, read from each row's `effective_limits`):
xcheck `strict_ok` and `official_ok` equal the stored values in every row, and the order efficiency equals the stored `eta_pct` to 1e-3 %. Largest rigid deviation: 5e-07 mm (the 6-decimal rounding). No violation of any kind, not even a tolerance-only one.

| sweep | rows | agree | xcheck total time | stored checker `check_time_s` total | largest single case (xcheck) |
|---|---:|---:|---:|---:|---:|
| V1 demo_fast | 33 | 33 | 5.8 s | 1.96 s | 0.35 s |
| stress | 33 | 33 | 3.8 s | 1.36 s | 0.21 s |

Speed: the largest real marker in the 66 outputs has 230 pieces. A synthetic 690-piece marker (the IN51 marker tiled 3 times): overlap stage 0.11 s, whole check 0.24 s. 800 pentagons on a grid with 0.02 mm gaps: 0.14 s.

## Beyond the 66 clean outputs: do the exact predicates see real defects?

1. Interior-overlap fuzz vs GEOS (`relate_pattern T********`), in the test suite: 1500 random star polygons on a 7x7 integer grid (both CW and CCW), 3000 grid rectangles. 0 differences.
2. Mutation of real outputs (scratch script, not committed): random pieces of V1 outputs 228, 54304, 44720, IN51, 9968, dev3 moved by 0.005 / 0.03 / 0.2 / 1.5 mm. xcheck found exactly the same overlapping piece pairs as GEOS: 897 / 897 pairs, 24 documents, symmetric difference 0 in every document, and the sweep's pair count equals the pair-level count.
3. Tolerance behaviour vs the stored checker on 850 single-piece mutations (shifts 0.021 to 0.05 mm against the 0.02 mm engine gap, so overlaps of 0 to 0.03 mm), documents 9968 free_180 / bundle_one_way, dev3, 232161: strict verdict agrees in 849, official verdict in 849 (details below).

## Disagreements (2 in 850 mutated documents, 0 in the 66 real outputs)

| # | case | xcheck | checker | cause |
|---|---|---|---|---|
| 1 | 9968 bundle_one_way, piece S:FRT (set 1, marker 2) moved by (-0.021, +0.021) mm | strict FAIL, penetration 0.00017 mm | strict ok | the checker's strict mode ignores intersection areas <= 1e-6 mm^2 (`STRICT_AREA_MM2`). GEOS gives area 3.75e-8 mm^2, so the interiors really intersect. |
| 2 | 9968 free_180, piece 198 moved by (0, +0.032) mm | official FAIL (estimate 0.01026 mm) | official ok | the true penetration is within 3 % of the 0.01 mm limit; the two tolerance definitions (distance estimate vs shrink-and-area) differ there. |

Minimal reproduction of #1 (no dataset needed): triangle (0,0) (10,0) (5,10) and square (0,Y) (20,Y) (20,Y+20) (0,Y+20), both in one set, `free_180`:

| apex depth (10 - Y) | xcheck strict / official | checker strict / official |
|---:|---|---|
| 0 | ok / ok | ok / ok |
| 0.0001 mm | FAIL / ok | ok / ok |
| 0.0005 mm | FAIL / ok | ok / ok |
| 0.005 mm | FAIL / ok | FAIL / ok |
| 0.02 mm | FAIL / FAIL | FAIL / FAIL |

Reading: the checker's strict mode is exact for overlaps above about 1e-3 mm of apex depth; below that it can pass a real, sub-micron intersection. This matters only if a solver output has pieces closer than 1 micron, which the 0.02 mm engine separation excludes. A claim of "strict" validity that must survive an exact referee should rely on xcheck.

## Limits of xcheck (known)

- The 0.01 mm official verdict uses a penetration estimate (sampled points), not an exact minimum translation distance; exact only for the strict verdict.
- Input pieces are assumed to be simple polygons (not verified). Pieces with a wrong vertex count are kept for set / order checks but dropped from the overlap check.
- A marker with more than 2000 overlapping pairs stops scanning (reported).

## Per-case tables

Columns: stored strict = checker strict result in the sweep row; eta stored vs xcheck; pieces = placements in the output; pairs = piece pairs with overlapping bounding boxes that went to the exact test; time = xcheck seconds.

### V1 demo_fast (commit 54755a01)
| case | mode | stored strict | xcheck strict | xcheck official | eta stored % | eta xcheck % | pieces | pairs | time s | agree |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| 228 | one_way | True | True | True | 74.5708 | 74.5708 | 572 | 894 | 0.16 | yes |
| 228 | bundle_one_way | True | True | True | 76.4128 | 76.4128 | 836 | 1082 | 0.18 | yes |
| 228 | free_180 | True | True | True | 78.303 | 78.3030 | 880 | 1238 | 0.19 | yes |
| 232161 | one_way | True | True | True | 78.5913 | 78.5913 | 486 | 535 | 0.12 | yes |
| 232161 | bundle_one_way | True | True | True | 80.0081 | 80.0081 | 288 | 353 | 0.11 | yes |
| 232161 | free_180 | True | True | True | 80.4145 | 80.4145 | 666 | 901 | 0.17 | yes |
| 282626 | one_way | True | True | True | 83.9672 | 83.9672 | 352 | 548 | 0.09 | yes |
| 282626 | bundle_one_way | True | True | True | 85.2496 | 85.2496 | 638 | 959 | 0.17 | yes |
| 282626 | free_180 | True | True | True | 84.7414 | 84.7414 | 858 | 1257 | 0.22 | yes |
| 44720 | one_way | True | True | True | 83.8227 | 83.8227 | 532 | 478 | 0.16 | yes |
| 44720 | bundle_one_way | True | True | True | 81.9613 | 81.9613 | 760 | 795 | 0.23 | yes |
| 44720 | free_180 | True | True | True | 83.5226 | 83.5226 | 1235 | 1068 | 0.35 | yes |
| 54304 | one_way | True | True | True | 81.9173 | 81.9173 | 1155 | 1161 | 0.28 | yes |
| 54304 | bundle_one_way | True | True | True | 80.8235 | 80.8235 | 1365 | 1181 | 0.34 | yes |
| 54304 | free_180 | True | True | True | 82.7955 | 82.7955 | 1155 | 1104 | 0.30 | yes |
| 9968 | one_way | True | True | True | 72.7224 | 72.7224 | 200 | 322 | 0.09 | yes |
| 9968 | bundle_one_way | True | True | True | 76.0101 | 76.0101 | 400 | 676 | 0.17 | yes |
| 9968 | free_180 | True | True | True | 78.7454 | 78.7454 | 200 | 331 | 0.10 | yes |
| IN51 | one_way | True | True | True | 81.86 | 81.8600 | 598 | 624 | 0.20 | yes |
| IN51 | bundle_one_way | True | True | True | 83.0742 | 83.0742 | 1035 | 903 | 0.33 | yes |
| IN51 | free_180 | True | True | True | 83.4279 | 83.4279 | 920 | 598 | 0.28 | yes |
| PPJ-QJM-002-100CT | one_way | True | True | True | 77.6608 | 77.6608 | 350 | 409 | 0.10 | yes |
| PPJ-QJM-002-100CT | bundle_one_way | True | True | True | 81.978 | 81.9780 | 546 | 705 | 0.17 | yes |
| PPJ-QJM-002-100CT | free_180 | True | True | True | 81.1385 | 81.1385 | 546 | 724 | 0.20 | yes |
| V3207-BLUE | one_way | True | True | True | 74.9428 | 74.9428 | 576 | 670 | 0.18 | yes |
| V3207-BLUE | bundle_one_way | True | True | True | 78.1843 | 78.1843 | 198 | 281 | 0.08 | yes |
| V3207-BLUE | free_180 | True | True | True | 78.8324 | 78.8324 | 324 | 466 | 0.17 | yes |
| Z80252 | one_way | True | True | True | 84.6036 | 84.6036 | 575 | 792 | 0.17 | yes |
| Z80252 | bundle_one_way | True | True | True | 86.9307 | 86.9307 | 828 | 818 | 0.24 | yes |
| Z80252 | free_180 | True | True | True | 86.1518 | 86.1518 | 690 | 822 | 0.22 | yes |
| dev3-105-pcs | one_way | True | True | True | 88.981 | 88.9810 | 76 | 1 | 0.01 | yes |
| dev3-105-pcs | bundle_one_way | True | True | True | 88.981 | 88.9810 | 76 | 1 | 0.01 | yes |
| dev3-105-pcs | free_180 | True | True | True | 88.9869 | 88.9869 | 76 | 8 | 0.01 | yes |

33/33 agree; total xcheck time 5.8 s

### Stress (max_plies 50, max_sets 6, max_table_len 8000)

| case | mode | stored strict | xcheck strict | xcheck official | eta stored % | eta xcheck % | pieces | pairs | time s | agree |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| 228 | one_way | True | True | True | 74.3066 | 74.3066 | 682 | 1161 | 0.16 | yes |
| 228 | bundle_one_way | True | True | True | 78.8262 | 78.8262 | 660 | 959 | 0.17 | yes |
| 228 | free_180 | True | True | True | 81.1276 | 81.1276 | 550 | 895 | 0.14 | yes |
| 232161 | one_way | True | True | True | 79.2967 | 79.2967 | 486 | 532 | 0.13 | yes |
| 232161 | bundle_one_way | True | True | True | 81.4522 | 81.4522 | 378 | 492 | 0.11 | yes |
| 232161 | free_180 | True | True | True | 81.1821 | 81.1821 | 486 | 633 | 0.14 | yes |
| 282626 | one_way | True | True | True | 84.9477 | 84.9477 | 506 | 799 | 0.14 | yes |
| 282626 | bundle_one_way | True | True | True | 84.9064 | 84.9064 | 484 | 734 | 0.13 | yes |
| 282626 | free_180 | True | True | True | 85.4013 | 85.4013 | 506 | 717 | 0.14 | yes |
| 44720 | one_way | True | True | True | 84.6852 | 84.6852 | 513 | 706 | 0.16 | yes |
| 44720 | bundle_one_way | True | True | True | 83.9863 | 83.9863 | 475 | 649 | 0.15 | yes |
| 44720 | free_180 | True | True | True | 85.2325 | 85.2325 | 285 | 383 | 0.10 | yes |
| 54304 | one_way | True | True | True | 82.2271 | 82.2271 | 336 | 315 | 0.07 | yes |
| 54304 | bundle_one_way | True | True | True | 80.0628 | 80.0628 | 462 | 417 | 0.11 | yes |
| 54304 | free_180 | True | True | True | 84.5946 | 84.5946 | 252 | 257 | 0.06 | yes |
| 9968 | one_way | True | True | True | 73.771 | 73.7710 | 420 | 650 | 0.15 | yes |
| 9968 | bundle_one_way | True | True | True | 76.1853 | 76.1853 | 540 | 861 | 0.21 | yes |
| 9968 | free_180 | True | True | True | 79.9045 | 79.9045 | 320 | 527 | 0.17 | yes |
| IN51 | one_way | True | True | True | 80.8413 | 80.8413 | 460 | 497 | 0.12 | yes |
| IN51 | bundle_one_way | True | True | True | 83.4385 | 83.4385 | 598 | 597 | 0.14 | yes |
| IN51 | free_180 | True | True | True | 86.5761 | 86.5761 | 483 | 527 | 0.12 | yes |
| PPJ-QJM-002-100CT | one_way | True | True | True | 77.549 | 77.5490 | 322 | 334 | 0.09 | yes |
| PPJ-QJM-002-100CT | bundle_one_way | True | True | True | 80.7066 | 80.7066 | 490 | 592 | 0.14 | yes |
| PPJ-QJM-002-100CT | free_180 | True | True | True | 81.5009 | 81.5009 | 322 | 404 | 0.09 | yes |
| V3207-BLUE | one_way | True | True | True | 75.847 | 75.8470 | 432 | 506 | 0.11 | yes |
| V3207-BLUE | bundle_one_way | True | True | True | 78.3502 | 78.3502 | 396 | 490 | 0.10 | yes |
| V3207-BLUE | free_180 | True | True | True | 80.2395 | 80.2395 | 252 | 321 | 0.07 | yes |
| Z80252 | one_way | True | True | True | 85.2213 | 85.2213 | 460 | 661 | 0.13 | yes |
| Z80252 | bundle_one_way | True | True | True | 87.5649 | 87.5649 | 414 | 585 | 0.13 | yes |
| Z80252 | free_180 | True | True | True | 87.8377 | 87.8377 | 414 | 621 | 0.10 | yes |
| dev3-105-pcs | one_way | True | True | True | 82.5785 | 82.5785 | 60 | 12 | 0.01 | yes |
| dev3-105-pcs | bundle_one_way | True | True | True | 82.5283 | 82.5283 | 60 | 2 | 0.01 | yes |
| dev3-105-pcs | free_180 | True | True | True | 80.577 | 80.5770 | 60 | 9 | 0.01 | yes |

33/33 agree; total xcheck time 3.8 s
