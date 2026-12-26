"""Super-Piece Pair Pre-Clustering -> Dissolve & Squeeze.

Breaks spyrrow's single-item GLS local-minimum barrier by pre-nesting pairs of
large garment panels head-to-toe (0/180 deg) at exact clearance >= PAIR_GAP,
bridging them into a single valid simple CCW polygon strictly containing both
real pieces, packing with spyrrow, and algebraically dissolving each placed
super-piece back into the two exact original rigid placements (guaranteed
overlap-free) ready for continuous 360-deg micro-squeeze.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from shapely.affinity import rotate as shp_rotate, translate as shp_translate
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient as orient_polygon
from shapely.ops import nearest_points, unary_union

PAIR_GAP = 1.016  # Strictly > SEPARATION_BUILD (1.010) and SQUEEZE_SEPARATION (1.006)
MIN_MBR_FILL_GAIN = 1.025  # Require >= +2.5% MBR fill gain over single piece(s)


@dataclass(frozen=True)
class SuperMember:
    piece_id: str
    rot_deg: float
    dx: float
    dy: float


@dataclass(frozen=True)
class SuperPieceSpec:
    super_id: str
    vertices: list[tuple[float, float]]
    members: tuple[SuperMember, SuperMember]
    area: float
    mbr_fill_ratio: float
    gain_ratio: float


def _rot_pts(
    verts: list[tuple[float, float]], deg: float, dx: float = 0.0, dy: float = 0.0
) -> list[tuple[float, float]]:
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return [(vx * c - vy * s + dx, vx * s + vy * c + dy) for vx, vy in verts]


def _mbr_fill(geom: Any, true_area: float) -> float:
    mrr_area = float(geom.minimum_rotated_rectangle.area)
    if mrr_area <= 1e-9:
        return 0.0
    return float(true_area / mrr_area)


def _poly_key_angles(verts: list[tuple[float, float]]) -> list[float]:
    poly = Polygon(verts)
    corners = list(poly.minimum_rotated_rectangle.exterior.coords)
    dx, dy = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
    mbr_ang = (-math.degrees(math.atan2(dy, dx))) % 180.0

    # Also include longest edge angle
    best_len, edge_ang = -1.0, 0.0
    n = len(verts)
    for i in range(n):
        ex = verts[(i + 1) % n][0] - verts[i][0]
        ey = verts[(i + 1) % n][1] - verts[i][1]
        elen = math.hypot(ex, ey)
        if elen > best_len:
            best_len = elen
            edge_ang = (-math.degrees(math.atan2(ey, ex))) % 180.0

    cands = [mbr_ang, (mbr_ang + 90.0) % 180.0, edge_ang, (edge_ang + 90.0) % 180.0, 0.0, 45.0, 90.0, 135.0]
    out: list[float] = []
    for a in cands:
        if all(min(abs(a - b), 180.0 - abs(a - b)) > 3.0 for b in out):
            out.append(round(a, 4))
    return out


def _slide_x_pair(poly_a: Polygon, poly_b: Polygon, dy: float, gap: float) -> float:
    """Minimum x-shift of poly_b (already offset by dy) right of poly_a maintaining >= gap."""
    ax0, _, ax1, _ = poly_a.bounds
    bx0, _, bx1, _ = poly_b.bounds
    b_shifted_y = shp_translate(poly_b, xoff=0.0, yoff=dy)

    hi = ax1 - bx0 + gap + 0.5
    lo_lim = ax0 - bx1 - gap - 0.5
    bw = max(1.0, bx1 - bx0)
    step = max(2.0, bw * 0.10)

    good = hi
    while good - step >= lo_lim:
        cand = good - step
        if poly_a.distance(shp_translate(b_shifted_y, xoff=cand)) >= gap:
            good = cand
        else:
            break
    bad = good - step
    for _ in range(15):
        mid = 0.5 * (good + bad)
        if poly_a.distance(shp_translate(b_shifted_y, xoff=mid)) >= gap:
            good = mid
        else:
            bad = mid
    return float(good)


def _bridge_two_polygons(poly_a: Polygon, poly_b: Polygon) -> list[tuple[float, float]] | None:
    """Connect two disjoint polygons with a minimal thin bridge into one valid simple CCW polygon."""
    p_a, p_b = nearest_points(poly_a, poly_b)
    # Slightly extend the bridge endpoints into A and B so unary_union merges cleanly.
    vx, vy = p_b.x - p_a.x, p_b.y - p_a.y
    dist = math.hypot(vx, vy)
    if dist < 1e-6:
        return None
    ux, uy = vx / dist, vy / dist
    seg = LineString([(p_a.x - 0.5 * ux, p_a.y - 0.5 * uy), (p_b.x + 0.5 * ux, p_b.y + 0.5 * uy)])
    bridge = seg.buffer(0.45, cap_style=2)
    merged = unary_union([poly_a, poly_b, bridge])

    if not isinstance(merged, Polygon):
        # Fallback: wider bridge if tangent contact produced MultiPolygon
        bridge2 = seg.buffer(1.2, cap_style=1)
        merged = unary_union([poly_a, poly_b, bridge2])
        if not isinstance(merged, Polygon):
            return None

    if merged.interiors:
        merged = Polygon(merged.exterior)

    if not merged.is_valid:
        merged = merged.buffer(0.0)
        if not isinstance(merged, Polygon):
            return None
        if merged.interiors:
            merged = Polygon(merged.exterior)

    # Gently simplify vertex count if very dense, ONLY if strict outer containment holds.
    coords_raw = list(merged.exterior.coords)[:-1]
    if len(coords_raw) > 110:
        cand = merged.buffer(0.18, join_style=2, mitre_limit=8.0).simplify(0.14, preserve_topology=True)
        if isinstance(cand, Polygon):
            if cand.interiors:
                cand = Polygon(cand.exterior)
            if cand.is_valid and cand.buffer(1e-5).contains(poly_a) and cand.buffer(1e-5).contains(poly_b):
                merged = cand

    merged = orient_polygon(merged, sign=1.0)
    if not merged.is_valid:
        return None
    # Verify strict outer containment of both real polygons!
    if not (merged.buffer(1e-4).contains(poly_a) and merged.buffer(1e-4).contains(poly_b)):
        return None
    pts = [(round(float(x), 7), round(float(y), 7)) for x, y in list(merged.exterior.coords)[:-1]]
    # Remove consecutive duplicate vertices after rounding
    clean: list[tuple[float, float]] = []
    for pt in pts:
        if not clean or pt != clean[-1]:
            clean.append(pt)
    if len(clean) >= 2 and clean[0] == clean[-1]:
        clean.pop()
    if len(clean) < 3:
        return None
    check_p = Polygon(clean)
    if not check_p.is_valid or not check_p.exterior.is_ccw:
        return None
    return clean


def find_best_super_pair(
    pid_a: str,
    piece_a: Any,
    pid_b: str,
    piece_b: Any,
    strip_width: float,
    *,
    gap: float = PAIR_GAP,
    min_gain: float = MIN_MBR_FILL_GAIN,
) -> SuperPieceSpec | None:
    """Find best head-to-toe 0/180-deg pair of (piece_a, piece_b) beating single MBR fill."""
    if getattr(piece_a, "radius", 0) or getattr(piece_b, "radius", 0):
        return None
    va = list(piece_a.vertices)
    vb = list(piece_b.vertices)
    poly_a0 = Polygon(va)
    poly_b0 = Polygon(vb)
    area_sum = float(piece_a.area + piece_b.area)

    # Weighted average single-piece MBR fill baseline
    mrr_a = float(poly_a0.minimum_rotated_rectangle.area)
    mrr_b = float(poly_b0.minimum_rotated_rectangle.area)
    base_fill = area_sum / max(1e-9, mrr_a + mrr_b)

    angles = _poly_key_angles(va)
    fracs = (-0.45, -0.30, -0.15, 0.0, 0.15, 0.30, 0.45)

    best: tuple[float, float, float, float, float, float, float, Polygon, Polygon] | None = None
    for ang in angles:
        rot_a = ang % 360.0
        rot_b = (ang + 180.0) % 360.0
        pts_a = _rot_pts(va, rot_a)
        ax0 = min(x for x, _ in pts_a)
        ay0 = min(y for _, y in pts_a)
        pa = Polygon([(x - ax0, y - ay0) for x, y in pts_a])
        ah = pa.bounds[3] - pa.bounds[1]

        pts_b = _rot_pts(vb, rot_b)
        bx0 = min(x for x, _ in pts_b)
        by0 = min(y for _, y in pts_b)
        pb = Polygon([(x - bx0, y - by0) for x, y in pts_b])

        for frac in fracs:
            dy = frac * ah
            dx = _slide_x_pair(pa, pb, dy, gap)
            pb_pos = shp_translate(pb, xoff=dx, yoff=dy)
            ux0 = min(pa.bounds[0], pb_pos.bounds[0])
            uy0 = min(pa.bounds[1], pb_pos.bounds[1])
            ux1 = max(pa.bounds[2], pb_pos.bounds[2])
            uy1 = max(pa.bounds[3], pb_pos.bounds[3])
            pw, ph = ux1 - ux0, uy1 - uy0
            if min(pw, ph) > strip_width - 3.0:
                continue
            union_ab = unary_union([pa, pb_pos])
            fill = _mbr_fill(union_ab, area_sum)
            if best is None or fill > best[0]:
                # Member translations relative to normalized (ux0, uy0) frame:
                # For member A: rotated by rot_a, then shifted by (-ax0 - ux0, -ay0 - uy0)
                # For member B: rotated by rot_b, then shifted by (-bx0 + dx - ux0, -by0 + dy - uy0)
                pa_n = shp_translate(pa, xoff=-ux0, yoff=-uy0)
                pb_n = shp_translate(pb_pos, xoff=-ux0, yoff=-uy0)
                best = (
                    fill,
                    rot_a,
                    -ax0 - ux0,
                    -ay0 - uy0,
                    rot_b,
                    -bx0 + dx - ux0,
                    -by0 + dy - uy0,
                    pa_n,
                    pb_n,
                )

    if best is None:
        return None
    fill, rot_a, dxa, dya, rot_b, dxb, dyb, pa_n, pb_n = best
    gain = fill / max(1e-9, base_fill)
    if gain < min_gain:
        return None
    # Verify exact distance between normalized polygons is >= gap - 1e-4
    if pa_n.distance(pb_n) < gap - 1e-4:
        return None

    bridged_verts = _bridge_two_polygons(pa_n, pb_n)
    if bridged_verts is None:
        return None

    sid = f"__super_{pid_a}_{pid_b}"
    return SuperPieceSpec(
        super_id=sid,
        vertices=bridged_verts,
        members=(
            SuperMember(pid_a, rot_a, dxa, dya),
            SuperMember(pid_b, rot_b, dxb, dyb),
        ),
        area=area_sum,
        mbr_fill_ratio=round(fill, 5),
        gain_ratio=round(gain, 5),
    )


def discover_super_pairs(
    pieces: dict[str, Any],
    counts: dict[str, int],
    strip_width: float,
    *,
    max_pairs: int = 2,
) -> tuple[list[tuple[SuperPieceSpec, int]], dict[str, int]]:
    """Select up to `max_pairs` disjoint high-gain super-piece specs and remaining counts."""
    rem_counts = {pid: int(c) for pid, c in counts.items() if c > 0}
    total_area = sum(pieces[pid].area * c for pid, c in rem_counts.items())
    if total_area <= 0:
        return [], rem_counts

    # Candidate large polygon types (>= 6% of single-kit or top 5 by area)
    poly_pids = [
        pid for pid in rem_counts if not getattr(pieces[pid], "radius", 0)
    ]
    poly_pids.sort(key=lambda pid: -pieces[pid].area)
    top_pids = poly_pids[:5]

    candidates: list[SuperPieceSpec] = []
    # 1. Same-type pairs (when count >= 2)
    for pid in top_pids:
        if rem_counts.get(pid, 0) >= 2:
            spec = find_best_super_pair(pid, pieces[pid], pid, pieces[pid], strip_width)
            if spec is not None:
                candidates.append(spec)
    # 2. Cross-type pairs among top 4 largest (e.g. front + back garment panels with qty=1 each)
    for i in range(min(4, len(top_pids))):
        for j in range(i + 1, min(4, len(top_pids))):
            pa, pb = top_pids[i], top_pids[j]
            if min(pieces[pa].area, pieces[pb].area) >= 0.45 * max(pieces[pa].area, pieces[pb].area):
                spec = find_best_super_pair(pa, pieces[pa], pb, pieces[pb], strip_width)
                if spec is not None:
                    candidates.append(spec)

    # Sort by combined gain weighted by piece area
    candidates.sort(key=lambda sp: -((sp.gain_ratio - 1.0) * sp.area))

    selected: list[tuple[SuperPieceSpec, int]] = []
    for sp in candidates:
        if len(selected) >= max_pairs:
            break
        m0, m1 = sp.members
        if m0.piece_id == m1.piece_id:
            avail = rem_counts.get(m0.piece_id, 0) // 2
            if avail < 1:
                continue
            rem_counts[m0.piece_id] -= 2 * avail
            selected.append((sp, avail))
        else:
            avail = min(rem_counts.get(m0.piece_id, 0), rem_counts.get(m1.piece_id, 0))
            if avail < 1:
                continue
            rem_counts[m0.piece_id] -= avail
            rem_counts[m1.piece_id] -= avail
            selected.append((sp, avail))

    rem_counts = {pid: c for pid, c in rem_counts.items() if c > 0}
    return selected, rem_counts


def dissolve_placed_items(
    placed_items: list[Any],
    specs_by_id: dict[str, SuperPieceSpec],
) -> list[tuple[str, float, float, float]] | None:
    """Algebraically dissolve spyrrow PlacedItems (including super-pieces) into exact original tuples."""
    out: list[tuple[str, float, float, float]] = []
    for item in placed_items:
        if item.reflected:
            return None
        pid = item.id
        rot_s = float(item.rotation)
        tx_s, ty_s = float(item.translation[0]), float(item.translation[1])
        spec = specs_by_id.get(pid)
        if spec is None:
            out.append((pid, rot_s, tx_s, ty_s))
            continue
        t = math.radians(rot_s)
        c, s = math.cos(t), math.sin(t)
        for mem in spec.members:
            ang = (rot_s + mem.rot_deg) % 360.0
            nx = mem.dx * c - mem.dy * s + tx_s
            ny = mem.dx * s + mem.dy * c + ty_s
            out.append((mem.piece_id, ang, nx, ny))
    return out
