"""Wave 3 Dedicated CPU-3 Orthogonal Solver (0 -> ~215s, Shared Bus with 2B+).

Implements Breakthroughs #2 and #3 from `E2E_GAP_ANALYSIS.md` on the 3rd CPU core
(replacing redundant 2A on general garment instances like BTC-1000 while keeping
full B / S / Z orientation compliance and >= 1.0001 mm margin verification):

  1. Paradigm A — Whole-Sheet Coarse-to-Fine with Overflow Absorption (`n_est <= 18`
     or large skeleton pieces <= 260):
       - Strips compact small guests (`area < 2.5% kit`, `aspect < 3.5`), cutting
         piece count by ~45-50% while preserving >92% area.
       - Packs ALL `(target_n) * large_pieces` whole-sheet (ZERO tile seams!).
       - Inserts compact guests into internal cavities via `distance_transform_edt`
         with exact Shapely verification; places any leftovers cleanly in the right
         overflow tail (zero overlap!).
       - Unfreezes ALL `(target_n)` full kits for continuous Sparrow compression +
         Homotopy L-BFGS-B (`1.005 mm`).

  2. Paradigm B — Pure-Type Bands (`W = 1,500 mm`) + Compensated Tiles + Column
     Generation MILP (`n_est > 18` or as complement):
       - Builds a reusable column pool on large pieces: pure-type head-to-toe bands
         (`W = 1,500 mm`), compensated tiles (`O_plus`, `O_minus`), and base fillers.
       - Solves exact ILP (`scipy.optimize.milp`) for `target_n` (and `target_n + 1`!).
       - Stitches selected columns with 0.25mm exact profiles, drops compact guests
         into cavities via EDT + tail overflow, then runs boundary-unlock + Homotopy
         L-BFGS-B.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
from scipy.ndimage import distance_transform_edt
from shapely.affinity import rotate as shp_rotate
from shapely.affinity import translate as shp_translate
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from orientation import OrientationSpec, parse_orientation_spec, split_kit_counts


# ---------------------------------------------------------------------------
# 1. Compact Guest Classifier & Exact EDT Cavity Insertion + Tail Overflow
# ---------------------------------------------------------------------------

def classify_compact_guests(
    data: dict[str, Any],
    *,
    area_frac_threshold: float = 0.025,
    max_aspect: float = 3.5,
) -> tuple[list[int], list[int]]:
    """Split piece type indices into `(large_indices, compact_guest_indices)`.

    Compact guests have `area < area_frac_threshold * kit_area` AND `bbox_aspect < max_aspect`.
    Never strips ALL pieces (always keeps at least 1 large piece type).
    """
    pieces = data.get("pieces", [])
    if len(pieces) < 2:
        return list(range(len(pieces))), []

    areas: list[float] = []
    aspects: list[float] = []
    kit_area = 0.0
    for p in pieces:
        qty = int(p["quantity"])
        if "radius" in p:
            r = float(p["radius"])
            a = math.pi * r * r
            asp = 1.0
        else:
            poly = Polygon(p["vertices"])
            a = float(poly.area)
            corners = list(poly.minimum_rotated_rectangle.exterior.coords)
            e1 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
            e2 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
            lo_e, hi_e = min(e1, e2), max(e1, e2)
            asp = (hi_e / lo_e) if lo_e > 1e-6 else 999.0
        areas.append(a)
        aspects.append(asp)
        kit_area += a * qty

    if kit_area <= 0.0:
        return list(range(len(pieces))), []

    large: list[int] = []
    guests: list[int] = []
    for idx, (a, asp) in enumerate(zip(areas, aspects)):
        if (a / kit_area) < area_frac_threshold and asp < max_aspect:
            guests.append(idx)
        else:
            large.append(idx)

    if not large:
        # Fallback: keep largest piece type in skeleton
        biggest = max(range(len(pieces)), key=lambda i: areas[i] * int(pieces[i]["quantity"]))
        large = [biggest]
        guests = [i for i in range(len(pieces)) if i != biggest]
    return large, guests


def _placed_item_to_polygon(data: dict[str, Any], item: dict[str, Any], core: Any) -> Polygon:
    p = data["pieces"][int(item["item_id"])]
    pts = core.transform(
        core.shape_polygon(p),
        float(item["transformation"]["rotation"]),
        tuple(item["transformation"]["translation"]),
    )
    return Polygon(pts)


def insert_guests_edt_and_overflow(
    data: dict[str, Any],
    skeleton_items: list[dict[str, Any]],
    guest_counts: dict[int, int],
    core: Any,
    *,
    spec: OrientationSpec | None = None,
    target_n: int | None = None,
    sep: float = 1.012,
    grid_mm: float = 2.5,
    deadline: float | None = None,
) -> tuple[list[dict[str, Any]], float, dict[str, Any]]:
    """Insert compact guest pieces into internal cavities via EDT; stack leftovers in tail.

    Guarantees:
      - Zero overlap (`exact Shapely distance >= sep`) between ALL placed pieces.
      - Strict B / S / Z orientation compliance for every inserted guest.
      - Every piece stays inside `[0, max_x] x [0, W]`.
    """
    spec = spec or parse_orientation_spec(data)
    L = float(data["L"])
    W = float(data["W"])

    placed_items = copy.deepcopy(skeleton_items)
    polys: list[Polygon] = [_placed_item_to_polygon(data, it, core) for it in placed_items]
    skel_len = max((p.bounds[2] for p in polys), default=0.0)

    # Expand guest queue: list of (area, piece_idx, allowed_angles)
    guest_queue: list[tuple[float, int, list[float]]] = []
    for idx, cnt in guest_counts.items():
        if cnt <= 0:
            continue
        p = data["pieces"][idx]
        if "radius" in p:
            a = math.pi * float(p["radius"]) ** 2
            for _ in range(cnt):
                guest_queue.append((a, idx, [0.0]))
        else:
            a = float(Polygon(p["vertices"]).area)
            if spec.mode == "B":
                ang = spec.base_angle(p["id"])
                for _ in range(cnt):
                    guest_queue.append((a, idx, [ang]))
            elif spec.mode == "S":
                # Keep exact fwd/rev balance matching split_kit_counts(target_n, "S") * qty
                qty_p = int(p["quantity"])
                if target_n is not None and cnt == target_n * qty_p:
                    kf, kr = split_kit_counts(target_n, "S")
                    c_fwd, c_rev = kf * qty_p, kr * qty_p
                else:
                    c_fwd = (cnt + 1) // 2
                    c_rev = cnt - c_fwd
                a_fwd = spec.base_angle(p["id"])
                a_rev = spec.rev_angle(p["id"])
                for _ in range(c_fwd):
                    guest_queue.append((a, idx, [a_fwd]))
                for _ in range(c_rev):
                    guest_queue.append((a, idx, [a_rev]))
            else:
                for _ in range(cnt):
                    guest_queue.append((a, idx, [0.0, 90.0, 180.0, 270.0]))

    if not guest_queue:
        return placed_items, float(skel_len), {"cavities": 0, "tail": 0, "skel_len": round(skel_len, 2)}

    # Largest guests first
    guest_queue.sort(key=lambda x: x[0], reverse=True)

    # Rasterize skeleton occupancy on [0, raster_L] x [0, W]
    raster_L = max(L, skel_len)
    nx = max(16, int(math.ceil(raster_L / grid_mm)))
    ny = max(16, int(math.ceil(W / grid_mm)))
    free_grid = np.ones((ny, nx), dtype=bool)
    # Mark all 4 sheet walls as occupied so EDT naturally respects sheet boundaries
    free_grid[0, :] = False
    free_grid[-1, :] = False
    free_grid[:, 0] = False
    free_grid[:, -1] = False
    # Mark border margin around skeleton polygons as occupied
    pad_cells = max(1, int(math.ceil((sep * 0.5) / grid_mm)))
    for poly in polys:
        x0, y0, x1, y1 = poly.bounds
        ix0 = max(0, int(math.floor(x0 / grid_mm)) - pad_cells)
        ix1 = min(nx, int(math.ceil(x1 / grid_mm)) + pad_cells)
        iy0 = max(0, int(math.floor(y0 / grid_mm)) - pad_cells)
        iy1 = min(ny, int(math.ceil(y1 / grid_mm)) + pad_cells)
        free_grid[iy0:iy1, ix0:ix1] = False

    # Precompute rotated local shapes centered at bbox center
    shape_cache: dict[tuple[int, float], tuple[Polygon, tuple[float, float], float, float, float]] = {}

    def get_shape(piece_idx: int, angle: float):
        key = (piece_idx, float(angle))
        if key not in shape_cache:
            p = data["pieces"][piece_idx]
            pts = core.transform(core.shape_polygon(p), float(angle), (0.0, 0.0))
            poly0 = Polygon(pts)
            x0, y0, x1, y1 = poly0.bounds
            cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            centered = shp_translate(poly0, xoff=-cx, yoff=-cy)
            w_p, h_p = x1 - x0, y1 - y0
            min_r = 0.45 * min(w_p, h_p)
            shape_cache[key] = (centered, (cx, cy), w_p, h_p, min_r)
        return shape_cache[key]

    edt = distance_transform_edt(free_grid) * grid_mm
    inserted_cavities = 0
    leftovers: list[tuple[float, int, list[float]]] = []

    def try_place_exact(centered_poly: Polygon, cx_orig: float, cy_orig: float, tx: float, ty: float, tree: STRtree) -> tuple[bool, Polygon | None, list[float]]:
        cand = shp_translate(centered_poly, xoff=tx, yoff=ty)
        bx0, by0, bx1, by1 = cand.bounds
        if bx0 < 1e-5 or by0 < 1e-5 or bx1 > raster_L - 1e-5 or by1 > W - 1e-5:
            return False, None, [0.0, 0.0]
        hits = tree.query(cand, predicate="dwithin", distance=sep)
        for hi in hits:
            if cand.distance(polys[int(hi)]) < sep - 1e-6:
                return False, None, [0.0, 0.0]
        return True, cand, [float(tx - cx_orig), float(ty - cy_orig)]

    tree = STRtree(polys)
    tree_dirty = 0

    for area_g, piece_idx, angs in guest_queue:
        if deadline is not None and time.perf_counter() >= deadline:
            leftovers.append((area_g, piece_idx, angs))
            continue

        placed_ok = False
        # Recompute EDT periodically after cavity insertions
        if tree_dirty >= 6:
            edt = distance_transform_edt(free_grid) * grid_mm
            tree = STRtree(polys)
            tree_dirty = 0

        _, _, w0, h0, min_r = get_shape(piece_idx, angs[0])
        thresh = max(grid_mm, min_r * 0.72)
        ys, xs = np.where(edt >= thresh)
        if len(xs) > 0:
            # Prefer deep internal cavities to the left (minimize strip extent)
            scores = edt[ys, xs] - 0.025 * (xs * grid_mm)
            top_n = min(40, len(xs))
            if len(xs) > top_n:
                top_idx = np.argpartition(scores, -top_n)[-top_n:]
                top_idx = top_idx[np.argsort(scores[top_idx])[::-1]]
            else:
                top_idx = np.argsort(scores)[::-1]

            # Subsample spaced peaks to avoid testing adjacent pixels of the same pocket
            chosen_pts: list[tuple[float, float]] = []
            min_pt_dist2 = max(grid_mm * 3.0, min_r * 0.6) ** 2
            for k in top_idx:
                px = (float(xs[k]) + 0.5) * grid_mm
                py = (float(ys[k]) + 0.5) * grid_mm
                if all((px - ox) ** 2 + (py - oy) ** 2 >= min_pt_dist2 for ox, oy in chosen_pts):
                    chosen_pts.append((px, py))
                    if len(chosen_pts) >= 12:
                        break

            for px, py in chosen_pts:
                for ang in angs:
                    centered, (cx0, cy0), _, _, _ = get_shape(piece_idx, ang)
                    ok, cand_poly, trans = try_place_exact(centered, cx0, cy0, px, py, tree)
                    if ok and cand_poly is not None:
                        placed_items.append(
                            {
                                "item_id": int(piece_idx),
                                "transformation": {"rotation": float(ang), "translation": trans},
                            }
                        )
                        polys.append(cand_poly)
                        bx0, by0, bx1, by1 = cand_poly.bounds
                        ix0 = max(0, int(math.floor(bx0 / grid_mm)) - pad_cells)
                        ix1 = min(nx, int(math.ceil(bx1 / grid_mm)) + pad_cells)
                        iy0 = max(0, int(math.floor(by0 / grid_mm)) - pad_cells)
                        iy1 = min(ny, int(math.ceil(by1 / grid_mm)) + pad_cells)
                        free_grid[iy0:iy1, ix0:ix1] = False
                        tree = STRtree(polys)
                        tree_dirty += 1
                        inserted_cavities += 1
                        placed_ok = True
                        break
                if placed_ok:
                    break

        if not placed_ok:
            leftovers.append((area_g, piece_idx, angs))

    # Stack any leftover guests cleanly in right overflow tail using exact shelf columns
    tail_x = max((p.bounds[2] for p in polys), default=0.0) + sep + 0.1
    col_x = tail_x
    col_y = 0.05
    col_w = 0.0
    tail_count = 0

    for _, piece_idx, angs in leftovers:
        # Pick narrowest orientation for compact tail columns
        best_choice = None
        for ang in angs:
            centered, (cx0, cy0), wp, hp, _ = get_shape(piece_idx, ang)
            if hp <= W - 0.1 and (best_choice is None or wp < best_choice[3]):
                best_choice = (ang, centered, (cx0, cy0), wp, hp)
        if best_choice is None:
            ang = angs[0]
            centered, (cx0, cy0), wp, hp, _ = get_shape(piece_idx, ang)
        else:
            ang, centered, (cx0, cy0), wp, hp = best_choice

        if col_y + hp > W - 0.05:
            col_x = col_x + col_w + sep + 0.1
            col_y = 0.05
            col_w = 0.0

        tx = col_x + 0.5 * wp
        ty = col_y + 0.5 * hp
        cand_poly = shp_translate(centered, xoff=tx, yoff=ty)
        placed_items.append(
            {
                "item_id": int(piece_idx),
                "transformation": {"rotation": float(ang), "translation": [float(tx - cx0), float(ty - cy0)]},
            }
        )
        polys.append(cand_poly)
        col_y += hp + sep + 0.1
        col_w = max(col_w, wp)
        tail_count += 1

    end_len = max((p.bounds[2] for p in polys), default=0.0)
    return placed_items, float(end_len), {
        "cavities": inserted_cavities,
        "tail": tail_count,
        "skel_len": round(skel_len, 2),
        "end_len": round(end_len, 2),
    }


# ---------------------------------------------------------------------------
# 2. Pure-Type Band Column Specification (W = 1,500 mm)
# ---------------------------------------------------------------------------

def plan_pure_type_bands(
    data: dict[str, Any],
    large_indices: list[int],
    target_n: int,
    *,
    spec: OrientationSpec | None = None,
    max_bands: int = 3,
) -> list[tuple[str, list[int], bool]]:
    """Design high-density pure-type band demand vectors across W = 1,500 mm.

    For each dominant large piece type `i` with `target_n * qty_i >= 12`, computes a
    tight band copy count `c_i` (fitting ~1.5-2.5 columns across W) so Sparrow can
    interlock identical shapes head-to-toe at 90-94% local density.
    """
    spec = spec or parse_orientation_spec(data)
    W = float(data["W"])
    pieces = data["pieces"]
    n_types = len(pieces)

    ranked: list[tuple[float, int]] = []
    for idx in large_indices:
        p = pieces[idx]
        if "radius" in p:
            continue
        qty = int(p["quantity"])
        if target_n * qty < 10:
            continue
        poly = Polygon(p["vertices"])
        ranked.append((float(poly.area) * qty, idx))

    ranked.sort(reverse=True)
    bands: list[tuple[str, list[int], bool]] = []
    for _, idx in ranked[:max_bands]:
        p = pieces[idx]
        total_avail = target_n * int(p["quantity"])
        poly = Polygon(p["vertices"])
        corners = list(poly.minimum_rotated_rectangle.exterior.coords)
        e1 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e2 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        minor_dim = max(10.0, min(e1, e2))
        # Aim for ~2 stacked columns across W, clamped to [6, min(32, total_avail // 2)]
        raw_c = int(round(2.0 * (W / (minor_dim + 1.0))))
        max_c = min(32, max(6, total_avail // 2))
        c_i = max(6, min(max_c, raw_c))
        if spec.mode == "S" and c_i % 2 == 1:
            c_i = max(6, c_i - 1)
        if c_i > total_avail:
            continue
        vec = [0] * n_types
        vec[idx] = c_i
        bands.append((f"pure_{idx}_x{c_i}", vec, True))
    return bands


# ---------------------------------------------------------------------------
# 3. Shared-Bus Helpers + Paradigm A & B Execution Loop
# ---------------------------------------------------------------------------

def _read_peer_n(peer_nbest_path: Path | None) -> int:
    if peer_nbest_path is None or not peer_nbest_path.is_file():
        return 0
    try:
        return int(peer_nbest_path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def _write_atomic_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def run_orthogonal_solver(
    root: Path,
    input_path: Path,
    output_path: Path,
    *,
    mode: str,
    deadline_mono: float,
    seed: int = 42,
    workers: int = 1,
    peer_nbest_path: Path | None = None,
    workdir: Path,
) -> dict[str, Any]:
    """Run CPU-3 Orthogonal Solver (Coarse-to-Fine + Pure-Band Column Gen MILP)."""
    for p in (
        root,
        root / "checker",
        root / "solver",
        root / "solver" / "FIT_FIX",
        root / "solver" / "parity_i1",
        root / "vinh",
    ):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    import bsz_checker  # noqa: E402
    import compensated_milp as cmilp  # noqa: E402
    import parity  # noqa: E402
    import parity_i1 as pi1  # noqa: E402
    import phase2_search as p2s  # noqa: E402
    import sparrow_tile as st  # noqa: E402
    import sparrow_warm as sw  # noqa: E402

    core = sw.core
    data = json.loads(input_path.read_text(encoding="utf-8-sig"))
    spec = parse_orientation_spec(data, cli_mode=mode)
    pi1._BSZ_ACTIVE_DATA = data
    os.environ["BOLT_MODE"] = mode
    os.environ["BOLT_PROFILE"] = "300s"

    rem_total = max(0.0, deadline_mono - time.monotonic())
    deadline = time.perf_counter() + rem_total
    started = time.perf_counter()

    L = float(data["L"])
    W = float(data["W"])
    ka = core.kit_area(data)
    ub = math.floor(L * W / ka) if ka > 0 else 0
    est_n = max(1, math.floor(0.84 * L * W / max(ka, 1e-9)))
    large_idx, guest_idx = classify_compact_guests(data)
    large_per_kit = sum(int(data["pieces"][i]["quantity"]) for i in large_idx)
    total_per_kit = sum(int(p["quantity"]) for p in data["pieces"])

    cand_path = output_path.with_suffix(".n1_cand.json")
    my_nbest_path = output_path.with_suffix(".n_best")
    best_n = 0
    best_cand_key = (0, math.inf)
    events: list[dict[str, Any]] = []

    def current_floor() -> int:
        return max(best_n, _read_peer_n(peer_nbest_path))

    def emit_candidate(target_n: int, length_mm: float, items: list[dict[str, Any]], source: str) -> None:
        nonlocal best_cand_key
        if target_n < best_cand_key[0] or (target_n == best_cand_key[0] and length_mm >= best_cand_key[1] - 0.5):
            return
        best_cand_key = (int(target_n), float(length_mm))
        _write_atomic_text(
            cand_path,
            json.dumps(
                {"target": int(target_n), "length": float(length_mm), "items": items, "source": source},
                default=float,
                allow_nan=False,
            ),
        )

    def try_commit(items: list[dict[str, Any]], target_n: int, tag: str, s_seed: int) -> bool:
        nonlocal best_n
        accepted, vinfo = p2s._try_accept_items(data, items, target_n, s_seed, deadline, mode, pi1, bsz_checker)
        events.append({"stage": tag, "target": target_n, "verify": vinfo})
        if accepted is not None and int(vinfo.get("n", 0)) > best_n:
            parity.atomic_write_json(output_path, accepted)
            best_n = int(vinfo["n"])
            _write_atomic_text(my_nbest_path, str(best_n))
            return True
        return False

    def polish_full_strip(
        items: list[dict[str, Any]],
        cur_len: float,
        target_n: int,
        tag: str,
        s_seed: int,
    ) -> bool:
        if cur_len <= L + 1e-6:
            if try_commit(items, target_n, f"{tag}_direct", s_seed):
                return True
        emit_candidate(target_n, cur_len, items, tag)
        excess = (cur_len / L) - 1.0
        rem = deadline - time.perf_counter()
        if rem < 12.0 or excess > 0.085:
            return False

        # Step 1: Full-strip continuous Sparrow compression (zero-seam boundary unlock!)
        comp_s = min(22.0, max(10.0, rem * 0.35))
        c_items, c_len, c_info = p2s._run_warm_kick_pass(
            data,
            items,
            target_n,
            sep=1.006 if mode == "Z" else 1.007,
            seconds=comp_s,
            seed=s_seed + 101,
            workers=workers,
            folder=workdir / f"{tag}_comp_{target_n}",
            pi1=pi1,
            st=st,
        )
        events.append({"stage": f"{tag}_compress", "target": target_n, "end_len": c_info.get("end_len")})
        if c_items is not None and c_len < cur_len:
            items, cur_len = c_items, c_len
            emit_candidate(target_n, cur_len, items, tag)
            if cur_len <= L + 1e-6 and try_commit(items, target_n, f"{tag}_comp_ok", s_seed + 102):
                return True

        # Step 2: Homotopy L-BFGS-B (`1.005 mm, quad_segs=8`) if excess <= 4.2%
        if (cur_len / L - 1.0) <= 0.042 and (deadline - time.perf_counter()) >= 10.0:
            accepted, _ = p2s._run_lbfgs_basin_hopping(
                data,
                items,
                target_n,
                deadline=min(deadline - 2.0, time.perf_counter() + 18.0),
                seed=s_seed + 203,
                workers=workers,
                mode=mode,
                folder=workdir / f"{tag}_lbfgs_{target_n}",
                pi1=pi1,
                st=st,
                core=core,
                bsz_checker=bsz_checker,
                events=events,
                max_hops=2,
            )
            if accepted is not None:
                parity.atomic_write_json(output_path, accepted)
                best_n = max(best_n, target_n)
                _write_atomic_text(my_nbest_path, str(best_n))
                return True
        return False

    sparrow_ok, sparrow_msg = pi1.check_sparrow_binary()
    if not sparrow_ok:
        return {"ran": False, "reason": f"sparrow_unavailable:{sparrow_msg}", "best_n": 0}

    # Decide primary paradigm: Coarse-to-Fine for smaller kit counts, Pure-Band Column Gen for larger
    prefer_c2f = (est_n <= 18) or ((est_n + 1) * large_per_kit <= 270)

    # ---------------- Paradigm A: Whole-Sheet Coarse-to-Fine ----------------
    if prefer_c2f and (deadline - time.perf_counter()) >= 45.0:
        for attempt in range(3):
            rem = deadline - time.perf_counter()
            if rem < 32.0:
                break
            floor_n = current_floor()
            target = (floor_n + 1) if floor_n > 0 else min(ub, est_n + 1)
            if target <= 0 or target > ub:
                break
            if target * large_per_kit > 380:
                break

            skel_vec = [target * int(data["pieces"][i]["quantity"]) if i in large_idx else 0 for i in range(len(data["pieces"]))]
            guest_counts = {i: target * int(data["pieces"][i]["quantity"]) for i in guest_idx}
            skel_s = min(55.0 if attempt == 0 else 40.0, max(16.0, rem * 0.42))
            blk = cmilp._pack_custom_tile(
                data,
                skel_vec,
                seconds=skel_s,
                seed=seed + 7100 + attempt * 53,
                workers=workers,
                folder=workdir / f"c2f_skel_a{attempt}_n{target}",
                pi1=pi1,
                core=core,
                spec=spec,
                sep=1.010,
                target_n=target,
            )
            if blk is None:
                continue

            full_items, full_len, edt_info = insert_guests_edt_and_overflow(
                data,
                blk["items"],
                guest_counts,
                core,
                spec=spec,
                target_n=target,
                sep=1.010,
                deadline=min(deadline - 8.0, time.perf_counter() + 10.0),
            )
            events.append({"stage": f"ortho_c2f_a{attempt}", "target": target, **edt_info})
            if polish_full_strip(full_items, full_len, target, f"ortho_c2f_a{attempt}", seed + 7300 + attempt * 31):
                continue  # Hunt target + 1!

    # ---------------- Paradigm B: Pure-Type Bands + Compensated Column Gen MILP ----------------
    if (deadline - time.perf_counter()) >= 40.0:
        floor_n = current_floor()
        ref_n = (floor_n + 1) if floor_n > 0 else min(ub, est_n + 1)
        use_large_only = bool(guest_idx and len(large_idx) >= 1 and large_per_kit < total_per_kit)
        active_idx = large_idx if use_large_only else list(range(len(data["pieces"])))

        unit_vec = [int(data["pieces"][i]["quantity"]) if i in active_idx else 0 for i in range(len(data["pieces"]))]
        k_base = max(1, min(3, round(44 / max(1, sum(unit_vec)))))
        base_vec = [k_base * v for v in unit_vec]

        tasks: list[tuple[str, list[int], bool]] = []
        # 1. Pure-type bands across W = 1,500 mm (the high-density breakthrough!)
        pure_bands = plan_pure_type_bands(data, active_idx, ref_n, spec=spec, max_bands=2)
        tasks.extend(pure_bands)

        # 2. Compensated non-homogeneous tiles (O_plus, O_minus)
        comp = cmilp.select_compensation_spec(data, spec=spec)
        if comp is not None and comp["big_idx"] in active_idx:
            delta = int(comp["delta"])
            if base_vec[comp["big_idx"]] > delta:
                p_vec = list(base_vec)
                m_vec = list(base_vec)
                p_vec[comp["big_idx"]] += delta
                m_vec[comp["big_idx"]] -= delta
                tasks.append(("comp_plus", p_vec, True))
                tasks.append(("comp_minus", m_vec, True))

        # 3. Base & unit1 fillers (guarantee exact MILP feasibility for ANY target_n)
        tasks.append(("base", base_vec, False))
        if k_base > 1:
            tasks.append(("unit1", unit_vec, False))

        # Spend ~60% of remaining time building a genuinely high-density column library
        build_budget = min(115.0, max(24.0, (deadline - time.perf_counter()) * 0.58))
        per_col_s = min(24.0, max(8.0, build_budget / max(1, len(tasks))))
        built_cols: list[dict[str, Any]] = []
        special_indices: list[int] = []

        for idx_t, (tag, vec, is_special) in enumerate(tasks):
            if deadline - time.perf_counter() < 18.0:
                break
            blk = cmilp._pack_custom_tile(
                data,
                vec,
                seconds=min(per_col_s, deadline - time.perf_counter() - 12.0),
                seed=seed + 8100 + idx_t * 41,
                workers=workers,
                folder=workdir / f"colgen_{tag}",
                pi1=pi1,
                core=core,
                spec=spec,
                sep=1.010,
            )
            if blk is not None:
                if is_special:
                    special_indices.append(len(built_cols))
                built_cols.append(blk)
                events.append({"stage": f"colgen_build_{tag}", "len": round(blk["length"], 2), "is_special": is_special})

        if len(built_cols) >= 2 and (deadline - time.perf_counter()) >= 14.0:
            variants = parity._prepare_block_variants(data, built_cols, slice_mm=0.25, pad_mm=0.510)
            vecs = [b["vec"] for b in built_cols]
            lens = [b["length"] for b in built_cols]

            # Solve MILP for target = current_floor + 1 (and immediately hunt +2 if it wins!)
            for milp_round in range(2):
                if deadline - time.perf_counter() < 12.0:
                    break
                floor_n = current_floor()
                target = (floor_n + 1) if floor_n > 0 else min(ub, est_n + 1)
                if target <= 0 or target > ub:
                    break
                target_counts = [target * v for v in unit_vec]

                best_skel: list[dict[str, Any]] | None = None
                best_skel_len = math.inf
                tried_counts: set[tuple[int, ...]] = set()
                for min_sp in (0, 1, 2, 4):
                    counts, _ = cmilp.solve_compensated_milp(
                        vecs,
                        lens,
                        target_counts,
                        sep=1.010,
                        min_compensated_tiles=min_sp,
                        compensated_indices=special_indices,
                    )
                    if counts is None or tuple(counts) in tried_counts:
                        continue
                    tried_counts.add(tuple(counts))
                    order_seq = parity.optimize_order_and_orient(
                        counts, variants, allow_flip=spec.allow_block_flip_180
                    )
                    placed, comp_len = parity.place_profile_sequence(data, order_seq, variants)
                    if placed and math.isfinite(comp_len) and comp_len < best_skel_len:
                        best_skel, best_skel_len = placed, float(comp_len)

                if best_skel is None:
                    break

                if use_large_only:
                    guest_counts = {i: target * int(data["pieces"][i]["quantity"]) for i in guest_idx}
                    full_items, full_len, edt_info = insert_guests_edt_and_overflow(
                        data,
                        best_skel,
                        guest_counts,
                        core,
                        spec=spec,
                        target_n=target,
                        sep=1.010,
                        deadline=min(deadline - 6.0, time.perf_counter() + 10.0),
                    )
                else:
                    full_items, full_len, edt_info = best_skel, best_skel_len, {"skel_len": round(best_skel_len, 2)}

                events.append({"stage": f"ortho_colgen_r{milp_round}", "target": target, **edt_info})
                won = polish_full_strip(
                    full_items, full_len, target, f"ortho_colgen_r{milp_round}", seed + 8600 + milp_round * 29
                )
                if not won:
                    break

    return {
        "ran": True,
        "best_n": best_n,
        "prefer_c2f": prefer_c2f,
        "large_types": len(large_idx),
        "guest_types": len(guest_idx),
        "elapsed_s": round(time.perf_counter() - started, 3),
        "events": events,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=["B", "S", "Z"], required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--peer-nbest", type=Path, default=None)
    parser.add_argument("--workdir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    res = run_orthogonal_solver(
        root=args.root,
        input_path=args.input,
        output_path=args.output,
        mode=args.mode,
        deadline_mono=args.deadline,
        seed=args.seed,
        workers=args.workers,
        peer_nbest_path=args.peer_nbest,
        workdir=args.workdir,
    )
    args.report.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "events"}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
