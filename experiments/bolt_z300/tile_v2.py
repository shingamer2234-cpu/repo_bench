"""BOLT-Z v1 Tile Engine: Pitch-aware Top-K library, exact global Viterbi DP chaining,
continuous 360-deg tile micro-squeeze, fused 2k super-tiles, complementary non-whole-kit
tile pairs, and shifted-seam overlapping group squeeze.
"""
from __future__ import annotations

from collections import Counter
import itertools
import math
from threading import Lock, Thread
import time
from typing import Any

from shapely.affinity import translate
from shapely.geometry import Point, Polygon

from orientation import OrientationPolicy

# Calibrated clearance hierarchy (BOLT-Z v5):
#   SEPARATION_BUILD (1.014) > SEAM (1.010) > SQUEEZE_SEPARATION (1.009)
#   10 chained relief levels: 1.009 - 9*0.0008 = 1.0018 >> 1.0001 mm margin gate.
#   2 * (SQUEEZE_RELIEF + SQUEEZE_RELIEF_MAX) = 0.016 < HEIGHT_TRIM (0.020).
SEAM = 1.010
SEPARATION_BUILD = 1.014
SQUEEZE_SEPARATION = 1.009
HEIGHT_TRIM = 0.020
SQUEEZE_RELIEF = 0.0008
SQUEEZE_RELIEF_MAX = 0.0072
ITEMS_PER_TILE = 56
EPSILON = 1e-6

SQUEEZE_OVERRIDES = dict(
    cmpr_strikes=1,
    cmpr_iters=10,
    cmpr_step0=0.001,
    cmpr_step1=0.00003,
    cmpr_decay=0.8,
    cmpr_recover=2,
)
SQUEEZE_OVERRIDES_FINE = dict(
    cmpr_strikes=2,
    cmpr_iters=14,
    cmpr_step0=0.0006,
    cmpr_step1=0.000015,
    cmpr_decay=0.78,
    cmpr_recover=2,
)
SQUEEZE_OVERRIDES_EXPLORE = dict(
    expl_step=0.012,
    cmpr_strikes=2,
    cmpr_iters=16,
    cmpr_step0=0.0012,
    cmpr_step1=0.00002,
    cmpr_decay=0.80,
    cmpr_recover=2,
)
CONT_BUILD_OVERRIDES = dict(
    cmpr_strikes=2,
    cmpr_iters=25,
    cmpr_step0=0.002,
    cmpr_step1=0.00003,
    cmpr_decay=0.80,
    cmpr_recover=2,
)
SPARROW_OPTIONS = dict(
    iter_no_imprv_limit=100,
    strike_limit=2,
    n_container_samples=80,
    n_focussed_samples=40,
    narrow_concavity_cutoff=(0.01, 0.01),
)
SPARROW_TUNING = dict(eps=0.005, snd_t0=0.005)


def init_spyrrow():
    import spyrrow

    can_squeeze = hasattr(spyrrow, "set_tuning")
    if can_squeeze:
        for k, v in SPARROW_TUNING.items():
            spyrrow.set_tuning(k, v)
    return spyrrow, can_squeeze


def _ys(placement: dict[str, Any], pieces: dict[str, Any]) -> list[float]:
    if "center" in placement:
        r = pieces[placement["piece_id"]].radius
        return [placement["center"][1] - r, placement["center"][1] + r]
    return [y for _, y in placement["vertices"]]


def right_edge(placement: dict[str, Any], pieces: dict[str, Any]) -> float:
    p = pieces[placement["piece_id"]]
    if p.radius:
        return placement["center"][0] + p.radius
    return max(x for x, _ in placement["vertices"])


def export_sparrow_custom(placed: list[Any], pieces: dict[str, Any]) -> dict[str, Any] | None:
    """Export spyrrow placed items to normalized layout starting at (0, 0)."""
    if not placed:
        return None
    counts: Counter[str] = Counter()
    raw = []
    left, bottom = math.inf, math.inf
    for item in placed:
        if item.reflected:
            return None
        piece = pieces[item.id]
        t = math.radians(item.rotation)
        c, s = math.cos(t), math.sin(t)
        x, y = item.translation
        pl: dict[str, Any] = {
            "piece_id": item.id,
            "set_id": counts[item.id] // piece.quantity + 1,
        }
        counts[item.id] += 1
        if piece.radius:
            pl["center"] = [x, y]
            left = min(left, x - piece.radius)
            bottom = min(bottom, y - piece.radius)
        else:
            pts = [[x + vx * c - vy * s, y + vx * s + vy * c] for vx, vy in piece.vertices]
            pl["vertices"] = pts
            left = min(left, min(pt[0] for pt in pts))
            bottom = min(bottom, min(pt[1] for pt in pts))
        raw.append(pl)
    for pl in raw:
        pts = pl["vertices"] if "vertices" in pl else [pl["center"]]
        for pt in pts:
            pt[0] = round(pt[0] - left, 9)
            pt[1] = round(pt[1] - bottom, 9)
    return {"placements": raw}


def _placed_in_layout(
    placed: list[Any], layout: dict[str, Any], pieces: dict[str, Any]
) -> list[tuple[str, float, float, float]]:
    item, first = placed[0], layout["placements"][0]
    piece = pieces[item.id]
    if piece.radius:
        ref = item.translation
        exp = first["center"]
    else:
        t = math.radians(item.rotation)
        vx, vy = piece.vertices[0]
        ref = (
            item.translation[0] + vx * math.cos(t) - vy * math.sin(t),
            item.translation[1] + vx * math.sin(t) + vy * math.cos(t),
        )
        exp = first["vertices"][0]
    dx, dy = ref[0] - exp[0], ref[1] - exp[1]
    return [(p.id, float(p.rotation), float(p.translation[0] - dx), float(p.translation[1] - dy)) for p in placed]


def _layout_from_placed_tuples(
    placed_tuples: list[tuple[str, float, float, float]], pieces: dict[str, Any]
) -> tuple[dict[str, Any], list[tuple[str, float, float, float]], float, float]:
    """Build normalized layout + aligned placed_tuples from raw (pid, angle, x, y)."""
    counts: Counter[str] = Counter()
    raw = []
    left, bottom = math.inf, math.inf
    for pid, angle, x, y in placed_tuples:
        piece = pieces[pid]
        pl: dict[str, Any] = {
            "piece_id": pid,
            "set_id": counts[pid] // piece.quantity + 1,
        }
        counts[pid] += 1
        if piece.radius:
            pl["center"] = [x, y]
            left = min(left, x - piece.radius)
            bottom = min(bottom, y - piece.radius)
        else:
            t = math.radians(angle)
            c, s = math.cos(t), math.sin(t)
            pts = [[x + vx * c - vy * s, y + vx * s + vy * c] for vx, vy in piece.vertices]
            pl["vertices"] = pts
            left = min(left, min(pt[0] for pt in pts))
            bottom = min(bottom, min(pt[1] for pt in pts))
        raw.append(pl)

    extent = 0.0
    max_y = 0.0
    for pl in raw:
        piece = pieces[pl["piece_id"]]
        pts = pl["vertices"] if "vertices" in pl else [pl["center"]]
        for pt in pts:
            pt[0] = round(pt[0] - left, 9)
            pt[1] = round(pt[1] - bottom, 9)
            extent = max(extent, pt[0] + piece.radius)
            max_y = max(max_y, pt[1] + piece.radius)
    norm_tuples = [(pid, angle, x - left, y - bottom) for pid, angle, x, y in placed_tuples]
    return {"placements": raw}, norm_tuples, extent, max_y


def _turn_layout(layout: dict[str, Any], extent: float, top: float) -> dict[str, Any]:
    turned = []
    for pl in layout["placements"]:
        moved = dict(pl)
        if "center" in pl:
            x, y = pl["center"]
            moved["center"] = [round(extent - x, 9), round(top - y, 9)]
        else:
            moved["vertices"] = [[round(extent - x, 9), round(top - y, 9)] for x, y in pl["vertices"]]
        turned.append(moved)
    return {"placements": turned}


def _shapes_of(layout: dict[str, Any], pieces: dict[str, Any]) -> list[tuple[Any, float, float, float]]:
    shapes = []
    for pl in layout["placements"]:
        r = pieces[pl["piece_id"]].radius
        geom = Point(pl["center"]) if r else Polygon(pl["vertices"])
        x0, _, x1, _ = geom.bounds
        shapes.append((geom, float(r), float(x0 - r), float(x1 + r)))
    return shapes


_TILE_UID_COUNTER = itertools.count(1)


class Tile:
    """Whole-kit (`sets > 0`) or custom-inventory (`sets == 0`) strip tile with optional 180-deg flip."""

    def __init__(
        self,
        sets: int,
        extent: float,
        layout: dict[str, Any],
        pieces: dict[str, Any],
        width: float,
        placed_tuples: list[tuple[str, float, float, float]],
        *,
        allow_180_flip: bool = True,
        counts: dict[str, int] | None = None,
        tag: str = "build",
        relief: float = 0.0,
    ) -> None:
        self.uid = next(_TILE_UID_COUNTER)
        self.sets = int(sets)
        self.extent = float(extent)
        self.tag = tag
        self.relief = float(relief)
        if counts is not None:
            self.counts = dict(counts)
        else:
            c: Counter[str] = Counter(pl["piece_id"] for pl in layout["placements"])
            self.counts = dict(c)

        tops = [y for pl in layout["placements"] for y in _ys(pl, pieces)]
        self.top = max(max(tops), width - HEIGHT_TRIM)
        self.variants = [layout]
        self.placed = [list(placed_tuples)]
        if allow_180_flip:
            self.variants.append(_turn_layout(layout, extent, self.top))
            self.placed.append(
                [
                    (pid, angle if pieces[pid].radius else (angle + 180.0) % 360.0, extent - x, self.top - y)
                    for pid, angle, x, y in placed_tuples
                ]
            )
        self.shapes = [_shapes_of(v, pieces) for v in self.variants]


def advance_pair(
    left: Tile, left_v: int, right: Tile, right_v: int, seam: float = SEAM
) -> float:
    """Exact minimum x-shift of right relative to left maintaining >= seam clearance."""
    start = left.extent + seam
    window = min(left.extent, right.extent) * 0.55
    near_left = [s for s in left.shapes[left_v] if s[3] >= left.extent - window]
    near_right = [s for s in right.shapes[right_v] if s[2] <= window]

    def clear(shift: float) -> bool:
        for a, ra, _, a1 in near_left:
            for b, rb, b0, _ in near_right:
                if b0 + shift - seam <= a1 and a.distance(translate(b, shift)) - ra - rb < seam:
                    return False
        return True

    good, step = start, 4.0
    while good - step >= start - window and clear(good - step):
        good -= step
    bad = good - step
    for _ in range(15):
        mid = 0.5 * (good + bad)
        if clear(mid):
            good = mid
        else:
            bad = mid
    return float(good)


class ChainEngine:
    """Exact 2-state Viterbi DP for fixed tile sequences AND global library DP."""

    def __init__(self, seam: float = SEAM) -> None:
        self.seam = float(seam)
        self.cache: dict[tuple[int, int, int, int], float] = {}

    def advance(self, a: Tile, va: int, b: Tile, vb: int) -> float:
        key = (a.uid, va, b.uid, vb)
        val = self.cache.get(key)
        if val is None:
            val = advance_pair(a, va, b, vb, seam=self.seam)
            self.cache[key] = val
        return val

    def self_pitch(self, t: Tile) -> float:
        n_v = len(t.variants)
        best = math.inf
        for va in range(n_v):
            for vb in range(n_v):
                best = min(best, self.advance(t, va, t, vb))
        return best

    def build_sequence(self, tiles: list[Tile]) -> tuple[float, list[float], list[int]]:
        """Exact Viterbi DP over all starting and intermediate orientations."""
        if not tiles:
            return 0.0, [], []
        n = len(tiles)
        if n == 1:
            return tiles[0].extent, [0.0], [0]

        dp: list[list[float]] = [[0.0] * len(tiles[0].variants)]
        parent: list[list[int]] = [[-1] * len(tiles[0].variants)]
        for i in range(1, n):
            prev_t, cur_t = tiles[i - 1], tiles[i]
            cur_dp = [math.inf] * len(cur_t.variants)
            cur_par = [-1] * len(cur_t.variants)
            for vc in range(len(cur_t.variants)):
                for vp in range(len(prev_t.variants)):
                    cand = dp[i - 1][vp] + self.advance(prev_t, vp, cur_t, vc)
                    if cand < cur_dp[vc]:
                        cur_dp[vc] = cand
                        cur_par[vc] = vp
            dp.append(cur_dp)
            parent.append(cur_par)

        last_v = min(range(len(dp[-1])), key=lambda v: dp[-1][v])
        total_len = dp[-1][last_v] + tiles[-1].extent
        variants = [0] * n
        offsets = [0.0] * n
        v = last_v
        for i in range(n - 1, -1, -1):
            variants[i] = v
            offsets[i] = dp[i][v]
            v = parent[i][v]
        return float(total_len), offsets, variants

    def dp_global(
        self, pool: list[Tile], max_sets: int
    ) -> dict[int, tuple[float, list[Tile], list[float], list[int]]]:
        """Exact globally optimal shortest chain of tiles in `pool` for every m in 1..max_sets."""
        active = [t for t in pool if 1 <= t.sets <= max_sets]
        if not active or max_sets < 1:
            return {}

        nt = len(active)
        # dp[m] maps (ti, v) -> (offset_of_last_tile, prev_m, prev_ti, prev_v)
        dp: list[dict[tuple[int, int], tuple[float, int, int, int]]] = [{} for _ in range(max_sets + 1)]
        for ti, t in enumerate(active):
            for v in range(len(t.variants)):
                dp[t.sets][(ti, v)] = (0.0, 0, -1, -1)

        for m in range(1, max_sets):
            states = dp[m]
            if not states:
                continue
            for (ti, vp), (off, _, _, _) in states.items():
                prev_t = active[ti]
                for tj, nxt_t in enumerate(active):
                    nm = m + nxt_t.sets
                    if nm > max_sets:
                        continue
                    nxt_states = dp[nm]
                    for vc in range(len(nxt_t.variants)):
                        cand = off + self.advance(prev_t, vp, nxt_t, vc)
                        cur = nxt_states.get((tj, vc))
                        if cur is None or cand < cur[0]:
                            nxt_states[(tj, vc)] = (cand, m, ti, vp)

        best_by_m: dict[int, tuple[float, list[Tile], list[float], list[int]]] = {}
        for m in range(1, max_sets + 1):
            if not dp[m]:
                continue
            best_state = min(dp[m].items(), key=lambda kv: kv[1][0] + active[kv[0][0]].extent)
            (ti, v), (off, pm, pti, pv) = best_state
            total_len = off + active[ti].extent
            seq_tiles: list[Tile] = []
            seq_offs: list[float] = []
            seq_vars: list[int] = []
            cm, cti, cv = m, ti, v
            while cm > 0 and cti >= 0:
                coff, ppm, ppti, ppv = dp[cm][(cti, cv)]
                seq_tiles.append(active[cti])
                seq_offs.append(coff)
                seq_vars.append(cv)
                cm, cti, cv = ppm, ppti, ppv
            seq_tiles.reverse()
            seq_offs.reverse()
            seq_vars.reverse()
            best_by_m[m] = (float(total_len), seq_tiles, seq_offs, seq_vars)
        return best_by_m


class TileLibrary:
    """Pitch-aware Top-K library keeping Pareto-optimal tiles (by extent and self-pitch)."""

    def __init__(self, chain: ChainEngine, set_area: float, width: float, max_per_sets: int = 3) -> None:
        self.chain = chain
        self.set_area = float(set_area)
        self.width = float(width)
        self.max_per_sets = int(max_per_sets)
        self.by_sets: dict[int, list[Tile]] = {}
        self._lock = Lock()

    def add(self, tile: Tile) -> bool:
        if tile.sets < 1:
            return False
        with self._lock:
            bucket = self.by_sets.setdefault(tile.sets, [])
            # Avoid exact duplicates.
            for existing in bucket:
                if abs(existing.extent - tile.extent) < 1e-4 and existing.tag == tile.tag:
                    return False
            bucket.append(tile)
            if len(bucket) > self.max_per_sets:
                best_ext = min(bucket, key=lambda t: t.extent)
                best_pitch = min(bucket, key=lambda t: self.chain.self_pitch(t))
                kept = [best_ext]
                if best_pitch is not best_ext:
                    kept.append(best_pitch)
                for cand in sorted(bucket, key=lambda t: (self.chain.self_pitch(t), t.extent)):
                    if len(kept) >= self.max_per_sets:
                        break
                    if all(cand is not k for k in kept):
                        kept.append(cand)
                self.by_sets[tile.sets] = kept
            return True

    def best_for(self, sets: int) -> Tile | None:
        with self._lock:
            b = self.by_sets.get(sets)
            if not b:
                return None
            return min(b, key=lambda t: (self.chain.self_pitch(t), t.extent))

    def active_pool(self, max_total: int = 12) -> list[Tile]:
        """Select up to `max_total` highest-leverage whole-kit tiles (always >=1 per size)."""
        with self._lock:
            if not self.by_sets:
                return []
            # First guarantee the best tile of every available sets count.
            primaries: list[Tile] = []
            extras: list[Tile] = []
            for k, bucket in sorted(self.by_sets.items()):
                ordered = sorted(bucket, key=lambda t: (self.chain.self_pitch(t), t.extent))
                primaries.append(ordered[0])
                extras.extend(ordered[1:])
            if len(primaries) >= max_total:
                primaries.sort(key=lambda t: -(t.sets / max(1e-6, self.chain.self_pitch(t))))
                return primaries[:max_total]
            extras.sort(key=lambda t: -(t.sets / max(1e-6, self.chain.self_pitch(t))))
            return primaries + extras[: max(0, max_total - len(primaries))]

    def top_tiles(self, k_count: int = 3, distinct_sets_first: bool = True) -> list[Tile]:
        with self._lock:
            all_tiles = [t for bucket in self.by_sets.values() for t in bucket]
            if not all_tiles:
                return []
            ranked = sorted(
                all_tiles,
                key=lambda t: -(t.sets * self.set_area / (max(1e-6, self.chain.self_pitch(t)) * self.width)),
            )
            if not distinct_sets_first:
                return ranked[:k_count]
            out: list[Tile] = []
            seen_sets: set[int] = set()
            for t in ranked:
                if t.sets not in seen_sets:
                    out.append(t)
                    seen_sets.add(t.sets)
                    if len(out) >= k_count:
                        return out
            for t in ranked:
                if all(t is not x for x in out):
                    out.append(t)
                    if len(out) >= k_count:
                        return out
            return out

    def summary(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = []
            for k, bucket in sorted(self.by_sets.items()):
                best = min(bucket, key=lambda t: t.extent)
                pitch = self.chain.self_pitch(best)
                rows.append(
                    {
                        "sets": k,
                        "count": len(bucket),
                        "best_extent": round(best.extent, 2),
                        "self_pitch": round(pitch, 2),
                        "pitch_density": round(k * self.set_area / (pitch * self.width), 5),
                        "tag": best.tag,
                    }
                )
            return rows


def combine_chain_to_contest(
    tiles: list[Tile], offsets: list[float], variants: list[int], pieces: dict[str, Any]
) -> dict[str, Any]:
    """Combine a chain of tiles into a contest placement dict with clean set_ids."""
    counts: Counter[str] = Counter()
    placements: list[dict[str, Any]] = []
    for tile, offset, variant in zip(tiles, offsets, variants):
        for pl in tile.variants[variant]["placements"]:
            pid = pl["piece_id"]
            qty = pieces[pid].quantity
            moved: dict[str, Any] = {
                "piece_id": pid,
                "set_id": counts[pid] // qty + 1,
            }
            counts[pid] += 1
            if "center" in pl:
                x, y = pl["center"]
                moved["center"] = [round(x + offset, 9), y]
            else:
                moved["vertices"] = [[round(x + offset, 9), y] for x, y in pl["vertices"]]
            placements.append(moved)
    return {"placements": placements}


def chain_to_placed_tuples(
    tiles: list[Tile], offsets: list[float], variants: list[int], pieces: dict[str, Any], *, add_circle_slack: bool = False
) -> tuple[list[tuple[str, float, float, float]], float]:
    slack = 0.0
    if add_circle_slack:
        max_r = max((p.radius or 0) for p in pieces.values())
        slack = 6.0 * max_r * (1.0 / math.cos(math.pi / 32.0) - 1.0)
    placed: list[tuple[str, float, float, float]] = []
    extent = 0.0
    base_off = offsets[0] if offsets else 0.0
    for idx, (tile, offset, variant) in enumerate(zip(tiles, offsets, variants)):
        shift = (offset - base_off) + idx * slack
        for pid, angle, x, y in tile.placed[variant]:
            placed.append((pid, angle, x + shift, y))
        extent = max(extent, shift + tile.extent)
    return placed, extent


def _strip_instance_counts(
    spyrrow_mod: Any,
    pieces: dict[str, Any],
    counts: dict[str, int],
    width: float,
    orientations: dict[str, list[float] | None],
) -> Any:
    items = []
    for pid, piece in pieces.items():
        qty = int(counts.get(pid, 0))
        if qty <= 0:
            continue
        if piece.radius:
            r = piece.radius / math.cos(math.pi / 32.0)
            contour = [(r * math.cos(i * math.tau / 32.0), r * math.sin(i * math.tau / 32.0)) for i in range(32)]
            angles = [0.0]
        else:
            contour = piece.vertices
            angles = orientations[pid]
        items.append(spyrrow_mod.Item(pid, contour, qty, angles))
    return spyrrow_mod.StripPackingInstance("bolt", float(width), items)


def build_tile_spyrrow(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    counts: dict[str, int],
    *,
    sets: int,
    seconds: int,
    seed: int,
    workers: int,
    policy: OrientationPolicy,
    validate_fn: Any,
    separation: float = SEPARATION_BUILD,
    include_long_edge: bool = False,
    tag: str = "build",
) -> Tile | None:
    if seconds < 1:
        return None
    width = float(problem["W"])
    orientations = policy.spyrrow_build_orientations(pieces, include_long_edge=include_long_edge)
    instance = _strip_instance_counts(
        spyrrow_mod, pieces, counts, width - HEIGHT_TRIM + 2.0 * separation, orientations
    )
    config = spyrrow_mod.StripPackingConfig(
        total_computation_time=int(seconds),
        min_items_separation=float(separation),
        num_workers=max(1, int(workers)),
        seed=int(seed),
        early_termination=False,
        **SPARROW_OPTIONS,
    )
    try:
        result = instance.solve(config)
    except (ValueError, RuntimeError):
        return None
    layout = export_sparrow_custom(result.placed_items, pieces)
    if layout is None:
        return None
    extent = max(right_edge(pl, pieces) for pl in layout["placements"])
    if sets > 0:
        if not validate_fn({**problem, "L": math.ceil(extent) + 2}, layout)["valid"]:
            return None
    else:
        tops = [y for pl in layout["placements"] for y in _ys(pl, pieces)]
        if min(tops) < -EPSILON or max(tops) > width + EPSILON:
            return None
    placed_tuples = _placed_in_layout(result.placed_items, layout, pieces)
    return Tile(
        sets=sets,
        extent=extent,
        layout=layout,
        pieces=pieces,
        width=width,
        placed_tuples=placed_tuples,
        allow_180_flip=policy.allow_180_flip,
        counts=counts,
        tag=tag,
        relief=0.0,
    )


def build_tile_continuous_spyrrow(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    counts: dict[str, int],
    *,
    sets: int,
    seconds: int,
    seed: int,
    workers: int,
    policy: OrientationPolicy,
    validate_fn: Any,
    separation: float = SEPARATION_BUILD,
    use_overrides: bool = True,
    tag: str = "cont_build",
) -> Tile | None:
    """Build a tile directly with full continuous 360-deg rotation from scratch (Mode Z).

    Discovers non-rectilinear (diagonal/chevron/herringbone) topologies during exploration
    that 8-angle discrete builds can never reach. Falls back cleanly to discrete under Mode B/S.
    """
    if seconds < 4:
        return None
    if not policy.continuous_allowed:
        return build_tile_spyrrow(
            spyrrow_mod,
            problem,
            pieces,
            counts,
            sets=sets,
            seconds=seconds,
            seed=seed,
            workers=workers,
            policy=policy,
            validate_fn=validate_fn,
            separation=separation,
            include_long_edge=True,
            tag=tag,
        )
    width = float(problem["W"])
    orientations = policy.spyrrow_squeeze_orientations(pieces)
    instance = _strip_instance_counts(
        spyrrow_mod, pieces, counts, width - HEIGHT_TRIM + 2.0 * separation, orientations
    )
    expl = max(2, int(seconds * 0.72))
    cmpr = max(2, int(seconds) - expl)
    config = spyrrow_mod.StripPackingConfig(
        total_computation_time=None,
        exploration_time=expl,
        compression_time=cmpr,
        min_items_separation=float(separation),
        num_workers=max(1, int(workers)),
        seed=int(seed),
        early_termination=False,
        **SPARROW_OPTIONS,
    )
    try:
        if use_overrides and hasattr(spyrrow_mod, "set_tuning"):
            result = instance.solve(config, overrides=CONT_BUILD_OVERRIDES)
        else:
            result = instance.solve(config)
    except (ValueError, RuntimeError):
        return None
    layout = export_sparrow_custom(result.placed_items, pieces)
    if layout is None:
        return None
    extent = max(right_edge(pl, pieces) for pl in layout["placements"])
    if sets > 0:
        if not validate_fn({**problem, "L": math.ceil(extent) + 2}, layout)["valid"]:
            return None
    else:
        tops = [y for pl in layout["placements"] for y in _ys(pl, pieces)]
        if min(tops) < -EPSILON or max(tops) > width + EPSILON:
            return None
    placed_tuples = _placed_in_layout(result.placed_items, layout, pieces)
    return Tile(
        sets=sets,
        extent=extent,
        layout=layout,
        pieces=pieces,
        width=width,
        placed_tuples=placed_tuples,
        allow_180_flip=policy.allow_180_flip,
        counts=counts,
        tag=tag,
        relief=0.0,
    )


def build_tile_super_piece_spyrrow(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    counts: dict[str, int],
    super_specs: list[Any],
    *,
    sets: int,
    seconds: int,
    seed: int,
    workers: int,
    policy: OrientationPolicy,
    validate_fn: Any,
    separation: float = SEPARATION_BUILD,
    tag: str = "super",
) -> Tile | None:
    """Pack with pre-clustered super-pieces, then dissolve algebraically into exact real pieces."""
    import super_piece as sp_mod

    if seconds < 1 or not super_specs:
        return None
    rem_counts = {pid: int(c) for pid, c in counts.items() if c > 0}
    specs_by_id: dict[str, Any] = {}
    items = []
    used_any = False

    for spec in super_specs:
        m0, m1 = spec.members
        if m0.piece_id == m1.piece_id:
            avail = rem_counts.get(m0.piece_id, 0) // 2
            if avail < 1:
                continue
            rem_counts[m0.piece_id] -= 2 * avail
        else:
            avail = min(rem_counts.get(m0.piece_id, 0), rem_counts.get(m1.piece_id, 0))
            if avail < 1:
                continue
            rem_counts[m0.piece_id] -= avail
            rem_counts[m1.piece_id] -= avail
        used_any = True
        specs_by_id[spec.super_id] = spec
        s_angles = policy.discrete_angles_for_polygon(spec.vertices, include_long_edge=False)
        items.append(spyrrow_mod.Item(spec.super_id, spec.vertices, avail, s_angles))

    if not used_any:
        return None

    orientations = policy.spyrrow_build_orientations(pieces, include_long_edge=False)
    for pid, qty in rem_counts.items():
        if qty <= 0:
            continue
        piece = pieces[pid]
        if piece.radius:
            r = piece.radius / math.cos(math.pi / 32.0)
            contour = [(r * math.cos(i * math.tau / 32.0), r * math.sin(i * math.tau / 32.0)) for i in range(32)]
            angles = [0.0]
        else:
            contour = piece.vertices
            angles = orientations[pid]
        items.append(spyrrow_mod.Item(pid, contour, qty, angles))

    width = float(problem["W"])
    instance = spyrrow_mod.StripPackingInstance("bolt_super", width - HEIGHT_TRIM + 2.0 * separation, items)
    config = spyrrow_mod.StripPackingConfig(
        total_computation_time=int(seconds),
        min_items_separation=float(separation),
        num_workers=max(1, int(workers)),
        seed=int(seed),
        early_termination=False,
        **SPARROW_OPTIONS,
    )
    try:
        result = instance.solve(config)
    except (ValueError, RuntimeError):
        return None

    dissolved = sp_mod.dissolve_placed_items(result.placed_items, specs_by_id)
    if not dissolved:
        return None
    layout, norm_tuples, extent, max_y = _layout_from_placed_tuples(dissolved, pieces)
    if max_y > width + EPSILON:
        return None
    if sets > 0:
        if not validate_fn({**problem, "L": math.ceil(extent) + 2}, layout)["valid"]:
            return None
    return Tile(
        sets=sets,
        extent=extent,
        layout=layout,
        pieces=pieces,
        width=width,
        placed_tuples=norm_tuples,
        allow_180_flip=policy.allow_180_flip,
        counts=counts,
        tag=tag,
        relief=0.0,
    )


def squeeze_placed_spyrrow(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    placed_tuples: list[tuple[str, float, float, float]],
    extent: float,
    counts: dict[str, int],
    *,
    sets: int,
    seconds: int,
    seed: int,
    workers: int,
    policy: OrientationPolicy,
    validate_fn: Any,
    start_relief: float = 0.0,
    exploration_s: int = 2,
    fine_overrides: bool = False,
    custom_overrides: dict[str, Any] | None = None,
    tag: str = "squeeze",
) -> Tile | None:
    """Continuous 360-deg (under Mode Z) micro-squeeze of a tile or fused group via patched spyrrow."""
    if seconds < 2 or not placed_tuples:
        return None
    width = float(problem["W"])
    options = {k: v for k, v in SPARROW_OPTIONS.items() if k != "narrow_concavity_cutoff"}
    orientations = policy.spyrrow_squeeze_orientations(pieces)
    expl = max(1, min(int(exploration_s), int(seconds) - 1))
    cmpr = max(1, int(seconds) - expl)
    relief = float(start_relief)
    ov = custom_overrides if custom_overrides is not None else (
        SQUEEZE_OVERRIDES_FINE if fine_overrides else SQUEEZE_OVERRIDES
    )

    result = None
    while relief <= SQUEEZE_RELIEF_MAX + 1e-9:
        sep = SQUEEZE_SEPARATION - relief
        margin = sep + SQUEEZE_RELIEF + relief
        state = spyrrow_mod.StripPackingSolution(
            extent + 2.0 * margin + 0.02,
            [
                spyrrow_mod.PlacedItem(pid, (x + margin, y + margin), angle)
                for pid, angle, x, y in placed_tuples
            ],
        )
        instance = _strip_instance_counts(
            spyrrow_mod,
            pieces,
            counts,
            width - HEIGHT_TRIM + 2.0 * margin,
            orientations,
        )
        config = spyrrow_mod.StripPackingConfig(
            total_computation_time=None,
            exploration_time=expl,
            compression_time=cmpr,
            min_items_separation=sep,
            num_workers=max(1, int(workers)),
            seed=int(seed),
            early_termination=False,
            poly_simpl_tolerance=None,
            **options,
        )
        try:
            result = instance.solve(config, initial_solution=state, overrides=ov)
            break
        except (ValueError, RuntimeError):
            relief += SQUEEZE_RELIEF

    if result is None:
        return None
    layout = export_sparrow_custom(result.placed_items, pieces)
    if layout is None:
        return None
    new_ext = max(right_edge(pl, pieces) for pl in layout["placements"])
    if sets > 0:
        if not validate_fn({**problem, "L": math.ceil(new_ext) + 2}, layout)["valid"]:
            return None
    else:
        tops = [y for pl in layout["placements"] for y in _ys(pl, pieces)]
        if min(tops) < -EPSILON or max(tops) > width + EPSILON:
            return None
    new_placed = _placed_in_layout(result.placed_items, layout, pieces)
    return Tile(
        sets=sets,
        extent=new_ext,
        layout=layout,
        pieces=pieces,
        width=width,
        placed_tuples=new_placed,
        allow_180_flip=policy.allow_180_flip,
        counts=counts,
        tag=tag,
        relief=min(SQUEEZE_RELIEF_MAX, relief),
    )


def build_complementary_inventories(
    pieces: dict[str, Any], pair_sets: int, skew: float = 0.70
) -> tuple[dict[str, int], dict[str, int]] | None:
    """Split `pair_sets` kits into two balanced complementary halves (skewing large types)."""
    if len(pieces) < 2 or pair_sets < 2:
        return None
    ordered = sorted(pieces.items(), key=lambda kv: -kv[1].area)
    n_large = max(2, len(ordered) // 2)
    inv_a: dict[str, int] = {}
    inv_b: dict[str, int] = {}
    area_a = 0.0
    area_b = 0.0

    for idx, (pid, piece) in enumerate(ordered):
        tot = int(piece.quantity) * int(pair_sets)
        if idx < n_large and tot >= 2:
            hi = max(1, min(tot, int(round(skew * tot))))
            lo = tot - hi
        else:
            hi = (tot + 1) // 2
            lo = tot - hi
        if area_a <= area_b:
            inv_a[pid], inv_b[pid] = hi, lo
            area_a += hi * piece.area
            area_b += lo * piece.area
        else:
            inv_a[pid], inv_b[pid] = lo, hi
            area_a += lo * piece.area
            area_b += hi * piece.area

    if sum(inv_a.values()) == 0 or sum(inv_b.values()) == 0:
        return None
    return inv_a, inv_b


def join_two_tiles_best(
    t_a: Tile, t_b: Tile, pieces: dict[str, Any], width: float, policy: OrientationPolicy, total_sets: int, tag: str
) -> Tile:
    """Join two tiles trying both orders (A+B, B+A) and all legal orientations via exact seam slide."""
    best: tuple[float, list[Tile], list[float], list[int]] | None = None
    pairs = [(t_a, t_b), (t_b, t_a)]
    for left, right in pairs:
        for va in range(len(left.variants)):
            for vb in range(len(right.variants)):
                shift = advance_pair(left, va, right, vb, seam=SEAM)
                ext = shift + right.extent
                if best is None or ext < best[0]:
                    best = (ext, [left, right], [0.0, shift], [va, vb])
    assert best is not None
    _, seq_tiles, seq_offs, seq_vars = best
    placed_raw, _ = chain_to_placed_tuples(seq_tiles, seq_offs, seq_vars, pieces, add_circle_slack=False)
    layout, norm_placed, ext, _ = _layout_from_placed_tuples(placed_raw, pieces)
    return Tile(
        sets=total_sets,
        extent=ext,
        layout=layout,
        pieces=pieces,
        width=width,
        placed_tuples=norm_placed,
        allow_180_flip=policy.allow_180_flip,
        tag=tag,
        relief=max(t_a.relief, t_b.relief),
    )


def run_parallel_jobs(fn_list: list[Any]) -> list[Any]:
    """Run callables concurrently in threads (spyrrow releases GIL inside Rust)."""
    results = [None] * len(fn_list)

    def _wrap(idx: int, fn: Any) -> None:
        try:
            results[idx] = fn()
        except Exception:
            results[idx] = None

    threads = [Thread(target=_wrap, args=(i, fn)) for i, fn in enumerate(fn_list)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return results


def _group_tiles_by_phase(
    tiles: list[Tile], offsets: list[float], variants: list[int], parts: int, phase: int
) -> list[tuple[list[Tile], list[float], list[int]]]:
    """Split a tile chain into <= parts contiguous groups; odd `phase` shifts cuts across seams."""
    n = len(tiles)
    if n <= 1 or parts <= 1:
        return [(tiles, offsets, variants)]
    parts = min(parts, n)
    used = offsets[-1] + tiles[-1].extent
    if phase % 2 == 0 or n <= 2:
        groups: list[list[tuple[Tile, float, int]]] = [[] for _ in range(parts)]
        for t, o, v in zip(tiles, offsets, variants):
            idx = min(parts - 1, int((o + 0.5 * t.extent) / max(1e-6, used) * parts))
            groups[idx].append((t, o, v))
    else:
        # Shifted cuts: offset boundaries by half a group so prior inter-group seams sit INSIDE groups.
        step = used / parts
        cuts = [max(0.0, (i + 0.5) * step) for i in range(parts)]
        groups = [[] for _ in range(parts + 1)]
        for t, o, v in zip(tiles, offsets, variants):
            c = o + 0.5 * t.extent
            idx = sum(1 for cut in cuts if c >= cut)
            groups[idx].append((t, o, v))
        # Merge tiny tail group if we created parts + 1 buckets.
        non_empty = [g for g in groups if g]
        while len(non_empty) > parts:
            # Merge the two smallest adjacent buckets.
            best_i = min(range(len(non_empty) - 1), key=lambda i: len(non_empty[i]) + len(non_empty[i + 1]))
            non_empty[best_i] = non_empty[best_i] + non_empty[best_i + 1]
            del non_empty[best_i + 1]
        groups = non_empty

    out = []
    for g in groups:
        if not g:
            continue
        ts, os_, vs = zip(*g)
        out.append((list(ts), list(os_), list(vs)))
    return out


def best_pair_fusion(
    tiles_a: list[Tile],
    tiles_b: list[Tile],
    pieces: dict[str, Any],
    width: float,
    policy: OrientationPolicy,
    total_sets: int,
    tag: str,
) -> Tile:
    """Pick the shortest exact seam-slid fusion across all (a, b) candidates and orientations."""
    best_tile: Tile | None = None
    seen: set[tuple[int, int]] = set()
    for ta in tiles_a:
        for tb in tiles_b:
            key = (min(ta.uid, tb.uid), max(ta.uid, tb.uid))
            if key in seen:
                continue
            seen.add(key)
            cand = join_two_tiles_best(ta, tb, pieces, width, policy, total_sets=total_sets, tag=tag)
            if best_tile is None or cand.extent < best_tile.extent:
                best_tile = cand
    assert best_tile is not None
    return best_tile


def tree_seam_melt_squeeze(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    tiles: list[Tile],
    offsets: list[float],
    variants: list[int],
    *,
    target_n: int,
    workers: int,
    deadline: float,
    policy: OrientationPolicy,
    validate_fn: Any,
    seed_iter: Any,
) -> tuple[float, list[Tile], list[float], list[int], list[dict[str, Any]]]:
    """Unlocked Cumulative Group Squeeze (3-group multi-round) -> 2-group seam-melt -> united whole strip.

    When input tiles are pure discrete (NOT pre-locked), the first 3-group rounds unlock
    continuous 360-deg rotation across entire multi-tile segments simultaneously, yielding
    30-100+ mm bursts before merging inter-group seams into one united 3-CPU whole strip!
    """
    L = float(problem["L"])
    cur_tiles, cur_offs, cur_vars = list(tiles), list(offsets), list(variants)
    cur_len = cur_offs[-1] + cur_tiles[-1].extent
    trace: list[dict[str, Any]] = []

    def _squeeze_group_list(
        groups: list[tuple[list[Tile], list[float], list[int]]],
        worker_alloc: list[int],
        sec: int,
        mode_label: str,
        expl_s: int = 1,
        fine_ov: bool = False,
    ) -> float:
        nonlocal cur_tiles, cur_offs, cur_vars, cur_len
        jobs = []
        for g_idx, ((g_tiles, g_offs, g_vars), nw) in enumerate(zip(groups, worker_alloc)):
            g_sets = sum(t.sets for t in g_tiles)
            g_counts: Counter[str] = Counter()
            for t in g_tiles:
                g_counts.update(t.counts)
            g_placed, g_ext = chain_to_placed_tuples(
                g_tiles, g_offs, g_vars, pieces, add_circle_slack=True
            )
            g_relief = min(max(t.relief for t in g_tiles), SQUEEZE_RELIEF_MAX)
            s = next(seed_iter)

            def _make_job(
                gp=g_placed,
                ge=g_ext,
                gc=dict(g_counts),
                gs=g_sets,
                gr=g_relief,
                w_cnt=nw,
                seed_val=s,
                orig=g_tiles,
                idx=g_idx,
            ):
                def _run():
                    sq = squeeze_placed_spyrrow(
                        spyrrow_mod,
                        problem,
                        pieces,
                        gp,
                        ge,
                        gc,
                        sets=gs,
                        seconds=sec,
                        seed=seed_val,
                        workers=w_cnt,
                        policy=policy,
                        validate_fn=validate_fn,
                        start_relief=gr,
                        exploration_s=expl_s,
                        fine_overrides=fine_ov,
                        tag=f"{mode_label}_{idx}",
                    )
                    return [sq] if (sq is not None and sq.extent < ge - 0.02) else orig

                return _run

            jobs.append(_make_job())

        res_lists = run_parallel_jobs(jobs)
        cand_tiles: list[Tile] = []
        for idx, rl in enumerate(res_lists):
            cand_tiles.extend(rl if rl else groups[idx][0])

        local_chain = ChainEngine(seam=SEAM)
        new_len, new_offs, new_vars = local_chain.build_sequence(cand_tiles)
        gain = cur_len - new_len
        trace.append(
            {
                "mode": mode_label,
                "n_tiles": len(cand_tiles),
                "before": round(cur_len, 2),
                "after": round(new_len, 2),
                "gain_mm": round(gain, 2),
                "sec": sec,
            }
        )
        if new_len < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = cand_tiles, new_offs, new_vars, new_len
        return gain

    # Stage 1: Cumulative 3-group parallel continuous squeeze (up to 5 rounds while making progress!).
    # Reserve >= 25s for Stage 2 (2-group seam-melt) + Stage 3 (whole_fwd); rev180 runs if time allows.
    for r_idx in range(5):
        rem = deadline - time.perf_counter()
        reserve_after = 25.0 if r_idx >= 1 else 20.0
        if len(cur_tiles) < 2 or cur_len <= L - EPSILON or rem < reserve_after + 9.0:
            break
        parts = min(workers, len(cur_tiles))
        groups = _group_tiles_by_phase(cur_tiles, cur_offs, cur_vars, parts=parts, phase=0)
        w_alloc = [1] * len(groups)
        if len(groups) == 2 and workers >= 3:
            w_alloc = [2, 1] if (r_idx % 2 == 0) else [1, 2]
        sec1 = int(min(12, max(7, rem - reserve_after)))
        gain = _squeeze_group_list(groups, w_alloc, sec1, f"grp{len(groups)}_r{r_idx}", expl_s=1)
        if r_idx >= 1 and gain < 2.2:
            break

    # Stage 2: Inter-group 2-way seam-melt (fuse left two groups on 2 CPUs + right group on 1 CPU!).
    rem = deadline - time.perf_counter()
    if len(cur_tiles) >= 3 and cur_len > L - EPSILON and rem >= 20.0:
        mid = max(2, (len(cur_tiles) + 1) // 2)
        if mid < len(cur_tiles):
            g_left = (cur_tiles[:mid], cur_offs[:mid], cur_vars[:mid])
            g_right = (cur_tiles[mid:], cur_offs[mid:], cur_vars[mid:])
            w_alloc = [2, 1] if workers >= 3 else [1, 1]
            sec2 = int(min(13, max(7, rem * 0.36)))
            _squeeze_group_list([g_left, g_right], w_alloc, sec2, "melt_2way", expl_s=1)

    # Stage 3A: Long uninterrupted 3-CPU Whole-Strip spyrrow pass (forward).
    rem = deadline - time.perf_counter()
    if cur_len > L - EPSILON and rem >= 10.0:
        # Leave 18s for 180-deg reversed whole-strip pass if we have plenty of time!
        w_cap = 26 if rem >= 46.0 else 36
        w_sec = int(min(w_cap, max(8, rem - 2.0)))
        use_fine = (cur_len <= L + 18.0)
        expl_w = 1 if use_fine else 2
        sq_whole, out_w = whole_strip_spyrrow_squeeze(
            spyrrow_mod,
            problem,
            pieces,
            cur_tiles,
            cur_offs,
            cur_vars,
            target_n=target_n,
            workers=workers,
            seconds=w_sec,
            seed=next(seed_iter),
            policy=policy,
            validate_fn=validate_fn,
            exploration_s=expl_w,
            fine_overrides=use_fine,
        )
        gain = cur_len - out_w if math.isfinite(out_w) else 0.0
        trace.append(
            {
                "mode": f"whole_fwd{'_fine' if use_fine else ''}",
                "n_tiles": 1,
                "before": round(cur_len, 2),
                "after": round(out_w, 2) if math.isfinite(out_w) else None,
                "gain_mm": round(gain, 2) if math.isfinite(out_w) else None,
                "sec": w_sec,
            }
        )
        if sq_whole is not None and out_w < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = [sq_whole], [0.0], [0], out_w

    # Stage 3B: 180-degree Strip Reversal Whole-Strip Pass!
    # Sparrow shrinks from the right wall; flipping the strip 180 deg puts the previously anchored
    # left end onto the right compression wall so it compacts the opposite half of the layout.
    rem = deadline - time.perf_counter()
    if (
        policy.allow_180_flip
        and cur_len > L - EPSILON
        and cur_len <= L + 65.0
        and rem >= 12.0
    ):
        r_sec = int(min(22, max(9, rem - 2.0)))
        use_fine_r = (cur_len <= L + 16.0)
        sq_rev, out_r = whole_strip_spyrrow_squeeze(
            spyrrow_mod,
            problem,
            pieces,
            cur_tiles,
            cur_offs,
            cur_vars,
            target_n=target_n,
            workers=workers,
            seconds=r_sec,
            seed=next(seed_iter),
            policy=policy,
            validate_fn=validate_fn,
            exploration_s=2 if not use_fine_r else 1,
            fine_overrides=use_fine_r,
            reverse_strip=True,
        )
        gain_r = cur_len - out_r if math.isfinite(out_r) else 0.0
        trace.append(
            {
                "mode": f"whole_rev180{'_fine' if use_fine_r else ''}",
                "n_tiles": 1,
                "before": round(cur_len, 2),
                "after": round(out_r, 2) if math.isfinite(out_r) else None,
                "gain_mm": round(gain_r, 2) if math.isfinite(out_r) else None,
                "sec": r_sec,
            }
        )
        if sq_rev is not None and out_r < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = [sq_rev], [0.0], [0], out_r

    return cur_len, cur_tiles, cur_offs, cur_vars, trace


def track_b_seam_squeeze(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    tiles: list[Tile],
    offsets: list[float],
    variants: list[int],
    *,
    target_n: int,
    workers: int,
    deadline: float,
    policy: OrientationPolicy,
    validate_fn: Any,
    seed_iter: Any,
) -> tuple[float, list[Tile], list[float], list[int], list[dict[str, Any]]]:
    """Targeted fast seam-melt + whole_fwd + 180-deg reversed whole_rev for Track B (already-squeezed tiles)."""
    L = float(problem["L"])
    cur_tiles, cur_offs, cur_vars = list(tiles), list(offsets), list(variants)
    cur_len = cur_offs[-1] + cur_tiles[-1].extent
    trace: list[dict[str, Any]] = []

    # 1. One fast 2-way (or 3-way) seam-melt round to fuse adjacent squeezed tiles.
    rem = deadline - time.perf_counter()
    if len(cur_tiles) >= 2 and cur_len > L - EPSILON and rem >= 22.0:
        parts = 2 if len(cur_tiles) <= 5 else min(workers, len(cur_tiles))
        groups = _group_tiles_by_phase(cur_tiles, cur_offs, cur_vars, parts=parts, phase=0)
        w_alloc = [2, 1] if (len(groups) == 2 and workers >= 3) else [1] * len(groups)
        sec1 = int(min(13, max(7, rem * 0.30)))
        jobs = []
        for g_idx, ((g_t, g_o, g_v), nw) in enumerate(zip(groups, w_alloc)):
            g_sets = sum(t.sets for t in g_t)
            g_cnt: Counter[str] = Counter()
            for t in g_t:
                g_cnt.update(t.counts)
            gp, ge = chain_to_placed_tuples(g_t, g_o, g_v, pieces, add_circle_slack=True)
            gr = min(max(t.relief for t in g_t), SQUEEZE_RELIEF_MAX)
            s = next(seed_iter)
            jobs.append(
                lambda gp=gp, ge=ge, gc=dict(g_cnt), gs=g_sets, gr=gr, nw=nw, s=s, orig=g_t, i=g_idx: (
                    [sq]
                    if (
                        (
                            sq := squeeze_placed_spyrrow(
                                spyrrow_mod,
                                problem,
                                pieces,
                                gp,
                                ge,
                                gc,
                                sets=gs,
                                seconds=sec1,
                                seed=s,
                                workers=nw,
                                policy=policy,
                                validate_fn=validate_fn,
                                start_relief=gr,
                                exploration_s=1,
                                tag=f"tb_g{parts}_{i}",
                            )
                        )
                        is not None
                        and sq.extent < ge - 0.02
                    )
                    else orig
                )
            )
        res_l = run_parallel_jobs(jobs)
        cand_tiles = []
        for idx, rl in enumerate(res_l):
            cand_tiles.extend(rl if rl else groups[idx][0])
        nl, no, nv = ChainEngine(seam=SEAM).build_sequence(cand_tiles)
        trace.append(
            {
                "mode": f"tb_grp{parts}",
                "n_tiles": len(cand_tiles),
                "before": round(cur_len, 2),
                "after": round(nl, 2),
                "gain_mm": round(cur_len - nl, 2),
                "sec": sec1,
            }
        )
        if nl < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = cand_tiles, no, nv, nl

    # 2. United 3-CPU whole-strip forward pass.
    rem = deadline - time.perf_counter()
    if cur_len > L - EPSILON and rem >= 10.0:
        sec2 = int(min(20, max(8, rem * 0.56)))
        use_fine = cur_len <= L + 18.0
        sq_w, out_w = whole_strip_spyrrow_squeeze(
            spyrrow_mod,
            problem,
            pieces,
            cur_tiles,
            cur_offs,
            cur_vars,
            target_n=target_n,
            workers=workers,
            seconds=sec2,
            seed=next(seed_iter),
            policy=policy,
            validate_fn=validate_fn,
            exploration_s=1 if use_fine else 2,
            fine_overrides=use_fine,
        )
        trace.append(
            {
                "mode": f"tb_whole_fwd{'_fine' if use_fine else ''}",
                "n_tiles": 1,
                "before": round(cur_len, 2),
                "after": round(out_w, 2) if math.isfinite(out_w) else None,
                "gain_mm": round(cur_len - out_w, 2) if math.isfinite(out_w) else None,
                "sec": sec2,
            }
        )
        if sq_w is not None and out_w < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = [sq_w], [0.0], [0], out_w

    # 3. 180-deg reversed whole-strip pass!
    rem = deadline - time.perf_counter()
    if policy.allow_180_flip and cur_len > L - EPSILON and cur_len <= L + 45.0 and rem >= 9.0:
        sec3 = int(min(16, max(7, rem - 1.5)))
        use_fine_r = cur_len <= L + 16.0
        sq_r, out_r = whole_strip_spyrrow_squeeze(
            spyrrow_mod,
            problem,
            pieces,
            cur_tiles,
            cur_offs,
            cur_vars,
            target_n=target_n,
            workers=workers,
            seconds=sec3,
            seed=next(seed_iter),
            policy=policy,
            validate_fn=validate_fn,
            exploration_s=2 if not use_fine_r else 1,
            fine_overrides=use_fine_r,
            reverse_strip=True,
        )
        trace.append(
            {
                "mode": f"tb_whole_rev180{'_fine' if use_fine_r else ''}",
                "n_tiles": 1,
                "before": round(cur_len, 2),
                "after": round(out_r, 2) if math.isfinite(out_r) else None,
                "gain_mm": round(cur_len - out_r, 2) if math.isfinite(out_r) else None,
                "sec": sec3,
            }
        )
        if sq_r is not None and out_r < cur_len - 0.02:
            cur_tiles, cur_offs, cur_vars, cur_len = [sq_r], [0.0], [0], out_r

    return cur_len, cur_tiles, cur_offs, cur_vars, trace


def reverse_chain_180(
    tiles: list[Tile], offsets: list[float], variants: list[int]
) -> tuple[list[Tile], list[float], list[int]]:
    """Exact 180-degree reversal of an entire tile chain (puts left anchor on right wall)."""
    if not tiles or any(len(t.placed) < 2 for t in tiles):
        return tiles, offsets, variants
    total_len = offsets[-1] + tiles[-1].extent
    rev_t: list[Tile] = []
    rev_o: list[float] = []
    rev_v: list[int] = []
    for t, o, v in zip(reversed(tiles), reversed(offsets), reversed(variants)):
        rev_t.append(t)
        rev_o.append(max(0.0, total_len - (o + t.extent)))
        rev_v.append(1 - v)
    return rev_t, rev_o, rev_v


def whole_strip_spyrrow_squeeze(
    spyrrow_mod: Any,
    problem: dict[str, Any],
    pieces: dict[str, Any],
    tiles: list[Tile],
    offsets: list[float],
    variants: list[int],
    *,
    target_n: int,
    workers: int,
    seconds: int,
    seed: int,
    policy: OrientationPolicy,
    validate_fn: Any,
    exploration_s: int = 2,
    fine_overrides: bool = False,
    custom_overrides: dict[str, Any] | None = None,
    reverse_strip: bool = False,
) -> tuple[Tile | None, float]:
    """United multi-CPU whole-strip spyrrow continuous squeeze (zero seam cuts!)."""
    if seconds < 5 or not tiles:
        return None, math.inf
    if reverse_strip and policy.allow_180_flip:
        tiles, offsets, variants = reverse_chain_180(tiles, offsets, variants)
    flat, ext = chain_to_placed_tuples(tiles, offsets, variants, pieces, add_circle_slack=True)
    counts: Counter[str] = Counter()
    for t in tiles:
        counts.update(t.counts)
    init_relief = min(max(t.relief for t in tiles), SQUEEZE_RELIEF_MAX)
    sq = squeeze_placed_spyrrow(
        spyrrow_mod,
        problem,
        pieces,
        flat,
        ext,
        dict(counts),
        sets=target_n,
        seconds=seconds,
        seed=seed,
        workers=workers,
        policy=policy,
        validate_fn=validate_fn,
        start_relief=init_relief,
        exploration_s=exploration_s,
        fine_overrides=fine_overrides,
        custom_overrides=custom_overrides,
        tag=f"whole_{'rev' if reverse_strip else 'fwd'}_n{target_n}",
    )
    if sq is None:
        return None, math.inf
    return sq, sq.extent
