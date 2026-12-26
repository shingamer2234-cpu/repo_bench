"""Tail-shortening cavity repair for nested markers (R5).

Removes the `k` rightmost tail-defining pieces (trying small subsets `k = 1, 2, 4, 6, 8` up to
`max_k`), keeps all other `N - k` pieces strictly fixed, and re-inserts the removed pieces
(largest-area first) into the earliest leftmost feasible cavity along `[0, best_len) x [0, W]`
using exact Shapely collision checks and boundary-touching binary-search slides (horizontal,
vertical, and diagonal).

Strictly enforces all three Finals orientation rules:
- `one_way`: `[0]` only
- `bundle_one_way`: pieces of a set that still has any fixed member keep that set's exact angle;
  only when ALL pieces of a set are in the removed subset may the set flip together (`0` or `180`),
  with every member of the set assigned the same angle
- `free_180`: `[0, 180]`, respecting `custom_piece_angles`

Every candidate is rebuilt via `schema.make_placement`, left-normalized, and verified through
`check_one_marker(..., strict=True)`. Never mutates or degrades the input marker.
"""
from __future__ import annotations

import time
from typing import Sequence

import numpy as np
import shapely
from shapely.geometry import Polygon

from ..schema import Instance, Marker, Placement, make_placement, marker_length, normalize_left
from .fallback import Shape, check_one_marker, custom_angle, get_shape

_EPS = 1e-9


def _to_poly(verts: Sequence[Sequence[float]]) -> Polygon:
    p = Polygon(verts)
    if not p.is_valid:
        p = p.buffer(0)
    if hasattr(shapely, "prepare"):
        shapely.prepare(p)
    return p


class _CavityPacker:
    """Exact polygon obstacle store with cavity-first leftmost search and binary-search slides."""

    def __init__(self, W: float, sep: float, deadline: float) -> None:
        self.W = float(W)
        self.sep = max(0.0, float(sep))
        self.deadline = float(deadline)
        self._cap = 128
        self.box = np.zeros((self._cap, 4), dtype=np.float64)
        self.polys = np.empty(self._cap, dtype=object)
        self.n = 0

    def add(self, poly: Polygon) -> int:
        if self.n == self._cap:
            self._cap *= 2
            box = np.zeros((self._cap, 4), dtype=np.float64)
            box[: self.n] = self.box[: self.n]
            polys = np.empty(self._cap, dtype=object)
            polys[: self.n] = self.polys[: self.n]
            self.box, self.polys = box, polys
        if hasattr(shapely, "prepare"):
            shapely.prepare(poly)
        self.box[self.n] = poly.bounds
        self.polys[self.n] = poly
        self.n += 1
        return self.n - 1

    def _collides(self, poly: Polygon, x0: float, y0: float, w: float, h: float) -> bool:
        n = self.n
        if n == 0:
            return False
        s = self.sep
        bx = self.box[:n]
        near = (
            (bx[:, 0] < x0 + w + s)
            & (bx[:, 2] > x0 - s)
            & (bx[:, 1] < y0 + h + s)
            & (bx[:, 3] > y0 - s)
        )
        idx = np.flatnonzero(near)
        if idx.size == 0:
            return False
        if s > 0.0:
            return bool(shapely.dwithin(poly, self.polys[idx], s - _EPS).any())
        # Zero-clearance mode: touching boundaries are allowed, interior overlap > 1e-9 is forbidden.
        hit = shapely.intersects(poly, self.polys[idx])
        if not hit.any():
            return False
        sub = idx[np.flatnonzero(hit)]
        areas = shapely.area(shapely.intersection(poly, self.polys[sub]))
        return bool((areas > 1e-9).any())

    def _slide_axis(self, sh: Shape, x: float, y: float, dx_dir: float, dy_dir: float, max_step: float) -> tuple[float, float, bool]:
        """Exact binary-search slide along (dx_dir, dy_dir) in {-1, 0, +1}."""
        w, h, ymax = sh.w, sh.h, self.W - sh.h
        step = max_step
        moved = False
        while step >= 0.05:
            nx = x + dx_dir * step
            ny = y + dy_dir * step
            if (
                -1e-12 <= nx
                and -1e-12 <= ny <= ymax + 1e-12
                and not self._collides(sh.poly_at(max(0.0, nx), min(max(0.0, ny), ymax)), max(0.0, nx), min(max(0.0, ny), ymax), w, h)
            ):
                x = max(0.0, nx)
                y = min(max(0.0, ny), ymax)
                moved = True
                rem = x if dx_dir < 0 else (y if dy_dir < 0 else (ymax - y if dy_dir > 0 else step))
                step = min(step, rem)
            else:
                step *= 0.5
            if time.perf_counter() > self.deadline:
                break
        return x, y, moved

    def _slide(self, sh: Shape, x: float, y: float) -> tuple[float, float]:
        """Push (x, y) as far left (and snugly down/diagonally along slanted edges) as possible."""
        w, h, ymax = sh.w, sh.h, self.W - sh.h
        for _ in range(4):
            moved = False
            x, y, m = self._slide_axis(sh, x, y, -1.0, 0.0, x)
            moved |= m
            if time.perf_counter() > self.deadline:
                break
            # Diagonal nudges follow tapered/slanted garment edges into pockets.
            for sdy in (-1.0, 1.0):
                for s in (min(x, 30.0), 10.0, 3.0, 0.8):
                    if s < 0.1 or s > x:
                        continue
                    nx = x - s
                    ny = y + sdy * s
                    if 0.0 <= ny <= ymax and not self._collides(sh.poly_at(nx, ny), nx, ny, w, h):
                        x, y, moved = nx, ny, True
                        x, y, _ = self._slide_axis(sh, x, y, -1.0, 0.0, x)
                        break
            if time.perf_counter() > self.deadline:
                break
            x, y, m2 = self._slide_axis(sh, x, y, 0.0, -1.0, y)
            if m2:
                moved = True
                x, y, _ = self._slide_axis(sh, x, y, -1.0, 0.0, x)
            if not moved:
                break
        return x, y

    def _candidate_xs(self, x_upper: float, w: float) -> np.ndarray:
        """Left-to-right X anchors combining obstacle right edges and a coarse-to-fine strip grid."""
        if x_upper <= 0.0:
            return np.array([0.0], dtype=np.float64)
        parts: list[np.ndarray] = [np.array([0.0], dtype=np.float64)]
        # Coarse grid across [0, x_upper] (~32 slices max)
        n_coarse = max(8, min(36, int(round(x_upper / max(20.0, w * 0.45))) + 1))
        parts.append(np.linspace(0.0, x_upper, n_coarse, dtype=np.float64))
        # Denser grid in the tail zone near x_upper
        tail_lo = max(0.0, x_upper - max(2.5 * w, 150.0))
        if tail_lo < x_upper:
            parts.append(np.linspace(tail_lo, x_upper, 10, dtype=np.float64))
        # Exact right edges of obstacles inside [0, x_upper]
        if self.n > 0:
            rx = self.box[: self.n, 2] + self.sep
            rx = rx[(rx >= 0.0) & (rx <= x_upper)]
            if rx.size > 40:
                # Keep evenly spaced + all rightmost 16 edges
                rx = np.sort(rx)
                head = rx[:-16]
                step = max(1, len(head) // 24)
                rx = np.concatenate((head[::step], rx[-16:]))
            if rx.size > 0:
                parts.append(rx)
        xs = np.sort(np.concatenate(parts))
        # Deduplicate near-identical X values without dropping exact obstacle right edges.
        tol = 0.05
        keep = [float(xs[0])]
        for v in xs[1:]:
            if v - keep[-1] >= tol:
                keep.append(float(v))
        if x_upper - keep[-1] > 1e-3:
            keep.append(float(x_upper))
        return np.asarray(keep, dtype=np.float64)

    def _find_at_x(self, sh: Shape, x: float) -> float | None:
        """Return a feasible y in [0, W - h] at column `x`, checking bbox corridors then exact polygons."""
        w, h = sh.w, sh.h
        ymax = self.W - h
        if ymax < -_EPS:
            return None
        ymax = max(0.0, ymax)
        if self.n == 0:
            return 0.0

        s = self.sep
        bx = self.box[: self.n]
        rel = (bx[:, 0] < x + w + s) & (bx[:, 2] > x - s)
        if not rel.any():
            return 0.0
        r = bx[rel]
        r_idx = np.flatnonzero(rel)

        # 1. O(k log k) exact bbox-corridor check (instant free slot without Shapely)
        intervals = np.column_stack((r[:, 1] - s, r[:, 3] + s))
        order = np.argsort(intervals[:, 0])
        cur_y = 0.0
        for oi in order:
            lo, hi = float(intervals[oi, 0]), float(intervals[oi, 1])
            if lo - cur_y >= h - _EPS and cur_y <= ymax + _EPS:
                y_try = min(cur_y, ymax)
                if not self._collides(sh.poly_at(x, y_try), x, y_try, w, h):
                    return y_try
            if hi > cur_y:
                cur_y = hi
        if self.W - cur_y >= h - _EPS and cur_y <= ymax + _EPS:
            y_try = min(cur_y, ymax)
            if not self._collides(sh.poly_at(x, y_try), x, y_try, w, h):
                return y_try

        # 2. Exact polygon cavity probes: obstacle bbox boundaries + uniform Y grid across [0, ymax]
        y_parts = [
            np.array([0.0, ymax], dtype=np.float64),
            r[:, 3] + s,
            r[:, 1] - h - s,
        ]
        n_y = max(6, min(20, int(round(ymax / max(h * 0.45, self.W / 20.0))) + 1)) if ymax > 0.0 else 1
        y_parts.append(np.linspace(0.0, ymax, n_y, dtype=np.float64))
        ys = np.concatenate(y_parts)
        ys = np.sort(ys[(ys >= -_EPS) & (ys <= ymax + _EPS)])
        if ys.size == 0:
            return None

        tol_y = 0.05
        prev_y = -1e9
        for yv in ys:
            y = min(max(0.0, float(yv)), ymax)
            if y - prev_y < tol_y and prev_y >= 0.0:
                continue
            prev_y = y
            # Pre-filter against r in Y before invoking Shapely
            sub_mask = (r[:, 1] < y + h + s) & (r[:, 3] > y - s)
            if not sub_mask.any():
                return y
            sub_idx = r_idx[sub_mask]
            cand = sh.poly_at(x, y)
            if s > 0.0:
                if not shapely.dwithin(cand, self.polys[sub_idx], s - _EPS).any():
                    return y
            else:
                hit = shapely.intersects(cand, self.polys[sub_idx])
                if not hit.any():
                    return y
                hit_idx = sub_idx[np.flatnonzero(hit)]
                if not (shapely.area(shapely.intersection(cand, self.polys[hit_idx])) > 1e-9).any():
                    return y
        return None

    def place_leftmost(self, shapes: Sequence[Shape], x_limit: float) -> tuple[Shape, float, float] | None:
        """Find the leftmost collision-free placement of any shape in `shapes` with `x + w < x_limit`."""
        best: tuple[float, float, Shape, float] | None = None  # (right_edge, y, sh, x)
        for sh in shapes:
            if sh.h > self.W + _EPS:
                continue
            cur_limit = best[0] if best is not None else x_limit
            x_upper = cur_limit - sh.w - 1e-4
            if x_upper < -_EPS:
                continue
            x_upper = max(0.0, x_upper)
            xs = self._candidate_xs(x_upper, sh.w)
            hit_count = 0
            for x in xs:
                if time.perf_counter() > self.deadline:
                    break
                if best is not None and x + sh.w >= best[0] - 1e-4:
                    break
                y = self._find_at_x(sh, float(x))
                if y is not None:
                    sx, sy = self._slide(sh, float(x), y)
                    right = sx + sh.w
                    if right < x_limit - 1e-4 and (
                        best is None or (right < best[0] - 1e-6) or (abs(right - best[0]) <= 1e-6 and sy < best[1])
                    ):
                        best = (right, sy, sh, sx)
                    hit_count += 1
                    # After 2 hits in increasing X order, sliding already pulled left; stop scanning deeper X.
                    if hit_count >= 2:
                        break
        if best is None:
            return None
        _, y, sh, x = best
        return sh, x, y


def _allowed_angles_for_piece(
    mode: str,
    pl: Placement,
    instance: Instance,
    chosen_set_angle: dict[int, int],
    custom: dict[str, int] | None,
) -> tuple[int, ...]:
    if mode == "one_way":
        return (0,)
    if mode == "bundle_one_way":
        if pl.set_id in chosen_set_angle:
            return (chosen_set_angle[pl.set_id],)
        return (0, 180)
    c = custom_angle(custom, instance.piece(pl.size, pl.piece_id))
    return (c,) if c in (0, 180) else (0, 180)


def _try_subset(
    instance: Instance,
    marker: Marker,
    mode: str,
    removed_indices: list[int],
    best_len: float,
    sep_mm: float,
    deadline: float,
    custom: dict[str, int] | None,
    order_key_fn,
    forced_free_set_angle: int | None = None,
) -> tuple[list[Placement], float] | None:
    """Fix all pieces outside `removed_indices` and re-insert `removed_indices` strictly left of `best_len`."""
    pls = marker.placements
    removed_set = set(removed_indices)
    packer = _CavityPacker(instance.W, sep_mm, deadline)

    # Fixed pieces become obstacles; record their set angles for bundle_one_way.
    chosen_set_angle: dict[int, int] = {}
    for i, pl in enumerate(pls):
        if i in removed_set:
            continue
        packer.add(_to_poly(pl.vertices))
        if mode == "bundle_one_way":
            chosen_set_angle.setdefault(pl.set_id, int(pl.angle))

    if mode == "bundle_one_way" and forced_free_set_angle in (0, 180):
        for i in removed_indices:
            sid = pls[i].set_id
            if sid not in chosen_set_angle:
                chosen_set_angle[sid] = int(forced_free_set_angle)

    # Order removed pieces (default: largest area first).
    ordered = sorted(removed_indices, key=lambda idx: order_key_fn(idx))
    placed_map: dict[int, Placement] = {}

    for idx in ordered:
        if time.perf_counter() > deadline:
            return None
        old = pls[idx]
        piece = instance.piece(old.size, old.piece_id)
        angs = _allowed_angles_for_piece(mode, old, instance, chosen_set_angle, custom)
        shapes = [get_shape(piece, a) for a in angs]
        res = packer.place_leftmost(shapes, best_len)
        if res is None:
            return None
        sh, x0, y0 = res
        if mode == "bundle_one_way" and old.set_id not in chosen_set_angle:
            chosen_set_angle[old.set_id] = sh.angle
        tx, ty = sh.tx_ty(x0, y0)
        new_pl = make_placement(
            piece,
            sh.angle,
            tx,
            ty,
            marker_id=old.marker_id,
            set_id=old.set_id,
            locked=old.locked,
        )
        placed_map[idx] = new_pl
        packer.add(sh.poly_at(x0, y0))

    cand_pls = [placed_map[i] if i in placed_map else pls[i] for i in range(len(pls))]
    if not any(p.locked for p in pls):
        cand_pls = normalize_left(cand_pls)
    L1 = marker_length(cand_pls)
    if not (L1 < best_len - 1e-4):
        return None
    rep = check_one_marker(
        instance,
        marker.ratio,
        cand_pls,
        mode,
        custom,
        marker_id=marker.marker_id,
        spreads=marker.spreads,
        strict=True,
    )
    if not rep.ok:
        return None
    return cand_pls, L1


def repair_marker_tail(
    instance: Instance,
    marker: Marker,
    mode: str,
    *,
    time_s: float = 3.0,
    custom_piece_angles: dict[str, int] | None = None,
    max_k: int = 8,
    sep_mm: float = 0.002,
) -> Marker:
    """Shorten a marker by removing the `k` rightmost tail-defining pieces and re-inserting them
    into earlier feasible cavities inside the strip.

    Tries subsets `k` in `(1, 2, 4, 6, 8)` (capped by `max_k` and unlocked piece count), repeating
    iteratively whenever an improvement is found within `time_s`. Returns the original `marker`
    unchanged if no strictly shorter, strictly valid layout is found.
    """
    t0 = time.perf_counter()
    if not marker.placements or time_s <= 0.05 or max_k <= 0:
        return marker

    deadline = t0 + float(time_s) - 0.05
    custom = custom_piece_angles if mode == "free_180" else None
    L0 = marker_length(marker.placements)
    best_marker = marker
    best_len = L0
    rounds_accepted = 0
    k_won: list[int] = []

    base_ks = [k for k in (1, 2, 4, 6, 8) if k <= int(max_k)]
    if int(max_k) not in base_ks and int(max_k) > 0:
        base_ks.append(int(max_k))
    base_ks = sorted(set(base_ks))

    for _round in range(4):
        if time.perf_counter() >= deadline:
            break
        pls = best_marker.placements
        # Never disturb explicitly locked placements.
        unlocked = [i for i, p in enumerate(pls) if not p.locked]
        if not unlocked:
            break
        # Sort by descending max_x (tail-defining pieces first), tie-break by min_x desc then area asc.
        metrics = {}
        for i in unlocked:
            xs = [v[0] for v in pls[i].vertices]
            piece = instance.piece(pls[i].size, pls[i].piece_id)
            metrics[i] = (max(xs), min(xs), piece.area, piece.bbox[2] - piece.bbox[0])
        ranked = sorted(unlocked, key=lambda i: (-metrics[i][0], -metrics[i][1], metrics[i][2]))

        round_improved = False
        for k in base_ks:
            if k > len(ranked) or time.perf_counter() >= deadline:
                break
            subset = ranked[:k]
            # Primary order: largest area first; secondary (for k >= 2): widest first.
            orders = [lambda idx: (-metrics[idx][2], -metrics[idx][3], idx)]
            if k >= 2:
                orders.append(lambda idx: (-metrics[idx][3], -metrics[idx][2], idx))
            for ord_fn in orders:
                if time.perf_counter() >= deadline:
                    break
                angle_trials: tuple[int | None, ...] = (None,)
                if mode == "bundle_one_way":
                    removed_set = set(subset)
                    fixed_sids = {pls[i].set_id for i in range(len(pls)) if i not in removed_set}
                    if any(pls[i].set_id not in fixed_sids for i in subset):
                        angle_trials = (None, 180, 0)
                for forced_ang in angle_trials:
                    if time.perf_counter() >= deadline:
                        break
                    res = _try_subset(
                        instance,
                        best_marker,
                        mode,
                        subset,
                        best_len,
                        float(sep_mm),
                        deadline,
                        custom,
                        ord_fn,
                        forced_free_set_angle=forced_ang,
                    )
                    if res is not None:
                        cand_pls, L1 = res
                        best_len = L1
                        rounds_accepted += 1
                        k_won.append(k)
                        meta = dict(best_marker.meta)
                        meta["tail_repair"] = {
                            "accepted": True,
                            "input_length": L0,
                            "length": L1,
                            "gain_mm": round(L0 - L1, 4),
                            "rounds": rounds_accepted,
                            "k_won": list(k_won),
                            "wall_s": round(time.perf_counter() - t0, 3),
                        }
                        best_marker = Marker(
                            best_marker.marker_id,
                            dict(best_marker.ratio),
                            list(best_marker.spreads),
                            cand_pls,
                            meta,
                        )
                        round_improved = True
                        break
                if round_improved:
                    break
            if round_improved:
                break
        if not round_improved:
            break

    return best_marker
