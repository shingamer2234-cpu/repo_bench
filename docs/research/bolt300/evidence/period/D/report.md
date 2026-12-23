# D: finite pattern and column generation

Status: implementation and real-interface synthetic checks passed. Competition gain, including the requested +2%, is UNVALIDATED pending parent benchmark. No training, solver deployment, simulator, checker, baseline, network, or Git mutation performed.

## Deliverables

- `candidate.py`: complete frozen W copy with one import, default period diagnostic, and a post-C3 early-exit hook.
- `helper.py`: deploy as `period_D.py` beside the candidate deployed as `solver/parity_i1/parity_i1.py`.
- `test_helper.py`: real parity, sblocks, sparrow_tile interfaces; unchanged checker and margin audit.

The hook requires `early_exit_triggered`, a finite n+1 excess above 0.01, an attainable area bound, and at least three seconds remaining. It spends at most 40 seconds and respects existing work deadline and hard deadline minus four seconds. C1 including k=1/2, C2 and ordinary C3 remain intact. Output adoption calls the unchanged `update_incumbent`, so adopted means strictly increased checked incumbent. Seed, hyperparameters and worker count are unchanged. The helper uses no subprocess or extra worker pool.

## Algorithm

Retain actual C1 alternate seeds, build additional variants by moving complete blocks within true vertical slack, prepare conservative inflated slice profiles, and initialize restricted master columns with both orientations. Solve an LP for exact target kit demand; its demand dual prices beam-generated sequences up to seven blocks, using cumulative interface envelopes rather than additive standalone lengths. Add negative reduced-cost finite patterns and repeat at most six times. Solve the resulting integer master with exact kit demand. Recompose selected finite patterns with cumulative interface envelopes and evaluate the actual finite strip length before passing to the unchanged incumbent gate. This is bounded heuristic pricing, not a proof of exhaustive pricing or global optimality. Integer-master objective is an additive surrogate; final interface assembly and geometric checker decide feasibility.

Diagnostics include activation/reason/adoption, target and before/after incumbent, generated variants, pattern count, pricing iterations, LP objectives, reduced costs, integer solver status/counts and actual finite assembled lengths.

## Verification

Executed `python -m pytest _publish/packingsolver/docs/research/triage_1216/period/D/test_helper.py -q -p no:cacheprovider`: **3 passed in 2.21s**. Covered a four-kit rectangle composition with generated patterns and unchanged checker/margin acceptance, expired deadline, and odd target unreachable using only two-kit blocks. The tests resolve the actual repository `solver/parity_i1` via `HERE.parents[4]`, rather than a nonexistent solver directory under docs.

Executed `python -c "import ast,pathlib; p=pathlib.Path('_publish/packingsolver/docs/research/triage_1216/period/D/candidate.py'); ast.parse(p.read_text()); print('candidate AST OK')"`: candidate AST OK.

Inspected W imports, C1/C2/C3 control flow, incumbent validation, raw alternate pools and helper interfaces through scoped `Get-Content` and `rg -n`; inspected solver listing with `Get-ChildItem`; checked scipy/shapely import versions (1.16.3/2.1.2). Created only the owned D directory with `New-Item`, copied frozen W with `Copy-Item`, and edited the four listed files with apply_patch. Failed exploratory lookup under `docs/solver` was corrected to actual repository solver path; no outside-scope files changed.

## Limits

No full Sparrow run or paired-seed competition evaluation was performed here. Full candidate deployment needs the same W gap_b/gap_e/gap_l/gap_t modules supplied by the parent harness plus period_D.py. LP/MILP calls have explicit remaining-time limits; profile preparation and final checker are synchronous and rely on the deliberately bounded pool/pattern sizes. Pricing does not certify absence of other improving patterns. A target that lacks a feasible integer decomposition returns no candidate safely.
