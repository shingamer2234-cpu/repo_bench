"""Coupled Rigid-Body (dx, dy, dtheta) Sequential Linear Programming (SLP) Compactor.

Uses scipy.optimize.linprog (HiGHS) with exact separating-hyperplane contact cuts
and exact Shapely rigid-body line-search backtracking to simultaneously translate
and micro-rotate ALL polygons in a strip — breaking single-item GLS gridlock
without needing NFP computation.

Guaranteed zero overlap (exact clearance >= MIN_ACCEPT_GAP > 1.0001 mm) and
monotonic strip-length reduction.
"""
from __future__ import annotations

import math
import threading
import time
from typing import Any

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csc_matrix
from shapely.geometry import Point, Polygon, box
from shapely.ops import nearest_points
from shapely.strtree import STRtree

try:
    from finals_core.cop.milp_planner import HIGHS_LOCK as _HIGHS_LOCK
except Exception:  # pragma: no cover
    _HIGHS_LOCK = threading.Lock()

TARGET_GAP = 1.0006
MIN_ACCEPT_GAP = 1.0003


def _transform_poly(verts_np: np.ndarray, angle_deg: float, tx: float, ty: float) -> np.ndarray:
    t = math.radians(angle_deg)
    c, s = math.cos(t), math.sin(t)
    x = verts_np[:, 0] * c - verts_np[:, 1] * s + tx
    y = verts_np[:, 0] * s + verts_np[:, 1] * c + ty
    return np.column_stack((x, y))


def _apply_rigid_delta(
    angle_deg: float, tx: float, ty: float, cx: float, cy: float, dx: float, dy: float, dtheta_rad: float
) -> tuple[float, float, float]:
    """Compose rigid rotation by dtheta_rad around (cx, cy) + translation (dx, dy) into (new_deg, new_tx, new_ty)."""
    new_deg = (angle_deg + math.degrees(dtheta_rad)) % 360.0
    c, s = math.cos(dtheta_rad), math.sin(dtheta_rad)
    # Rotating point p by dtheta around c=(cx,cy) then + (dx,dy):
    # p' = c + R(dtheta)(p - c) + (dx, dy)
    # Applied to p = R(angle)*v + (tx, ty):
    # new_t = c + R(dtheta)((tx, ty) - c) + (dx, dy)
    rx, ry = tx - cx, ty - cy
    new_tx = cx + (c * rx - s * ry) + dx
    new_ty = cy + (s * rx + c * ry) + dy
    return float(new_deg), float(new_tx), float(new_ty)


def _build_state(
    placed_tuples: list[tuple[str, float, float, float]],
    pieces: dict[str, Any],
    verts_cache: dict[str, np.ndarray],
) -> tuple[list[Any], list[float], np.ndarray, np.ndarray, list[np.ndarray]]:
    """Build Shapely geometries, radii, centroids (N,2), bounds (N,4), and world vertices."""
    geoms: list[Any] = []
    radii: list[float] = []
    centroids = np.zeros((len(placed_tuples), 2), dtype=float)
    bounds = np.zeros((len(placed_tuples), 4), dtype=float)
    world_verts: list[np.ndarray] = []

    for i, (pid, ang, tx, ty) in enumerate(placed_tuples):
        p = pieces[pid]
        if p.radius:
            r = float(p.radius)
            geoms.append(Point(tx, ty))
            radii.append(r)
            centroids[i] = (tx, ty)
            bounds[i] = (tx - r, ty - r, tx + r, ty + r)
            world_verts.append(np.empty((0, 2), dtype=float))
        else:
            pts = _transform_poly(verts_cache[pid], ang, tx, ty)
            poly = Polygon(pts)
            geoms.append(poly)
            radii.append(0.0)
            c = poly.centroid
            centroids[i] = (c.x, c.y)
            bounds[i] = (float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max()))
            world_verts.append(pts)
    return geoms, radii, centroids, bounds, world_verts


def _check_feasible(
    geoms: list[Any], radii: list[float], bounds: np.ndarray, width: float, min_gap: float
) -> tuple[bool, list[tuple[int, int]]]:
    """Exact bounds + STRtree pairwise clearance check; returns (ok, colliding_pairs)."""
    if len(geoms) == 0:
        return True, []
    if bounds[:, 0].min() < -1e-6 or bounds[:, 1].min() < -1e-6 or bounds[:, 3].max() > width + 1e-6:
        return False, []
    proxies = [box(b[0], b[1], b[2], b[3]) for b in bounds]
    tree = STRtree(proxies)
    bad_pairs: list[tuple[int, int]] = []
    pad = min_gap + 0.05
    for i, b in enumerate(bounds):
        q = box(b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
        for j in tree.query(q):
            jj = int(j)
            if jj <= i:
                continue
            d = float(geoms[i].distance(geoms[jj])) - radii[i] - radii[jj]
            if d < min_gap:
                bad_pairs.append((i, jj))
                if len(bad_pairs) >= 32:
                    return False, bad_pairs
    return len(bad_pairs) == 0, bad_pairs


def _run_slp_pass(
    cur: list[tuple[str, float, float, float]],
    pieces: dict[str, Any],
    verts_cache: dict[str, np.ndarray],
    width: float,
    target_length: float,
    *,
    allow_rotation: bool,
    max_iters: int,
    deadline: float,
    target_gap: float,
    min_accept_gap: float,
    init_delta_xy: float,
    init_delta_th: float,
) -> tuple[list[tuple[str, float, float, float]], float, int, int]:
    n = len(cur)
    geoms, radii, centroids, bounds, world_verts = _build_state(cur, pieces, verts_cache)
    best_ext = float(bounds[:, 2].max())
    best_cur = list(cur)
    delta_xy = float(init_delta_xy)
    delta_th = float(init_delta_th) if allow_rotation else 0.0
    extra_pairs: set[tuple[int, int]] = set()
    accepted_iters = 0
    total_iters = 0

    for _ in range(max_iters):
        if time.perf_counter() >= deadline - 0.12 or best_ext <= target_length - 1e-4:
            break
        total_iters += 1

        n_vars = (3 * n + 1) if allow_rotation else (2 * n + 1)
        l_idx = n_vars - 1
        c_obj = np.zeros(n_vars, dtype=float)
        c_obj[l_idx] = 1.0
        c_obj[:n] = 1e-4 / max(1, n)

        rows: list[int] = []
        cols: list[int] = []
        vals: list[float] = []
        rhs: list[float] = []
        r_idx = 0

        def _add_row(entries: list[tuple[int, float]], ub_val: float) -> None:
            nonlocal r_idx
            for col_i, val in entries:
                if abs(val) > 1e-12:
                    rows.append(r_idx)
                    cols.append(col_i)
                    vals.append(val)
            rhs.append(float(ub_val))
            r_idx += 1

        # 1. Boundary constraints (with exact 2nd-order safety buffer when rotating).
        margin_v = delta_xy + 4.0
        for i in range(n):
            cx, cy = centroids[i]
            if radii[i] > 0.0:
                r = radii[i]
                _add_row([(i, -1.0)], cx - r)
                _add_row([(i, 1.0), (l_idx, -1.0)], -cx - r)
                _add_row([(n + i, -1.0)], cy - r)
                _add_row([(n + i, 1.0)], width - r - cy)
            elif not allow_rotation:
                b = bounds[i]
                _add_row([(i, -1.0)], float(b[0]))
                _add_row([(i, 1.0), (l_idx, -1.0)], -float(b[2]))
                _add_row([(n + i, -1.0)], float(b[1]))
                _add_row([(n + i, 1.0)], float(width - b[3]))
            else:
                pts = world_verts[i]
                b = bounds[i]
                mask = (
                    (pts[:, 0] <= b[0] + margin_v)
                    | (pts[:, 0] >= b[2] - margin_v)
                    | (pts[:, 1] <= b[1] + margin_v)
                    | (pts[:, 1] >= b[3] - margin_v)
                )
                sel = pts[mask]
                if len(sel) > 20:
                    stride = max(1, len(sel) // 16)
                    idx_ext = {
                        int(np.argmin(pts[:, 0])),
                        int(np.argmax(pts[:, 0])),
                        int(np.argmin(pts[:, 1])),
                        int(np.argmax(pts[:, 1])),
                    }
                    sel = np.vstack((pts[sorted(idx_ext)], sel[::stride]))
                for vx, vy in sel:
                    rx, ry = float(vx - cx), float(vy - cy)
                    quad_pad = 0.55 * math.hypot(rx, ry) * (delta_th ** 2)
                    _add_row([(i, -1.0), (2 * n + i, ry)], float(vx) - quad_pad)
                    _add_row([(i, 1.0), (2 * n + i, -ry), (l_idx, -1.0)], -float(vx) - quad_pad)
                    _add_row([(n + i, -1.0), (2 * n + i, -rx)], float(vy) - quad_pad)
                    _add_row([(n + i, 1.0), (2 * n + i, rx)], float(width - vy) - quad_pad)

        # 2. Pairwise separating-hyperplane constraints via STRtree!
        proxies = [box(b[0], b[1], b[2], b[3]) for b in bounds]
        tree = STRtree(proxies)
        search_r = 2.0 * delta_xy + target_gap + 1.5
        seen_pairs: set[tuple[int, int]] = set()

        def _add_pair_cut(i: int, j: int) -> None:
            p_i, p_j = nearest_points(geoms[i], geoms[j])
            dx_p = float(p_j.x - p_i.x)
            dy_p = float(p_j.y - p_i.y)
            dist = math.hypot(dx_p, dy_p)
            if dist < 1e-9:
                return
            g_ij = dist - radii[i] - radii[j]
            if g_ij > search_r:
                return
            nx, ny = dx_p / dist, dy_p / dist
            if not allow_rotation:
                _add_row([(i, nx), (n + i, ny), (j, -nx), (n + j, -ny)], g_ij - target_gap)
            else:
                rix, riy = float(p_i.x - centroids[i, 0]), float(p_i.y - centroids[i, 1])
                rjx, rjy = float(p_j.x - centroids[j, 0]), float(p_j.y - centroids[j, 1])
                quad_pad = 0.55 * (math.hypot(rix, riy) + math.hypot(rjx, rjy)) * (delta_th ** 2)
                ti_coeff = (ny * rix - nx * riy) if radii[i] == 0.0 else 0.0
                tj_coeff = -(ny * rjx - nx * rjy) if radii[j] == 0.0 else 0.0
                _add_row(
                    [
                        (i, nx),
                        (n + i, ny),
                        (2 * n + i, ti_coeff),
                        (j, -nx),
                        (n + j, -ny),
                        (2 * n + j, tj_coeff),
                    ],
                    g_ij - target_gap - quad_pad,
                )

        for i, b in enumerate(bounds):
            q = box(b[0] - search_r, b[1] - search_r, b[2] + search_r, b[3] + search_r)
            for j in tree.query(q):
                jj = int(j)
                if jj <= i:
                    continue
                seen_pairs.add((i, jj))
                _add_pair_cut(i, jj)
        for i, j in extra_pairs:
            if (i, j) not in seen_pairs:
                _add_pair_cut(i, j)

        if allow_rotation:
            var_bounds = (
                [(-delta_xy, delta_xy)] * n
                + [(-delta_xy, delta_xy)] * n
                + [((0.0, 0.0) if radii[i] > 0.0 else (-delta_th, delta_th)) for i in range(n)]
                + [(0.0, best_ext + 1e-3)]
            )
        else:
            var_bounds = [(-delta_xy, delta_xy)] * (2 * n) + [(0.0, best_ext + 1e-3)]

        A_ub = csc_matrix((vals, (rows, cols)), shape=(r_idx, n_vars))
        b_ub = np.asarray(rhs, dtype=float)

        with _HIGHS_LOCK:
            res = linprog(
                c_obj,
                A_ub=A_ub,
                b_ub=b_ub,
                bounds=var_bounds,
                method="highs",
                options={"time_limit": max(0.2, min(1.5, deadline - time.perf_counter()))},
            )
        if not res.success or res.x is None:
            delta_xy *= 0.5
            delta_th *= 0.5
            if delta_xy < 0.05:
                break
            continue

        sol = res.x
        dxs = sol[:n]
        dys = sol[n : 2 * n]
        dths = sol[2 * n : 3 * n] if allow_rotation else np.zeros(n, dtype=float)
        if float(np.max(np.abs(dxs))) < 1e-5 and float(np.max(np.abs(dys))) < 1e-5:
            break

        step_accepted = False
        cur_sum_x = float(bounds[:, 2].sum())
        last_bad: list[tuple[int, int]] = []

        for alpha in (1.0, 0.5, 0.25, 0.125, 0.0625):
            if time.perf_counter() >= deadline:
                break
            cand_cur: list[tuple[str, float, float, float]] = []
            for i, (pid, ang, tx, ty) in enumerate(cur):
                if (not allow_rotation) or radii[i] > 0.0:
                    cand_cur.append((pid, ang, tx + alpha * float(dxs[i]), ty + alpha * float(dys[i])))
                else:
                    na, ntx, nty = _apply_rigid_delta(
                        ang,
                        tx,
                        ty,
                        float(centroids[i, 0]),
                        float(centroids[i, 1]),
                        alpha * float(dxs[i]),
                        alpha * float(dys[i]),
                        alpha * float(dths[i]),
                    )
                    cand_cur.append((pid, na, ntx, nty))

            c_geoms, c_radii, c_cents, c_bounds, c_verts = _build_state(cand_cur, pieces, verts_cache)
            cx0 = float(c_bounds[:, 0].min())
            if cx0 > 1e-7:
                cand_cur = [(pid, ang, tx - cx0, ty) for pid, ang, tx, ty in cand_cur]
                c_geoms, c_radii, c_cents, c_bounds, c_verts = _build_state(cand_cur, pieces, verts_cache)

            c_ext = float(c_bounds[:, 2].max())
            if c_ext > best_ext + 1e-4:
                continue

            ok_c, bad_pairs = _check_feasible(c_geoms, c_radii, c_bounds, width, min_accept_gap)
            if ok_c and (c_ext < best_ext - 1e-4 or float(c_bounds[:, 2].sum()) < cur_sum_x - 1e-2):
                cur = cand_cur
                geoms, radii, centroids, bounds, world_verts = c_geoms, c_radii, c_cents, c_bounds, c_verts
                if c_ext < best_ext:
                    best_ext = c_ext
                    best_cur = list(cur)
                accepted_iters += 1
                step_accepted = True
                if alpha == 1.0:
                    delta_xy = min(15.0 if not allow_rotation else 5.0, delta_xy * 1.25)
                    delta_th = min(0.015, delta_th * 1.1) if allow_rotation else 0.0
                else:
                    delta_xy = max(0.1, delta_xy * alpha)
                    delta_th = max(0.0005, delta_th * alpha) if allow_rotation else 0.0
                break
            last_bad = bad_pairs

        if not step_accepted:
            for pair in last_bad:
                extra_pairs.add(pair)
            delta_xy *= 0.5
            delta_th *= 0.5
            if delta_xy < 0.05:
                break

    return best_cur, best_ext, total_iters, accepted_iters


def slp_compact_strip(
    placed_tuples: list[tuple[str, float, float, float]],
    pieces: dict[str, Any],
    width: float,
    target_length: float,
    *,
    allow_rotation: bool = True,
    max_iters: int = 12,
    time_budget_s: float = 6.0,
    target_gap: float = TARGET_GAP,
    min_accept_gap: float = MIN_ACCEPT_GAP,
) -> tuple[list[tuple[str, float, float, float]], float, dict[str, Any]]:
    """Two-stage Coupled Rigid-Body SLP via HiGHS:
      Stage 1: Pure (dx, dy) translation SLP (zero 2nd-order curvature, large steps).
      Stage 2: Coupled (dx, dy, dtheta) SLP with exact quadratic rotation safety buffer.
    """
    t0 = time.perf_counter()
    deadline = t0 + float(time_budget_s)
    n = len(placed_tuples)
    if n == 0:
        return list(placed_tuples), 0.0, {"iters": 0, "gain_mm": 0.0}

    verts_cache = {
        pid: np.asarray(p.vertices, dtype=float)
        for pid, p in pieces.items()
        if not p.radius
    }

    cur = list(placed_tuples)
    geoms, radii, _, bounds, _ = _build_state(cur, pieces, verts_cache)
    x0 = float(bounds[:, 0].min())
    if abs(x0) > 1e-9:
        cur = [(pid, ang, tx - x0, ty) for pid, ang, tx, ty in cur]
        geoms, radii, _, bounds, _ = _build_state(cur, pieces, verts_cache)

    init_ext = float(bounds[:, 2].max())
    ok_init, _ = _check_feasible(geoms, radii, bounds, width, min_accept_gap)
    if not ok_init:
        return cur, init_ext, {"iters": 0, "gain_mm": 0.0, "skip": "init_infeasible"}

    # Stage 1: Pure 2D translation SLP (up to 45% of budget)
    it1_max = max(3, max_iters // 2)
    dl1 = min(deadline, t0 + time_budget_s * (0.45 if allow_rotation else 1.0))
    cur, ext1, t1, a1 = _run_slp_pass(
        cur,
        pieces,
        verts_cache,
        width,
        target_length,
        allow_rotation=False,
        max_iters=it1_max,
        deadline=dl1,
        target_gap=target_gap,
        min_accept_gap=min_accept_gap,
        init_delta_xy=10.0,
        init_delta_th=0.0,
    )

    # Stage 2: Coupled (dx, dy, dtheta) SLP with remaining budget!
    t2 = a2 = 0
    ext2 = ext1
    if allow_rotation and ext1 > target_length - 1e-4 and time.perf_counter() < deadline - 0.2:
        cur, ext2, t2, a2 = _run_slp_pass(
            cur,
            pieces,
            verts_cache,
            width,
            target_length,
            allow_rotation=True,
            max_iters=max(3, max_iters - it1_max),
            deadline=deadline,
            target_gap=target_gap,
            min_accept_gap=min_accept_gap,
            init_delta_xy=2.5,
            init_delta_th=0.008,
        )

    return cur, ext2, {
        "iters": t1 + t2,
        "accepted": a1 + a2,
        "init_ext": round(init_ext, 3),
        "trans_ext": round(ext1, 3),
        "final_ext": round(ext2, 3),
        "gain_mm": round(init_ext - ext2, 3),
        "wall_s": round(time.perf_counter() - t0, 3),
    }
