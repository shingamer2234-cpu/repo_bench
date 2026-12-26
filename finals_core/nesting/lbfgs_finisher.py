"""Zero-gap translation-only Homotopy L-BFGS-B finisher using Rust `libfast_v2.so` (R4).

Strictly preserves every piece's exact 0 / 180 degree orientation (`lock_rotation=True`,
angular gradient zeroed, vertices rebuilt via `schema.make_placement` from original angles)
so all three Finals modes (`one_way`, `bundle_one_way`, `free_180`) and `custom_piece_angles`
remain 100% intact.

Uses gradual Homotopy shrinking of the marker length (`0.30%` steps down to `max_shrink_pct`)
with tight safe clearance (`0.004 mm`, `quad_segs=4`) and verifies every candidate through the
strict checker (`check_one_marker(..., strict=True)`) before accepting.
"""
from __future__ import annotations

import ctypes
import math
from pathlib import Path
import time
from typing import Any

import numpy as np
from scipy.optimize import minimize
from shapely.geometry import Polygon

from ..schema import Instance, Marker, Placement, make_placement, marker_length, normalize_left
from .fallback import check_one_marker

_LIB_CACHE: tuple[Any, Any] | None = None
_LIB_TRIED = False


def _load_v2_kernel() -> tuple[Any, Any] | None:
    """Load compiled `libfast_v2.so` (or fallback `libfast.so`) once; None if unavailable."""
    global _LIB_CACHE, _LIB_TRIED
    if _LIB_TRIED:
        return _LIB_CACHE
    _LIB_TRIED = True
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    candidates = [
        here / "libfast_v2.so",
        root / "finals_core" / "nesting" / "libfast_v2.so",
        root / "experiments" / "hybrid_bsz" / "src" / "libfast_v2.so",
        root / "experiments" / "hybrid_v1" / "frozen" / "solver" / "parity_i1" / "libfast.so",
    ]
    for cand in candidates:
        if cand.is_file():
            try:
                lib = ctypes.CDLL(str(cand))
                fn = lib.evaluate
                dp = ctypes.POINTER(ctypes.c_double)
                fn.argtypes = [
                    ctypes.c_size_t,
                    ctypes.POINTER(ctypes.c_int32),
                    dp,
                    dp,
                    dp,
                    ctypes.c_double,
                    ctypes.c_double,
                    ctypes.c_double,
                    dp,
                ]
                fn.restype = ctypes.c_double
                _LIB_CACHE = (lib, fn)
                return _LIB_CACHE
            except OSError:
                continue
    return None


def _eval_kernel(fn: Any, offsets: np.ndarray, vertices: np.ndarray, radii: np.ndarray,
                 state: np.ndarray, length: float, width: float, wall: float) -> tuple[float, np.ndarray]:
    grad = np.zeros_like(state)
    dp = ctypes.POINTER(ctypes.c_double)
    val = fn(
        len(radii),
        offsets.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        vertices.ctypes.data_as(dp),
        radii.ctypes.data_as(dp),
        state.ctypes.data_as(dp),
        float(length),
        float(width),
        float(wall),
        grad.ctypes.data_as(dp),
    )
    return float(val), grad


def compact_marker_lbfgs(
    instance: Instance,
    marker: Marker,
    mode: str,
    *,
    time_s: float = 4.0,
    clearance_mm: float = 0.004,
    step_frac: float = 0.003,
    max_steps: int = 8,
    custom_piece_angles: dict[str, int] | None = None,
    kernel_fn: Any = None,
) -> Marker:
    """Gradually shrink marker length with translation-only L-BFGS-B; accept only strictly valid shorter layouts."""
    t0 = time.perf_counter()
    pls = marker.placements
    if len(pls) < 2 or time_s <= 0.4:
        return marker

    if kernel_fn is None:
        loaded = _load_v2_kernel()
        if loaded is None:
            return marker
        _, fn = loaded

        def _eval(offsets, vertices, radii, shifted, L_pad, W_pad, w):
            return _eval_kernel(fn, offsets, vertices, radii, shifted, L_pad, W_pad, w)
    else:
        _eval = kernel_fn

    L0 = marker_length(pls)
    W = float(instance.W)
    n = len(pls)
    deadline = t0 + float(time_s) - 0.25

    allowance = float(clearance_mm) * 0.5
    quad_segs = 4
    buf_r = (allowance + 1e-6) / math.cos(math.pi / (4 * quad_segs))

    # Build centered, buffered CCW polygons at their exact fixed 0 / 180 orientations
    padded_list: list[np.ndarray] = []
    centers: list[np.ndarray] = []
    radii_list: list[float] = []
    init_xy: list[list[float]] = []

    try:
        for p in pls:
            pts = np.asarray(p.vertices, dtype=np.float64)
            c = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
            local = pts - c
            poly = Polygon(local)
            if not poly.is_valid or poly.is_empty or poly.area <= 0.0:
                return marker
            exp = poly.buffer(buf_r, quad_segs=quad_segs)
            if exp.geom_type != "Polygon" or exp.interiors:
                exp = poly.buffer(buf_r, join_style=2, mitre_limit=4.0)
                if exp.geom_type != "Polygon" or exp.interiors:
                    return marker
            coords = np.asarray(exp.exterior.coords[:-1], dtype=np.float64)
            signed = float(np.sum(coords[:, 0] * np.roll(coords[:, 1], -1) - coords[:, 1] * np.roll(coords[:, 0], -1)))
            if signed < 0.0:
                coords = coords[::-1].copy()
            r = max(1.0, float(np.linalg.norm(local, axis=1).max()))
            padded_list.append(coords)
            centers.append(c)
            radii_list.append(r)
            init_xy.append([float(c[0]), float(c[1]), 0.0])
    except Exception:  # noqa: BLE001
        return marker

    radii = np.ascontiguousarray(radii_list, dtype=np.float64)
    offsets = np.asarray([0] + list(np.cumsum([len(c) for c in padded_list])), dtype=np.int32)
    vertices = np.ascontiguousarray(np.concatenate(padded_list), dtype=np.float64)
    state = np.asarray(init_xy, dtype=np.float64)
    orig_centers = state[:, :2].copy()

    best_marker = marker
    best_len = L0
    cur_L = L0
    wall = 15.0
    steps_accepted = 0

    class _Stop(Exception):
        pass

    for step in range(max_steps):
        if time.perf_counter() >= deadline:
            break
        target_L = cur_L * (1.0 - float(step_frac))
        trial = state.copy()
        trial[:, 0] *= target_L / max(cur_L, 1.0)
        trial[:, 2] = 0.0

        stage_best_val = float("inf")
        stage_best_xy = trial[:, :2].copy()

        def obj(flat_xy: np.ndarray) -> tuple[float, np.ndarray]:
            nonlocal stage_best_val, stage_best_xy
            if time.perf_counter() >= deadline:
                raise _Stop()
            cur = np.zeros((n, 3), dtype=np.float64)
            cur[:, :2] = flat_xy.reshape(n, 2)
            shifted = cur.copy()
            shifted[:, :2] += allowance
            val, grad = _eval(offsets, vertices, radii, shifted, target_L + 2.0 * allowance, W + 2.0 * allowance, wall)
            if not math.isfinite(val) or not np.all(np.isfinite(grad)):
                raise ValueError("nonfinite kernel output")
            if val < stage_best_val:
                stage_best_val = val
                stage_best_xy = cur[:, :2].copy()
            return val, np.ascontiguousarray(grad[:, :2]).ravel()

        try:
            minimize(
                obj,
                trial[:, :2].ravel(),
                jac=True,
                method="L-BFGS-B",
                options={"maxiter": 140, "maxls": 20, "ftol": 1e-10, "gtol": 1e-6, "maxcor": 10},
            )
        except (_Stop, ValueError, OSError):
            pass

        if stage_best_val > 1e-3:
            # Step didn't converge cleanly -> stop shrinking further
            break

        # Rebuild exact placements from translation deltas (exact 0 / 180 angles preserved!)
        deltas = stage_best_xy - orig_centers
        cand_pls: list[Placement] = []
        for idx_p, old in enumerate(pls):
            piece = instance.piece(old.size, old.piece_id)
            cand_pls.append(
                make_placement(
                    piece,
                    old.angle,
                    old.tx + float(deltas[idx_p, 0]),
                    old.ty + float(deltas[idx_p, 1]),
                    marker_id=old.marker_id,
                    set_id=old.set_id,
                    locked=old.locked,
                )
            )
        cand_pls = normalize_left(cand_pls)
        L1 = marker_length(cand_pls)
        if L1 < best_len - 1e-4:
            rep = check_one_marker(
                instance,
                marker.ratio,
                cand_pls,
                mode,
                custom_piece_angles,
                marker_id=marker.marker_id,
                spreads=marker.spreads,
            )
            if rep.ok:
                best_len = L1
                state[:, :2] = stage_best_xy
                cur_L = L1
                steps_accepted += 1
                meta = dict(marker.meta)
                meta["lbfgs_v2"] = {
                    "accepted": True,
                    "input_length": L0,
                    "length": L1,
                    "gain_mm": round(L0 - L1, 4),
                    "steps": steps_accepted,
                    "wall_s": round(time.perf_counter() - t0, 3),
                }
                best_marker = Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), cand_pls, meta)
            else:
                break
        else:
            break

    return best_marker
