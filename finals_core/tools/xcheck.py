"""xcheck: a second, independent validator for the final-round cutting plan (cross-check of finals_core/checker.py).

It shares NO code with finals_core/checker.py or finals_core/schema.py (it imports neither) and does not use shapely.

Method
    * Parsing: json with Decimal floats, then every coordinate becomes an exact integer (multiples of 10^-k, k = the
      largest number of decimals found in the files). All geometric predicates run in Python integers / Fractions.
    * Rigid check: for each placement, Q_i - P_i (angle 0) or Q_i + P_i (angle 180) must be one constant vector T
      (same vertex count, same vertex order, no mirror). The deviation from the best T (mid-range) is exact; official
      tolerance 0.01 mm, strict tolerance 1e-6 mm (the 6-decimal rounding of the output writer).
    * Bounds: x >= 0, 0 <= y <= W (strict = exact; official = 0.01 mm).
    * Overlaps, per marker: bounding-box sweep prunes piece pairs; per pair only edges inside the common bounding box
      are kept, a float orientation filter with a rigorous error margin removes the clearly separated edge pairs, and
      the survivors get exact integer segment-intersection predicates. Edges that touch the other polygon's boundary
      are split at the exact (rational) contact points and each sub-edge midpoint is located exactly (inside /
      outside / on an edge). Interiors intersect iff a sub-edge midpoint of A lies strictly inside B, or one of B in A,
      or two coincident sub-edges have the interior on the same side. A polygon pair without any boundary contact is
      decided by one exact point-in-polygon test per polygon. Touching (shared edge or vertex) is allowed.
    * Penetration estimate (a float estimate used only for the 0.01 mm "official" tolerance, never for the strict
      verdict): the largest distance to the other polygon's boundary among sample points of one polygon that lie
      inside the other (vertices, centroid, quartile points of the sub-edges found inside).
    * Orientation modes, bundle coherence per (marker_id, set_id), complete sets, exact order counts, user limits.

Usage:  python -m finals_core.tools.xcheck INPUT OUTPUT --mode {one_way,bundle_one_way,free_180}
            [--max-plies N] [--max-sets N] [--max-table-len MM] [--custom-angles FILE.json] [--official]
Prints a JSON verdict; exit code 0 when strict_ok (or official_ok with --official).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter, defaultdict
from decimal import Context, Decimal
from fractions import Fraction

import numpy as np

MODES = ("one_way", "bundle_one_way", "free_180")
TOL_MM = Fraction(1, 100)             # official tolerance (statement): vertices, overlaps, fabric edges
RIGID_STRICT_MM = Fraction(1, 10**6)  # strict: only the 6-decimal rounding of the output may remain
EPS_F = 1e-7                          # float bbox margin (mm) for the conservative pruning
MAX_OVERLAPS_PER_MARKER = 2000        # stop scanning a hopeless marker after this many overlapping pairs
MAX_REPORTED = 60
_CTX = Context(prec=300)


class XFormat(Exception):
    """The input or output document does not have the statement's structure."""


# ---------------------------------------------------------------------------------------------------------------
# parsing -> exact integers
# ---------------------------------------------------------------------------------------------------------------

def _bad_constant(name: str):
    raise ValueError(f"non-finite number {name} in JSON")


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as fh:
        return json.loads(fh.read(), parse_float=Decimal, parse_constant=_bad_constant)


def _dec(v, what: str):
    if isinstance(v, bool) or not isinstance(v, (int, Decimal)):
        raise XFormat(f"{what}: expected a number, got {v!r}")
    return v


def _exp(v) -> int:
    return 0 if isinstance(v, int) else -v.as_tuple().exponent


def _scaled(v, k: int) -> int:
    if isinstance(v, int):
        return v * 10 ** k
    return int(v.scaleb(k, _CTX))


# ---------------------------------------------------------------------------------------------------------------
# polygons
# ---------------------------------------------------------------------------------------------------------------

class Poly:
    """Polygon with exact integer vertices (units of 1/S mm) and float edge arrays (mm) for pruning only."""

    __slots__ = ("xs", "ys", "n", "S", "x0", "x1", "y0", "y1", "area2", "sgn", "ax", "ay", "bx", "by", "exmin",
                 "exmax", "eymin", "eymax", "nz", "mag", "nxs", "nys")

    def __init__(self, xs: list[int], ys: list[int], S: int):
        self.xs, self.ys, self.S, self.n = xs, ys, S, len(xs)
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        self.nxs = xs[1:] + xs[:1]
        self.nys = ys[1:] + ys[:1]
        self.area2 = sum(xs[i] * self.nys[i] - self.nxs[i] * ys[i] for i in range(self.n))
        self.sgn = (self.area2 > 0) - (self.area2 < 0)
        fx = np.array([x / S for x in xs])
        fy = np.array([y / S for y in ys])
        self.ax, self.ay = fx, fy
        self.bx, self.by = np.roll(fx, -1), np.roll(fy, -1)
        self.exmin, self.exmax = np.minimum(self.ax, self.bx), np.maximum(self.ax, self.bx)
        self.eymin, self.eymax = np.minimum(self.ay, self.by), np.maximum(self.ay, self.by)
        self.nz = np.array([(xs[i] != self.nxs[i]) or (ys[i] != self.nys[i]) for i in range(self.n)])
        self.mag = float(max(np.abs(fx).max(), np.abs(fy).max(), 1.0))

    def edges_in(self, rx0: float, ry0: float, rx1: float, ry1: float) -> np.ndarray:
        m = (self.nz & (self.exmax >= rx0 - EPS_F) & (self.exmin <= rx1 + EPS_F)
             & (self.eymax >= ry0 - EPS_F) & (self.eymin <= ry1 + EPS_F))
        return np.nonzero(m)[0]


def _orient(ax, ay, bx, by, cx, cy):
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _sign(v) -> int:
    return (v > 0) - (v < 0)


_ZERO, _ONE = Fraction(0), Fraction(1)


def seg_contact(ax, ay, bx, by, cx, cy, dx, dy):
    """Exact contact of segments ab and cd (integer coordinates). None when disjoint, else (tp, tq): the contact
    parameters (Fractions in [0,1]) on ab and on cd (two values each for a collinear overlap)."""
    d1 = _orient(cx, cy, dx, dy, ax, ay)
    d2 = _orient(cx, cy, dx, dy, bx, by)
    d3 = _orient(ax, ay, bx, by, cx, cy)
    d4 = _orient(ax, ay, bx, by, dx, dy)
    s1, s2, s3, s4 = _sign(d1), _sign(d2), _sign(d3), _sign(d4)
    if s1 * s2 > 0 or s3 * s4 > 0:
        return None
    if s1 == 0 and s2 == 0 and s3 == 0 and s4 == 0:  # collinear
        ux, uy = bx - ax, by - ay
        den = ux * ux + uy * uy
        tc = Fraction((cx - ax) * ux + (cy - ay) * uy, den)
        td = Fraction((dx - ax) * ux + (dy - ay) * uy, den)
        lo, hi = max(_ZERO, min(tc, td)), min(_ONE, max(tc, td))
        if lo > hi:
            return None
        vx, vy = dx - cx, dy - cy
        den2 = vx * vx + vy * vy
        tq = []
        for t in (lo, hi):
            px, py = ax + t * ux, ay + t * uy
            tq.append(((px - cx) * vx + (py - cy) * vy) / den2)
        return [lo, hi], tq
    return [Fraction(d1, d1 - d2)], [Fraction(d3, d3 - d4)]


_OUT, _IN = 0, 1


def locate(Q: Poly, px, py):
    """Exact position of the point (px, py) (ints / Fractions in Q's integer units): _IN, _OUT or (2, j) when it
    lies on edge j of Q."""
    fy = float(py) / Q.S
    cand = np.nonzero(Q.nz & (Q.eymin <= fy + EPS_F) & (Q.eymax >= fy - EPS_F))[0]
    xs, ys, nxs, nys = Q.xs, Q.ys, Q.nxs, Q.nys
    inside = False
    for j in cand.tolist():
        x1, y1, x2, y2 = xs[j], ys[j], nxs[j], nys[j]
        dx, dy = x2 - x1, y2 - y1
        cr = dx * (py - y1) - dy * (px - x1)
        if cr == 0 and min(x1, x2) <= px <= max(x1, x2) and min(y1, y2) <= py <= max(y1, y2):
            return (2, j)
        if (y1 > py) != (y2 > py):
            lhs = (px - x1) * dy
            rhs = (py - y1) * dx
            if (lhs < rhs) == (dy > 0):
                inside = not inside
    return _IN if inside else _OUT


def _depth_into(Q: Poly, pts: np.ndarray) -> float:
    """Float estimate: the largest distance to the boundary of Q among the points that lie inside Q."""
    if len(pts) == 0:
        return 0.0
    px, py = pts[:, 0][:, None], pts[:, 1][:, None]
    ax, ay, bx, by = Q.ax[None, :], Q.ay[None, :], Q.bx[None, :], Q.by[None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        cond = (ay > py) != (by > py)
        xint = ax + (py - ay) * (bx - ax) / (by - ay)
        inside = ((cond & (px < xint)).sum(axis=1) % 2) == 1
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = np.where(l2 > 0, ((px - ax) * dx + (py - ay) * dy) / np.where(l2 > 0, l2, 1.0), 0.0)
        t = np.clip(t, 0.0, 1.0)
        dist = np.hypot(px - (ax + t * dx), py - (ay + t * dy)).min(axis=1)
    return float(dist[inside].max()) if inside.any() else 0.0


def _centroid(P: Poly) -> tuple[float, float]:
    a2 = P.area2
    if a2 == 0:
        return float(np.mean(P.ax)), float(np.mean(P.ay))
    cx = sum((P.xs[i] + P.nxs[i]) * (P.xs[i] * P.nys[i] - P.nxs[i] * P.ys[i]) for i in range(P.n))
    cy = sum((P.ys[i] + P.nys[i]) * (P.xs[i] * P.nys[i] - P.nxs[i] * P.ys[i]) for i in range(P.n))
    return cx / (3 * a2) / P.S, cy / (3 * a2) / P.S


def _split_classify(P: Poly, Q: Poly, contacts: dict[int, set], samples: list[tuple[float, float]]):
    """Split the edges of P that touch Q at the contact parameters, locate every sub-edge midpoint in Q.
    Returns (interior_overlap, coincident_same_side_overlap)."""
    overlap = coincident = False
    S = P.S
    for i, bps in contacts.items():
        ts = sorted(bps | {_ZERO, _ONE})
        ax, ay, bx, by = P.xs[i], P.ys[i], P.nxs[i], P.nys[i]
        ux, uy = bx - ax, by - ay
        for t0, t1 in zip(ts, ts[1:]):
            if t0 == t1:
                continue
            tm = (t0 + t1) / 2
            loc = locate(Q, ax + tm * ux, ay + tm * uy)
            if loc == _IN:
                overlap = True
                for q in (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)):
                    t = t0 + (t1 - t0) * q
                    samples.append((float(ax + t * ux) / S, float(ay + t * uy) / S))
            elif loc != _OUT:
                j = loc[1]
                dot = (ux * (Q.nxs[j] - Q.xs[j]) + uy * (Q.nys[j] - Q.ys[j])) * P.sgn * Q.sgn
                if dot > 0:
                    overlap = coincident = True
    return overlap, coincident


def pair_overlap(P: Poly, Q: Poly):
    """Do the interiors of P and Q intersect? Returns (overlap, depth_estimate_mm, note)."""
    x0, x1 = max(P.x0, Q.x0), min(P.x1, Q.x1)
    y0, y1 = max(P.y0, Q.y0), min(P.y1, Q.y1)
    if x0 >= x1 or y0 >= y1:
        return False, 0.0, ""
    S = P.S
    rx0, rx1, ry0, ry1 = x0 / S, x1 / S, y0 / S, y1 / S
    ip, iq = P.edges_in(rx0, ry0, rx1, ry1), Q.edges_in(rx0, ry0, rx1, ry1)
    cP: dict[int, set] = defaultdict(set)
    cQ: dict[int, set] = defaultdict(set)
    if ip.size and iq.size:
        m = ((P.exmax[ip][:, None] >= Q.exmin[iq][None, :] - EPS_F) & (P.exmin[ip][:, None] <= Q.exmax[iq][None, :] + EPS_F)
             & (P.eymax[ip][:, None] >= Q.eymin[iq][None, :] - EPS_F) & (P.eymin[ip][:, None] <= Q.eymax[iq][None, :] + EPS_F))
        a, b = np.nonzero(m)
        if a.size:
            ii, jj = ip[a], iq[b]
            Ax, Ay, Bx, By = P.ax[ii], P.ay[ii], P.bx[ii], P.by[ii]
            Cx, Cy, Dx, Dy = Q.ax[jj], Q.ay[jj], Q.bx[jj], Q.by[jj]
            mag = max(P.mag, Q.mag)
            lu, lv = np.hypot(Bx - Ax, By - Ay), np.hypot(Dx - Cx, Dy - Cy)

            def tol(l1, l2):  # rigorous float error margin of an orientation determinant
                return 1e-15 * mag * (l1 + l2) + 1e-14 * l1 * l2 + 1e-12

            ux, uy, vx, vy = Bx - Ax, By - Ay, Dx - Cx, Dy - Cy
            lc, ld = np.hypot(Cx - Ax, Cy - Ay), np.hypot(Dx - Ax, Dy - Ay)
            o1 = ux * (Cy - Ay) - uy * (Cx - Ax)
            o2 = ux * (Dy - Ay) - uy * (Dx - Ax)
            la, lb = np.hypot(Ax - Cx, Ay - Cy), np.hypot(Bx - Cx, By - Cy)
            o3 = vx * (Ay - Cy) - vy * (Ax - Cx)
            o4 = vx * (By - Cy) - vy * (Bx - Cx)
            t1, t2, t3, t4 = tol(lu, lc), tol(lu, ld), tol(lv, la), tol(lv, lb)
            sep = (((o1 > t1) & (o2 > t2)) | ((o1 < -t1) & (o2 < -t2))
                   | ((o3 > t3) & (o4 > t4)) | ((o3 < -t3) & (o4 < -t4)))
            keep = np.nonzero(~sep)[0]
            xs, ys, nxs, nys = P.xs, P.ys, P.nxs, P.nys
            qx, qy, qnx, qny = Q.xs, Q.ys, Q.nxs, Q.nys
            for k in keep.tolist():
                i, j = int(ii[k]), int(jj[k])
                r = seg_contact(xs[i], ys[i], nxs[i], nys[i], qx[j], qy[j], qnx[j], qny[j])
                if r is not None:
                    cP[i].update(r[0])
                    cQ[j].update(r[1])
    samples_p: list[tuple[float, float]] = []
    samples_q: list[tuple[float, float]] = []
    note = ""
    if cP:
        o1, c1 = _split_classify(P, Q, cP, samples_p)
        o2, c2 = _split_classify(Q, P, cQ, samples_q)
        overlap = o1 or o2
        if (c1 or c2) and not (samples_p or samples_q):
            note = "coincident boundaries, interiors on the same side"
    else:
        overlap = locate(Q, P.xs[0], P.ys[0]) == _IN or locate(P, Q.xs[0], Q.ys[0]) == _IN
        if overlap:
            note = "one polygon lies inside the other"
    if not overlap:
        return False, 0.0, ""
    # penetration estimate
    def in_rect(R: Poly):
        m = (R.ax >= rx0 - EPS_F) & (R.ax <= rx1 + EPS_F) & (R.ay >= ry0 - EPS_F) & (R.ay <= ry1 + EPS_F)
        return np.stack([R.ax[m], R.ay[m]], axis=1) if m.any() else np.zeros((0, 2))

    pp = np.vstack([in_rect(P), np.array(samples_p).reshape(-1, 2), np.array([_centroid(P)])])
    qq = np.vstack([in_rect(Q), np.array(samples_q).reshape(-1, 2), np.array([_centroid(Q)])])
    return True, max(_depth_into(Q, pp), _depth_into(P, qq)), note


# ---------------------------------------------------------------------------------------------------------------
# rigid check
# ---------------------------------------------------------------------------------------------------------------

def _fit_dev2(P: list[tuple[int, int]], Q: list[tuple[int, int]], f) -> int:
    """Largest squared deviation (integer units^2) of Q_i - f(P_i) from the best constant vector (L-inf mid-range)."""
    dxs, dys = [], []
    for (px, py), (qx, qy) in zip(P, Q):
        fx, fy = f(px, py)
        dxs.append(qx - fx)
        dys.append(qy - fy)
    mx2, my2 = min(dxs) + max(dxs), min(dys) + max(dys)  # 2 * mid-range
    return max((2 * ddx - mx2) ** 2 + (2 * ddy - my2) ** 2 for ddx, ddy in zip(dxs, dys))  # 4 * dev^2


_ROT = {
    0: lambda x, y: (x, y),
    180: lambda x, y: (-x, -y),
}
_OTHER = {
    "mirror_x": lambda x, y: (-x, y),
    "mirror_y": lambda x, y: (x, -y),
    "rot90": lambda x, y: (-y, x),
    "rot270": lambda x, y: (y, -x),
}


def _dev_mm(dev2x4: int, S: int) -> float:
    return math.sqrt(dev2x4) / 2.0 / S


def _diagnose(P, Q, S) -> str:
    """Why is Q not a 0/180 rigid copy of P? Best effort, text only."""
    best = None
    for name, f in _OTHER.items():
        d = _dev_mm(_fit_dev2(P, Q, f), S)
        if d <= 0.01:
            return f"{name}: placed polygon is a {'mirror' if name.startswith('mirror') else 'quarter-turn'} of the pattern"
        best = d if best is None else min(best, d)
    n = len(P)
    for sh in range(1, n):
        for ang, f in _ROT.items():
            if _dev_mm(_fit_dev2(P[sh:] + P[:sh], Q, f), S) <= 0.01:
                return f"vertex order is cyclically shifted by {sh} (angle {ang})"
    for ang, f in _ROT.items():
        if _dev_mm(_fit_dev2(P[::-1], Q, f), S) <= 0.01:
            return f"vertex order is reversed (angle {ang})"
    return "not a rigid 0/180 copy of the pattern"


# ---------------------------------------------------------------------------------------------------------------
# main check
# ---------------------------------------------------------------------------------------------------------------

def _viol(kind, msg, marker=None, set_id=None, within_tol=False, **extra):
    d = {"kind": kind, "msg": msg, "marker_id": marker, "set_id": set_id, "within_tol": bool(within_tol)}
    d.update(extra)
    return d


def check(inp: dict, out: dict, mode: str, limits: dict | None = None, custom_angles: dict | None = None) -> dict:
    """Independent verdict for one (input, output) pair. `inp` / `out` come from `load_json` (Decimal floats)."""
    t_start = time.perf_counter()
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    limits = limits or {}
    custom_angles = custom_angles or {}
    V: list[dict] = []
    stats: dict = {}

    # ---- input --------------------------------------------------------------------------------------------
    try:
        W_raw = _dec(inp["W"], "W")
        order_raw = inp["order"]
        pieces_raw = inp["pieces"]
        order = {str(k): int(_dec(v, f"order[{k}]")) for k, v in order_raw.items()}
        if any(isinstance(v, Decimal) and v != v.to_integral_value() for v in order_raw.values()):
            raise XFormat("order quantities must be integers")
        in_pieces: dict[tuple[str, str], dict] = {}
        coords_raw = []
        for r in pieces_raw:
            key = (str(r["size"]), str(r["id"]))
            if key in in_pieces:
                raise XFormat(f"duplicate input piece {key}")
            verts = [(_dec(x, "x"), _dec(y, "y")) for x, y in r["vertices"]]
            if len(verts) < 3:
                raise XFormat(f"input piece {key} has < 3 vertices")
            in_pieces[key] = {"qty": int(r.get("quantity", 1)), "raw": verts}
            coords_raw.extend(v for xy in verts for v in xy)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise XFormat(f"input: {exc}") from exc
    if not (W_raw > 0):
        raise XFormat("W must be positive")
    # ---- output (structure) -------------------------------------------------------------------------------------
    try:
        if not isinstance(out, dict) or set(out.keys()) != {"markers", "placements"}:
            V.append(_viol("format", f"output root keys must be exactly markers and placements, got "
                                     f"{sorted(out.keys()) if isinstance(out, dict) else type(out).__name__}"))
        raw_markers = list(out["markers"])
        raw_places = list(out["placements"])
        markers: dict[int, list[int]] = {}
        for m in raw_markers:
            mid = m["marker_id"]
            if isinstance(mid, bool) or not isinstance(mid, int):
                raise XFormat(f"marker_id must be an integer: {mid!r}")
            sp = m["spreads"]
            if not isinstance(sp, list) or not sp or any(isinstance(h, bool) or not isinstance(h, int) or h < 1
                                                         for h in sp):
                V.append(_viol("format", f"spreads must be a non-empty list of positive integers: {sp!r}", mid))
                sp = [h for h in sp if isinstance(h, int) and not isinstance(h, bool) and h >= 1] \
                    if isinstance(sp, list) else []
            if mid in markers:
                V.append(_viol("format", f"duplicate marker_id {mid}", mid))
            markers[mid] = sp
        places = []
        for i, p in enumerate(raw_places):
            mid, sid = p["marker_id"], p["set_id"]
            if isinstance(mid, bool) or not isinstance(mid, int) or isinstance(sid, bool) or not isinstance(sid, int):
                raise XFormat(f"placement #{i}: marker_id and set_id must be integers")
            verts = [(_dec(x, "x"), _dec(y, "y")) for x, y in p["vertices"]]
            coords_raw.extend(v for xy in verts for v in xy)
            places.append((i, mid, sid, str(p["size"]), str(p["piece_id"]), verts))
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise XFormat(f"output: {exc}") from exc

    k = max([_exp(v) for v in coords_raw] + [_exp(W_raw), 0])
    S = 10 ** k
    W = _scaled(W_raw, k)
    tol_i = TOL_MM * S           # Fraction, in integer units
    for key, d in in_pieces.items():
        d["P"] = [(_scaled(x, k), _scaled(y, k)) for x, y in d["raw"]]
        d["area2"] = abs(sum(d["P"][i][0] * d["P"][(i + 1) % len(d["P"])][1]
                             - d["P"][(i + 1) % len(d["P"])][0] * d["P"][i][1] for i in range(len(d["P"]))))
    stats["scale_decimals"] = k

    # ---- per placement: pattern, rigid, angle, bounds -----------------------------------------------------------
    by_marker: dict[int, list[dict]] = defaultdict(list)
    ok_angles: dict[tuple[int, int], set] = {}
    worst_dev = 0.0
    n_rigid_strict = 0
    for (i, mid, sid, size, pid, verts) in places:
        tag = f"{size}:{pid}"
        if mid not in markers:
            V.append(_viol("format", f"placement #{i} ({tag}) refers to undeclared marker {mid}", mid, sid))
            continue
        d = in_pieces.get((size, pid))
        if d is None:
            V.append(_viol("format", f"placement #{i}: unknown piece {tag}", mid, sid))
            continue
        P = d["P"]
        if len(verts) != len(P):
            V.append(_viol("rigid", f"{tag}: {len(verts)} vertices, pattern has {len(P)}", mid, sid))
        Q = [(_scaled(x, k), _scaled(y, k)) for x, y in verts]
        if len(verts) != len(P):   # keep the piece for the set / order / bounds / overlap checks
            by_marker[mid].append({"set_id": sid, "size": size, "piece_id": pid, "Q": Q, "key": tag})
            continue
        devs = {a: _dev_mm(_fit_dev2(P, Q, f), S) for a, f in _ROT.items()}
        ang = min(devs, key=devs.get)
        dev = devs[ang]
        worst_dev = max(worst_dev, dev)
        ok = {a for a, dv in devs.items() if dv <= 0.01}
        if not ok:
            V.append(_viol("rigid", f"{tag}: {_diagnose(P, Q, S)} (best 0/180 deviation {dev:.6g} mm)", mid, sid,
                           deviation_mm=dev))
            ok = None   # not a rigid copy: no orientation verdict, geometry is still used below
        elif dev > 1e-6:
            n_rigid_strict += 1
            V.append(_viol("rigid", f"{tag}: deviation {dev:.6g} mm from an exact 0/180 copy", mid, sid,
                           within_tol=True, deviation_mm=dev))
        # orientation
        want = custom_angles.get(f"{size}:{pid}")
        if ok is None:
            pass
        elif mode == "one_way":
            ok &= {0}
            if not ok:
                V.append(_viol("orientation", f"one_way: {tag} is not at 0 degrees", mid, sid))
        elif mode == "free_180" and want is not None:
            ok &= {int(want)}
            if not ok:
                V.append(_viol("orientation", f"free_180: {tag} must be at {int(want)} degrees", mid, sid))
        elif mode == "bundle_one_way":
            cur = ok_angles.get((mid, sid))
            ok_angles[(mid, sid)] = ok if cur is None else (cur & ok)
        xs = [q[0] for q in Q]
        ys = [q[1] for q in Q]
        for lab, amount in (("x < 0", -min(xs)), ("y < 0", -min(ys)), ("y > W", max(ys) - W)):
            if amount > 0:
                V.append(_viol("bounds", f"{tag} outside the fabric ({lab} by {amount / S:.6g} mm)", mid, sid,
                               within_tol=amount <= tol_i, amount_mm=amount / S))
        by_marker[mid].append({"set_id": sid, "size": size, "piece_id": pid, "Q": Q, "key": tag})
    if mode == "bundle_one_way":
        for (mid, sid), a in sorted(ok_angles.items()):
            if not a:
                V.append(_viol("orientation", "bundle_one_way: the pieces of one set are at both 0 and 180 degrees",
                               mid, sid))
    stats["max_rigid_dev_mm"] = worst_dev

    # ---- sets: one size per set, complete, quantities -----------------------------------------------------------
    set_size: dict[tuple[int, int], str] = {}
    set_count: dict[tuple[int, int], Counter] = defaultdict(Counter)
    for mid, pls in by_marker.items():
        for p in pls:
            key = (mid, p["set_id"])
            if key in set_size and set_size[key] != p["size"]:
                V.append(_viol("bundle", f"a set mixes sizes {set_size[key]} and {p['size']}", mid, p["set_id"]))
            set_size.setdefault(key, p["size"])
            set_count[key][p["piece_id"]] += 1
    for (mid, sid), size in sorted(set_size.items()):
        cnt = set_count[(mid, sid)]
        miss, extra = {}, {}
        for (s, pid), d in in_pieces.items():
            if s != size:
                continue
            diff = cnt.get(pid, 0) - d["qty"]
            if diff < 0:
                miss[pid] = -diff
            elif diff > 0:
                extra[pid] = diff
        if miss or extra:
            V.append(_viol("bundle", f"size {size}: missing {miss}, extra {extra}", mid, sid))

    # ---- markers: limits, lengths, overlaps ---------------------------------------------------------------------
    produced: Counter = Counter()
    lengths: dict[int, Fraction] = {}
    n_pieces = n_pairs = n_overlap = 0
    max_depth = 0.0
    t_ov = time.perf_counter()
    for mid in sorted(markers):
        spreads = markers[mid]
        pls = by_marker.get(mid, [])
        if not pls:
            V.append(_viol("format", "marker without placements", mid))
            continue
        n_pieces += len(pls)
        sizes_of_sets = {}
        for p in pls:
            sizes_of_sets.setdefault(p["set_id"], p["size"])
        H = sum(spreads)
        for s in sizes_of_sets.values():
            produced[s] += H
        if limits.get("max_plies") is not None:
            for h in spreads:
                if h > limits["max_plies"]:
                    V.append(_viol("limit_plies", f"spread of {h} plies > max_plies={limits['max_plies']}", mid))
        if limits.get("max_sets") is not None and len(sizes_of_sets) > limits["max_sets"]:
            V.append(_viol("limit_sets", f"{len(sizes_of_sets)} sets > max_sets={limits['max_sets']}", mid))
        Lint = max(q[0] for p in pls for q in p["Q"])
        lengths[mid] = Fraction(Lint, S)
        if limits.get("max_table_len") is not None:
            lim = Fraction(str(limits["max_table_len"])) * S
            if Lint > lim:
                V.append(_viol("limit_length", f"length {float(lengths[mid]):.6g} > max_table_len="
                                               f"{limits['max_table_len']}", mid, within_tol=Lint - lim <= tol_i))
        pls = [p for p in pls if len(p["Q"]) >= 3]
        polys = [Poly([q[0] for q in p["Q"]], [q[1] for q in p["Q"]], S) for p in pls]
        order_ix = sorted(range(len(polys)), key=lambda t: polys[t].x0)
        n_bad = 0
        stop = False
        for a_pos, a in enumerate(order_ix):
            A = polys[a]
            for b in order_ix[a_pos + 1:]:
                B = polys[b]
                if B.x0 >= A.x1:
                    break
                if B.y0 >= A.y1 or A.y0 >= B.y1 or B.x1 <= A.x0:
                    continue
                n_pairs += 1
                ov, depth, note = pair_overlap(A, B)
                if ov:
                    n_overlap += 1
                    n_bad += 1
                    max_depth = max(max_depth, depth)
                    if n_bad <= MAX_REPORTED:
                        pa, pb = pls[a], pls[b]
                        V.append(_viol("overlap", f"{pa['key']} (set {pa['set_id']}) x {pb['key']} (set {pb['set_id']})"
                                                  f": interiors intersect, penetration ~{depth:.6g} mm"
                                                  + (f" ({note})" if note else ""), mid, pa["set_id"],
                                       within_tol=depth <= 0.01, depth_mm=depth))
                    if n_bad >= MAX_OVERLAPS_PER_MARKER:
                        V.append(_viol("overlap", f"more overlapping pairs exist (scan stopped at {n_bad})", mid))
                        stop = True
                        break
            if stop:
                break
    stats["overlap_time_s"] = round(time.perf_counter() - t_ov, 4)

    # ---- exact order ---------------------------------------------------------------------------------------
    for s in sorted(set(produced) | {s for s, q in order.items() if q > 0}):
        got, want = produced.get(s, 0), order.get(s, 0)
        if got != want:
            why = "not ordered" if want <= 0 else ("shortage" if got < want else "surplus")
            V.append(_viol("order", f"size {s}: cut {got} != ordered {want} ({why})"))

    # ---- metrics ---------------------------------------------------------------------------------------------
    size_area2 = Counter()
    for (s, _), d in in_pieces.items():
        size_area2[s] += d["qty"] * d["area2"]
    order_area = sum(Fraction(size_area2[s] * q, 2 * S * S) for s, q in order.items() if q > 0 and s in size_area2)
    fabric = sum(Fraction(sum(markers[m])) * lengths[m] for m in lengths)
    metrics = {
        "n_markers": len(markers), "n_spreads": sum(len(v) for v in markers.values()),
        "marker_length_mm": {str(m): float(lengths[m]) for m in sorted(lengths)},
        "total_fabric_m": float(fabric) / 1000.0,
        "order_area_mm2": float(order_area),
        "order_efficiency_pct": (float(order_area / (Fraction(W, S) * fabric)) * 100.0) if fabric > 0 else None,
    }
    kinds = Counter(v["kind"] for v in V)
    strict_ok = not V
    official_ok = all(v["within_tol"] for v in V)
    stats.update({"n_pieces": n_pieces, "n_candidate_pairs": n_pairs, "n_overlapping_pairs": n_overlap,
                  "max_penetration_est_mm": max_depth, "n_rigid_strict_only": n_rigid_strict})
    return {"tool": "xcheck", "mode": mode, "valid": official_ok, "strict_ok": strict_ok, "official_ok": official_ok,
            "n_violations": len(V), "violation_kinds": dict(kinds), "violations": V[:MAX_REPORTED * 2],
            "metrics": metrics, "stats": stats, "time_s": round(time.perf_counter() - t_start, 4)}


def sweep(bench_json: str, data_dir: str, json_out: str | None = None) -> int:
    """Re-validate every row of a benchmark sweep table (rows with case, mode, out, effective_limits, strict_ok,
    official_ok, eta_pct) and print a markdown agreement table. Exit 1 on any disagreement."""
    import os
    with open(bench_json, "r", encoding="utf-8-sig") as fh:
        rows = json.load(fh)["rows"]
    res, bad = [], 0
    print("| case | mode | stored strict | xcheck strict | xcheck official | eta stored % | eta xcheck % | "
          "pieces | pairs | time s | agree |")
    print("|---|---|---|---|---|---:|---:|---:|---:|---:|---|")
    for r in rows:
        inp = load_json(os.path.join(data_dir, r["case"] + ".json"))
        lim = r.get("effective_limits") or {}
        t0 = time.perf_counter()
        v = check(inp, load_json(r["out"]), r["mode"], lim)
        dt = time.perf_counter() - t0
        eta = v["metrics"]["order_efficiency_pct"]
        agree = (bool(r.get("strict_ok")) == v["strict_ok"] and bool(r.get("official_ok")) == v["official_ok"]
                 and eta is not None and abs(eta - float(r["eta_pct"])) < 1e-3)
        bad += not agree
        keep = ("valid", "strict_ok", "official_ok", "eta_pct", "fabric_m")
        res.append({"case": r["case"], "mode": r["mode"], "stored": {k: r.get(k) for k in keep},
                    "xcheck": {k: v[k] for k in ("strict_ok", "official_ok", "n_violations", "violation_kinds",
                                                 "metrics", "stats", "time_s")},
                    "agree": agree, "violations": v["violations"][:5], "wall_s": round(dt, 3)})
        st = v["stats"]
        print(f"| {r['case']} | {r['mode']} | {r.get('strict_ok')} | {v['strict_ok']} | {v['official_ok']} | "
              f"{r['eta_pct']} | {eta:.4f} | {st['n_pieces']} | {st['n_candidate_pairs']} | "
              f"{dt:.2f} | {'yes' if agree else 'NO'} |", flush=True)
    print(f"\n{len(rows) - bad}/{len(rows)} agree; total xcheck time {sum(x['wall_s'] for x in res):.1f} s")
    if json_out:
        with open(json_out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m finals_core.tools.xcheck", description=__doc__.split("\n\n")[0])
    ap.add_argument("input", nargs="?")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--mode", choices=MODES)
    ap.add_argument("--sweep", metavar="BENCH.json", help="re-validate every row of a benchmark sweep table")
    ap.add_argument("--data-dir", default="finals_data", help="folder of the input files for --sweep")
    ap.add_argument("--json-out", default=None, help="--sweep: write the full per-case results here")
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--custom-angles", default=None, help='JSON file {"S:R1": 180, ...} for free_180')
    ap.add_argument("--official", action="store_true", help="exit code from official_ok (0.01 mm tolerance)")
    a = ap.parse_args(argv)
    if a.sweep:
        return sweep(a.sweep, a.data_dir, a.json_out)
    if not (a.input and a.output and a.mode):
        ap.error("INPUT OUTPUT and --mode are required (or use --sweep)")
    custom = None
    if a.custom_angles:
        with open(a.custom_angles, "r", encoding="utf-8-sig") as fh:
            custom = json.load(fh)
    try:
        verdict = check(load_json(a.input), load_json(a.output), a.mode,
                        {"max_plies": a.max_plies, "max_sets": a.max_sets, "max_table_len": a.max_table_len}, custom)
    except (XFormat, ValueError, OSError) as exc:
        verdict = {"tool": "xcheck", "mode": a.mode, "valid": False, "strict_ok": False, "official_ok": False,
                   "n_violations": 1, "violations": [_viol("format", str(exc))]}
    print(json.dumps(verdict, indent=1, default=str))
    return 0 if verdict["official_ok" if a.official else "strict_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())


