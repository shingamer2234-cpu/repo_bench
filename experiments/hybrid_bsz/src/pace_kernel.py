"""Analytic polygon relaxation with B / S / Z rotation-lock and 300s tight-gap support.

Under modes B and S (`lock_rotation=True`):
  - Angular random perturbation is skipped.
  - Angular gradient (`gradient[:, 2]`) is zeroed at every evaluation so L-BFGS-B
    only optimizes translations `(x, y)` while preserving exact piece angles.
  - Output angles are restored verbatim from input `placed` items (zero drift).

Under profile '300s' (`BOLT_PROFILE=300s`):
  - Lowers pair clearance from 1.03 mm (resolution=4, effective ~1.050 mm) to
    1.005 mm (quad_segs=8, effective ~1.010 mm) — recovering ~0.040 mm per seam
    while keeping ~100x safety margin over 1.0001 mm.
  - Uses gradual Homotopy Continuation (`0.38%` length steps) instead of single-shot
    affine crushing when excess > 0.5%, unlocking rescue in the 1.0% - 3.5% excess band.
"""
import copy
import ctypes
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
from scipy.optimize import minimize
from shapely.geometry import Polygon
from shapely import affinity
from shapely.strtree import STRtree

_HERE = Path(__file__).resolve().parent
for _cand in (_HERE, _HERE.parent, _HERE.parent.parent):
    if (_cand / "orientation.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from orientation import parse_orientation_spec  # noqa: E402


class Deadline(Exception):
    pass


def load_kernel(path=None):
    here = Path(__file__).resolve().parent
    candidates = [Path(path)] if path else [
        here / "libfast_v2.so",
        here.parent / "libfast_v2.so",
        here.parent.parent / "libfast_v2.so",
        here / "libfast.so",
        here.parent / "libfast.so",
        here.parent / "R" / "libfast.so",
        here.parent.parent / "libfast.so",
    ]
    for candidate in candidates:
        if candidate.exists():
            library = ctypes.CDLL(str(candidate))
            function = library.evaluate
            dp = ctypes.POINTER(ctypes.c_double)
            function.argtypes = [
                ctypes.c_size_t, ctypes.POINTER(ctypes.c_int32), dp, dp, dp,
                ctypes.c_double, ctypes.c_double, ctypes.c_double, dp,
            ]
            function.restype = ctypes.c_double
            return library, function
    raise FileNotFoundError("libfast.so missing: " + ", ".join(map(str, candidates)))


def kernel_evaluate(function, offsets, vertices, radii, state, length, width, wall):
    """Arrays must be C contiguous float64 (offsets int32). Returns value, gradient."""
    gradient = np.zeros_like(state)
    dp = ctypes.POINTER(ctypes.c_double)
    value = function(
        len(radii),
        offsets.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        vertices.ctypes.data_as(dp),
        radii.ctypes.data_as(dp),
        state.ctypes.data_as(dp),
        length,
        width,
        wall,
        gradient.ctypes.data_as(dp),
    )
    return float(value), gradient


def resolve_padding_params(profile: str | None = None, clearance: float | None = None, resolution: int | None = None):
    prof = (profile or os.environ.get("BOLT_PROFILE") or "120s").strip().lower()
    if prof in ("300s", "300", "finals", "aggressive"):
        default_clr, default_res = 1.005, 8
    else:
        default_clr, default_res = 1.03, 4
    clr = float(default_clr if clearance is None else clearance)
    res = int(default_res if resolution is None else resolution)
    return clr, res


def build_homotopy_schedule(extent: float, target_L: float, *, max_step_frac: float = 0.0035, max_stages: int = 10) -> list[float]:
    """Build gradual box-length shrinking schedule `[L_1, L_2, ..., target_L]`.

    For small excess (<= 0.5%), jumps directly to `target_L` in 1 stage.
    For 0.5% - 4.5% excess, steps down by ~0.38% per stage so pieces slide past
    each other smoothly instead of getting crushed into deep local-minimum overlap.
    """
    ext = float(extent)
    L = float(target_L)
    if ext <= L * 1.005:
        return [L]
    excess = (ext - L) / L
    n_steps = max(2, min(int(max_stages), int(math.ceil(excess / max(1e-4, float(max_step_frac))))))
    schedule = [ext - (ext - L) * (k / n_steps) for k in range(1, n_steps)]
    schedule.append(L)
    return schedule


def optimize(
    data,
    placed,
    target,
    deadline,
    seed,
    shape_polygon,
    stop_event=None,
    *,
    lock_rotation=None,
    kernel_eval_fn=None,
    clearance=None,
    resolution=None,
    profile=None,
):
    started = time.perf_counter()
    n = len(placed)
    spec = parse_orientation_spec(data)
    if lock_rotation is None:
        lock_rotation = spec.lock_continuous_rotation
    lock_rotation = bool(lock_rotation)
    clr, res = resolve_padding_params(profile=profile, clearance=clearance, resolution=resolution)

    diag = dict(
        attempts=0,
        evaluations=0,
        rotations=0,
        minimum_penalty=None,
        elapsed_s=0.0,
        finite_lengths=[],
        feasible=False,
        pieces=n,
        mode=spec.mode,
        lock_rotation=lock_rotation,
        clearance=clr,
        resolution=res,
        geometry="actual polygons, conservative round padding, analytic gradient",
    )
    if not n:
        return None, diag

    def check_deadline():
        if time.perf_counter() >= deadline or (stop_event is not None and stop_event.is_set()):
            raise Deadline()

    try:
        check_deadline()
        if kernel_eval_fn is None:
            library, function = load_kernel()

            def _eval(offsets, vertices, radii, shifted, L_pad, W_pad, weight):
                return kernel_evaluate(function, offsets, vertices, radii, shifted, L_pad, W_pad, weight)
        else:
            library = None
            _eval = kernel_eval_fn

        L, W = float(data["L"]), float(data["W"])
        allowance = clr / 2.0
        buffer_radius = (allowance + 1e-7) / np.cos(np.pi / (4 * res))
        centers, radii, raw, padded, initial, initial_deg = [], [], [], [], [], []
        for item in placed:
            check_deadline()
            points = np.asarray(shape_polygon(data["pieces"][item["item_id"]]), dtype=np.float64)
            center = (points.min(axis=0) + points.max(axis=0)) / 2
            local = points - center
            polygon = Polygon(local)
            if not polygon.is_valid or polygon.is_empty or polygon.area <= 0:
                raise ValueError("shape_polygon returned an invalid simple polygon")
            expanded = polygon.buffer(buffer_radius, quad_segs=res)
            if expanded.geom_type != "Polygon" or expanded.interiors:
                raise ValueError("buffer must produce one polygon without holes")
            coords = np.asarray(expanded.exterior.coords[:-1], dtype=np.float64)
            signed = np.sum(
                coords[:, 0] * np.roll(coords[:, 1], -1) - coords[:, 1] * np.roll(coords[:, 0], -1)
            )
            if signed < 0:
                coords = coords[::-1]
            radius = max(1.0, float(np.linalg.norm(local, axis=1).max()))
            deg = float(item["transformation"]["rotation"])
            angle = np.deg2rad(deg)
            c, s = np.cos(angle), np.sin(angle)
            xy = center @ np.array([[c, s], [-s, c]]) + np.asarray(item["transformation"]["translation"])
            centers.append(center)
            radii.append(radius)
            raw.append(polygon)
            padded.append(coords)
            initial.append([xy[0], xy[1], angle * radius])
            initial_deg.append(deg)

        radii = np.ascontiguousarray(radii, dtype=np.float64)
        initial = np.asarray(initial, dtype=np.float64)
        offsets = np.asarray([0] + list(np.cumsum([len(p) for p in padded])), dtype=np.int32)
        vertices = np.ascontiguousarray(np.concatenate(padded), dtype=np.float64)
        rng = np.random.default_rng(seed)
        state = initial.copy()
        extent = max(
            affinity.translate(
                affinity.rotate(raw[i], state[i, 2] / radii[i], origin=(0, 0), use_radians=True),
                *state[i, :2],
            ).bounds[2]
            for i in range(n)
        )
        prof_name = (profile or os.environ.get("BOLT_PROFILE") or "120s").strip().lower()
        use_homotopy = prof_name in ("300s", "300", "finals", "aggressive") and extent > L * 1.005
        schedule = build_homotopy_schedule(extent, L) if use_homotopy else [L]
        diag["homotopy_stages"] = len(schedule)

        if seed:
            state[:, :2] += rng.normal(0, 0.5, (n, 2))
            if not lock_rotation:
                state[:, 2] += rng.normal(0, 1.0, n)

        best_state, best_score = None, float("inf")
        weight = 10.0
        history = []
        diag["pace"] = {"stopped": False, "samples": history}
        prev_L = max(extent, L)

        for stage_idx, L_curr in enumerate(schedule):
            check_deadline()
            is_final = stage_idx == len(schedule) - 1
            if prev_L > L_curr:
                state[:, 0] *= float(L_curr) / float(prev_L)
            prev_L = float(L_curr)
            if lock_rotation:
                state[:, 2] = initial[:, 2]

            stage_best_score = float("inf")
            stage_best_state = state.copy()
            stale = 0
            tick = time.perf_counter()
            tols = (1e-8, 1e-11, 1e-14) if is_final else (1e-7,)
            max_it = 350 if is_final else 130

            for tolerance in tols:
                check_deadline()
                diag["attempts"] += 1

                def evaluate(flat):
                    nonlocal best_score, best_state, stage_best_score, stage_best_state, stale, tick
                    check_deadline()
                    current = np.ascontiguousarray(flat.reshape(n, 3))
                    if lock_rotation:
                        current[:, 2] = initial[:, 2]
                    shifted = current.copy()
                    shifted[:, :2] += allowance
                    value, gradient = _eval(
                        offsets, vertices, radii, shifted, float(L_curr) + 2 * allowance, W + 2 * allowance, weight
                    )
                    diag["evaluations"] += 1
                    if not np.isfinite(value) or not np.all(np.isfinite(gradient)):
                        raise ValueError("kernel returned nonfinite objective or gradient")
                    if lock_rotation:
                        gradient = np.array(gradient, dtype=np.float64, copy=True)
                        gradient[:, 2] = 0.0
                    if value < stage_best_score:
                        stage_best_score, stage_best_state = value, current.copy()
                    if is_final and value < best_score:
                        best_score, best_state = value, current.copy()
                    now = time.perf_counter()
                    if is_final and (not history or now - tick >= 2.0):
                        tick = now
                        history.append((round(now - started, 3), float(best_score)))
                        if len(history) >= 4 and best_score > 1e-6 and diag["evaluations"] >= 80:
                            previous = history[-4][1]
                            gain = (previous - best_score) / max(previous, 1e-12)
                            stale = stale + 1 if gain < 0.01 else 0
                            if stale >= 2 and deadline - now > 0.5:
                                diag["pace"].update(
                                    stopped=True, gain6=float(gain), remaining=round(deadline - now, 3)
                                )
                                raise Deadline()
                    return value, gradient.ravel()

                result = minimize(
                    evaluate,
                    state.ravel(),
                    jac=True,
                    method="L-BFGS-B",
                    options=dict(maxiter=max_it, maxls=25, ftol=tolerance, gtol=1e-7, maxcor=12),
                )
                state = stage_best_state.copy()
                if lock_rotation:
                    state[:, 2] = initial[:, 2]
                diag["last_message"] = str(result.message)
                if is_final and best_score < 1e-12:
                    break
                if (not is_final) and stage_best_score < 1e-5:
                    break

            # If an intermediate homotopy stage cannot relieve deep overlap, don't burn remaining budget
            if (not is_final) and stage_best_score > 250.0:
                best_state = state.copy()
                best_score = float(stage_best_score)
                break
            if is_final and best_state is None:
                best_state = stage_best_state.copy()
                best_score = float(stage_best_score)
    except Deadline:
        diag["deadline"] = not diag.get("pace", {}).get("stopped", False)
    except (OSError, ValueError) as error:
        diag["error"] = str(error)

    if "best_state" not in locals() or best_state is None:
        diag["elapsed_s"] = time.perf_counter() - started
        return None, diag
    if lock_rotation:
        best_state[:, 2] = initial[:, 2]
    diag["minimum_penalty"] = float(best_score)
    diag["rotations"] = int(np.count_nonzero(np.abs(best_state[:, 2] - initial[:, 2]) > 1e-6))
    out = copy.deepcopy(placed)
    actual = []
    for i, item in enumerate(out):
        if lock_rotation:
            deg_out = initial_deg[i]
            angle = np.deg2rad(deg_out)
        else:
            angle = best_state[i, 2] / radii[i]
            deg_out = float(np.rad2deg(angle))
        c, s = np.cos(angle), np.sin(angle)
        trans = best_state[i, :2] - centers[i] @ np.array([[c, s], [-s, c]])
        item["transformation"] = dict(rotation=deg_out, translation=trans.tolist())
        actual.append(
            affinity.translate(
                affinity.rotate(raw[i], angle, origin=(0, 0), use_radians=True),
                *best_state[i, :2],
            )
        )
    bounds = np.asarray([p.bounds for p in actual])
    diag["finite_lengths"] = [float(bounds[:, 2].max())]
    inside = bool(np.all(bounds[:, :2] >= -1e-8) and np.all(bounds[:, 2:] <= [L + 1e-8, W + 1e-8]))
    pairs = STRtree(actual).query(actual, predicate="dwithin", distance=1.0001)
    left, right = pairs[:, pairs[0] < pairs[1]]
    diag["feasible"] = inside and all(actual[i].distance(actual[j]) >= 1.0001 for i, j in zip(left, right))
    diag["elapsed_s"] = time.perf_counter() - started
    return out, diag
