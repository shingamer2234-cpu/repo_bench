"""HiGHS SLP compaction finisher (owner: SA-4 / R2-D).

Wraps experiments/bolt_z300/slp_compact.py (imported read-only): coupled translation-only SLP with exact shapely
line-search. The angles stay fixed (0 / 180), so every orientation mode keeps holding. After the SLP every vertex is
rebuilt exactly with schema.transform from (angle, tx, ty), normalised to x = 0 and run through the strict checker;
the result is accepted only if it is shorter and valid.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
import time
from typing import Any

from ..schema import (DEFAULT_SEP_MM, Instance, Marker, Placement, marker_length, normalize_left, make_placement)
from .fallback import check_one_marker

_EXP_DIR = Path(__file__).resolve().parents[2] / "experiments" / "bolt_z300"

# The finisher is translation-only by contract: a rotation would break one_way / bundle_one_way / custom angles.
_ALLOW_ROTATION = False


def _slp_module():
    if str(_EXP_DIR) not in sys.path:
        sys.path.append(str(_EXP_DIR))
    import slp_compact  # noqa: WPS433  (read-only import of the qualifier solver's compactor)
    return slp_compact


@dataclass
class _Adapter:
    """What slp_compact expects of a piece: .vertices and .radius (0 = polygon)."""

    vertices: tuple
    radius: float = 0.0


def _unchanged(marker: Marker, rec: dict[str, Any]) -> Marker:
    """The input layout with the diagnostics in a fresh meta dict (the input marker itself is never mutated, so
    concurrent calls on the same marker cannot race). Placements are the very same objects."""
    meta = dict(marker.meta)
    meta["slp"] = {**rec, "accepted": False}
    compact_marker_slp.last = dict(meta["slp"])  # best-effort alias for old callers / tests; NOT thread-safe
    return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), marker.placements, meta)


def compact_marker_slp(instance: Instance, marker: Marker, mode: str, *, time_s: float = 5.0,
                       target_gap: float = DEFAULT_SEP_MM, min_accept_gap: float | None = None,
                       custom_piece_angles: dict[str, int] | None = None) -> Marker:
    """Translation-only (angles fixed, allow_rotation=False) SLP compaction toward x = 0. Returns the shorter marker
    only if it passes the strict checker, otherwise a marker with the input's placements unchanged.

    Needs the input layout to keep >= min_accept_gap between pieces (default 0.6 x target_gap); otherwise the SLP
    skips it and the input comes back unchanged.

    Diagnostics are always in the RETURNED marker's meta["slp"] (thread-safe): {accepted, input_length, length,
    gain_mm, wall_s, rounds, slp: {...}} plus "why" (or "error") when not accepted. A too-small call (< 2 pieces or
    time_s <= 0.3) returns the input marker object itself. `compact_marker_slp.last` mirrors the latest meta["slp"]
    as a best-effort alias (shared module state: do not rely on it from threads)."""
    t0 = time.perf_counter()
    pls = marker.placements
    if len(pls) < 2 or time_s <= 0.3:
        return marker
    if min_accept_gap is None:
        min_accept_gap = 0.6 * target_gap
    try:
        slp = _slp_module()
    except Exception as exc:  # noqa: BLE001
        return _unchanged(marker, {"error": f"import failed: {exc!r}"})

    adapters: dict[str, _Adapter] = {}
    tuples: list[tuple[str, float, float, float]] = []
    for p in pls:
        key = f"{p.size}:{p.piece_id}"
        if key not in adapters:
            adapters[key] = _Adapter(tuple(instance.piece(p.size, p.piece_id).vertices))
        tuples.append((key, float(p.angle), float(p.tx), float(p.ty)))
    L0 = marker_length(pls)
    lower = instance.ratio_area(marker.ratio) / instance.W  # unreachable target: let the SLP run to its budget
    out, info, rounds = tuples, {}, 0
    try:
        # the SLP stops when its trust region shrinks; restarting from its output often gains a little more
        while rounds < 6:
            left = time_s - 0.3 - (time.perf_counter() - t0)
            if left < 0.3:
                break
            out, ext, info = slp.slp_compact_strip(out, adapters, float(instance.W), 0.5 * lower,
                                                   allow_rotation=_ALLOW_ROTATION, max_iters=60,
                                                   time_budget_s=left, target_gap=target_gap,
                                                   min_accept_gap=min_accept_gap)
            rounds += 1
            assert len(out) == len(tuples), "slp changed the number of pieces"
            assert all(o[0] == t[0] and abs(o[1] - t[1]) < 1e-9 for o, t in zip(out, tuples)), \
                "slp rotated a piece (translation-only contract)"
            if info.get("skip") or info.get("gain_mm", 0.0) < 0.05:
                break
    except Exception as exc:  # noqa: BLE001  (a finisher must never break a valid marker; includes AssertionError)
        return _unchanged(marker, {"error": repr(exc), "input_length": L0, "wall_s": time.perf_counter() - t0})
    info = {**info, "rounds": rounds}

    # rebuild exactly: the SLP's own float rotation is only used internally
    new: list[Placement] = []
    for (key, _a, tx, ty), old in zip(out, pls):
        piece = instance.piece(old.size, old.piece_id)
        new.append(make_placement(piece, old.angle, tx, ty, marker_id=old.marker_id, set_id=old.set_id,
                                  locked=old.locked))
    new = normalize_left(new)
    L1 = marker_length(new)
    rec: dict[str, Any] = {"input_length": L0, "length": L1, "gain_mm": L0 - L1, "wall_s": time.perf_counter() - t0,
                           "rounds": rounds, "slp": info}
    if not (L1 < L0 - 1e-6):
        return _unchanged(marker, {**rec, "why": info.get("skip", "no gain")})
    rep = check_one_marker(instance, marker.ratio, new, mode, custom_piece_angles, marker_id=marker.marker_id,
                           spreads=marker.spreads)
    if not rep.ok:
        return _unchanged(marker, {**rec, "why": "strict checker: " + rep.violations[0].message})
    meta = dict(marker.meta)
    meta["slp"] = {**rec, "accepted": True}
    compact_marker_slp.last = dict(meta["slp"])
    return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), new, meta)


compact_marker_slp.last = {}
