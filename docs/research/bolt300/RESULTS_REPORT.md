# HYBRID V1 — BTC1000: 120s vs 300s

All 120 shards and 1,000 unique cases collected. Same input hashes, seed 42, three CPUs and unchanged checker/margin audit. The 300s experiment scales C1/C3/branch deadlines; it is a separate timing variant, without the later time-guard patch. One seed per budget; results describe these two saved runs.

| Metric | Original 120s | 300s | Difference |
|---|---:|---:|---:|
| Valid, in time | 999/1000 | 1000/1000 | +1 |
| Kits (invalid/timeout = 0) | 19,217 | 19,379 | +162 (0.843%) |
| Mean coverage over all 1000 cases | 82.96294% | 83.61383% | +0.65088 percentage points |

140 wins / 858 ties / 2 losses. Each loss is one kit.

| Case | Old kits | New kits | Old coverage | New coverage | Change |
|---|---:|---:|---:|---:|---:|
| set_000242 | 11 | 10 | 87.8977% | 79.9070% | -7.9907 pp |
| set_000288 | 25 | 24 | 86.3935% | 82.9378% | -3.4557 pp |

The previous timeout set_000125 contributes +24 counted kits; the other 999 cases contribute +138. Maximum wall time: 281.2545s. Minimum margin lower bound: 1.003528mm.

Full per-case numbers: [PAIRED_COVERAGE.csv](data/PAIRED_COVERAGE.csv). No default, solver, checker or proposal changes were made during this analysis.
