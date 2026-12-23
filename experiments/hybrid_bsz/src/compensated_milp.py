"""Step 2 structural weapons: Compensated Non-Homogeneous Tiles (MILP) + Pairwise Interlocking Meta-Polygons.

Breaks the homogeneity quantization barrier of Branch 2B (`k` whole kits per tile):
  1. Pairwise Interlocking Meta-Polygons: finds tight 0/180 interlocking pairs for concave
     dominant pieces using exact Shapely distance sliding (compatible with Z and S).
  2. Compensated Tiles (`O_plus`, `O_minus`): allows tiles to trade +-1 (or +-2 under S)
     copies of the dominant piece type so bulky pieces interlock head-to-toe inside `O_plus`
     while `O_minus` packs dramatically shorter.
  3. Exact MILP (`scipy.optimize.milp`): chooses integer tile counts `x_t >= 0` satisfying
     `sum_t x_t * count(t, i) == target_n * qty[i]` for EVERY piece type `i`, then stitches
     the multiset with 0.25mm exact edge profiles (`parity.optimize_order_and_orient`).
"""
from __future__ import annotations

from collections import Counter
import copy
import math
from pathlib import Path
import time
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from shapely.affinity import translate
from shapely.geometry import Polygon

from orientation import OrientationSpec, parse_orientation_spec, split_kit_counts


# ---------------------------------------------------------------------------
# 1. Pairwise Interlocking Meta-Polygon Finder (exact Shapely slide)
# ---------------------------------------------------------------------------

def find_best_interlocking_pair(
    vertices: list[list[float]],
    core: Any,
    *,
    sep: float = 1.015,
    base_angles: list[float] | None = None,
    min_savings: float = 0.07,
) -> dict[str, Any] | None:
    """Find a tight 0/180 interlocking pair of two identical concave polygons.

    Returns `{ang0, ang1, t0, t1, width, height, savings_ratio}` where `t0`, `t1`
    place both copies cleanly inside `[0, width] x [0, height]` with exact gap >= `sep`.
    Returns None if polygon is nearly convex or savings < `min_savings`.
    """
    poly_raw = Polygon(vertices)
    if not poly_raw.is_valid or poly_raw.area <= 0:
        return None
    hull_area = float(poly_raw.convex_hull.area)
    if hull_area <= 0 or (poly_raw.area / hull_area) > 0.93:
        return None

    if base_angles is None:
        corners = poly_raw.minimum_rotated_rectangle.exterior.coords
        dx, dy = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
        mrr_ang = (-math.degrees(math.atan2(dy, dx))) % 180.0
        base_angles = sorted({0.0, 90.0, round(mrr_ang, 3)})

    best: dict[str, Any] | None = None
    for a0 in base_angles:
        a1 = (float(a0) + 180.0) % 360.0
        pts0 = core.transform(vertices, a0, (0.0, 0.0))
        lo0 = pts0.min(axis=0)
        p0 = Polygon(pts0 - lo0)
        w0, h0 = p0.bounds[2], p0.bounds[3]
        single_bbox_area = w0 * h0
        if single_bbox_area <= 0:
            continue

        pts1 = core.transform(vertices, a1, (0.0, 0.0))
        lo1 = pts1.min(axis=0)
        p1_base = Polygon(pts1 - lo1)

        # Slide p1 left toward p0 across 7 vertical phase offsets
        for frac in (-0.35, -0.20, -0.08, 0.0, 0.08, 0.20, 0.35):
            dy = frac * h0
            p1_y = translate(p1_base, xoff=0.0, yoff=dy)
            hi = w0 + sep + 0.5
            lo = -w0 - sep
            if p0.distance(translate(p1_y, xoff=hi)) < sep:
                continue
            # Coarse sweep left to find first collision
            x = hi
            step = max(2.0, 0.12 * w0)
            while x - step >= lo and p0.distance(translate(p1_y, xoff=x - step)) >= sep:
                x -= step
            good, bad = x, x - step
            for _ in range(13):
                mid = 0.5 * (good + bad)
                if p0.distance(translate(p1_y, xoff=mid)) >= sep:
                    good = mid
                else:
                    bad = mid

            p1_final = translate(p1_y, xoff=good)
            if p0.distance(p1_final) < sep - 1e-6:
                continue
            minx = min(p0.bounds[0], p1_final.bounds[0])
            miny = min(p0.bounds[1], p1_final.bounds[1])
            maxx = max(p0.bounds[2], p1_final.bounds[2])
            maxy = max(p0.bounds[3], p1_final.bounds[3])
            pair_w = maxx - minx
            pair_h = maxy - miny
            savings = 1.0 - (pair_w * pair_h) / (2.0 * single_bbox_area)
            if savings < min_savings:
                continue
            if best is None or savings > best["savings_ratio"]:
                best = {
                    "ang0": float(a0),
                    "ang1": float(a1),
                    "t0": [float(-lo0[0] - minx), float(-lo0[1] - miny)],
                    "t1": [float(-lo1[0] + good - minx), float(-lo1[1] + dy - miny)],
                    "width": float(pair_w),
                    "height": float(pair_h),
                    "savings_ratio": round(float(savings), 4),
                }
    return best


def build_pair_tile_items(
    piece_idx: int,
    pair_spec: dict[str, Any],
    origin_x: float = 0.0,
    origin_y: float = 0.0,
) -> list[dict[str, Any]]:
    """Unpack an interlocking pair into 2 exact physical placed_items."""
    return [
        {
            "item_id": int(piece_idx),
            "transformation": {
                "rotation": float(pair_spec["ang0"]),
                "translation": [float(pair_spec["t0"][0] + origin_x), float(pair_spec["t0"][1] + origin_y)],
            },
        },
        {
            "item_id": int(piece_idx),
            "transformation": {
                "rotation": float(pair_spec["ang1"]),
                "translation": [float(pair_spec["t1"][0] + origin_x), float(pair_spec["t1"][1] + origin_y)],
            },
        },
    ]


# ---------------------------------------------------------------------------
# 2. Compensated Tile Specification & Exact MILP Selector
# ---------------------------------------------------------------------------

def select_compensation_spec(
    data: dict[str, Any],
    spec: OrientationSpec | None = None,
) -> dict[str, Any] | None:
    """Choose dominant piece index & compensated demand vectors (`base`, `plus`, `minus`)."""
    spec = spec or parse_orientation_spec(data)
    pieces = data.get("pieces", [])
    if len(pieces) < 2:
        return None

    poly_areas: list[tuple[float, int]] = []
    kit_area = 0.0
    npk = 0
    for i, p in enumerate(pieces):
        qty = int(p["quantity"])
        npk += qty
        if "radius" in p:
            a = math.pi * float(p["radius"]) ** 2
        else:
            a = float(Polygon(p["vertices"]).area)
            poly_areas.append((a, i))
        kit_area += a * qty

    if not poly_areas or kit_area <= 0:
        return None
    poly_areas.sort(reverse=True)
    big_area, big_idx = poly_areas[0]
    big_qty = int(pieces[big_idx]["quantity"])
    if (big_area * big_qty) / kit_area < 0.12:
        return None

    # Under S mode, shift by delta=2 (1 fwd + 1 rev) so each compensated tile stays direction-balanced!
    delta = 2 if spec.mode == "S" else 1
    k_base = max(1, min(3, round(48 / max(1, npk))))
    if k_base * big_qty <= delta:
        k_base = max(k_base, math.ceil((delta + 1) / max(1, big_qty)))
    if k_base * npk > 96:
        k_base = max(1, 96 // max(1, npk))
        if k_base * big_qty <= delta:
            return None

    base_vec = [k_base * int(p["quantity"]) for p in pieces]
    plus_vec = list(base_vec)
    minus_vec = list(base_vec)
    plus_vec[big_idx] += delta
    minus_vec[big_idx] -= delta
    if minus_vec[big_idx] < 0:
        return None

    return {
        "big_idx": int(big_idx),
        "big_id": str(pieces[big_idx]["id"]),
        "delta": int(delta),
        "k_base": int(k_base),
        "base_vec": base_vec,
        "plus_vec": plus_vec,
        "minus_vec": minus_vec,
    }


def solve_compensated_milp(
    tile_vectors: list[list[int]],
    tile_lengths: list[float],
    target_counts: list[int],
    *,
    sep: float = 1.015,
    min_compensated_tiles: int = 0,
    compensated_indices: list[int] | None = None,
) -> tuple[list[int] | None, float]:
    """Solve exact integer linear program:

        minimize   sum_t x_t * (tile_lengths[t] + sep)
        subject to sum_t x_t * tile_vectors[t][i] == target_counts[i]   (for all piece types i)
                   sum_{t in comp} x_t >= min_compensated_tiles
                   x_t in Z_{>= 0}

    Returns `(counts_per_tile, objective_length)` or `(None, inf)` if infeasible.
    """
    n_tiles = len(tile_vectors)
    n_pieces = len(target_counts)
    if n_tiles == 0 or n_pieces == 0:
        return None, math.inf

    c = np.array([float(L) + float(sep) for L in tile_lengths], dtype=np.float64)
    A_eq = np.array(tile_vectors, dtype=np.float64).T  # shape (n_pieces, n_tiles)
    b_eq = np.array(target_counts, dtype=np.float64)

    constraints = [LinearConstraint(A_eq, b_eq, b_eq)]
    if min_compensated_tiles > 0 and compensated_indices:
        row = np.zeros((1, n_tiles), dtype=np.float64)
        for idx in compensated_indices:
            if 0 <= idx < n_tiles:
                row[0, idx] = 1.0
        constraints.append(LinearConstraint(row, float(min_compensated_tiles), np.inf))

    # Upper bound on each tile count
    ub = np.zeros(n_tiles, dtype=np.float64)
    for t in range(n_tiles):
        ratios = [target_counts[i] // tile_vectors[t][i] for i in range(n_pieces) if tile_vectors[t][i] > 0]
        ub[t] = float(min(ratios)) if ratios else 0.0

    res = milp(
        c=c,
        integrality=np.ones(n_tiles, dtype=np.int32),
        bounds=Bounds(np.zeros(n_tiles, dtype=np.float64), ub),
        constraints=constraints,
    )
    if not res.success or res.x is None:
        return None, math.inf

    counts = [int(round(v)) for v in res.x]
    # Exact integer verification (never trust floating-point MILP tolerance blindly)
    for i in range(n_pieces):
        if sum(counts[t] * tile_vectors[t][i] for t in range(n_tiles)) != int(target_counts[i]):
            return None, math.inf
    if min_compensated_tiles > 0 and compensated_indices:
        if sum(counts[idx] for idx in compensated_indices) < min_compensated_tiles:
            return None, math.inf
    return counts, float(res.fun)


def build_custom_demand_sparrow_doc(
    data: dict[str, Any],
    demand_vec: list[int],
    core: Any,
    *,
    sep: float = 1.012,
    spec: OrientationSpec | None = None,
    target_n: int | None = None,
) -> tuple[dict[str, Any], dict[int, int]]:
    """Build a Sparrow doc for an arbitrary piece count vector `demand_vec` honoring B/S/Z."""
    spec = spec or parse_orientation_spec(data)
    pieces = data["pieces"]
    items = []
    local_to_phys: dict[int, int] = {}
    local_id = 0

    for phys_idx, (p, count) in enumerate(zip(pieces, demand_vec)):
        cnt = int(count)
        if cnt <= 0:
            continue
        shape_pts = [list(map(float, v)) for v in core.shape_polygon(p)]
        if "radius" in p:
            items.append(
                {
                    "id": local_id,
                    "orientation": {"rotation": {"mode": "discrete", "angles": [0.0]}},
                    "shape": {"type": "simple_polygon", "data": shape_pts},
                    "min_quality": None,
                    "demand": cnt,
                }
            )
            local_to_phys[local_id] = phys_idx
            local_id += 1
        elif spec.mode == "B":
            items.append(
                {
                    "id": local_id,
                    "orientation": {"rotation": {"mode": "discrete", "angles": [spec.base_angle(p["id"])]}},
                    "shape": {"type": "simple_polygon", "data": shape_pts},
                    "min_quality": None,
                    "demand": cnt,
                }
            )
            local_to_phys[local_id] = phys_idx
            local_id += 1
        elif spec.mode == "S":
            qty_p = int(p["quantity"])
            if target_n is not None and cnt == target_n * qty_p:
                kf, kr = split_kit_counts(target_n, "S")
                c_fwd, c_rev = kf * qty_p, kr * qty_p
            else:
                c_fwd = (cnt + 1) // 2
                c_rev = cnt // 2
            if c_fwd > 0:
                items.append(
                    {
                        "id": local_id,
                        "orientation": {"rotation": {"mode": "discrete", "angles": [spec.base_angle(p["id"])]}},
                        "shape": {"type": "simple_polygon", "data": shape_pts},
                        "min_quality": None,
                        "demand": c_fwd,
                    }
                )
                local_to_phys[local_id] = phys_idx
                local_id += 1
            if c_rev > 0:
                items.append(
                    {
                        "id": local_id,
                        "orientation": {"rotation": {"mode": "discrete", "angles": [spec.rev_angle(p["id"])]}},
                        "shape": {"type": "simple_polygon", "data": shape_pts},
                        "min_quality": None,
                        "demand": c_rev,
                    }
                )
                local_to_phys[local_id] = phys_idx
                local_id += 1
        else:
            items.append(
                {
                    "id": local_id,
                    "orientation": {"rotation": {"mode": "continuous"}},
                    "shape": {"type": "simple_polygon", "data": shape_pts},
                    "min_quality": None,
                    "demand": cnt,
                }
            )
            local_to_phys[local_id] = phys_idx
            local_id += 1

    doc = {
        "name": "comp",
        "min_item_separation": float(sep),
        "items": items,
        "strip_height": float(data["W"]),
    }
    return doc, local_to_phys


def _pack_custom_tile(
    data: dict[str, Any],
    demand_vec: list[int],
    seconds: float,
    seed: int,
    workers: int,
    folder: Path,
    pi1: Any,
    core: Any,
    spec: OrientationSpec,
    *,
    sep: float = 1.012,
    target_n: int | None = None,
) -> dict[str, Any] | None:
    doc, local_to_phys = build_custom_demand_sparrow_doc(
        data, demand_vec, core, sep=sep, spec=spec, target_n=target_n
    )
    padded = pi1.pad_doc_warm(doc, sep=sep)
    old_active = pi1._BSZ_ACTIVE_DATA
    try:
        pi1._BSZ_ACTIVE_DATA = None
        res, _ = pi1.run_sparrow_deadline(
            padded,
            folder,
            seconds=seconds,
            seed=seed,
            workers=workers,
            compress_only=False,
            tune_params=pi1.STEP3_TUNE_PARAMS,
        )
    finally:
        pi1._BSZ_ACTIVE_DATA = old_active

    if res is None or "solution" not in res:
        return None
    unpadded = pi1.unpad_placed_items(res["solution"]["layout"]["placed_items"], sep=sep)
    phys_items = [
        {
            "item_id": int(local_to_phys[int(pi["item_id"])]),
            "transformation": copy.deepcopy(pi["transformation"]),
        }
        for pi in unpadded
    ]
    norm_items, width, _, _ = pi1._normalize_x_and_align_y(data, phys_items)
    y_ok, _, _ = pi1.check_items_within_y_bounds(data, norm_items, tol=1e-6)
    if not y_ok or not math.isfinite(width) or width <= 0:
        return None
    # Verify exact demand vector
    actual = Counter(int(it["item_id"]) for it in norm_items)
    if any(actual.get(i, 0) != int(demand_vec[i]) for i in range(len(demand_vec))):
        return None
    return {"k": 0, "items": norm_items, "length": float(width), "vec": list(demand_vec)}


def run_compensated_milp_stage(
    data: dict[str, Any],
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
) -> tuple[list[dict[str, Any]] | None, float, dict[str, Any]]:
    """Build compensated tiles (`base`, `plus`, `minus`, `k=1`) -> solve MILP -> stitch exact profiles."""
    t0 = time.perf_counter()
    spec = spec or parse_orientation_spec(data)
    comp = select_compensation_spec(data, spec=spec)
    if comp is None:
        return None, math.inf, {"skip": "not_eligible"}

    rem = deadline - time.perf_counter()
    if rem < 18.0:
        return None, math.inf, {"skip": "budget"}

    # Build up to 4 tile types: k=1 (filler), base, plus, minus
    unit_vec = [int(p["quantity"]) for p in data["pieces"]]
    tasks: list[tuple[str, list[int], bool]] = [
        ("plus", comp["plus_vec"], True),
        ("minus", comp["minus_vec"], True),
        ("base", comp["base_vec"], False),
    ]
    if comp["k_base"] > 1:
        tasks.append(("unit1", unit_vec, False))

    per_tile_s = min(9.0, max(5.0, (rem - 5.0) / len(tasks)))
    built_blocks: list[dict[str, Any]] = []
    comp_indices: list[int] = []
    tile_summary: list[dict[str, Any]] = []

    for idx_t, (tag, vec, is_comp) in enumerate(tasks):
        if deadline - time.perf_counter() < 5.0:
            break
        blk = _pack_custom_tile(
            data,
            vec,
            seconds=min(per_tile_s, deadline - time.perf_counter() - 2.0),
            seed=seed + 5100 + idx_t * 37,
            workers=workers,
            folder=folder / f"tile_{tag}",
            pi1=pi1,
            core=core,
            spec=spec,
            sep=1.012,
        )
        if blk is not None:
            if is_comp:
                comp_indices.append(len(built_blocks))
            built_blocks.append(blk)
            tile_summary.append({"tag": tag, "len": round(blk["length"], 2), "is_comp": is_comp})

    if len(built_blocks) < 2:
        return None, math.inf, {"skip": "too_few_tiles", "tiles": tile_summary}

    target_counts = [int(target_n) * int(p["quantity"]) for p in data["pieces"]]
    vecs = [b["vec"] for b in built_blocks]
    lens = [b["length"] for b in built_blocks]

    # Compute exact 0.25mm profiles once for all built tiles
    variants = parity_mod._prepare_block_variants(data, built_blocks, slice_mm=0.25, pad_mm=0.512)
    allow_flip = spec.allow_block_flip_180

    best_items: list[dict[str, Any]] | None = None
    best_len = math.inf
    tried_counts: set[tuple[int, ...]] = set()

    # Try unconstrained MILP + forced compensated pairs (min 2, min 4 compensated tiles)
    for min_comp in (0, 2, 4):
        counts, _ = solve_compensated_milp(
            vecs,
            lens,
            target_counts,
            sep=1.012,
            min_compensated_tiles=min_comp,
            compensated_indices=comp_indices,
        )
        if counts is None or tuple(counts) in tried_counts:
            continue
        tried_counts.add(tuple(counts))
        order_seq = parity_mod.optimize_order_and_orient(counts, variants, allow_flip=allow_flip)
        placed, comp_len = parity_mod.place_profile_sequence(data, order_seq, variants)
        if placed and math.isfinite(comp_len) and comp_len < best_len:
            best_items, best_len = placed, float(comp_len)

    # Check if interlocking pair meta-polygon exists for diagnostics
    pair_info = None
    if spec.mode in ("Z", "S") and "vertices" in data["pieces"][comp["big_idx"]]:
        ang_pool = [spec.base_angle(comp["big_id"])] if spec.mode == "S" else None
        pair_info = find_best_interlocking_pair(
            data["pieces"][comp["big_idx"]]["vertices"], core, sep=1.012, base_angles=ang_pool
        )

    return best_items, best_len, {
        "tiles": tile_summary,
        "milp_solutions_tried": len(tried_counts),
        "best_len": round(best_len, 2) if math.isfinite(best_len) else None,
        "pair_savings": pair_info["savings_ratio"] if pair_info else None,
        "elapsed_s": round(time.perf_counter() - t0, 3),
    }
