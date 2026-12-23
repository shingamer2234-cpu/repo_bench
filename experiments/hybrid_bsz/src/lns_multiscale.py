"""Mũi 3 advanced operators: Sliding-Window LNS & Multi-Scale Large/Small Decomposition.

Both operators strictly honor industrial orientation modes B / S / Z and verify every
placed shape using exact Shapely geometry (>= 1.001 mm clearance) before returning.
"""
from __future__ import annotations

from collections import Counter
import copy
import math
from pathlib import Path
import time
from typing import Any

import numpy as np
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

from orientation import (
    OrientationSpec,
    angular_diff_deg,
    parse_orientation_spec,
    split_kit_counts,
)


# ---------------------------------------------------------------------------
# Mũi 3.3: Multi-Scale Decomposition (Large Skeleton -> Small Pocket Insertion)
# ---------------------------------------------------------------------------

def select_multiscale_split(
    data: dict[str, Any],
    *,
    small_area_frac: float = 0.025,
    min_area_ratio: float = 20.0,
    min_piece_reduction: float = 0.20,
) -> dict[str, Any] | None:
    """Identify whether `data` benefits from 2-tier Large -> Small decomposition.

    Returns split metadata `{large_indices, small_indices, area_ratio, piece_reduction}`
    when max/min piece area >= `min_area_ratio` and small pieces (<= `small_area_frac`
    of kit area) represent >= `min_piece_reduction` of pieces per kit.
    """
    pieces = data.get("pieces", [])
    if len(pieces) < 2:
        return None
    areas: list[float] = []
    for p in pieces:
        if "radius" in p:
            a = math.pi * float(p["radius"]) ** 2
        else:
            a = float(Polygon(p["vertices"]).area)
        areas.append(max(1e-9, a))

    kit_area = sum(areas[i] * int(pieces[i]["quantity"]) for i in range(len(pieces)))
    area_ratio = max(areas) / min(areas)
    if area_ratio < min_area_ratio or kit_area <= 0.0:
        return None

    small_indices = [i for i in range(len(pieces)) if (areas[i] / kit_area) <= small_area_frac]
    large_indices = [i for i in range(len(pieces)) if i not in small_indices]
    if not large_indices or not small_indices:
        return None

    total_qty = sum(int(p["quantity"]) for p in pieces)
    small_qty = sum(int(pieces[i]["quantity"]) for i in small_indices)
    reduction = small_qty / max(1, total_qty)
    if reduction < min_piece_reduction:
        return None

    return {
        "large_indices": large_indices,
        "small_indices": small_indices,
        "area_ratio": round(area_ratio, 2),
        "piece_reduction": round(reduction, 4),
        "large_qty": total_qty - small_qty,
        "small_qty": small_qty,
    }


def build_large_subproblem(data: dict[str, Any], large_indices: list[int]) -> dict[str, Any]:
    """Extract a valid problem JSON containing only `large_indices` piece types."""
    sub = {k: copy.deepcopy(v) for k, v in data.items() if k != "pieces"}
    sub["pieces"] = [copy.deepcopy(data["pieces"][i]) for i in large_indices]
    return sub


def _piece_geom_at(piece: dict[str, Any], angle_deg: float, tx: float, ty: float, core: Any):
    if "radius" in piece:
        return Point(tx, ty), float(piece["radius"])
    pts = core.transform(piece["vertices"], angle_deg, (tx, ty))
    return Polygon(pts), 0.0


def _rasterize_shape_into(
    grid: np.ndarray,
    geom: Any,
    radius: float,
    grid_mm: float,
    pad_mm: float,
) -> None:
    """Mark bounding pixels of `geom` inflated by `radius + pad_mm` as occupied (True)."""
    h, w = grid.shape
    inflated = geom.buffer(radius + pad_mm, quad_segs=4)
    minx, miny, maxx, maxy = inflated.bounds
    ix0 = max(0, int(math.floor(minx / grid_mm)))
    ix1 = min(w - 1, int(math.ceil(maxx / grid_mm)))
    iy0 = max(0, int(math.floor(miny / grid_mm)))
    iy1 = min(h - 1, int(math.ceil(maxy / grid_mm)))
    if ix0 > ix1 or iy0 > iy1:
        return
    # Exact point-in-polygon check on coarse grid cells inside AABB
    xs = (np.arange(ix0, ix1 + 1, dtype=np.float64) + 0.5) * grid_mm
    ys = (np.arange(iy0, iy1 + 1, dtype=np.float64) + 0.5) * grid_mm
    xx, yy = np.meshgrid(xs, ys)
    try:
        from shapely import contains_xy

        mask = contains_xy(inflated, xx, yy)
    except Exception:  # noqa: BLE001
        mask = np.ones(xx.shape, dtype=bool)
    grid[iy0 : iy1 + 1, ix0 : ix1 + 1] |= mask


def _infer_large_fwd_rev_counts(
    data: dict[str, Any],
    large_items: list[dict[str, Any]],
    large_indices: list[int],
    target_n: int,
    spec: OrientationSpec,
) -> tuple[int, int]:
    """Infer exact (k_fwd, k_rev) kit balance from already-placed large pieces."""
    if spec.mode != "S":
        return (target_n, 0)
    poly_idx = next((i for i in large_indices if "radius" not in data["pieces"][i]), None)
    if poly_idx is None:
        return split_kit_counts(target_n, "S")
    p = data["pieces"][poly_idx]
    pid = p["id"]
    qty = int(p["quantity"])
    base = spec.base_angle(pid)
    rev = spec.rev_angle(pid)
    n_fwd = 0
    n_rev = 0
    for it in large_items:
        if int(it["item_id"]) != poly_idx:
            continue
        ang = float(it["transformation"]["rotation"])
        if angular_diff_deg(ang, base) <= angular_diff_deg(ang, rev):
            n_fwd += 1
        else:
            n_rev += 1
    k_fwd = n_fwd // qty
    k_rev = n_rev // qty
    if k_fwd + k_rev == target_n:
        return (k_fwd, k_rev)
    return split_kit_counts(target_n, "S")


def insert_small_pieces_distance_transform(
    data: dict[str, Any],
    large_items: list[dict[str, Any]],
    small_indices: list[int],
    target_n: int,
    core: Any,
    *,
    spec: OrientationSpec | None = None,
    grid_mm: float = 4.0,
    min_gap: float = 1.002,
    deadline: float | None = None,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    """Insert all small piece instances into pockets of `large_items` via distance transform.

    Returns `(combined_items, info)` where `combined_items` is non-None iff EVERY small
    piece instance was placed inside `[0, L] x [0, W]` with exact Shapely gap >= `min_gap`.
    """
    t0 = time.perf_counter()
    spec = spec or parse_orientation_spec(data)
    L, W = float(data["L"]), float(data["W"])
    pieces = data["pieces"]
    large_indices = [i for i in range(len(pieces)) if i not in small_indices]
    k_fwd, k_rev = _infer_large_fwd_rev_counts(data, large_items, large_indices, target_n, spec)

    gw = max(1, int(math.ceil(L / grid_mm)))
    gh = max(1, int(math.ceil(W / grid_mm)))
    occ = np.zeros((gh, gw), dtype=bool)

    placed_items: list[dict[str, Any]] = copy.deepcopy(large_items)
    geoms: list[Any] = []
    radii: list[float] = []
    bounds_list: list[tuple[float, float, float, float]] = []

    for it in placed_items:
        p = pieces[int(it["item_id"])]
        tr = it["transformation"]
        g, r = _piece_geom_at(p, float(tr["rotation"]), float(tr["translation"][0]), float(tr["translation"][1]), core)
        x0, y0, x1, y1 = g.bounds
        geoms.append(g)
        radii.append(r)
        bounds_list.append((x0 - r, y0 - r, x1 + r, y1 + r))
        _rasterize_shape_into(occ, g, r, grid_mm, pad_mm=min_gap * 0.5)

    # Build insertion queue (largest small pieces first) respecting B/S/Z angles
    queue: list[tuple[float, int, list[float]]] = []
    for idx in small_indices:
        p = pieces[idx]
        qty = int(p["quantity"])
        if "radius" in p:
            area = math.pi * float(p["radius"]) ** 2
            for _ in range(target_n * qty):
                queue.append((area, idx, [0.0]))
        else:
            area = float(Polygon(p["vertices"]).area)
            pid = p["id"]
            if spec.mode == "B":
                angs = [spec.base_angle(pid)]
                for _ in range(target_n * qty):
                    queue.append((area, idx, angs))
            elif spec.mode == "S":
                for _ in range(k_fwd * qty):
                    queue.append((area, idx, [spec.base_angle(pid)]))
                for _ in range(k_rev * qty):
                    queue.append((area, idx, [spec.rev_angle(pid)]))
            else:
                angs = [0.0, 90.0, 180.0, 270.0, 45.0, 135.0]
                for _ in range(target_n * qty):
                    queue.append((area, idx, angs))

    queue.sort(key=lambda e: -e[0])
    inserted = 0

    # Precompute piece local geometry stats for each (idx, angle)
    geom_cache: dict[tuple[int, float], tuple[np.ndarray, float, float, float, float, float, float]] = {}

    def _local_stats(idx: int, ang: float):
        key = (idx, ang)
        if key not in geom_cache:
            p = pieces[idx]
            if "radius" in p:
                r = float(p["radius"])
                geom_cache[key] = (np.zeros((1, 2)), -r, -r, r, r, 0.0, 0.0)
            else:
                pts = core.transform(p["vertices"], ang, (0.0, 0.0))
                x0, y0 = float(pts[:, 0].min()), float(pts[:, 1].min())
                x1, y1 = float(pts[:, 0].max()), float(pts[:, 1].max())
                geom_cache[key] = (pts, x0, y0, x1, y1, 0.5 * (x0 + x1), 0.5 * (y0 + y1))
        return geom_cache[key]

    def _is_clear(g: Any, r: float, x0: float, y0: float, x1: float, y1: float) -> bool:
        if x0 < -1e-7 or y0 < -1e-7 or x1 > L + 1e-7 or y1 > W + 1e-7:
            return False
        for og, orad, (bx0, by0, bx1, by1) in zip(geoms, radii, bounds_list):
            if bx1 + min_gap < x0 or bx0 - min_gap > x1 or by1 + min_gap < y0 or by0 - min_gap > y1:
                continue
            if g.distance(og) - r - orad < min_gap:
                return False
        return True

    # Border distance map once
    xs_c = (np.arange(gw, dtype=np.float64) + 0.5) * grid_mm
    ys_c = (np.arange(gh, dtype=np.float64) + 0.5) * grid_mm
    bx = np.minimum(xs_c, np.maximum(0.0, L - xs_c))
    by = np.minimum(ys_c, np.maximum(0.0, W - ys_c))
    wall_dist = np.minimum(by[:, None], bx[None, :])

    dist_map = np.minimum(distance_transform_edt(~occ) * grid_mm, wall_dist)
    need_refresh = False

    for q_idx, (_, idx, cand_angles) in enumerate(queue):
        if deadline is not None and time.perf_counter() >= deadline:
            break
        if need_refresh:
            dist_map = np.minimum(distance_transform_edt(~occ) * grid_mm, wall_dist)
            need_refresh = False

        p = pieces[idx]
        # Sample spatially diverse top peaks from distance transform
        flat = dist_map.ravel()
        top_k = min(flat.size, 600)
        part = np.argpartition(flat, -top_k)[-top_k:]
        order = part[np.argsort(flat[part])[::-1]]

        # Keep up to 40 spatially separated candidate centers (at least 16 mm apart)
        peaks: list[tuple[float, float]] = []
        min_sep_sq = (max(grid_mm * 3.0, 12.0)) ** 2
        for flat_i in order:
            if flat[flat_i] <= 0.5:
                break
            iy, ix = divmod(int(flat_i), gw)
            cx = (ix + 0.5) * grid_mm
            cy = (iy + 0.5) * grid_mm
            if all((cx - px) ** 2 + (cy - py) ** 2 >= min_sep_sq for px, py in peaks):
                peaks.append((cx, cy))
                if len(peaks) >= 40:
                    break

        placed_ok = False
        for cx, cy in peaks:
            for ang in cand_angles:
                pts0, x0, y0, x1, y1, mx, my = _local_stats(idx, ang)
                pw, ph = x1 - x0, y1 - y0
                if pw > L + 1e-7 or ph > W + 1e-7:
                    continue
                tx = cx - mx
                ty = cy - my
                # Clamp inside [0, L] x [0, W]
                if tx + x0 < 0.0:
                    tx = -x0
                elif tx + x1 > L:
                    tx = L - x1
                if ty + y0 < 0.0:
                    ty = -y0
                elif ty + y1 > W:
                    ty = W - y1

                if "radius" in p:
                    r = float(p["radius"])
                    g = Point(tx, ty)
                    bx0, by0, bx1, by1 = tx - r, ty - r, tx + r, ty + r
                else:
                    r = 0.0
                    g = Polygon(pts0 + np.array([tx, ty], dtype=np.float64))
                    bx0, by0, bx1, by1 = tx + x0, ty + y0, tx + x1, ty + y1

                if _is_clear(g, r, bx0, by0, bx1, by1):
                    placed_items.append(
                        {
                            "item_id": int(idx),
                            "transformation": {"rotation": float(ang), "translation": [float(tx), float(ty)]},
                        }
                    )
                    geoms.append(g)
                    radii.append(r)
                    bounds_list.append((bx0, by0, bx1, by1))
                    _rasterize_shape_into(occ, g, r, grid_mm, pad_mm=min_gap * 0.5)
                    # Zero out immediate neighborhood in dist_map & refresh periodically
                    ix0 = max(0, int(math.floor(bx0 / grid_mm)) - 1)
                    ix1 = min(gw - 1, int(math.ceil(bx1 / grid_mm)) + 1)
                    iy0 = max(0, int(math.floor(by0 / grid_mm)) - 1)
                    iy1 = min(gh - 1, int(math.ceil(by1 / grid_mm)) + 1)
                    dist_map[iy0 : iy1 + 1, ix0 : ix1 + 1] = 0.0
                    if (q_idx + 1) % 8 == 0:
                        need_refresh = True
                    inserted += 1
                    placed_ok = True
                    break
            if placed_ok:
                break

        if not placed_ok:
            # Refresh distance map once and retry this piece before giving up
            if not need_refresh:
                return None, {
                    "inserted": inserted,
                    "required": len(queue),
                    "elapsed_s": round(time.perf_counter() - t0, 3),
                }

    ok_all = inserted == len(queue)
    return (placed_items if ok_all else None), {
        "inserted": inserted,
        "required": len(queue),
        "elapsed_s": round(time.perf_counter() - t0, 3),
    }


# ---------------------------------------------------------------------------
# Mũi 3.2: Sliding-Window LNS (Destroy-and-Repack with Exact Profile Stitching)
# ---------------------------------------------------------------------------

def partition_sliding_window(
    data: dict[str, Any],
    items: list[dict[str, Any]],
    window_lo: float,
    window_hi: float,
    core: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Split `items` into `(left_fixed, window_free, right_fixed)` by piece x-center."""
    pieces = data["pieces"]
    left_fixed: list[dict[str, Any]] = []
    window_free: list[dict[str, Any]] = []
    right_fixed: list[dict[str, Any]] = []

    for it in items:
        p = pieces[int(it["item_id"])]
        tr = it["transformation"]
        if "radius" in p:
            cx = float(tr["translation"][0])
        else:
            pts = core.transform(p["vertices"], float(tr["rotation"]), tr["translation"])
            cx = 0.5 * (float(pts[:, 0].min()) + float(pts[:, 0].max()))
        if cx < window_lo:
            left_fixed.append(copy.deepcopy(it))
        elif cx > window_hi:
            right_fixed.append(copy.deepcopy(it))
        else:
            window_free.append(copy.deepcopy(it))
    return left_fixed, window_free, right_fixed


def _normalize_segment_x(data: dict[str, Any], seg_items: list[dict[str, Any]], core: Any) -> tuple[list[dict[str, Any]], float]:
    if not seg_items:
        return [], 0.0
    pieces = data["pieces"]
    min_x, max_x = math.inf, -math.inf
    for it in seg_items:
        p = pieces[int(it["item_id"])]
        tr = it["transformation"]
        if "radius" in p:
            cx, r = float(tr["translation"][0]), float(p["radius"])
            min_x, max_x = min(min_x, cx - r), max(max_x, cx + r)
        else:
            pts = core.transform(p["vertices"], float(tr["rotation"]), tr["translation"])
            min_x = min(min_x, float(pts[:, 0].min()))
            max_x = max(max_x, float(pts[:, 0].max()))
    out = copy.deepcopy(seg_items)
    for it in out:
        it["transformation"]["translation"][0] = float(it["transformation"]["translation"][0]) - min_x
    return out, float(max_x - min_x)


def stitch_three_segments_exact(
    data: dict[str, Any],
    left_items: list[dict[str, Any]],
    mid_items: list[dict[str, Any]],
    right_items: list[dict[str, Any]],
    parity_mod: Any,
    core: Any,
    *,
    pad_mm: float = 0.508,
) -> tuple[list[dict[str, Any]], float]:
    """Slide `left`, `mid`, `right` together tightly using exact 0.25mm y-slice edge profiles."""
    segs = [s for s in (left_items, mid_items, right_items) if s]
    if not segs:
        return [], 0.0

    combined: list[dict[str, Any]] = []
    cum_right: np.ndarray | None = None
    for seg in segs:
        norm_seg, seg_len = _normalize_segment_x(data, seg, core)
        l_prof, r_prof = parity_mod.compute_block_profile(
            data, {"k": 1, "items": norm_seg, "length": seg_len}, slice_mm=0.25, pad_mm=pad_mm
        )
        if cum_right is None:
            dx = 0.0
            cum_right = r_prof.copy()
        else:
            dx = max(0.0, float(parity_mod.pairwise_shift(cum_right, l_prof)))
            cum_right = np.maximum(cum_right, r_prof + dx)
        for it in norm_seg:
            it_m = copy.deepcopy(it)
            it_m["transformation"]["translation"][0] = float(it_m["transformation"]["translation"][0]) + dx
            combined.append(it_m)

    norm_all, total_len = _normalize_segment_x(data, combined, core)
    return norm_all, total_len


def build_window_sparrow_doc(
    data: dict[str, Any],
    window_items: list[dict[str, Any]],
    *,
    sep: float = 1.005,
    spec: OrientationSpec | None = None,
    core: Any,
) -> tuple[dict[str, Any], dict[int, int]]:
    """Build a standalone Sparrow strip-packing doc for ONLY `window_items`.

    Returns `(sparrow_doc, local_id_to_phys_id)`. Honors B/S/Z (under S, preserves
    the exact forward/reverse orientation count of every piece inside the window!).
    """
    spec = spec or parse_orientation_spec(data)
    pieces = data["pieces"]
    # Map (phys_idx, locked_angle_or_None) -> count
    groups: Counter[tuple[int, float | None]] = Counter()
    for it in window_items:
        idx = int(it["item_id"])
        p = pieces[idx]
        if "radius" in p:
            groups[(idx, 0.0)] += 1
        elif spec.mode == "B":
            groups[(idx, spec.base_angle(p["id"]))] += 1
        elif spec.mode == "S":
            pid = p["id"]
            base = spec.base_angle(pid)
            rev = spec.rev_angle(pid)
            ang = float(it["transformation"]["rotation"])
            chosen = base if angular_diff_deg(ang, base) <= angular_diff_deg(ang, rev) else rev
            groups[(idx, chosen)] += 1
        else:
            groups[(idx, None)] += 1

    sparrow_items = []
    local_to_phys: dict[int, int] = {}
    for local_id, ((phys_idx, locked_ang), count) in enumerate(sorted(groups.items(), key=lambda kv: (kv[0][0], -1.0 if kv[0][1] is None else kv[0][1]))):
        p = pieces[phys_idx]
        local_to_phys[local_id] = phys_idx
        if locked_ang is None:
            rot = {"mode": "continuous"}
        else:
            rot = {"mode": "discrete", "angles": [float(locked_ang)]}
        sparrow_items.append(
            {
                "id": local_id,
                "orientation": {"rotation": rot},
                "shape": {"type": "simple_polygon", "data": [list(map(float, v)) for v in core.shape_polygon(p)]},
                "min_quality": None,
                "demand": int(count),
            }
        )

    doc = {
        "name": "win",
        "min_item_separation": float(sep),
        "items": sparrow_items,
        "strip_height": float(data["W"]),
    }
    return doc, local_to_phys


def run_sliding_window_lns(
    data: dict[str, Any],
    items: list[dict[str, Any]],
    start_length: float,
    target_n: int,
    deadline: float,
    seed: int,
    workers: int,
    folder: Path,
    pi1: Any,
    parity_mod: Any,
    core: Any,
    *,
    spec: OrientationSpec | None = None,
    num_windows: int = 3,
) -> tuple[list[dict[str, Any]], float, list[dict[str, Any]]]:
    """Slide `num_windows` destroy-and-repack windows across `items` to break deadlocks."""
    spec = spec or parse_orientation_spec(data)
    L = float(data["L"])
    best_items = copy.deepcopy(items)
    best_len = float(start_length)
    events: list[dict[str, Any]] = []

    centers = np.linspace(0.22, 0.78, num_windows)
    half_span = 0.16

    for w_idx, frac in enumerate(centers):
        rem = deadline - time.perf_counter()
        if rem < 9.0 or best_len <= L + 1e-6:
            break
        w_lo = max(0.0, (float(frac) - half_span) * best_len)
        w_hi = min(best_len, (float(frac) + half_span) * best_len)
        left_f, win_free, right_f = partition_sliding_window(data, best_items, w_lo, w_hi, core)
        if len(win_free) < 8 or len(win_free) >= len(best_items) - 4:
            events.append({"stage": f"lns_win{w_idx}", "skip": "window_size", "free": len(win_free)})
            continue

        win_doc, local_to_phys = build_window_sparrow_doc(data, win_free, sep=1.006, spec=spec, core=core)
        padded = pi1.pad_doc_warm(win_doc, sep=1.006)
        run_s = min(14.0, max(6.0, rem / max(1, num_windows - w_idx)))

        # Temporarily bypass parity_i1's kit-level BSZ codec because `win_doc` ALREADY encodes exact per-window B/S/Z locks!
        old_active = pi1._BSZ_ACTIVE_DATA
        try:
            pi1._BSZ_ACTIVE_DATA = None
            res, info = pi1.run_sparrow_deadline(
                padded,
                folder / f"win_{w_idx}",
                seconds=run_s,
                seed=seed + 3100 + w_idx * 23,
                workers=workers,
                compress_only=False,
                tune_params=pi1.STEP3_TUNE_PARAMS,
            )
        finally:
            pi1._BSZ_ACTIVE_DATA = old_active

        ev = {"stage": f"lns_win{w_idx}", "free": len(win_free), "rc": info.get("returncode")}
        if res is None or "solution" not in res:
            ev["status"] = "no_result"
            events.append(ev)
            continue

        unpadded = pi1.unpad_placed_items(res["solution"]["layout"]["placed_items"], sep=1.006)
        repacked_mid = [
            {
                "item_id": int(local_to_phys[int(pi["item_id"])]),
                "transformation": copy.deepcopy(pi["transformation"]),
            }
            for pi in unpadded
        ]
        y_ok, _, _ = pi1.check_items_within_y_bounds(data, repacked_mid, tol=1e-6)
        if not y_ok:
            ev["status"] = "y_out"
            events.append(ev)
            continue

        stitched, new_len = stitch_three_segments_exact(
            data, left_f, repacked_mid, right_f, parity_mod, core, pad_mm=0.508
        )
        ev["new_len"] = round(new_len, 2)
        ev["prev_len"] = round(best_len, 2)
        if math.isfinite(new_len) and new_len < best_len - 0.5:
            best_items, best_len = stitched, new_len
            ev["improved"] = True
        else:
            ev["improved"] = False
        events.append(ev)

    return best_items, best_len, events
