"""finals_core: cutting-plan + marker-nesting engine for the IT Hackathon 2026 final round.

Layout (owners in docs/CLAUDE_FINALS_COP_NESTING_E2E.md):
    schema.py, checker.py          data model, exact I/O, strict checker, 8 KPIs        (SA-1)
    cop/                           columns, surrogate, HiGHS MILP, strategies           (SA-2)
    nesting/spyrrow_engine.py      spyrrow wrapper, cache; bundle_split.py              (SA-3)
    nesting/lock_renest.py, compact_finisher.py, fallback.py                           (SA-4)
    pipeline.py, transparency.py   solve_order(), CLI, profiles, AI transparency        (SA-5)
    benchmark.py, REPORT_BENCH.md  33-case sweep + ablations                            (SA-6)
"""
__version__ = "0.1.0"
