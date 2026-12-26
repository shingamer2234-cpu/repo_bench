"""Zero-gap translation-only Homotopy L-BFGS-B finisher using Rust `libfast_v2.so` (R5).

Designed for `bolt-core`'s zero-gap regime (pieces may touch; strict checker allows <= 1e-6 mm^2
overlap and official tolerance is 0.01 mm):
- Pure translation (`2n` optimization variables), preserving every piece's exact 0 / 180 degree
  orientation and original vertex order via `schema.make_placement`.
- Multi-stage progressive homotopy squeeze (`0.4% -> 0.8% -> 1.5% -> 2.5% -> 4.0%`) with binary
  backoff when a target reduction fails, so small gains (`0.1% - 0.3%`) are captured even when an
  aggressive step fails, and large gains are unlocked when slack exists.
- Strict `check_one_marker(..., strict=True)` gate on every accepted candidate: can NEVER degrade
  or invalidate a marker.
- Graceful immediate return when `libfast_v2.so` is absent (e.g., on Windows local runs without a
  compiled Rust shared library).
"""
from __future__ import annotations

import ctypes
import math
import os
from pathlib import Path
import threading
import time
from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize
from shapely.geometry import Polygon

from ..schema import Instance, Marker, Placement, make_placement, marker_length, normalize_left
from .fallback import check_one_marker

_LIB_LOCK = threading.Lock()
_LIB_CACHE: tuple[Any, Any] | None = None
_LIB_TRIED = False

DEFAULT_HOMOTOPY_STAGES: tuple[float, ...] = (0.004, 0.008, 0.015, 0.025, 0.040)


def _load_v2_kernel() -> tuple[Any, Any] | None:
    """Load compiled `libfast_v2.so` (or platform equivalent) once, thread-safely; None if absent."""
    global _LIB_CACHE, _LIB_TRIED
    if _LIB_TRIED:
        return _LIB_CACHE
    with _LIB_LOCK:
        if _LIB_TRIED:
            return _LIB_CACHE
        _LIB_TRIED = True
        here = Path(__file__).resolve().parent
        root = here.parents[1]
        env_path = os.environ.get("FINALS_KERNEL_V2", "").strip()
        candidates: list[Path] = []
        if env_path:
            candidates.append(Path(env_path))
        candidates.extend([
            here / "libfast_v2.so",
            here / "libfast_v2.dll",
            here / "libfast_v2.dylib",
            root / "finals_core" / "nesting" / "libfast_v2.so",
            root / "experiments" / "hybrid_bsz" / "src" / "libfast_v2.so",
            root / "experiments" / "hybrid_v1" / "frozen" / "solver" / "parity_i1" / "libfast.so",
        ])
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


def has_v2_kernel() -> bool:
    """Return True if the compiled Rust Sweep-and-Prune kernel is available."""
    return _load_v2_kernel() is not None


def _eval_kernel(
    fn: Any,
    offsets: np.ndarray,
    vertices: np.ndarray,
    radii: np.ndarray,
    state: np.ndarray,
    length: float,
    width: float,
    wall: float,
) -> tuple[float, np.ndarray]:
    offsets = np.ascontiguousarray(offsets, dtype=np.int32)
    vertices = np.ascontiguousarray(vertices, dtype=np.float64)
    radii = np.ascontiguousarray(radii, dtype=np.float64)
    state = np.ascontiguousarray(state, dtype=np.float64)
    n = len(radii)
    if len(offsets) != n + 1 or int(offsets[-1]) * 2 != vertices.size or state.size != 3 * n:
        raise ValueError("invalid kernel buffer dimensions")
    grad = np.zeros_like(state)
    dp = ctypes.POINTER(ctypes.c_double)
    val = fn(
        n,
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


def _rebuild_and_validate(
    instance: Instance,
    marker: Marker,
    mode: str,
    orig_centers: np.ndarray,
    xy: np.ndarray,
    best_len: float,
    custom_piece_angles: dict[str, int] | None,
) -> tuple[list[Placement], float] | None:
    """Rebuild exact placements via `schema.make_placement` and strictly validate them."""
    pls = marker.placements
    W = float(instance.W)
    deltas = xy - orig_centers
    cand_pls: list[Placement] = []
    for idx_p, old in enumerate(pls):
        piece = instance.piece(old.size, old.piece_id)
        tx = old.tx + float(deltas[idx_p, 0])
        ty = old.ty + float(deltas[idx_p, 1])
        pl = make_placement(
            piece,
            old.angle,
            tx,
            ty,
            marker_id=old.marker_id,
            set_id=old.set_id,
            locked=old.locked,
        )
        # Clamp tiny sub-micron y wall drift from numerical tolerance without distorting geometry.
        ys = [v[1] for v in pl.vertices]
        ymin, ymax = min(ys), max(ys)
        dy = 0.0
        if ymin < 0.0 and ymin > -1e-2:
            dy = -ymin
        elif ymax > W and ymax < W + 1e-2:
            dy = W - ymax
        if dy != 0.0:
            pl = make_placement(
                piece,
                old.angle,
                tx,
                ty + dy,
                marker_id=old.marker_id,
                set_id=old.set_id,
                locked=old.locked,
            )
        cand_pls.append(pl)

    cand_pls = normalize_left(cand_pls)
    L1 = marker_length(cand_pls)
    if not (L1 < best_len - 1e-4):
        return None
    rep = check_one_marker(
        instance,
        marker.ratio,
        cand_pls,
        mode,
        custom_piece_angles if mode == "free_180" else None,
        marker_id=marker.marker_id,
        spreads=marker.spreads,
        strict=True,
    )
    if not rep.ok:
        return None
    return cand_pls, L1


def compact_marker_lbfgs(
    instance: Instance,
    marker: Marker,
    mode: str,
    *,
    time_s: float = 4.0,
    clearance_mm: float = 0.002,
    stage_fracs: Sequence[float] = DEFAULT_HOMOTOPY_STAGES,
    max_backoff: int = 3,
    max_iter: int = 120,
    custom_piece_angles: dict[str, int] | None = None,
    kernel_fn: Any = None,
) -> Marker:
    """Zero-gap translation-only multi-stage Homotopy L-BFGS-B compaction.

    Progressively attempts cumulative length reductions in `stage_fracs` (e.g. 0.4% -> 0.8% -> 1.5%
    -> 2.5% -> 4.0%). Whenever a stage fails, runs up to `max_backoff` binary-search halvings
    between the last accepted reduction and the failed reduction. Every candidate is rebuilt with
    exact 0/180 angles via `schema.make_placement` and gated by `check_one_marker(..., strict=True)`.
    """
    t0 = time.perf_counter()
    pls = marker.placements
    if len(pls) < 2 or time_s <= 0.35:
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
    if L0 <= 1e-6:
        return marker
    W = float(instance.W)
    n = len(pls)
    deadline = t0 + float(time_s) - 0.15

    allowance = max(0.0, float(clearance_mm) * 0.5)
    quad_segs = 4
    buf_r = (allowance + 1e-6) / math.cos(math.pi / (4 * quad_segs)) if allowance > 0.0 else 0.0

    # Build centered, buffered CCW polygons at their exact fixed 0 / 180 orientations
    padded_list: list[np.ndarray] = []
    radii_list: list[float] = []
    init_xy: list[list[float]] = []

    try:
        for p in pls:
            pts = np.asarray(p.vertices, dtype=np.float64)
            c = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
            local = pts - c
            poly = Polygon(local)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if not poly.is_valid or poly.is_empty or poly.area <= 0.0:
                return marker
            if buf_r > 0.0:
                exp = poly.buffer(buf_r, quad_segs=quad_segs)
                if exp.geom_type != "Polygon" or exp.interiors:
                    exp = poly.buffer(buf_r, join_style=2, mitre_limit=4.0)
                    if exp.geom_type != "Polygon" or exp.interiors:
                        return marker
                coords = np.asarray(exp.exterior.coords[:-1], dtype=np.float64)
            else:
                coords = np.asarray(poly.exterior.coords[:-1], dtype=np.float64)
            signed = float(
                np.sum(coords[:, 0] * np.roll(coords[:, 1], -1) - coords[:, 1] * np.roll(coords[:, 0], -1))
            )
            if signed < 0.0:
                coords = coords[::-1].copy()
            r = max(1.0, float(np.linalg.norm(local, axis=1).max()))
            padded_list.append(coords)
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
    wall = 20.0
    stages_accepted = 0
    stages_tried = 0

    class _Stop(Exception):
        pass

    def _attempt_target(target_L: float) -> tuple[bool, np.ndarray | None, list[Placement] | None, float]:
        """Run one translation-only L-BFGS-B squeeze toward `target_L`; return (accepted, xy, pls, L1)."""
        nonlocal stages_tried
        if time.perf_counter() >= deadline or target_L >= best_len - 1e-3 or target_L <= 0.0:
            return False, None, None, best_len
        stages_tried += 1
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
            val, grad = _eval(
                offsets,
                vertices,
                radii,
                shifted,
                target_L + 2.0 * allowance,
                W + 2.0 * allowance,
                wall,
            )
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
                options={"maxiter": int(max_iter), "maxls": 20, "ftol": 1e-10, "gtol": 1e-6, "maxcor": 10},
            )
        except (_Stop, ValueError, OSError):
            pass

        # Allow tiny residual buffered energy because unbuffered pieces may already have 0 overlap.
        if stage_best_val > 5e-2:
            return False, None, None, best_len

        res = _rebuild_and_validate(
            instance,
            marker,
            mode,
            orig_centers,
            stage_best_xy,
            best_len,
            custom_piece_angles,
        )
        if res is None:
            return False, None, None, best_len
        cand_pls, L1 = res
        return True, stage_best_xy, cand_pls, L1

    def _accept(xy: np.ndarray, cand_pls: list[Placement], L1: float) -> None:
        nonlocal best_marker, best_len, cur_L, stages_accepted
        best_len = L1
        cur_L = L1
        state[:, :2] = xy
        stages_accepted += 1
        meta = dict(marker.meta)
        meta["lbfgs_v2"] = {
            "accepted": True,
            "input_length": L0,
            "length": L1,
            "gain_mm": round(L0 - L1, 4),
            "stages_accepted": stages_accepted,
            "stages_tried": stages_tried,
            "wall_s": round(time.perf_counter() - t0, 3),
        }
        best_marker = Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), cand_pls, meta)

    f_ok = 0.0
    f_fail: float | None = None

    # Phase 1: progressive homotopy stages (e.g. 0.4% -> 0.8% -> 1.5% -> 2.5% -> 4.0%)
    for frac in stage_fracs:
        if time.perf_counter() >= deadline:
            break
        f_try = float(frac)
        if f_try <= f_ok + 1e-6:
            continue
        target_L = L0 * (1.0 - f_try)
        ok, xy, cand_pls, L1 = _attempt_target(target_L)
        if ok and xy is not None and cand_pls is not None:
            _accept(xy, cand_pls, L1)
            f_ok = max(f_try, 1.0 - best_len / L0)
        else:
            f_fail = f_try
            break

    # Phase 2: binary backoff between last accepted reduction `f_ok` and failed reduction `f_fail`
    if f_fail is not None and max_backoff > 0:
        lo, hi = f_ok, f_fail
        for _ in range(int(max_backoff)):
            if time.perf_counter() >= deadline:
                break
            mid = 0.5 * (lo + hi)
            if (mid - lo) * L0 < 0.25:
                break
            target_L = L0 * (1.0 - mid)
            ok, xy, cand_pls, L1 = _attempt_target(target_L)
            if ok and xy is not None and cand_pls is not None:
                _accept(xy, cand_pls, L1)
                lo = max(mid, 1.0 - best_len / L0)
            else:
                hi = mid

    return best_marker
