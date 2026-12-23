"""Tìm thêm bộ bằng bộ xếp dải Sparrow và kiểm tra lại theo đề (hỗ trợ chế độ B / S / Z)."""

import math
from collections import Counter, defaultdict
from time import perf_counter

try:
    import spyrrow
except ImportError:  # pragma: no cover - Windows unit tests without Linux spyrrow wheel
    spyrrow = None

from shapely import Polygon

from .nest_geometry import layout_shapes, shape_options
from .repack_layout import place_queue
from orientation import (
    FWD_SUFFIX,
    REV_SUFFIX,
    OrientationSpec,
    parse_orientation_spec,
    split_kit_counts,
    strip_virtual_suffix,
)
from validate_layout import EPSILON, read_problem, validate_layout


def _is_bsz_virtual(placed) -> bool:
    for item in placed:
        _, tag = strip_virtual_suffix(item.id)
        if tag is not None:
            return True
    return False


def export_sparrow(placed, pieces, *, spec: OrientationSpec | None = None):
    """Export spyrrow placed_items into contest placements with B/S/Z-valid `set_id`s."""
    use_s_grouping = (spec is not None and spec.mode == "S") or _is_bsz_virtual(placed)
    left, bottom = math.inf, math.inf
    entries = []

    for item in placed:
        base_id, tag = strip_virtual_suffix(item.id)
        if base_id not in pieces:
            return None
        piece = pieces[base_id]
        if getattr(item, "reflected", False):
            return None
        t = math.radians(item.rotation)
        c, s = math.cos(t), math.sin(t)
        x, y = item.translation
        placement = {"piece_id": base_id}
        if piece.radius:
            placement["center"] = [x, y]
            left, bottom = min(left, x - piece.radius), min(bottom, y - piece.radius)
            direction = None
        else:
            positions = [[x + vx * c - vy * s, y + vx * s + vy * c] for vx, vy in piece.vertices]
            placement["vertices"] = positions
            left = min(left, min(p[0] for p in positions))
            bottom = min(bottom, min(p[1] for p in positions))
            if tag == "fwd":
                direction = 0
            elif tag == "rev":
                direction = 1
            elif spec is not None and spec.mode in ("B", "S"):
                direction = spec.classify_direction(base_id, float(item.rotation))
                if direction is None or (spec.mode == "B" and direction != 0):
                    return None
            else:
                direction = 0
        entries.append((base_id, piece, placement, direction))

    if not entries:
        return {"placements": []}

    for _, _, placement, _ in entries:
        points = placement["vertices"] if "vertices" in placement else [placement["center"]]
        for pt in points:
            pt[0], pt[1] = round(pt[0] - left, 9), round(pt[1] - bottom, 9)

    if not use_s_grouping:
        counts = Counter()
        raw = []
        for base_id, piece, placement, _ in entries:
            placement["set_id"] = counts[base_id] // piece.quantity + 1
            counts[base_id] += 1
            raw.append(placement)
        return {"placements": raw}

    # Mode S: assign set_id = 1..k_fwd to forward polygons, k_fwd+1..k_fwd+k_rev to reversed polygons,
    # and distribute circles across 1..k_fwd+k_rev.
    poly_ids = [pid for pid, piece in pieces.items() if not piece.radius]
    circ_ids = [pid for pid, piece in pieces.items() if piece.radius]

    fwd_by_pid = defaultdict(list)
    rev_by_pid = defaultdict(list)
    circ_by_pid = defaultdict(list)

    for base_id, piece, placement, direction in entries:
        if piece.radius:
            circ_by_pid[base_id].append(placement)
        elif direction == 0:
            fwd_by_pid[base_id].append(placement)
        elif direction == 1:
            rev_by_pid[base_id].append(placement)
        else:
            return None

    if not poly_ids:
        counts = Counter()
        raw = []
        for base_id, piece, placement, _ in entries:
            placement["set_id"] = counts[base_id] // piece.quantity + 1
            counts[base_id] += 1
            raw.append(placement)
        return {"placements": raw}

    k_fwd = min(len(fwd_by_pid[pid]) // pieces[pid].quantity for pid in poly_ids)
    k_rev = min(len(rev_by_pid[pid]) // pieces[pid].quantity for pid in poly_ids)
    if circ_ids:
        k_circ = min(len(circ_by_pid[pid]) // pieces[pid].quantity for pid in circ_ids)
        if k_fwd + k_rev > k_circ:
            excess = (k_fwd + k_rev) - k_circ
            cut_rev = min(k_rev, excess)
            k_rev -= cut_rev
            k_fwd = max(0, k_fwd - (excess - cut_rev))

    k_total = k_fwd + k_rev
    raw = []
    for pid in poly_ids:
        qty = pieces[pid].quantity
        for idx, pl in enumerate(fwd_by_pid[pid][: k_fwd * qty]):
            pl["set_id"] = idx // qty + 1
            raw.append(pl)
        for idx, pl in enumerate(rev_by_pid[pid][: k_rev * qty]):
            pl["set_id"] = k_fwd + idx // qty + 1
            raw.append(pl)
    for pid in circ_ids:
        qty = pieces[pid].quantity
        for idx, pl in enumerate(circ_by_pid[pid][: k_total * qty]):
            pl["set_id"] = idx // qty + 1
            raw.append(pl)
    return {"placements": raw}


def improve_sparrow(problem, seed, report, *, deadline, on_improvement=None, deep=False, mode=None):
    length, width, pieces = read_problem(problem)
    spec = parse_orientation_spec(problem, cli_mode=mode)
    ceiling = math.floor(length * width / math.fsum(p.area * p.quantity for p in pieces.values()) + EPSILON)
    best = seed
    attempts = 0
    upper = ceiling + 1
    while report["n"] + 1 < upper and deadline - perf_counter() >= 2 and (not deep or attempts < 9):
        target = report["n"] + 1
        if attempts and attempts % 3 == 0:
            target = min(target + 1, upper - 1)
        orientations = [0, 90, 180, 270] if attempts % 4 < 2 else list(range(0, 360, 45))
        if deep and attempts % 3 == 2:
            orientations = None
        counters = (12, 18, 24) if deep else (8, 11, 14, 9)
        seconds = counters[attempts % len(counters)]
        if math.isfinite(deadline):
            seconds = min(seconds, int(deadline - perf_counter()) - 1)
        if seconds < 1:
            break
        instance = _strip_instance(pieces, target, width - 0.02, dict.fromkeys(pieces, orientations), spec=spec)
        config = spyrrow.StripPackingConfig(
            total_computation_time=seconds,
            min_items_separation=1.035,
            num_workers=1,
            seed=attempts + (101 if deep else 13),
            early_termination=False,
        )
        try:
            result = instance.solve(config)
        except (ValueError, RuntimeError):
            attempts += 1
            continue
        attempts += 1
        if result.width > length + 0.1:
            continue
        solution = export_sparrow(result.placed_items, pieces, spec=spec)
        if solution is None:
            continue
        checked = validate_layout(problem, solution, mode=spec.mode)
        if checked["valid"] and checked["n"] == target:
            best, report = solution, checked
            if on_improvement is not None:
                on_improvement((best, report))
            if not deep:
                break
    return best, report


def _strip_instance(pieces, target, width, orientations, *, spec: OrientationSpec | None = None, fwd_rev_counts=None):
    """Build a spyrrow StripPackingInstance honoring B / S / Z orientation constraints."""
    mode = spec.mode if spec is not None else "Z"
    items = []
    k_fwd, k_rev = (
        fwd_rev_counts if fwd_rev_counts is not None else split_kit_counts(target, mode)
    )
    total_kits = k_fwd + k_rev if fwd_rev_counts is not None else target

    for piece_id, piece in pieces.items():
        if piece.radius:
            radius = piece.radius / math.cos(math.pi / 32)
            contour = [(radius * math.cos(i * math.tau / 32), radius * math.sin(i * math.tau / 32)) for i in range(32)]
            items.append(spyrrow.Item(piece_id, contour, piece.quantity * total_kits, [0]))
            continue

        contour = piece.vertices
        if mode == "B" and spec is not None:
            items.append(spyrrow.Item(piece_id, contour, piece.quantity * target, [spec.base_angle(piece_id)]))
        elif mode == "S" and spec is not None:
            if k_fwd > 0:
                items.append(
                    spyrrow.Item(
                        piece_id + FWD_SUFFIX,
                        contour,
                        piece.quantity * k_fwd,
                        [spec.base_angle(piece_id)],
                    )
                )
            if k_rev > 0:
                items.append(
                    spyrrow.Item(
                        piece_id + REV_SUFFIX,
                        contour,
                        piece.quantity * k_rev,
                        [spec.rev_angle(piece_id)],
                    )
                )
        else:
            angles = orientations[piece_id]
            items.append(spyrrow.Item(piece_id, contour, piece.quantity * target, angles))

    return spyrrow.StripPackingInstance("hackathon", width, items)


def right_edge(placement, pieces):
    piece = pieces[placement["piece_id"]]
    if piece.radius:
        return placement["center"][0] + piece.radius
    return max(x for x, _ in placement["vertices"])


def clipped_sparrow(result, pieces, length, fabric_width, columns, target, deadline, *, spec: OrientationSpec | None = None):
    exported = export_sparrow(result.placed_items, pieces, spec=spec)
    if exported is None:
        return None
    if spec is not None and spec.mode in ("B", "S"):
        # Under B/S, column rotation (+90 deg) and arbitrary repair would violate angles.
        if columns:
            return None
        return exported

    span = fabric_width if columns else length
    offset = 0.0
    if deadline is not None and getattr(result, "width", span) > span:
        bounds = []
        for placement in exported["placements"]:
            piece = pieces[placement["piece_id"]]
            left = placement["center"][0] - piece.radius if piece.radius else min(x for x, _ in placement["vertices"])
            bounds.append((left, right_edge(placement, pieces), piece.area))
        excess = max(right for _, right, _ in bounds) - span
        if 0 < excess <= span / 8:
            cuts = {0.0, excess} | {left for left, _, _ in bounds if 0 < left < excess}

            def cost(cut):
                dropped = [area for left, right, area in bounds if left < cut or right > cut + span + EPSILON / 2]
                return len(dropped), sum(dropped)

            offset = min(cuts, key=cost)
    by_type = {piece_id: [] for piece_id in pieces}
    for placement in exported["placements"]:
        if right_edge(placement, pieces) > offset + span + EPSILON / 2:
            continue
        if offset:
            piece = pieces[placement["piece_id"]]
            points = placement["vertices"] if not piece.radius else [placement["center"]]
            if min(point[0] for point in points) - piece.radius < offset:
                continue
            for point in points:
                point[0] = round(point[0] - offset, 9)
        by_type[placement["piece_id"]].append(placement)

    count = min(len(group) // pieces[piece_id].quantity for piece_id, group in by_type.items())
    missing = sum(max(0, target * pieces[key].quantity - len(group)) for key, group in by_type.items())
    repair = deadline is not None and 0 < missing <= 4
    placements = []
    queue = []
    options = shape_options(pieces) if repair else {}
    for piece_id, group in by_type.items():
        quantity = pieces[piece_id].quantity
        limit = target * quantity if repair else count * quantity
        for index, placement in enumerate(group[:limit]):
            placement["set_id"] = index // quantity + 1
            if columns:
                points = placement["vertices"] if "vertices" in placement else [placement["center"]]
                for point in points:
                    point[0], point[1] = round(length - point[1], 9), point[0]
            placements.append(placement)
        if repair:
            queue.extend((options[piece_id], index // quantity + 1) for index in range(len(group), limit))
    if queue:
        complete = [placement for placement in placements if placement["set_id"] <= count]
        queue.sort(key=lambda entry: entry[0][0][0].area, reverse=True)
        occupied = layout_shapes(pieces, placements)
        if place_queue(length, fabric_width, queue, occupied, placements,
                       min(deadline, perf_counter() + 0.8)) != len(queue):
            placements = complete
    return {"placements": placements}


def aligned_orientations(pieces):
    """Góc vuông và góc vuông lệch theo hình chữ nhật bao nhỏ nhất của từng đa giác; hình tròn không cần góc."""
    aligned = {}
    for piece_id, piece in pieces.items():
        if piece.radius:
            continue
        corners = Polygon(piece.vertices).minimum_rotated_rectangle.exterior.coords
        dx, dy = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
        offset = (45 - math.degrees(math.atan2(dy, dx))) % 90 - 45
        aligned[piece_id] = sorted({(angle + shift) % 360 for angle in range(0, 360, 90) for shift in (0, offset)})
    return aligned


def edge_aligned_orientations(pieces, max_extra_edges: int = 2):
    """MRR-aligned angles PLUS angles aligning the longest edges horizontally (for tapered garments)."""
    base = aligned_orientations(pieces)
    for piece_id, piece in pieces.items():
        if piece.radius or piece_id not in base:
            continue
        verts = piece.vertices
        n_v = len(verts)
        if n_v < 3:
            continue
        edges = []
        for i in range(n_v):
            x0, y0 = verts[i]
            x1, y1 = verts[(i + 1) % n_v]
            dx, dy = x1 - x0, y1 - y0
            elen = math.hypot(dx, dy)
            if elen > 1e-6:
                ang = (-math.degrees(math.atan2(dy, dx))) % 180.0
                edges.append((elen, ang))
        edges.sort(reverse=True)
        angles = list(base[piece_id])
        added = 0
        for _, ang in edges:
            if added >= max_extra_edges:
                break
            # Add ang and ang+180 only if not within 2.5 deg of an existing angle
            if all(min(abs((ang - a) % 360.0), 360.0 - abs((ang - a) % 360.0)) > 2.5 for a in angles):
                angles.append(round(ang % 360.0, 3))
                angles.append(round((ang + 180.0) % 360.0, 3))
                added += 1
        base[piece_id] = sorted(set(angles))
    return base


def search_strip(problem, count, ceiling, deadline, keep, *, known_count=lambda: 0, mode=None):
    length, width, pieces = read_problem(problem)
    spec = parse_orientation_spec(problem, cli_mode=mode)
    plans = [(False, 90), (False, 45), (True, 90), (False, 0),
             (False, None), (True, 45), (True, 0), (False, 15)]
    if spec.mode in ("B", "S"):
        plans = [(False, 0)]
    aligned = aligned_orientations(pieces)
    trials = []
    attempt = 0
    set_size = sum(piece.quantity for piece in pieces.values())
    while count < ceiling:
        if known_count() > count:
            count = known_count()
            trials.clear()
        if count >= ceiling:
            return
        remaining = int(deadline - perf_counter()) - 1
        if remaining < 2:
            return
        nearby = [trial for trial in trials if trial[1] == count + 1]
        if nearby and (len(nearby) >= 3 or remaining < 10) and attempt % 3 != 1:
            trial = min(nearby, key=lambda trial: trial[0])
            _, target, columns, instance, initial = trial
            seconds = min(remaining, 20)
            trials.remove(trial)
        else:
            columns, angle = plans[attempt % len(plans)]
            target = count + 1
            seconds = min(remaining, 11)
            if angle == 0:
                orientations = aligned
            else:
                orientations = dict.fromkeys(pieces, None if angle is None else list(range(0, 360, angle)))
            instance = _strip_instance(pieces, target, (length if columns else width) - 0.01, orientations, spec=spec)
            initial = None
        compression = max(1, seconds * (3 if initial else 1) // 4)
        config = spyrrow.StripPackingConfig(
            total_computation_time=None, exploration_time=seconds - compression, compression_time=compression,
            min_items_separation=1.022, poly_simpl_tolerance=0.001,
            num_workers=1, seed=102 + attempt, early_termination=False,
        )
        attempt += 1
        try:
            result = instance.solve(config, initial_solution=initial)
        except (ValueError, RuntimeError):
            continue
        solution = clipped_sparrow(
            result, pieces, length, width, columns, count + 1,
            min(deadline - 1, perf_counter() + 0.8), spec=spec,
        )
        if solution is not None and len(solution["placements"]) // set_size > count:
            report = validate_layout(problem, solution, mode=spec.mode)
            if report["valid"]:
                count = report["n"]
                trials.clear()
                keep((solution, report))
                continue
        if initial is None:
            span = width if columns else length
            trials.append((result.width / span, target, columns, instance, result))


def tile_strips(problem, count, deadline, keep, *, mode=None):
    length, width, pieces = read_problem(problem)
    spec = parse_orientation_spec(problem, cli_mode=mode)
    ceiling = int(length * width / sum(piece.area * piece.quantity for piece in pieces.values()) + EPSILON)
    patterns = {0: (0.0, [])}
    for attempt, fraction in enumerate((0.5, 0.34, 0.25, 0.45, 0.58, 0.5)):
        seconds = min(13, int(deadline - perf_counter()) - 1)
        if seconds < 2 or count == ceiling:
            break
        size = max(1, round((count + 1) * fraction))
        angles = [0, 90, 180, 270] if attempt < 4 else list(range(0, 360, 45))
        instance = _strip_instance(pieces, size, width - 0.01, dict.fromkeys(pieces, angles), spec=spec)
        config = spyrrow.StripPackingConfig(total_computation_time=seconds, min_items_separation=1.025,
                                            num_workers=1, seed=217 + attempt, early_termination=False)
        try:
            result = instance.solve(config)
        except (ValueError, RuntimeError):
            continue
        exported = export_sparrow(result.placed_items, pieces, spec=spec)
        if exported is None:
            continue
        extent = max(right_edge(placement, pieces) for placement in exported["placements"])
        if not validate_layout({**problem, "L": math.ceil(extent)}, exported, mode=spec.mode)["valid"]:
            continue
        span = extent + 1.015
        for total in range(size, ceiling + 1):
            previous = patterns.get(total - size)
            if previous and previous[0] + span <= length + 1.015 and previous[0] + span < patterns.get(total, (math.inf, []))[0]:
                patterns[total] = previous[0] + span, previous[1] + [(size, previous[0], exported)]
        for total in range(ceiling, count, -1):
            used, tiles = patterns.get(total, (math.inf, []))
            if used - 1.015 > length:
                continue
            solution = combine_tiles(tiles)
            report = validate_layout(problem, solution, mode=spec.mode)
            if report["valid"]:
                count = report["n"]
                keep((solution, report))
                break
    return count


def combine_tiles(tiles):
    placements = []
    set_offset = 0
    for size, offset, tile in tiles:
        for placement in tile["placements"]:
            moved = {**placement, "set_id": placement["set_id"] + set_offset}
            if "center" in placement:
                x, y = placement["center"]
                moved["center"] = [round(x + offset, 9), y]
            else:
                moved["vertices"] = [[round(x + offset, 9), y] for x, y in placement["vertices"]]
            placements.append(moved)
        set_offset += size
    return {"placements": placements}
