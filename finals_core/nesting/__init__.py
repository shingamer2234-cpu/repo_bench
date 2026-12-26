"""Marker nesting (owners: SA-3 / R2-G spyrrow_engine + bundle_split; SA-4 / R2-D lock_renest + compact_finisher +
fallback; R2-C race).

Public API (contract): engine_info, NestRequest, NestResult, NestError, NestCache, nest_marker,
renest_with_locks, compact_marker_slp, shelf_nest, RaceBranch, RaceOutcome, race_variants, race_nests.
"""
from .spyrrow_engine import NestCache, NestError, NestRequest, NestResult, engine_info, nest_marker
from .lock_renest import renest_with_locks
from .compact_finisher import compact_marker_slp
from .lbfgs_finisher import compact_marker_lbfgs
from .fallback import shelf_nest
from .race import RaceBranch, RaceOutcome, race_nests, race_variants

__all__ = ["NestCache", "NestError", "NestRequest", "NestResult", "engine_info", "nest_marker",
           "renest_with_locks", "compact_marker_slp", "compact_marker_lbfgs", "shelf_nest",
           "RaceBranch", "RaceOutcome", "race_nests", "race_variants"]
