# Engine tuning, round 2 (R2-G measurement agent)

Branch `finals/r2g-engine` (base 608b763d). spyrrow 0.10.0 from PyPI (not the patched build), `num_workers = 2`,
one solver process at a time, BLAS threads = 1, every run through `nest_marker` (strict checker, one marker) plus
an explicit second `check_marker_strict`. Solver wall time used: 1272 s (21 min; cap 25 min).
Raw rows: 142 runs, 0 strict-checker violations, 0 retries (`attempts == 1` everywhere, so the retry sep never fired).
Noise: the same setting with another seed differs by about 0.6 % in length on one case (per-pair sd below);
the mean over 12 pairs has a standard error of about 0.18 %.

Cases: 9968 (W 1390), 228, V3207-BLUE (W 1500). 6-set ratios (S/M/L/XL): 9968 and V3207-BLUE 1/2/2/1, 228 2/2/1/1.
Seeds 1 and 2 for every setting (paired by case, mode, seed).

## 1. `NestRequest.expl_frac` (exploration / compression split), 10 s, free_180 and one_way

Plumbing: `expl_split(T, f)` = (max(1, round(f*T)), max(1, T - that)). spyrrow 0.10.0 raises
"Either total_computation_time or both exploration_time and compression_time" when the default
`total_computation_time=600` is left in, so the engine passes `total_computation_time=None` with the two phase times.
Measured on the build: exploration 2 s + compression 1 s ran 3.32 s; 1 s + 3 s ran 4.04 s (phases are honoured).
`expl_frac` must lie in (0, 1) (ValueError otherwise). `T = 1` with a fraction gives 1 + 1 = 2 s.
`meta["expl_compr_s"]` records the split.

Mean over 6 (case, mode) cells x 2 seeds = 12 runs per setting. d_len = paired change vs `None`
(negative = shorter = better); sd = per-pair standard deviation.

| setting | mean length mm | mean eff | d_len % | sd % | d_eff pp |
|---|---|---|---|---|---|
| None (total only) | 5207.4 | 78.86 % | 0 | 0 | 0 |
| 0.70 / 0.30 | 5204.3 | 78.93 % | -0.09 | 0.61 | +0.07 |
| 0.50 / 0.50 | 5212.6 | 78.84 % | +0.04 | 0.91 | -0.02 |
| 0.85 / 0.15 | 5210.7 | 78.84 % | +0.04 | 0.58 | -0.02 |

Per cell, mean eff % (2 seeds), None / 0.7 / 0.5 / 0.85:

| case / mode | None | 0.7 | 0.5 | 0.85 |
|---|---|---|---|---|
| 228 free_180 | 82.60 | 82.37 | 81.84 | 82.25 |
| 228 one_way | 75.52 | 75.05 | 75.15 | 74.98 |
| 9968 free_180 | 81.22 | 81.19 | 81.40 | 81.54 |
| 9968 one_way | 73.77 | 74.17 | 73.64 | 73.81 |
| V3207-BLUE free_180 | 81.54 | 81.81 | 82.08 | 81.60 |
| V3207-BLUE one_way | 78.53 | 78.99 | 78.93 | 78.85 |

Verdict: no setting beats total-only by more than the seed noise (best is 0.7 at -0.09 % on average, SE 0.18 %;
it loses on 228 by +0.3..+0.6 % and wins on the other two cases). **Default stays `expl_frac = None`.** The option
is ready for the integrator's ablation. At 10 s spyrrow's own default split is already close to 80/20.

## 2. `min_items_separation` 0.005 vs 0.02 at nest level (free_180, 10 s, 2 seeds)

| case | len 0.02 | len 0.005 | d_len % | d_eff pp |
|---|---|---|---|---|
| 228 | 5325.6 | 5354.6 | +0.55 | -0.45 |
| 9968 | 5594.7 | 5567.1 | -0.49 | +0.40 |
| V3207-BLUE | 4042.4 | 3989.8 | -1.30 | +1.08 |
| mean of 6 runs | 4987.6 | 4970.5 | -0.42 (sd 0.90) | +0.35 (eff 82.06 -> 82.40 %) |

All 12 runs pass the strict checker (`check_marker_strict`, strict = no 0.01 mm tolerance) at the first attempt with
`sep_used` equal to the requested value, so 0.005 never needed the retry sep. The gain is small and inconsistent on
this sample (228 worse, V3207-BLUE +1.1 pp on both seeds). Not adopted as a default (`DEFAULT_SEP_MM` is not mine);
safe to try as an option via `NestRequest.sep_mm`.

## 3. bundle_one_way phase variants (228 and 9968; 6 and 9 sets; 6 s; seeds 1 and 2)

Ratios: 228 6 sets 2/2/1/1, 9 sets 3/3/2/1; 9968 6 sets 1/2/2/1, 9 sets 2/3/2/2. 52 runs, all strict-valid.
Names: floor = engine default `default_k`; alt_true = odd sizes ceil / floor / ceil ... (first odd size ceil);
alt_false = the same starting with floor; ceil; all0 = every set at 0 degrees; all180.
Length change vs floor in the same (case, sets, seed) group, % (negative = better):

| group | seed | alt_true | alt_false | ceil | all0 | all180 |
|---|---|---|---|---|---|---|
| 228 / 6 | 1 | +0.17 | +1.43 | +1.75 | +5.95 | +5.58 |
| 228 / 6 | 2 | -2.59 | -1.59 | +1.88 | +5.03 | +3.03 |
| 228 / 9 | 1 | -3.42 | -2.50 | -1.99 | +4.42 | +2.18 |
| 228 / 9 | 2 | -2.27 | -0.40 | +0.51 | +5.35 | +6.03 |
| 9968 / 6 | 1 | -2.19 | -3.42 | +1.69 | +4.59 | +7.38 |
| 9968 / 6 | 2 | -1.76 | -1.41 | -2.21 | +2.19 | +3.70 |
| 9968 / 9 | 1 | -0.70 | (= all0 here: +3.97) | (= alt_true) | +3.97 | +5.51 |
| 9968 / 9 | 2 | +0.97 | (= all0 here: +3.27) | (= alt_true) | +3.27 | +6.13 |

(For 9968 / 9 only M is odd, so ceil == alt_true and alt_false == floor; those cells are not separate variants.)
alt_true: better than floor in 6 of 8 groups, mean -1.47 %. alt_false: better in 5 of 6 distinct groups, mean -1.3 %.
ceil: mixed (mean about +0.2 %). all0 / all180: worse in every group (+2.2..+7.4 %).
Caveat: 2 seeds x 8 groups, one 6 s run each; the winner of 6-8 draws is biased low against the single floor draw, so
read the per-variant means, not the "best of group". The ranking alt_true < alt_false < floor < ceil << all0, all180 is
what the data supports.

Change: `bundle_split.phase_variants` now orders `PHASE_ORDER = (alt_true, alt_false, floor, ceil, all0, all180,
thirds_lo, thirds_hi)` (duplicates dropped, first kept; prefix property: `phase_variants(r, n)` is the first n of the
full list). New `bundle_split.named_variants(ratio)` returns every split by name (`VARIANT_NAMES`), so floor,
alt_true, alt_false and all0 are reachable by name whatever the order (all0 is the 5th entry of the ordered list,
so `n >= 5`). `default_k` (floor) and the cache key default are unchanged. `nest_best_phase(n=3)` therefore now tries
alt_true, alt_false, floor. The pipeline still calls `default_k` for plain bundle nests: switching it to
`phase_variants(ratio, 1)[0]` is the one-line way to bank the ~1.5 % (not done here, file not mine).

## 4. Cheap convergence options (free_180, 8 s, 3 cases x 2 seeds = 6 runs per setting)

| setting | mean length mm | mean eff | d_len % | sd % | d_eff pp |
|---|---|---|---|---|---|
| base | 5004.3 | 81.77 % | 0 | 0 | 0 |
| early_termination=False | 5007.4 | 81.72 % | +0.06 | 0.08 | -0.05 |
| poly_simpl_tolerance 0.0005 | 5001.4 | 81.85 % | -0.09 | 0.97 | +0.07 |
| poly_simpl_tolerance 0.005 | 5004.3 | 81.79 % | -0.03 | 0.56 | +0.02 |
| poly_simpl_tolerance 0.01 | 5046.6 | 81.13 % | +0.79 | 0.80 | -0.64 |

No option beats the base by more than noise; 0.01 is clearly worse (+0.8 %, worse on all 3 cases at most seeds).
Nothing adopted (all of them are already reachable through `NestRequest.spyrrow_kwargs`). Not measured: piece-count
dependent tolerance, `iter_no_imprv_limit`, `strike_limit`, 1-worker vs 2-worker.

## Reproduce

Scripts live outside the repo: `C:\Users\Administrator\.kiro\crew\workspace\r2g\{run,agg,agg3}.py`, rows in
`...\r2g\results.jsonl`. `python run.py exp1|exp2|exp3|exp4`, then `python agg.py exp1` / `python agg3.py`.
