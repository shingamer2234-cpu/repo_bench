"""Regenerates the small synthetic edge-case inputs next to this file (deterministic, no randomness).

Run:  python finals_core/tests/data_edge/make_data.py
The JSONs are committed; this script documents how each one is built. Statement format:
{"W": mm, "order": {size: n}, "pieces": [{"id", "size", "quantity", "vertices": [[x, y], ...]}]}, all CCW.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = ("S", "M", "L", "XL")


def r3(v):
    return [[round(x, 3), round(y, 3)] for x, y in v]


def mirror_x(v):
    """Mirror about a vertical axis and reverse the order so the polygon stays CCW (a -DX piece)."""
    xs = [x for x, _ in v]
    c = max(xs) + min(xs)
    return [(c - x, y) for x, y in reversed(v)]


def piece(pid, size, qty, verts):
    return {"id": pid, "size": size, "quantity": qty, "vertices": r3(verts)}


def basic4():
    """4 sizes x 4 pieces (rectangle, concave L, scalene triangle, trapezoid), 6 pieces per set."""
    pcs = []
    for i, s in enumerate(SIZES):
        k = 1 + 0.06 * i
        pcs += [
            piece("R1", s, 1, [(0, 0), (220 * k, 0), (220 * k, 140 * k), (0, 140 * k)]),
            piece("R2", s, 1, [(0, 0), (240 * k, 0), (240 * k, 60 * k), (80 * k, 60 * k), (80 * k, 200 * k),
                               (0, 200 * k)]),
            piece("R3", s, 2, [(0, 0), (260 * k, 0), (60 * k, 150 * k)]),
            piece("R4", s, 2, [(0, 0), (120 * k, 0), (120 * k, 40 * k), (40 * k, 80 * k), (0, 80 * k)]),
        ]
    return {"W": 1500, "order": {"S": 8, "M": 8, "L": 6, "XL": 4}, "pieces": pcs}


def long_pieces():
    """Two sizes with a long bar each (S 1000 mm, M 1100 mm in x) and four small rectangles."""
    pcs = []
    for s, ln, h in (("S", 1000, 280), ("M", 1100, 300)):
        pcs.append(piece("BAR", s, 1, [(0, 0), (ln, 0), (ln, h), (0, h)]))
        pcs.append(piece("SQ", s, 4, [(0, 0), (150, 0), (150, 100), (0, 100)]))
    return {"W": 1500, "order": {"S": 6, "M": 4}, "pieces": pcs}


def tall():
    """Small base pieces + extra pieces that are as tall as, or nearly as tall as, the fabric (W = 1500)."""
    base = [piece("SQ", s, 2, [(0, 0), (150, 0), (150, 100), (0, 100)]) for s in ("S", "M")]
    extra = {
        "TALL_1500": [(0, 0), (40, 0), (40, 1500), (0, 1500)],      # exactly W tall
        "TALL_1499": [(0, 0), (40, 0), (40, 1499.5), (0, 1499.5)],  # nearly W tall
        "WIDE_1499": [(0, 0), (1499, 0), (1499, 40), (0, 40)],      # nearly W long (x)
        "TALL_1600": [(0, 0), (40, 0), (40, 1600), (0, 1600)],      # taller than W: infeasible
    }
    pcs = list(base)
    for pid, v in extra.items():
        pcs.append(piece(pid, "M", 1, v))
    return {"W": 1500, "order": {"S": 3, "M": 3}, "pieces": pcs}


def w1390():
    """W = 1390 (like 9968.json): a piece 1385 tall fits, one 1450 tall does not."""
    pcs = []
    for i, s in enumerate(("S", "M")):
        k = 1 + 0.05 * i
        pcs += [piece("TALL", s, 1, [(0, 0), (60 * k, 0), (60 * k, 1385), (0, 1385)]),
                piece("R2", s, 1, [(0, 0), (240 * k, 0), (240 * k, 60 * k), (80 * k, 60 * k), (80 * k, 200 * k),
                                   (0, 200 * k)]),
                piece("R3", s, 2, [(0, 0), (260 * k, 0), (60 * k, 150 * k)])]
    return {"W": 1390, "order": {"S": 4, "M": 3}, "pieces": pcs}


def mirror_dx():
    """Two mirrored pairs (X and X-DX), asymmetric, plus a plain piece. -DX are separate pieces, never flipped."""
    pcs = []
    for i, s in enumerate(("S", "M")):
        k = 1 + 0.08 * i
        a = [(0, 0), (300 * k, 0), (300 * k, 200 * k), (120 * k, 200 * k), (0, 80 * k)]
        b = [(0, 0), (200 * k, 0), (260 * k, 90 * k), (200 * k, 150 * k), (30 * k, 150 * k)]
        pcs += [piece("SL", s, 1, a), piece("SL-DX", s, 1, mirror_x(a)),
                piece("CF", s, 2, b), piece("CF-DX", s, 2, mirror_x(b)),
                piece("R1", s, 1, [(0, 0), (180 * k, 0), (180 * k, 120 * k), (0, 120 * k)])]
    return {"W": 1500, "order": {"S": 5, "M": 4}, "pieces": pcs}


def star(n_teeth, r_out, r_in):
    v = []
    for j in range(2 * n_teeth):
        r = r_out if j % 2 == 0 else r_in
        a = 2 * math.pi * j / (2 * n_teeth)
        v.append((r * math.cos(a), r * math.sin(a)))
    return v


def comb(teeth, base_w=400, base_h=60, tooth_w=20, gap=30, tooth_h=120):
    v = [(0, 0), (base_w, 0), (base_w, base_h)]
    x = base_w
    for _ in range(teeth):
        v += [(x, base_h + tooth_h), (x - tooth_w, base_h + tooth_h)]
        x -= tooth_w
        v += [(x, base_h), (x - gap, base_h)]
        x -= gap
    return v   # the last gap ends at (0, base_h): the polygon closes down to (0, 0)


def wavy(n, length=600, h=60, amp=20):
    bottom = [(length * j / (n - 1), amp * math.sin(j * 0.9)) for j in range(n)]
    top = [(length * j / (n - 1), h + amp * math.sin(j * 0.9 + 1.0)) for j in range(n - 1, -1, -1)]
    return bottom + top


def concave_many():
    """Concave pieces with many vertices: a 120-vertex gear centred on the origin (negative coordinates), a comb
    and a 110-vertex wavy strip."""
    pcs = []
    for i, s in enumerate(("S", "M")):
        k = 1 + 0.1 * i
        pcs += [piece("GEAR", s, 1, [(x * k, y * k) for x, y in star(60, 160, 135)]),
                piece("COMB", s, 1, [(x * k, y * k) for x, y in comb(8)]),
                piece("WAVY", s, 2, [(x * k, y * k) for x, y in wavy(55)])]
    return {"W": 1500, "order": {"S": 4, "M": 3}, "pieces": pcs}


def tiny_huge():
    """Huge notched panel (area 1.4 m2) next to tiny pieces (area 100-400 mm2): ratio > 3000."""
    pcs = []
    for i, s in enumerate(("S", "M")):
        k = 1 + 0.05 * i
        huge = [(0, 0), (1100 * k, 0), (1100 * k, 1300), (600 * k, 1300), (600 * k, 1100), (0, 1100)]
        pcs += [piece("HUGE", s, 1, huge),
                piece("TINY1", s, 6, [(0, 0), (12, 0), (12, 9), (0, 9)]),
                piece("TINY2", s, 4, [(0, 0), (30, 0), (5, 25)]),
                piece("MED", s, 2, [(0, 0), (300, 0), (300, 200), (0, 200)])]
    return {"W": 1500, "order": {"S": 3, "M": 2}, "pieces": pcs}


FILES = {"basic4": basic4, "long_pieces": long_pieces, "tall": tall, "w1390": w1390, "mirror_dx": mirror_dx,
         "concave_many": concave_many, "tiny_huge": tiny_huge}


def main():
    for name, fn in FILES.items():
        (HERE / f"{name}.json").write_text(json.dumps(fn(), separators=(",", ":")), encoding="utf-8")
        print(name)


if __name__ == "__main__":
    main()
