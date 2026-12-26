"""Marker nesting (owners: SA-3 spyrrow_engine + bundle_split; SA-4 lock_renest + compact_finisher + fallback).

Public API (contract): engine_info, NestRequest, NestResult, NestError, NestCache, nest_marker,
renest_with_locks, compact_marker_slp, compact_marker_lbfgs, repair_marker_tail, shelf_nest.
"""
from .spyrrow_engine import NestCache, NestError, NestRequest, NestResult, engine_info, nest_marker
from .lock_renest import renest_with_locks
from .compact_finisher import compact_marker_slp
from .lbfgs_finisher import compact_marker_lbfgs
from .tail_repair import repair_marker_tail
from .fallback import shelf_nest

__all__ = [
    "NestCache",
    "NestError",
    "NestRequest",
    "NestResult",
    "engine_info",
    "nest_marker",
    "renest_with_locks",
    "compact_marker_slp",
    "compact_marker_lbfgs",
    "repair_marker_tail",
    "shelf_nest",
]
