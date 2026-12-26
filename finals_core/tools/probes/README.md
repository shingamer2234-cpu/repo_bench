# Research probes (round 3)

One-off measurement scripts kept for reproducibility. They hard-code the worktree path
`D:\.Code\ITHack-wt-finals` and read `finals_data/`; run them with the venv Python on an idle machine
(`OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1`). They are not imported by the solver.

| script | what it measures |
|---|---|
| `phase_audit.py WORKDIR` | per run of a sweep: scout columns / times, polish window, polish and SLP fabric saved |
| `warm_probe2.py CASE MODE RATIO T1 T2 [seed] [workers] [chain]` | spyrrow warm start (initial_solution) vs a cold nest |
| `conc_probe.py CASE MODE RATIO T N_PAR WORKERS` | N nests side by side with W workers each |
| `knob_probe.py OUT.jsonl T SEEDS [PAR] [WORKERS]` | paired-seed StripPackingConfig knob arms on 6 heavy markers |
| `knob_summary.py OUT.jsonl [CONTROL]` | paired deltas of a knob_probe file |
