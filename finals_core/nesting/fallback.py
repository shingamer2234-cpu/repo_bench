"""Guaranteed-valid fallback nester (owner: SA-4).

`shelf_nest` is the pipeline's last resort: pure Python + shapely, valid for any ratio and mode. Stage 1 stacks the
piece bounding boxes in columns across W (valid by construction, bounding boxes never touch). Stage 2 is a
bottom-left fill with exact polygon clearance checks; every placement is checked, then the whole layout goes through
the strict checker, and Stage 1 is returned if Stage 2 were ever rejected.

`BLPacker` / `Shape` are shared with lock_renest (placing free pieces around locked ones).
"""
from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Iterable, Sequence

import numpy as np
import shapely
from shapely.affinity import translate
from shapely.geometry import Polygon

from ..schema import (DEFAULT_SEP_MM, Instance, Marker, Piece, Placement, Solution, make_placement,
                      marker_length, size_sort_key)
from .spyrrow_engine import NestError, NestRequest, NestResult

_EPS = 1e-9


# --------------------------------------------------------------------------------------------------- shapes
class Shape:
    """A piece at a fixed angle (0 / 180) with its lower-left bbox corner at the origin."""

    __slots__ = ("piece", "angle", "minx", "miny", "w", "h", "poly0", "_area")

    def __init__(self, piece: Piece, angle: int) -> None:
        sg = 1.0 if angle == 0 else -1.0
        pts = [(sg * x, sg * y) for x, y in piece.vertices]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.piece = piece
        self.angle = int(angle)
        self.minx, self.miny = min(xs), min(ys)
        self.w, self.h = max(xs) - self.minx, max(ys) - self.miny
        poly = Polygon([(x - self.minx, y - self.miny) for x, y in pts])
        if not poly.is_valid:
            poly = poly.buffer(0)
        self.poly0 = poly
        self._area = piece.area

    def tx_ty(self, x0: float, y0: float) -> tuple[float, float]:
        """Translation (schema.transform) that puts the lower-left bbox corner at (x0, y0)."""
        return x0 - self.minx, y0 - self.miny

    def poly_at(self, x0: float, y0: float) -> Polygon:
        return translate(self.poly0, x0, y0)


_SHAPES: dict[tuple[str, str, int], Shape] = {}


def get_shape(piece: Piece, angle: int) -> Shape:
    k = (piece.size, piece.id, int(angle))
    s = _SHAPES.get(k)
    if s is None or s.piece is not piece:
        s = _SHAPES[k] = Shape(piece, angle)
    return s


# -------------------------------------------------------------------------------------------- bottom-left packer
class BLPacker:
    """Bottom-left placement among obstacles with exact clearance `sep` (shapely) inside [0, inf) x [0, W]."""

    def __init__(self, W: float, sep: float, deadline: float | None = None) -> None:
        self.W, self.sep, self.deadline = float(W), float(sep), deadline
        self._cap = 256
        self.box = np.zeros((self._cap, 4))
        self.n = 0
        self.polys = np.empty(self._cap, dtype=object)
        self.max_x = 0.0

    # obstacles ------------------------------------------------------------------------------------------
    def add(self, poly: Polygon) -> int:
        if self.n == self._cap:
            self._cap *= 2
            box = np.zeros((self._cap, 4))
            box[: self.n] = self.box[: self.n]
            polys = np.empty(self._cap, dtype=object)
            polys[: self.n] = self.polys[: self.n]
            self.box, self.polys = box, polys
        b = poly.bounds
        self.box[self.n] = b
        self.polys[self.n] = poly
        self.n += 1
        self.max_x = max(self.max_x, b[2])
        return self.n - 1

    def remove(self, i: int) -> None:
        """Take obstacle i out (its box moves far away; the slot stays so indices are stable)."""
        self.box[i] = (-1e12, -1e12, -1e12 + 1.0, -1e12 + 1.0)

    def set(self, i: int, poly: Polygon) -> None:
        self.box[i] = poly.bounds
        self.polys[i] = poly

    def _collides(self, poly: Polygon, x0: float, y0: float, w: float, h: float) -> bool:
        n, s = self.n, self.sep
        if n == 0:
            return False
        bx = self.box[:n]
        near = (bx[:, 0] < x0 + w + s) & (bx[:, 2] > x0 - s) & (bx[:, 1] < y0 + h + s) & (bx[:, 3] > y0 - s)
        idx = np.flatnonzero(near)
        if idx.size == 0:
            return False
        return bool(shapely.dwithin(poly, self.polys[idx], s - _EPS).any())

    # candidate search -----------------------------------------------------------------------------------
    def bbox_slot(self, w: float, h: float) -> tuple[float, float]:
        """Lowest-leftmost position whose bbox keeps clearance `sep` from every obstacle bbox (always valid)."""
        n, s, W = self.n, self.sep, self.W
        ymax = W - h
        if n == 0:
            return 0.0, 0.0
        bx = self.box[:n]
        xs = np.unique(np.concatenate(([0.0], bx[:, 2] + s)))
        xs = xs[xs >= 0.0]
        for x in xs:
            rel = (bx[:, 0] - s < x + w) & (bx[:, 2] + s > x)
            if not rel.any():
                return float(x), 0.0
            r = bx[rel]
            ys = np.unique(np.concatenate(([0.0, ymax], r[:, 3] + s)))
            ys = ys[(ys <= ymax + _EPS) & (ys >= 0.0)]
            if ys.size == 0:
                continue
            free = ((ys[:, None] >= r[None, :, 3] + s) | (ys[:, None] + h <= r[None, :, 1] - s)).all(axis=1)
            if free.any():
                return float(x), float(min(ys[np.argmax(free)], max(ymax, 0.0)))
        return float(xs[-1]), 0.0  # pragma: no cover  (the last x is always free)

    def _slide(self, shape: Shape, x: float, y: float) -> tuple[float, float]:
        """Greedy exact slide left then down (then left again); only collision-free positions are accepted."""
        w, h, ymax = shape.w, shape.h, self.W - shape.h
        for _ in range(3):
            moved = False
            for axis in (0, 1):
                step = x if axis == 0 else y
                while step >= 0.1:
                    nx, ny = (x - step, y) if axis == 0 else (x, y - step)
                    if nx >= 0.0 and ny >= 0.0 and not self._collides(shape.poly_at(nx, ny), nx, ny, w, h):
                        x, y, moved = nx, ny, True
                        step = min(step, x if axis == 0 else y)
                    else:
                        step *= 0.5
                if self.deadline is not None and time.perf_counter() > self.deadline:
                    return x, min(y, ymax)
            if not moved:
                break
        return x, y

    def place(self, shapes: Sequence[Shape], slide: bool = True, add: bool = True) -> tuple[Shape, float, float]:
        """Place the best of `shapes` (alternative angles of one piece). Returns (shape, x0, y0) of its bbox corner."""
        cands = []
        for sh in shapes:
            if sh.h > self.W + _EPS:
                continue
            x, y = self.bbox_slot(sh.w, sh.h)
            cands.append((x + sh.w, y, sh, x))
        if not cands:
            raise NestError(f"piece {shapes[0].piece.key} is taller than the fabric width {self.W}")
        cands.sort(key=lambda c: (round(c[0], 6), c[1]))
        _, y, sh, x = cands[0]
        if slide and (self.deadline is None or time.perf_counter() < self.deadline):
            x, y = self._slide(sh, x, y)
        if add:
            self.add(sh.poly_at(x, y))
        return sh, x, y


# ------------------------------------------------------------------------------------------------ helpers
def expand_sets(instance: Instance, ratio: dict[str, int]) -> list[tuple[int, str, Piece]]:
    """[(set_id, size, piece)] with one entry per physical piece (quantity copies), set ids 1..n_sets."""
    out: list[tuple[int, str, Piece]] = []
    sid = 0
    for size in sorted((s for s, c in ratio.items() if int(c) > 0), key=size_sort_key):
        pieces = instance.pieces_of(size)
        if not pieces:
            raise NestError(f"size {size!r} has no pieces")
        for _ in range(int(ratio[size])):
            sid += 1
            for p in pieces:
                for _q in range(p.quantity):
                    out.append((sid, size, p))
    return out


def custom_angle(custom: dict[str, int] | None, piece: Piece) -> int | None:
    if not custom:
        return None
    for k in (f"{piece.size}:{piece.id}", piece.id):
        if k in custom:
            return int(custom[k])
    return None


def check_one_marker(instance: Instance, ratio: dict[str, int], placements: list[Placement], mode: str,
                     custom: dict[str, int] | None = None, *, marker_id: int | None = None,
                     spreads: Iterable[int] = (1,), limits=None, strict: bool = True):
    """Strict checker on ONE marker (a copy of the instance whose order is ratio x spreads)."""
    from dataclasses import replace
    from ..checker import check_solution
    sp = [int(h) for h in spreads]
    plies = sum(sp)
    inst = replace(instance, order={s: int(c) * plies for s, c in ratio.items() if int(c) > 0})
    mid = placements[0].marker_id if marker_id is None and placements else (marker_id or 0)
    # NestResult placements carry marker_id 0 by contract; the checker requires a positive id, and
    # Solution.to_output_json writes the Marker's id on every placement, so check under id 1 in that case
    mid = int(mid) if mid and int(mid) > 0 else 1
    doc = Solution([Marker(mid, dict(ratio), sp, placements)]).to_output_json()
    return check_solution(inst, doc, mode, limits, custom if mode == "free_180" else None, strict=strict)


def _angles_for(mode: str, piece: Piece, custom: dict[str, int] | None) -> tuple[int, ...]:
    if mode == "free_180":
        c = custom_angle(custom, piece)
        return (c,) if c in (0, 180) else (0, 180)
    return (0,)


def _stage1_columns(items, W: float, sep: float, order_key) -> tuple[list[tuple[float, float]], float]:
    """Bounding-box columns across W. items: list of Shape. Returns lower-left corners and the length."""
    order = sorted(range(len(items)), key=lambda i: order_key(items[i]))
    pos: list[tuple[float, float]] = [(0.0, 0.0)] * len(items)
    x_col, y_cur, col_w, length = 0.0, 0.0, 0.0, 0.0
    started = False
    for i in order:
        sh = items[i]
        if sh.h > W + _EPS:
            raise NestError(f"piece {sh.piece.key} is taller than the fabric width {W}")
        if started and y_cur + sh.h > W + _EPS:
            x_col += col_w + sep
            y_cur, col_w = 0.0, 0.0
        pos[i] = (x_col, y_cur)
        y_cur += sh.h + sep
        col_w = max(col_w, sh.w)
        length = max(length, x_col + sh.w)
        started = True
    return pos, length


def _make_result(instance: Instance, req: NestRequest, items, shapes, pos, engine: str, t0: float,
                 meta: dict) -> NestResult:
    pls = []
    for (sid, size, piece), sh, (x0, y0) in zip(items, shapes, pos):
        tx, ty = sh.tx_ty(x0, y0)
        pls.append(make_placement(piece, sh.angle, tx, ty, marker_id=0, set_id=sid))
    length = marker_length(pls)
    area = instance.ratio_area(req.ratio)
    eff = area / (length * instance.W) if length > 0 else 0.0
    feas = req.max_len is None or length <= req.max_len + 1e-6
    return NestResult(dict(req.ratio), req.mode, length, eff, pls, feas, time.perf_counter() - t0, engine, meta)


# ------------------------------------------------------------------------------------------------- shelf_nest
def shelf_nest(instance: Instance, req: NestRequest) -> NestResult:
    """Pure-Python placement that is always valid (bounding-box shelves / bottom-left fill with shapely checks,
    respecting the orientation mode and custom angles). Used when spyrrow fails or times out.

    shortcut: bottom-left with greedy slides gives ~55-70 % efficiency, not competitive with spyrrow; it exists so a
    dataset never fails. Upgrade path: none needed, spyrrow is the quality engine."""
    t0 = time.perf_counter()
    sep = float(req.sep_mm)
    W = float(instance.W)
    items = expand_sets(instance, req.ratio)
    if not items:
        raise NestError("empty ratio")
    custom = req.custom_piece_angles if req.mode == "free_180" else None
    base_angle = [(_angles_for(req.mode, p, custom)[0]) for _, _, p in items]
    base_shapes = [get_shape(p, a) for (_, _, p), a in zip(items, base_angle)]

    # Stage 1: columns of bounding boxes (two orders, keep the shorter).
    best1 = None
    for key in (lambda s: (-s.h, -s.w), lambda s: (-s.w, -s.h)):
        pos1, len1 = _stage1_columns(base_shapes, W, sep, key)
        if best1 is None or len1 < best1[1] - 1e-9:
            best1 = (pos1, len1)
    pos1, len1 = best1
    res1 = _make_result(instance, req, items, base_shapes, pos1, "shelf-fallback", t0, {"stage": "columns"})

    # Stage 2: bottom-left fill with exact polygon clearance (time-boxed, still valid when cut short).
    budget = max(0.3, min(0.7 * float(req.time_s), 2.0))

    def bottom_left(order_key, deadline: float, stage: str) -> NestResult | None:
        pk = BLPacker(W, sep, deadline=deadline)
        shapes2: list[Shape | None] = [None] * len(items)
        pos2: list[tuple[float, float]] = [(0.0, 0.0)] * len(items)
        try:
            for i in sorted(range(len(items)), key=order_key):
                p = items[i][2]
                cand = [get_shape(p, a) for a in _angles_for(req.mode, p, custom)]
                sh, x, y = pk.place(cand)
                shapes2[i], pos2[i] = sh, (x, y)
            return _make_result(instance, req, items, shapes2, pos2, "shelf-fallback", t0, {"stage": stage})
        except Exception:  # noqa: BLE001  (never let stage 2 break the guarantee)
            return None

    res2 = bottom_left(lambda i: (-items[i][2].area, items[i][0]), t0 + budget, "bottom-left")
    cands = [r for r in (res2, res1) if r is not None]
    if req.max_len is not None and min(r.length for r in cands) > req.max_len + 1e-6:
        # max_len awareness: other insertion orders, only while the best layout is still too long
        t_end = t0 + max(budget, min(0.85 * float(req.time_s), 8.0))
        for tag, key in (("bl-height", lambda i: (-get_shape(items[i][2], 0).h, -items[i][2].area)),
                         ("bl-width", lambda i: (-get_shape(items[i][2], 0).w, -items[i][2].area)),
                         ("bl-size-major", lambda i: (items[i][0], -items[i][2].area))):
            if time.perf_counter() >= t_end:
                break
            extra = bottom_left(key, t_end, tag)
            if extra is not None:
                cands.append(extra)
                if extra.length <= req.max_len + 1e-6:
                    break

    for res in sorted(cands, key=lambda r: r.length):
        rep = check_one_marker(instance, req.ratio, res.placements, req.mode, custom, marker_id=0)
        if rep.ok:
            res.time_s = time.perf_counter() - t0
            res.meta["stage1_length"] = len1
            return res
    raise NestError("shelf_nest produced an invalid layout (should be impossible): "
                    + "; ".join(v.message for v in rep.violations[:3]))
