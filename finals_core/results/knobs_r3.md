# Round 3: spyrrow 0.10.0 config knobs (paired seeds)

Setup: 6 heaviest markers of the V2 runs, 8 paired seeds (100-107), T = 8 s, 3 nests side by side with 4 workers each
(the pipeline polish regime), sep 0.02 mm, every layout strict-checked by `nest_marker`. 288 nests, 842 s.
Raw rows: `finals_core/results/knobs_r3.jsonl`. Script: `finals_core/tools/probes/knob_probe.py` (summary:
`knob_summary.py`). Knob semantics and source citations: `docs/R3_SPYRROW_KNOBS_RESEARCH.md`.

| arm | StripPackingConfig kwargs | mean delta eff vs A0 (pp) | se | wins / 48 | wall s |
|---|---|---:|---:|---:|---:|
| A0 | defaults (early_termination=True) | 0 | - | - | 8.87 |
| A1 | early_termination=False, compression_failure_decay_ratio=0.9 | -0.019 | 0.025 | 9 | 8.82 |
| A2 | early_termination=False | -0.046 | 0.035 | 17 | 8.74 |
| A3 | early_termination=False, iter_no_imprv_limit=60, strike_limit=3 | -0.187 | 0.094 | 14 | 8.51 |
| A4 | early_termination=False, narrow_concavity_cutoff=(0.01, 0.01) | -0.104 | 0.111 | 22 | 8.78 |
| A5 | early_termination=False, n_container_samples=20, n_focussed_samples=40 | -0.115 | 0.124 | 24 | 8.73 |

Mean efficiency per marker (%):

| marker | A0 | A1 | A2 | A3 | A4 | A5 |
|---|---:|---:|---:|---:|---:|---:|
| 54304 free_180 S2-M2-L1-XL1 | 84.85 | 84.75 | 84.67 | 84.90 | 84.66 | 84.90 |
| 228 one_way S2-M2-L2-XL1 | 75.83 | 75.81 | 75.80 | 75.31 | 75.75 | 75.58 |
| 9968 bundle S1-M1-L1-XL1 | 78.71 | 78.76 | 78.88 | 79.07 | 79.40 | 78.95 |
| IN51 free_180 S2-M2-L1-XL1 | 87.15 | 87.18 | 87.10 | 86.94 | 86.77 | 87.11 |
| V3207-BLUE bundle S1-M2-L3-XL2 | 80.69 | 80.59 | 80.61 | 79.83 | 80.07 | 80.23 |
| PPJ one_way S2-M3-L1-XL2 | 80.65 | 80.68 | 80.54 | 80.71 | 80.61 | 80.42 |

Verdict: no arm beats the defaults (all deltas <= 0, within 2 se except A3, which is worse). A0 and A1 give almost the
same layouts with the same seed: the exploration stop rule (10 consecutive failures) never fires in 8 s, as the source
reading predicted. The engine stays on its defaults; the levers are in the pipeline (time allocation, plan choice).

Earlier round-3 probes (same machine, one marker 54304 free_180 S2-M2-L1-XL1, 8 s, one sample each):
1 x 4 workers 86.32 %, 1 x 6 85.46 %, 1 x 12 85.12 %, 2 x 6 best 85.00 %, 3 x 4 best 85.78 %, 6 x 2 best 85.66 %.
Warm start (`initial_solution`): 1 s + 6 s warm = 86.02 % vs cold 7 s 85.97 % (54304 free_180), 79.12 vs 79.60 %
(228 bundle), 72.95 vs 72.73 % (9968 one_way): the scout seconds are kept, not lost.
