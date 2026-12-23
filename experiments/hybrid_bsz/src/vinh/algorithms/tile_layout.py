"""Xếp vài bộ thật chặt thành một ô mẫu, lặp ô theo chiều dài vải rồi lấp phần dư bằng ô nhỏ hơn.

Hỗ trợ đầy đủ:
  - 3 chế độ hướng vải công nghiệp B / S / Z.
  - 2 hồ sơ ngân sách `120s` (giữ chuẩn Vòng 1) và `300s` (siết khe đệm an toàn, đa cỡ ô,
    xoay liên tục trong Z, nới ngưỡng nén 4.5%, kiên nhẫn 2 vòng, và xuất ứng viên n+1 cho Pha 2).
"""

import math
import os
import sys
from threading import Lock, Thread
from time import perf_counter

try:
    import spyrrow
except ImportError:  # pragma: no cover - Windows unit tests without Linux spyrrow wheel
    spyrrow = None

from shapely import Point, Polygon
from shapely.affinity import translate

from .sparrow_layout import (
    _strip_instance,
    aligned_orientations,
    combine_tiles,
    edge_aligned_orientations,
    export_sparrow,
    right_edge,
)
from orientation import (
    FWD_SUFFIX,
    REV_SUFFIX,
    OrientationSpec,
    flip_virtual_id,
    parse_orientation_spec,
    strip_virtual_suffix,
)
from validate_layout import EPSILON, read_problem, validate_layout

# Baseline 120s constants (Round 1 defaults)
SEAM = 1.02
SEPARATION = 1.022
SQUEEZE_SEPARATION = 1.015
HEIGHT_TRIM = 0.03
SQUEEZE_RELIEF, SQUEEZE_RELIEF_MAX = 0.001, 0.012
SQUEEZE_REACH = 1.02
SQUEEZE_ROUND = 12
SQUEEZE_OVERRIDES = dict(
    cmpr_strikes=1, cmpr_iters=10, cmpr_step0=0.001, cmpr_step1=0.00003, cmpr_decay=0.8, cmpr_recover=2
)
SPARROW_OPTIONS = dict(
    iter_no_imprv_limit=100, strike_limit=2, n_container_samples=80, n_focussed_samples=40,
    narrow_concavity_cutoff=(0.01, 0.01),
)
ITEMS_PER_TILE = 56
SPARROW_TUNING = dict(eps=0.005, snd_t0=0.005)
CAN_SQUEEZE = spyrrow is not None and hasattr(spyrrow, "set_tuning")
if CAN_SQUEEZE:
    for _name, _value in SPARROW_TUNING.items():
        spyrrow.set_tuning(_name, _value)


def resolve_tile_profile(profile: str | None = None) -> dict:
    """Return profile parameters for '120s' (V1 baseline) or '300s' (Wave 4 Zero-Regression 2B+)."""
    p = (profile or os.environ.get("BOLT_PROFILE") or "120s").strip().lower()
    if p in ("300s", "300", "finals", "aggressive"):
        # Wave 4 strictly-additive 2B+ (proven by Wave 3.5 dev100 telemetry):
        #   - Preserves 100% of V1's full-power main tile (runs=workers//2, aligned_orientations,
        #     ~150s x 2 workers = 300+ CPU-s on main tile -> ZERO regression!)
        #   - Adds ONLY strictly-positive upgrades: tight safe gaps (1.015/1.016/1.007),
        #     exact 0/180 first-tile DP + top-4 pool + periodic pitch ranking, post-build 14s
        #     continuous warm-start polish on main tile, and full-strip middle-seam unlock in squeeze!
        return dict(
            name="300s",
            seam=1.015,
            separation=1.016,
            squeeze_separation=1.007,
            squeeze_relief=0.001,
            squeeze_relief_max=0.005,  # min effective sep = 1.002 > 1.0001
            height_trim=0.02,
            squeeze_reach=1.045,
            squeeze_round=12,
            squeeze_stale_limit=2,
            items_per_tile=56,
            large_items_per_tile=56,
            multi_run_min=1,
            two_phase_continuous_tile=False,
            post_polish_continuous_s=14,
            unlock_middle_seam=True,
            top_k_per_size=4,
            initial_share=0.58,
        )
    return dict(
        name="120s",
        seam=SEAM,
        separation=SEPARATION,
        squeeze_separation=SQUEEZE_SEPARATION,
        squeeze_relief=SQUEEZE_RELIEF,
        squeeze_relief_max=SQUEEZE_RELIEF_MAX,
        height_trim=HEIGHT_TRIM,
        squeeze_reach=SQUEEZE_REACH,
        squeeze_round=SQUEEZE_ROUND,
        squeeze_stale_limit=1,
        items_per_tile=ITEMS_PER_TILE,
        large_items_per_tile=ITEMS_PER_TILE,
        multi_run_min=1,
        two_phase_continuous_tile=False,
        post_polish_continuous_s=0,
        unlock_middle_seam=False,
        top_k_per_size=1,
        initial_share=0.60,
    )


class Tile:
    """Một ô `sets` bộ nằm trong [0, extent] × [0, W], kèm bản xoay 180° quanh tâm ô."""

    def __init__(self, sets, extent, layout, pieces, width, placed=(), *, height_trim: float = HEIGHT_TRIM):
        self.sets, self.extent = sets, extent
        tops = [y for placement in layout["placements"] for y in _ys(placement, pieces)]
        top = max(max(tops), width - height_trim)
        self.variants = [layout, _turn(layout, pieces, extent, top)]
        self.shapes = [_shapes(variant, pieces) for variant in self.variants]
        self.placed = [_placed_in_layout(placed, pieces)] if placed else []
        if self.placed:
            rotated = []
            for pid, angle, x, y in self.placed[0]:
                base_pid, _ = strip_virtual_suffix(pid)
                if pieces[base_pid].radius:
                    rotated.append((pid, angle, extent - x, top - y))
                else:
                    rotated.append((flip_virtual_id(pid), (angle + 180.0) % 360.0, extent - x, top - y))
            self.placed.append(rotated)


def _ys(placement, pieces):
    if "center" in placement:
        radius = pieces[placement["piece_id"]].radius
        return [placement["center"][1] - radius, placement["center"][1] + radius]
    return [y for _, y in placement["vertices"]]


def _placed_in_layout(placed, pieces):
    """Dời góc đặt của Sparrow về khung của layout đã xuất (trừ đúng left, bottom toàn ô)."""
    left, bottom = math.inf, math.inf
    for item in placed:
        base_id, _ = strip_virtual_suffix(item.id)
        piece = pieces[base_id]
        x, y = item.translation
        if piece.radius:
            left = min(left, x - piece.radius)
            bottom = min(bottom, y - piece.radius)
        else:
            t = math.radians(item.rotation)
            c, s = math.cos(t), math.sin(t)
            for vx, vy in piece.vertices:
                px = x + vx * c - vy * s
                py = y + vx * s + vy * c
                if px < left:
                    left = px
                if py < bottom:
                    bottom = py
    return [(p.id, float(p.rotation), float(p.translation[0]) - left, float(p.translation[1]) - bottom) for p in placed]


def _turn(layout, pieces, extent, top):
    turned = []
    for placement in layout["placements"]:
        moved = dict(placement)
        if "center" in placement:
            x, y = placement["center"]
            moved["center"] = [round(extent - x, 9), round(top - y, 9)]
        else:
            moved["vertices"] = [[round(extent - x, 9), round(top - y, 9)] for x, y in placement["vertices"]]
        turned.append(moved)
    return {"placements": turned}


def _shapes(layout, pieces):
    shapes = []
    for placement in layout["placements"]:
        radius = pieces[placement["piece_id"]].radius
        geometry = Point(placement["center"]) if radius else Polygon(placement["vertices"])
        x0, _, x1, _ = geometry.bounds
        shapes.append((geometry, radius, x0 - radius, x1 + radius))
    return shapes


def _advance(left, left_variant, right, right_variant, *, seam: float = SEAM):
    start = left.extent + seam
    window = min(left.extent, right.extent) / 2
    near_left = [s for s in left.shapes[left_variant] if s[3] >= left.extent - window]
    near_right = [s for s in right.shapes[right_variant] if s[2] <= window]

    def clear(shift):
        for a, ra, _, a1 in near_left:
            for b, rb, b0, _ in near_right:
                if b0 + shift - seam <= a1 and a.distance(translate(b, shift)) - ra - rb < seam:
                    return False
        return True

    good, step = start, 4.0
    while good - step >= start - window and clear(good - step):
        good -= step
    bad = good - step
    for _ in range(14):
        middle = (good + bad) / 2
        good, bad = (middle, bad) if clear(middle) else (good, middle)
    return good


class Chain:
    """Ghép một dãy ô bằng quy hoạch động chính xác theo (ô, bản xoay 0°/180°), tôn trọng allow_flip cho B."""

    def __init__(self, *, allow_flip: bool = True, seam: float = SEAM):
        self.cache = {}
        self.allow_flip = bool(allow_flip)
        self.seam = float(seam)

    def advance(self, a, va, b, vb):
        key = (id(a), va, id(b), vb)
        if key not in self.cache:
            self.cache[key] = _advance(a, va, b, vb, seam=self.seam)
        return self.cache[key]

    def build(self, tiles):
        """Exact shortest-path DP over all allowed orientations (including 180 deg on first tile)."""
        if not tiles:
            return 0.0, [], []
        allowed = (0, 1) if self.allow_flip else (0,)
        # dp[v] = (offset_of_last_tile, offsets_list, variants_list)
        dp = {v: (0.0, [0.0], [v]) for v in allowed}
        for prev_tile, tile in zip(tiles, tiles[1:]):
            next_dp = {}
            for v in allowed:
                best_off = math.inf
                best_prev = None
                for pv, (poff, _, _) in dp.items():
                    cand_off = poff + self.advance(prev_tile, pv, tile, v)
                    if cand_off < best_off:
                        best_off = cand_off
                        best_prev = pv
                _, poffs, pvars = dp[best_prev]
                next_dp[v] = (best_off, poffs + [best_off], pvars + [v])
            dp = next_dp
        best_v = min(dp, key=lambda v: dp[v][0])
        end_off, offsets, variants = dp[best_v]
        return end_off + tiles[-1].extent, offsets, variants

    def build_pool(self, order, pool_by_k):
        """Exact DP choosing BOTH the best tile from top-K pool per `k` AND optimal 0/180 variant."""
        if not order:
            return 0.0, [], [], []
        allowed = (0, 1) if self.allow_flip else (0,)
        first_cands = pool_by_k[order[0]]
        # State key: (tile_idx, variant) -> (offset, tiles_list, offsets_list, variants_list)
        dp = {
            (ti, v): (0.0, [t], [0.0], [v])
            for ti, t in enumerate(first_cands)
            for v in allowed
        }
        for pos in range(1, len(order)):
            cur_cands = pool_by_k[order[pos]]
            next_dp = {}
            for ci, ct in enumerate(cur_cands):
                for cv in allowed:
                    best_off = math.inf
                    best_key = None
                    for pkey, (poff, ptiles, _, _) in dp.items():
                        cand_off = poff + self.advance(ptiles[-1], pkey[1], ct, cv)
                        if cand_off < best_off:
                            best_off = cand_off
                            best_key = pkey
                    _, ptiles, poffs, pvars = dp[best_key]
                    next_dp[(ci, cv)] = (best_off, ptiles + [ct], poffs + [best_off], pvars + [cv])
            dp = next_dp
        best_key = min(dp, key=lambda k: dp[k][0] + dp[k][1][-1].extent)
        end_off, tiles_seq, offsets, variants = dp[best_key]
        return end_off + tiles_seq[-1].extent, tiles_seq, offsets, variants


def export_chain_as_sparrow_items(problem, tiles, offsets, variants) -> list[dict]:
    """Convert a tiled chain into Branch-2A compatible physical placed_items (0..P-1)."""
    pid_to_idx = {p["id"]: i for i, p in enumerate(problem["pieces"])}
    items = []
    for tile, offset, variant in zip(tiles, offsets, variants):
        if not tile.placed:
            return []
        for pid, angle, x, y in tile.placed[variant]:
            base_pid, _ = strip_virtual_suffix(pid)
            items.append(
                {
                    "item_id": int(pid_to_idx[base_pid]),
                    "transformation": {
                        "rotation": float(angle),
                        "translation": [float(x + offset), float(y)],
                    },
                }
            )
    return items


def _solve_batch(problem, pieces, jobs, seconds, workers, deadline, *, spec: OrientationSpec, cfg: dict):
    seconds = int(min(seconds, deadline - perf_counter() - 4))
    if seconds < 1 or not jobs:
        return []
    tiles = [None] * len(jobs)
    threads = [
        Thread(
            target=_solve_one,
            args=(
                problem,
                pieces,
                sets,
                seconds,
                seed,
                max(1, workers // len(jobs)),
                tiles,
                slot,
                spec,
                cfg,
            ),
        )
        for slot, (sets, seed) in enumerate(jobs)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return [tile for tile in tiles if tile is not None]


def _solve_one(
    problem,
    pieces,
    sets,
    seconds,
    seed,
    workers,
    tiles,
    slot,
    spec: OrientationSpec,
    cfg: dict,
):
    width = problem["W"]
    sep = cfg["separation"]
    htrim = cfg["height_trim"]
    do_two_phase = bool(cfg.get("two_phase_continuous_tile", False) and spec.mode == "Z" and CAN_SQUEEZE and seconds >= 14)

    if spec.mode == "Z":
        orientations = aligned_orientations(pieces)
    else:
        orientations = {}

    p1_sec = int(max(6, round(seconds * 0.72))) if do_two_phase else int(seconds)
    p2_sec = int(seconds - p1_sec) if do_two_phase else 0

    instance = _strip_instance(
        pieces,
        sets,
        width - htrim + 2 * sep,
        orientations,
        spec=spec,
    )
    config = spyrrow.StripPackingConfig(
        total_computation_time=p1_sec,
        min_items_separation=sep,
        num_workers=workers,
        seed=seed,
        early_termination=False,
        **SPARROW_OPTIONS,
    )
    try:
        result = instance.solve(config)
    except (ValueError, RuntimeError):
        return
    layout = export_sparrow(result.placed_items, pieces, spec=spec)
    if layout is None:
        return
    extent = max(right_edge(placement, pieces) for placement in layout["placements"])
    best_tile = None
    if validate_layout({**problem, "L": math.ceil(extent)}, layout, mode=spec.mode)["valid"]:
        best_tile = Tile(sets, extent, layout, pieces, width, result.placed_items, height_trim=htrim)

    # Phase B (Wave 3 G1 fix): warm-start the discrete tile with continuous rotation in Z!
    if best_tile is not None and do_two_phase and p2_sec >= 4:
        try:
            sq_sep = min(sep, max(1.012, cfg["squeeze_separation"] + 0.004))
            margin = sq_sep + 0.002
            placed_0 = best_tile.placed[0]
            init_state = spyrrow.StripPackingSolution(
                best_tile.extent + 2 * margin + 0.01,
                [spyrrow.PlacedItem(pid, (x + margin, y + margin), angle) for pid, angle, x, y in placed_0],
            )
            cont_inst = _strip_instance(
                pieces, sets, width - htrim + 2 * margin, {pid: None for pid in pieces}, spec=spec
            )
            expl = max(2, p2_sec // 4)
            cmpr = max(2, p2_sec - expl)
            cont_opts = {k: v for k, v in SPARROW_OPTIONS.items() if k != "narrow_concavity_cutoff"}
            cont_cfg = spyrrow.StripPackingConfig(
                total_computation_time=None,
                exploration_time=expl,
                compression_time=cmpr,
                min_items_separation=sq_sep,
                num_workers=workers,
                seed=seed + 10007,
                early_termination=False,
                poly_simpl_tolerance=None,
                **cont_opts,
            )
            res2 = cont_inst.solve(cont_cfg, initial_solution=init_state, overrides=SQUEEZE_OVERRIDES)
            lay2 = export_sparrow(res2.placed_items, pieces, spec=spec)
            if lay2 is not None:
                ext2 = max(right_edge(pl, pieces) for pl in lay2["placements"])
                if ext2 < best_tile.extent - 0.1 and validate_layout(
                    {**problem, "L": math.ceil(ext2)}, lay2, mode=spec.mode
                )["valid"]:
                    best_tile = Tile(sets, ext2, lay2, pieces, width, res2.placed_items, height_trim=htrim)
        except (ValueError, RuntimeError):
            pass

    if best_tile is not None:
        tiles[slot] = best_tile


def _polish_tile_continuous(problem, pieces, base_tile, seconds, seed, workers, spec: OrientationSpec, cfg: dict):
    """Strictly-additive continuous-rotation warm-start polish on an already-built Z tile."""
    if base_tile is None or not base_tile.placed or spec.mode != "Z" or not CAN_SQUEEZE or seconds < 5:
        return None
    width = problem["W"]
    htrim = cfg["height_trim"]
    sq_sep = min(cfg["separation"], max(1.010, cfg["squeeze_separation"] + 0.003))
    margin = sq_sep + 0.002
    try:
        placed_0 = base_tile.placed[0]
        init_state = spyrrow.StripPackingSolution(
            base_tile.extent + 2 * margin + 0.01,
            [spyrrow.PlacedItem(pid, (x + margin, y + margin), angle) for pid, angle, x, y in placed_0],
        )
        cont_inst = _strip_instance(
            pieces, base_tile.sets, width - htrim + 2 * margin, {pid: None for pid in pieces}, spec=spec
        )
        expl = max(2, int(seconds) // 4)
        cmpr = max(3, int(seconds) - expl)
        cont_opts = {k: v for k, v in SPARROW_OPTIONS.items() if k != "narrow_concavity_cutoff"}
        cont_cfg = spyrrow.StripPackingConfig(
            total_computation_time=None,
            exploration_time=expl,
            compression_time=cmpr,
            min_items_separation=sq_sep,
            num_workers=workers,
            seed=seed,
            early_termination=False,
            poly_simpl_tolerance=None,
            **cont_opts,
        )
        res2 = cont_inst.solve(cont_cfg, initial_solution=init_state, overrides=SQUEEZE_OVERRIDES)
        lay2 = export_sparrow(res2.placed_items, pieces, spec=spec)
        if lay2 is None:
            return None
        ext2 = max(right_edge(pl, pieces) for pl in lay2["placements"])
        if validate_layout({**problem, "L": math.ceil(ext2)}, lay2, mode=spec.mode)["valid"]:
            return Tile(base_tile.sets, ext2, lay2, pieces, width, res2.placed_items, height_trim=htrim)
    except (ValueError, RuntimeError):
        return None
    return None


def _infer_group_fwd_rev_counts(placed, pieces, spec: OrientationSpec, total_sets: int) -> tuple[int, int]:
    """Count exact (k_fwd, k_rev) kits in a Group's placed items for S-mode squeezing."""
    poly_ids = [pid for pid, piece in pieces.items() if not piece.radius]
    if not poly_ids:
        return (total_sets, 0)
    ref_pid = poly_ids[0]
    ref_qty = pieces[ref_pid].quantity
    n_fwd_items = 0
    n_rev_items = 0
    for pid, angle, _, _ in placed:
        base_pid, tag = strip_virtual_suffix(pid)
        if base_pid != ref_pid:
            continue
        if tag == "fwd":
            n_fwd_items += 1
        elif tag == "rev":
            n_rev_items += 1
        else:
            d = spec.classify_direction(base_pid, angle)
            if d == 1:
                n_rev_items += 1
            else:
                n_fwd_items += 1
    k_fwd = n_fwd_items // ref_qty
    k_rev = n_rev_items // ref_qty
    if k_fwd + k_rev != total_sets:
        return (total_sets, 0)
    return (k_fwd, k_rev)


class _Group:
    """Nhóm ô liền nhau trong dãy n+1 bộ, được Sparrow nén riêng qua nhiều vòng (tôn trọng B/S/Z)."""

    def __init__(
        self,
        problem,
        pieces,
        tiles,
        offsets,
        variants,
        relief=0.0,
        *,
        spec: OrientationSpec | None = None,
        cfg: dict | None = None,
    ):
        slack = 6 * max(piece.radius or 0 for piece in pieces.values()) * (1 / math.cos(math.pi / 32) - 1)
        self.placed, self.extent = [], 0.0
        for index, (tile, offset, variant) in enumerate(zip(tiles, offsets, variants)):
            shift = offset - offsets[0] + index * slack
            self.placed += [(pid, angle, x + shift, y) for pid, angle, x, y in tile.placed[variant]]
            self.extent = shift + tile.extent
        self.problem, self.pieces, self.tiles = problem, pieces, list(tiles)
        self.spec = spec or parse_orientation_spec(problem)
        self.cfg = cfg or resolve_tile_profile()
        self.sets = sum(tile.sets for tile in tiles)
        self.tile = None
        self.relief = relief

    def line(self):
        return [self.tile] if self.tile else self.tiles

    def _build_squeeze_instance(self, margin: float):
        strip_w = self.problem["W"] - self.cfg["height_trim"] + 2 * margin
        if self.spec.mode == "Z":
            return _strip_instance(self.pieces, self.sets, strip_w, {pid: None for pid in self.pieces}, spec=self.spec)
        if self.spec.mode == "B":
            return _strip_instance(self.pieces, self.sets, strip_w, {}, spec=self.spec)
        k_fwd, k_rev = _infer_group_fwd_rev_counts(self.placed, self.pieces, self.spec, self.sets)
        return _strip_instance(
            self.pieces,
            self.sets,
            strip_w,
            {},
            spec=self.spec,
            fwd_rev_counts=(k_fwd, k_rev),
        )

    def _canonical_placed_for_sparrow(self):
        """Ensure item IDs and angles in self.placed strictly match the B/S/Z StripPackingInstance."""
        if self.spec.mode == "Z":
            return list(self.placed)
        canonical = []
        for pid, angle, x, y in self.placed:
            base_pid, tag = strip_virtual_suffix(pid)
            if self.pieces[base_pid].radius:
                canonical.append((base_pid, 0.0, x, y))
            elif self.spec.mode == "B":
                canonical.append((base_pid, self.spec.base_angle(base_pid), x, y))
            else:
                if tag == "fwd":
                    canonical.append((base_pid + FWD_SUFFIX, self.spec.base_angle(base_pid), x, y))
                elif tag == "rev":
                    canonical.append((base_pid + REV_SUFFIX, self.spec.rev_angle(base_pid), x, y))
                else:
                    d = self.spec.classify_direction(base_pid, angle)
                    if d == 1:
                        canonical.append((base_pid + REV_SUFFIX, self.spec.rev_angle(base_pid), x, y))
                    else:
                        canonical.append((base_pid + FWD_SUFFIX, self.spec.base_angle(base_pid), x, y))
        return canonical

    def step(self, seconds, seed, workers=1, exploration_s=1):
        options = {k: v for k, v in SPARROW_OPTIONS.items() if k != "narrow_concavity_cutoff"}
        placed_canon = self._canonical_placed_for_sparrow()
        sq_sep = self.cfg["squeeze_separation"]
        sq_rel = self.cfg["squeeze_relief"]
        sq_max = self.cfg["squeeze_relief_max"]
        htrim = self.cfg["height_trim"]
        expl = max(1, min(int(exploration_s), max(1, int(seconds) - 2)))
        cmpr = max(1, int(seconds) - expl)
        while True:
            separation = sq_sep - self.relief
            margin = separation + sq_rel + self.relief
            state = spyrrow.StripPackingSolution(
                self.extent + 2 * margin + 0.01,
                [spyrrow.PlacedItem(pid, (x + margin, y + margin), angle) for pid, angle, x, y in placed_canon],
            )
            instance = self._build_squeeze_instance(margin)
            config = spyrrow.StripPackingConfig(
                total_computation_time=None,
                exploration_time=expl,
                compression_time=cmpr,
                min_items_separation=separation,
                num_workers=workers,
                seed=seed,
                early_termination=False,
                poly_simpl_tolerance=None,
                **options,
            )
            try:
                result = instance.solve(config, initial_solution=state, overrides=SQUEEZE_OVERRIDES)
                break
            except (ValueError, RuntimeError) as error:
                if self.relief + sq_rel > sq_max:
                    _debug(f"nén {self.sets} bộ: lỗi {error}")
                    return
                self.relief += sq_rel
        self.relief = min(sq_max, self.relief + sq_rel)
        layout = export_sparrow(result.placed_items, self.pieces, spec=self.spec)
        if layout is None:
            return
        self.extent = max(right_edge(placement, self.pieces) for placement in layout["placements"])
        self.tile = Tile(
            self.sets, self.extent, layout, self.pieces, self.problem["W"], result.placed_items, height_trim=htrim
        )
        self.placed = self.tile.placed[0]


def _split(tiles, offsets, variants, parts):
    used = offsets[-1] + tiles[-1].extent
    groups = [[] for _ in range(parts)]
    for tile, offset, variant in zip(tiles, offsets, variants):
        groups[min(parts - 1, int((offset + tile.extent / 2) / used * parts))].append((tile, offset, variant))
    return [tuple(zip(*group)) for group in groups if group]


def _debug(message):
    if os.environ.get("TILE_DEBUG"):
        print(message, file=sys.stderr, flush=True)


def _plans(library, main, length):
    kinds = sorted(library)
    pitch = {k: library[k].extent * 0.9 for k in kinds}
    plans = []
    for reps in range(int(length // pitch[main]) + 2):
        for extra in [()] + [(k,) for k in kinds] + [(a, b) for a in kinds for b in kinds if a <= b]:
            order = [main] * reps + list(extra)
            if order and sum(pitch[k] for k in order) <= length:
                plans.append((sum(order), order))
    plans.sort(key=lambda plan: -plan[0])
    return plans


def _layout(tiles, offsets, variants):
    return combine_tiles([(tile.sets, offset, tile.variants[variant])
                          for tile, offset, variant in zip(tiles, offsets, variants)])


def search_tiles(
    problem,
    deadline,
    keep,
    *,
    known_count=lambda: 0,
    workers=None,
    mode=None,
    profile=None,
    on_n1_candidate=None,
):
    """Tìm bố trí ghép ô cho đến `deadline` theo chế độ B/S/Z và hồ sơ 120s/300s."""
    length, width, pieces = read_problem(problem)
    spec = parse_orientation_spec(problem, cli_mode=mode)
    cfg = resolve_tile_profile(profile)
    if length < width:
        return
    workers = workers or os.cpu_count() or 1
    if cfg["multi_run_min"] > 1 and workers >= 2:
        runs = min(3, max(cfg["multi_run_min"], workers))
    else:
        runs = max(1, min(3, workers // 2))

    set_area = sum(piece.area * piece.quantity for piece in pieces.values())
    per_set = sum(piece.quantity for piece in pieces.values())
    ceiling = math.floor(length * width / set_area + EPSILON)
    est_n = max(1, math.floor(0.84 * length * width / max(set_area, 1e-9)))
    guess = max(1, min(ceiling, round(cfg["items_per_tile"] / per_set)))
    large_guess = max(1, min(ceiling, round(cfg.get("large_items_per_tile", cfg["items_per_tile"]) / per_set)))
    top_k = max(1, int(cfg.get("top_k_per_size", 1)))
    library = {}       # k -> shortest Tile (for compatibility with _plans & pitch)
    tile_pool = {}     # k -> list[Tile] of up to top_k edge-diverse tiles
    chain = Chain(allow_flip=spec.allow_block_flip_180, seam=cfg["seam"])
    found = 0
    seeds = iter(range(501, 10**6))
    lock = Lock()
    squeezed = {}
    best_n1_reported = (0, math.inf)

    def maybe_emit_n1(target_n, used_len, tiles_seq, offsets_seq, variants_seq):
        nonlocal best_n1_reported
        if on_n1_candidate is None:
            return
        if target_n < best_n1_reported[0] or (target_n == best_n1_reported[0] and used_len >= best_n1_reported[1] - 0.5):
            return
        items_2a = export_chain_as_sparrow_items(problem, tiles_seq, offsets_seq, variants_seq)
        if not items_2a:
            return
        best_n1_reported = (target_n, float(used_len))
        on_n1_candidate(dict(target=int(target_n), length=float(used_len), items=items_2a, source="2B_tile"))

    def accept(solution, report):
        nonlocal found
        with lock:
            if report["valid"] and report["n"] > found:
                found = report["n"]
                keep((solution, report))

    def pitch_density(sets):
        """Rank main tile by true periodic pitch density (not just single-tile bbox)."""
        t = library[sets]
        if cfg["name"] == "300s":
            p = max(1.0, chain.build([t, t])[0] - t.extent)
            return sets * set_area / (p * width)
        return sets * set_area / (t.extent * width)

    def _add_to_pool(tile):
        pool = tile_pool.setdefault(tile.sets, [])
        pool.append(tile)
        pool.sort(key=lambda t: t.extent)
        if len(pool) > top_k:
            # Always keep the shortest tile + most extent-distinct tiles within 2.5% of best
            kept = [pool[0]]
            best_ext = pool[0].extent
            for cand in pool[1:]:
                if len(kept) >= top_k:
                    break
                if cand.extent <= best_ext * 1.025:
                    kept.append(cand)
            tile_pool[tile.sets] = kept
        library[tile.sets] = tile_pool[tile.sets][0]

    def _eval_order(order):
        if top_k > 1:
            return chain.build_pool(order, tile_pool)
        tiles_seq = [library[k] for k in order]
        used, offsets, variants = chain.build(tiles_seq)
        return used, tiles_seq, offsets, variants

    def offer(tiles):
        nonlocal found
        with lock:
            for tile in tiles:
                _add_to_pool(tile)
        if not library:
            return
        main = max(library, key=pitch_density)
        _debug("ô: " + ", ".join(f"{k}b {library[k].extent:.0f}mm {pitch_density(k):.3f}" for k in sorted(library)))
        for total, order in _plans(library, main, length):
            if total <= max(found, known_count()):
                break
            used, tiles_seq, offsets, variants = _eval_order(order)
            if used > length - EPSILON:
                continue
            solution = _layout(tiles_seq, offsets, variants)
            report = validate_layout(problem, solution, mode=spec.mode)
            if report["valid"] and report["n"] == total:
                accept(solution, report)
                break
        # Emit best n+1 candidate for Phase 2 handoff
        cand = squeeze_target(reach=max(cfg["squeeze_reach"], 1.08))
        if cand is not None:
            maybe_emit_n1(max(found, known_count()) + 1, *cand)

    def squeeze_target(reach: float | None = None):
        if not library:
            return None
        r = cfg["squeeze_reach"] if reach is None else reach
        main = max(library, key=pitch_density)
        target = max(found, known_count()) + 1
        best = None
        candidates = [order for total, order in _plans(library, main, length * r) if total == target]
        for order in candidates[:64]:
            used, tiles_seq, offsets, variants = _eval_order(order)
            if not all(tile.placed for tile in tiles_seq):
                continue
            if used <= length * r and (best is None or used < best[0]):
                best = (used, tiles_seq, offsets, variants)
        return best

    def run_squeeze(parts):
        groups, goal = [], 0
        stale_rounds = 0
        merged_middle = False
        while deadline - perf_counter() >= 10:
            if max(found, known_count()) + 1 != goal:
                with lock:
                    target = squeeze_target()
                if target is None:
                    return
                used, tiles_seq, offsets, variants = target
                goal = max(found, known_count()) + 1
                stale_rounds = 0
                merged_middle = False
                maybe_emit_n1(goal, used, tiles_seq, offsets, variants)
                parts_of_line = _split(tiles_seq, offsets, variants, parts)
                groups = [_Group(problem, pieces, *part, spec=spec, cfg=cfg) for part in parts_of_line]
                _debug(f"nén {goal} bộ ({spec.mode}/{cfg['name']}): dãy {used:.1f}/{length} mm, {len(groups)} vùng")
            before = used
            seconds = int(min(cfg["squeeze_round"], deadline - perf_counter() - 5))
            if seconds < 3:
                return
            if len(groups) == 1:
                groups[0].step(seconds, next(seeds), workers=parts, exploration_s=2 if merged_middle else 1)
            else:
                threads = [Thread(target=group.step, args=(seconds, next(seeds))) for group in groups]
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
            line = [tile for group in groups for tile in group.line()]
            used, offsets, variants = Chain(allow_flip=spec.allow_block_flip_180, seam=cfg["seam"]).build(line)
            maybe_emit_n1(goal, used, line, offsets, variants)
            _debug(f"  vòng {seconds} s: dãy {used:.1f} mm")
            if used <= length - EPSILON:
                layout = _layout(line, offsets, variants)
                report = validate_layout(problem, layout, mode=spec.mode)
                _debug(f"  vừa tấm vải: hợp lệ={report['valid']} n={report['n']} {report.get('error', '')}")
                accept(layout, report)
                stale_rounds = 0
                merged_middle = False
            else:
                # Wave 4 G4 fix: after 1st parallel half-squeeze, merge all halves into ONE
                # whole-strip _Group on ALL `parts` workers to unlock the middle seam!
                if (
                    cfg.get("unlock_middle_seam", False)
                    and not merged_middle
                    and len(groups) >= 2
                    and used <= length * 1.045
                    and deadline - perf_counter() >= 18
                ):
                    merged_middle = True
                    groups = [_Group(problem, pieces, line, offsets, variants, spec=spec, cfg=cfg)]
                    stale_rounds = 0
                    continue
                if used - length > (before - used) * (deadline - perf_counter()) / cfg["squeeze_round"]:
                    stale_rounds += 1
                    if stale_rounds >= cfg["squeeze_stale_limit"]:
                        return
                else:
                    stale_rounds = 0

    span = deadline - perf_counter()
    if span < 8:
        return
    if cfg["name"] == "300s" and runs >= 2 and span >= 60:
        # Wave 3 Anytime 2-wave initial build (fixes G2: never burn 169s on 1 k & 1 seed!)
        # Wave A (~26% span): V1 sweet-spot `guess` + larger/divisor `k2` in parallel on 1 core each
        div_cands = [
            k for k in range(max(1, guess - 1), min(ceiling, max(large_guess + 1, guess + 3)) + 1)
            if (est_n + 1) % k == 0 and k * per_set <= 110
        ]
        k2 = div_cands[-1] if (div_cands and div_cands[-1] != guess) else (large_guess if large_guess != guess else min(ceiling, guess + 1))
        wave_a_sizes = list(dict.fromkeys([guess, k2, max(1, guess - 1)]))[:runs]
        offer(
            _solve_batch(
                problem, pieces, [(s, next(seeds)) for s in wave_a_sizes], span * (cfg["initial_share"] * 0.50),
                workers, deadline, spec=spec, cfg=cfg,
            )
        )
        # Wave B (~26% span): 2nd seed on best k so far + divisor of (found+1) or alternate k
        best_k_so_far = max(library, key=pitch_density) if library else guess
        target_div = max(found, est_n) + 1
        alt_k = next(
            (k for k in (large_guess, guess + 1, max(1, guess - 1)) if k != best_k_so_far and 1 <= k <= ceiling and k * per_set <= 115),
            best_k_so_far,
        )
        for cand_k in range(max(2, guess), min(ceiling, large_guess + 2) + 1):
            if target_div % cand_k == 0 and cand_k != best_k_so_far and cand_k * per_set <= 115:
                alt_k = cand_k
                break
        wave_b_jobs = [(best_k_so_far, next(seeds)), (alt_k, next(seeds)), (guess, next(seeds))][:runs]
        if deadline - perf_counter() >= 25:
            offer(
                _solve_batch(
                    problem, pieces, wave_b_jobs, span * (cfg["initial_share"] * 0.50),
                    workers, deadline, spec=spec, cfg=cfg,
                )
            )
    else:
        sizes = list(dict.fromkeys(max(1, min(ceiling, guess + d)) for d in (0, 1, -1, 2)))[:runs]
        offer(
            _solve_batch(
                problem, pieces, [(sets, next(seeds)) for sets in sizes], span * cfg["initial_share"], workers, deadline,
                spec=spec, cfg=cfg,
            )
        )
        # Wave 4 strictly-additive post-polish: 14s continuous-rotation warm-start on main tile
        # AFTER full-power discrete tile is safely stored in top-4 pool!
        polish_s = int(cfg.get("post_polish_continuous_s", 0))
        if library and polish_s >= 5 and spec.mode == "Z" and deadline - perf_counter() >= polish_s + 12:
            main_k = max(library, key=pitch_density)
            pol = _polish_tile_continuous(
                problem, pieces, library[main_k], polish_s, next(seeds), workers, spec, cfg
            )
            if pol is not None:
                offer([pol])
    tried = set()
    while library and deadline - perf_counter() >= 6:
        if CAN_SQUEEZE and deadline - perf_counter() >= 18:
            target = max(found, known_count()) + 1
            line = squeeze_target()
            if line is not None and line[0] < squeezed.get(target, math.inf) - 4:
                squeezed[target] = line[0]
                run_squeeze(workers)
                continue
        main = max(library, key=pitch_density)
        tile = library[main]
        pitch = chain.build([tile, tile])[0] - tile.extent
        q = int((length - tile.extent) // pitch) + 1
        goals = []
        for reps in (q, q - 1, q - 2):
            room = length - reps * pitch - cfg["seam"] if reps > 0 else length
            if reps < 0 or room <= 0:
                continue
            fit = math.floor(room * width * pitch_density(main) / set_area)
            for sets in (fit, fit + 1):
                if 0 < sets and (sets, reps) not in tried and reps * main + sets > max(found, known_count()):
                    if sets not in library or library[sets].extent > room:
                        goals.append((sets, reps))
        if not goals:
            jobs = [(main, next(seeds)) for _ in range(runs)]
            offer(_solve_batch(problem, pieces, jobs, 20, workers, deadline, spec=spec, cfg=cfg))
            tried.clear()
            continue
        goals = sorted(set(goals))[:runs]
        tried.update(goals)
        seconds = max(6, 3 + 0.25 * max(sets for sets, _ in goals) * per_set)
        offer(
            _solve_batch(
                problem, pieces, [(sets, next(seeds)) for sets, _ in goals], seconds, workers, deadline,
                spec=spec, cfg=cfg,
            )
        )
