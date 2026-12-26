"""Manual edit support: lock pieces, re-nest the rest (owner: SA-4 / R2-D).

Path B (always works, computed first): bottom-left fill of the free pieces around the locked polygons with exact
shapely clearance checks (fallback.BLPacker); the marker grows to the right as far as needed.
Path C: re-insertion descent from the input layout (or from the best layout so far); never longer than its start.
Path A (only when the loaded spyrrow supports the `pin_first_n` override, detected by a tiny probe solve): the best
layout so far is the warm start, the locked items come first in `initial_solution` and `pin_first_n = n_locked`, so
the solver compresses the free pieces around fixed ones. Locked pieces are never taken from the solver: they are
copied from the input marker, and every result goes through the strict checker before it is returned.

`max_len` (max_table_len): the result is never longer than it. When the first pass is too long, other insertion
orders and more descent rounds are tried until the deadline (1.5 x time_s); ValueError when the locked pieces alone
are already longer, NestError when the free pieces cannot be fitted after all paths.
"""
from __future__ import annotations

from collections import defaultdict
import os
from pathlib import Path
import random
import sys
import time
from typing import Any, Callable, Iterable

from shapely.geometry import Polygon

from ..schema import DEFAULT_SEP_MM, Instance, Marker, Placement, make_placement, marker_length
from .fallback import BLPacker, check_one_marker, custom_angle, get_shape
from .spyrrow_engine import NestError

_PIN_CAP: dict[str, Any] = {}
_SetKey = tuple[int, int]  # (marker_id, set_id): the checker's identity of a set


def _set_key(pl: Placement) -> _SetKey:
    return (int(pl.marker_id), int(pl.set_id))


# ----------------------------------------------------------------------------------------- spyrrow capability
def _import_spyrrow():
    d = os.environ.get("FINALS_SPYRROW_DIR", "").strip()
    if d and Path(d).is_dir() and d not in sys.path and "spyrrow" not in sys.modules:
        sys.path.insert(0, d)
    import spyrrow  # noqa: WPS433
    return spyrrow


def pin_supported() -> bool:
    """True when the loaded spyrrow accepts overrides={"pin_first_n": n} (patched build). Cached."""
    if "ok" in _PIN_CAP:
        return bool(_PIN_CAP["ok"])
    ok = False
    try:
        sp = _import_spyrrow()
        if hasattr(sp, "set_tuning"):
            it = sp.Item("probe", [(0, 0), (10, 0), (10, 5), (0, 5)], demand=2, allowed_orientations=[0.0])
            inst = sp.StripPackingInstance("probe", 50.0, [it])
            cfg = sp.StripPackingConfig(total_computation_time=None, exploration_time=1, compression_time=1,
                                        num_workers=1, seed=1, early_termination=False, min_items_separation=0.02)
            init = sp.StripPackingSolution(40.0, [sp.PlacedItem("probe", (1.0, 1.0), 0.0),
                                                  sp.PlacedItem("probe", (15.0, 1.0), 0.0)])
            inst.solve(cfg, initial_solution=init, overrides={"pin_first_n": 1.0})
            ok = True
    except Exception as exc:  # noqa: BLE001  ("Unknown override 'pin_first_n'" or no spyrrow at all)
        _PIN_CAP["why"] = repr(exc)
    _PIN_CAP["ok"] = ok
    return ok


# ------------------------------------------------------------------------------------------------- helpers
def _free_angles(mode: str, pl: Placement, set_angle: dict[_SetKey, int], custom: dict[str, int] | None,
                 instance: Instance) -> tuple[int, ...]:
    if mode == "one_way":
        return (0,)
    if mode == "bundle_one_way":
        return (set_angle.get(_set_key(pl), 0),)
    c = custom_angle(custom, instance.piece(pl.size, pl.piece_id))
    return (c,) if c in (0, 180) else (0, 180)


def _poly(vertices) -> Polygon:
    p = Polygon(vertices)
    return p if p.is_valid else p.buffer(0)


def _path_b(instance: Instance, marker: Marker, locked: set[int], mode: str, sep: float, deadline: float,
            set_angle: dict[_SetKey, int], custom: dict[str, int] | None,
            free_key: Callable[[int], Any] | None = None) -> list[Placement]:
    """Bottom-left fill of the free pieces around the locked ones; `free_key` (index -> sort key) sets the
    insertion order (default: largest area first)."""
    pk = BLPacker(instance.W, sep, deadline=deadline)
    for i in sorted(locked):
        pk.add(_poly(marker.placements[i].vertices))
    out: list[Placement | None] = [marker.placements[i] if i in locked else None
                                   for i in range(len(marker.placements))]
    free = [i for i in range(len(out)) if i not in locked]
    free.sort(key=free_key or (lambda i: -instance.piece(marker.placements[i].size,
                                                          marker.placements[i].piece_id).area))
    for i in free:
        old = marker.placements[i]
        piece = instance.piece(old.size, old.piece_id)
        cand = [get_shape(piece, a) for a in _free_angles(mode, old, set_angle, custom, instance)]
        sh, x, y = pk.place(cand)
        tx, ty = sh.tx_ty(x, y)
        out[i] = make_placement(piece, sh.angle, tx, ty, marker_id=old.marker_id, set_id=old.set_id)
    return out  # type: ignore[return-value]


def _path_c(instance: Instance, pls: list[Placement], locked: set[int], mode: str, sep: float, deadline: float,
            set_angle: dict[_SetKey, int], custom: dict[str, int] | None, rounds: int = 4) -> list[Placement]:
    """Re-insertion descent from a VALID layout `pls`: take the free piece with the largest right edge out and put
    it back at its bottom-left slot among all other pieces; keep the move only if its right edge gets smaller. Valid
    by construction (every position is exact-checked) and never longer than the start. Locked pieces never move."""
    pk = BLPacker(instance.W, sep, deadline=deadline)
    idx = [pk.add(_poly(p.vertices)) for p in pls]
    cur = list(pls)
    free = [i for i in range(len(pls)) if i not in locked]
    for _ in range(rounds):
        improved = False
        for i in sorted(free, key=lambda k: -max(x for x, _ in cur[k].vertices)):
            if time.perf_counter() > deadline:
                return cur
            old = cur[i]
            right = max(x for x, _ in old.vertices)
            piece = instance.piece(old.size, old.piece_id)
            pk.remove(idx[i])
            cand = [get_shape(piece, a) for a in _free_angles(mode, old, set_angle, custom, instance)]
            sh, x, y = pk.place(cand, add=False)
            if x + sh.w < right - 1e-6:
                tx, ty = sh.tx_ty(x, y)
                cur[i] = make_placement(piece, sh.angle, tx, ty, marker_id=old.marker_id, set_id=old.set_id)
                pk.set(idx[i], sh.poly_at(x, y))
                improved = True
            else:
                pk.set(idx[i], _poly(old.vertices))
        if not improved:
            break
    return cur


def _path_a(instance: Instance, marker: Marker, locked: set[int], mode: str, warm: list[Placement], sep: float,
            time_s: float, seed: int, workers: int, set_angle: dict[_SetKey, int], custom: dict[str, int] | None,
            *, pin: bool = True) -> list[Placement]:
    """Spyrrow with the locked items pinned first. `pin=False` is a test hook for the plumbing (the solver may then
    move locked items, so the caller must not treat the result as lock-preserving)."""
    sp = _import_spyrrow()
    n = len(marker.placements)
    # item classes: (size, piece_id, angle or None for "either")
    def cls(i: int, pl: Placement) -> tuple[str, str, int | None]:
        if i in locked:
            return (pl.size, pl.piece_id, int(pl.angle))
        a = _free_angles(mode, pl, set_angle, custom, instance)
        return (pl.size, pl.piece_id, a[0] if len(a) == 1 else None)

    def cid(c: tuple[str, str, int | None]) -> str:
        return f"{c[0]}:{c[1]}@{'x' if c[2] is None else c[2]}"

    classes = [cls(i, marker.placements[i]) for i in range(n)]
    demand: dict[tuple, int] = defaultdict(int)
    for c in classes:
        demand[c] += 1
    items = []
    for c, d in demand.items():
        piece = instance.piece(c[0], c[1])
        orient = [0.0, 180.0] if c[2] is None else [float(c[2])]
        items.append(sp.Item(cid(c), [(x, y) for x, y in piece.vertices], demand=d, allowed_orientations=orient))
    # sparrow keeps items >= min_items_separation away from the strip walls too, so an item touching x = 0 or
    # y = 0 / W is "infeasible": work in a frame shifted by m (a hair more than the solver separation) and clamp
    # the < 1 micron the solver may take back at the end.
    s_c = 0.9 * sep
    m = s_c + 0.001
    inst = sp.StripPackingInstance(f"{instance.name}-renest", float(instance.W) + 2.0 * m, items)

    order = sorted(locked) + [i for i in range(n) if i not in locked]  # locked items FIRST (pin_first_n)
    placed = []
    for i in order:
        pl = warm[i]
        placed.append(sp.PlacedItem(cid(classes[i]), (float(pl.tx) + m, float(pl.ty) + m), float(pl.angle)))
    width0 = marker_length(warm) + 2.0 * m + s_c
    init = sp.StripPackingSolution(float(width0), placed)
    expl = max(1, int(round(0.3 * time_s)))
    cmpr = max(1, int(round(time_s)) - expl)
    cfg = sp.StripPackingConfig(total_computation_time=None, exploration_time=expl, compression_time=cmpr,
                                min_items_separation=s_c, num_workers=max(1, min(int(workers), 2)),
                                seed=int(seed), early_termination=False)
    ov = {"pin_first_n": float(len(locked))} if pin else None
    sol = inst.solve(cfg, initial_solution=init, overrides=ov)

    pools: dict[tuple, list] = defaultdict(list)
    for p in sol.placed_items:
        pools[p.id].append(p)
    out: list[Placement | None] = [marker.placements[i] if (pin and i in locked) else None for i in range(n)]
    # locked items come back first-class too: drop the ones matching a locked position, hand out the rest
    for i in (sorted(locked) if pin else []):
        lp = marker.placements[i]
        pool = pools[cid(classes[i])]
        for k, p in enumerate(pool):
            if abs(p.translation[0] - m - lp.tx) < 1e-6 and abs(p.translation[1] - m - lp.ty) < 1e-6:
                pool.pop(k)
                break
        else:
            if pin:
                raise NestError("solver moved a pinned item")
    for i in range(n):
        if pin and i in locked:
            continue
        old = marker.placements[i]
        pool = pools[cid(classes[i])]
        if not pool:
            raise NestError("solver returned too few items")
        p = pool.pop()
        ang = int(round(p.rotation)) % 360
        if ang not in (0, 180):
            raise NestError(f"solver returned angle {p.rotation}")
        piece = instance.piece(old.size, old.piece_id)
        tx, ty = p.translation[0] - m, p.translation[1] - m
        q = make_placement(piece, ang, tx, ty, marker_id=old.marker_id, set_id=old.set_id)
        xs = [v[0] for v in q.vertices]
        ys = [v[1] for v in q.vertices]
        dx = -min(xs) if min(xs) < 0 else 0.0
        dy = -min(ys) if min(ys) < 0 else (instance.W - max(ys) if max(ys) > instance.W else 0.0)
        if dx or dy:  # clamp the micron the solver took back from the fabric edge (clearance stays > 0.017)
            q = make_placement(piece, ang, tx + dx, ty + dy, marker_id=old.marker_id, set_id=old.set_id)
        out[i] = q
    return out  # type: ignore[return-value]


def _bundle_angles(marker: Marker, locked: set[int]) -> dict[_SetKey, int]:
    """bundle_one_way, keyed by (marker_id, set_id): a set with a locked piece keeps that piece's angle for all of
    its pieces; a set without locked pieces keeps the angle of its first piece in the input (0 if it has none)."""
    out: dict[_SetKey, int] = {}
    for i in sorted(locked):
        out.setdefault(_set_key(marker.placements[i]), int(marker.placements[i].angle))
    for pl in marker.placements:
        out.setdefault(_set_key(pl), int(pl.angle) if int(pl.angle) in (0, 180) else 0)
    return out


# --------------------------------------------------------------------------------------------- public API
def renest_with_locks(instance: Instance, marker: Marker, locked: Iterable[int], mode: str, *, time_s: float = 10.0,
                      sep_mm: float = DEFAULT_SEP_MM, seed: int = 0, workers: int = 2,
                      custom_piece_angles: dict[str, int] | None = None,
                      max_len: float | None = None) -> Marker:
    """Keep marker.placements[i] for i in `locked` exactly (position and angle); re-place every other piece of the
    marker (same sets) as short as possible. Uses spyrrow `pin_first_n` when the patched build is present, else a
    guaranteed-valid polygon fallback. The result passes the strict checker (same marker_id, ratio, spreads), keeps
    the custom angles (free_180) and the one-angle-per-(marker_id, set_id) rule (bundle_one_way).

    max_len: the result length is <= max_len (the retry phase may use up to 1.5 x time_s when the first pass is too
    long). Raises ValueError (Vietnamese message) for an out-of-range lock index, locked pieces that are not valid
    themselves, or locked pieces whose own length already exceeds max_len; NestError when the free pieces cannot be
    fitted within max_len. Diagnostics: result.meta["renest"] = {engine, length_b, length_a, locked, ...}."""
    t0 = time.perf_counter()
    n = len(marker.placements)
    lk = {int(i) for i in locked}
    if any(i < 0 or i >= n for i in lk):
        raise ValueError(f"chỉ số chi tiết khóa phải nằm trong 0..{n - 1}")
    custom = custom_piece_angles if mode == "free_180" else None
    meta = dict(marker.meta)
    lim = None if max_len is None else float(max_len)
    if lim is not None:
        lock_len = marker_length([marker.placements[i] for i in sorted(lk)])
        if lock_len > lim:
            raise ValueError(f"các chi tiết bị khóa đã dài {lock_len:.2f} mm, vượt quá giới hạn bàn cắt "
                             f"max_len = {lim:.2f} mm: không thể dàn lại trong giới hạn này")
    if len(lk) == n:
        meta["renest"] = {"engine": "all-locked", "locked": n}
        return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), list(marker.placements), meta)
    set_angle = _bundle_angles(marker, lk) if mode == "bundle_one_way" else {}
    if mode == "bundle_one_way":  # a locked set must itself be one-angle
        seen: dict[_SetKey, set[int]] = defaultdict(set)
        for i in lk:
            seen[_set_key(marker.placements[i])].add(int(marker.placements[i].angle))
        if any(len(a) > 1 for a in seen.values()):
            raise ValueError("bundle_one_way: các chi tiết khóa của cùng một bộ có góc xoay khác nhau")

    sep = float(sep_mm)
    budget = max(0.5, float(time_s))

    def strict(pls: list[Placement]) -> bool:
        return check_one_marker(instance, marker.ratio, pls, mode, custom, marker_id=marker.marker_id,
                                spreads=marker.spreads).ok

    out_b = _path_b(instance, marker, lk, mode, sep, t0 + 0.5 * budget, set_angle, custom)
    rep = check_one_marker(instance, marker.ratio, out_b, mode, custom, marker_id=marker.marker_id,
                           spreads=marker.spreads)
    if not rep.ok:
        raise ValueError("không thể giữ nguyên các chi tiết khóa (chúng chồng nhau hoặc vi phạm luật chế độ): "
                         + "; ".join(v.message for v in rep.violations[:3]))
    best, info = out_b, {"engine": "bottom-left", "length_b": marker_length(out_b), "locked": len(lk)}
    # Path C: descent from the input layout (needs the input itself to be valid; never longer than the input)
    if strict(list(marker.placements)):
        out_c = _path_c(instance, list(marker.placements), lk, mode, sep, t0 + 0.8 * budget, set_angle, custom)
        info["length_c"] = marker_length(out_c)
        info["length_in"] = marker_length(marker.placements)
        if info["length_c"] < marker_length(best) - 1e-6 and strict(out_c):
            best, info["engine"] = out_c, "reinsert"

    def spyrrow_pass(start: list[Placement], t_s: float, sd: int) -> None:
        nonlocal best
        try:
            out_a = _path_a(instance, marker, lk, mode, start, sep, t_s, sd, workers, set_angle, custom)
            ok = all(out_a[i] is marker.placements[i] for i in lk)
            la = marker_length(out_a)
            info["length_a"] = min(la, info.get("length_a", la))
            if ok and la < marker_length(best) - 1e-6 and strict(out_a):
                best, info["engine"] = out_a, "spyrrow-pin"
        except Exception as exc:  # noqa: BLE001  (the best layout so far stays the answer)
            info["path_a_error"] = repr(exc)

    use_a = bool(lk) and pin_supported()
    if use_a and budget >= 3.0:
        spyrrow_pass(best, max(2.0, budget - (time.perf_counter() - t0)), seed)
    elif lk:
        info["path_a_skipped"] = _PIN_CAP.get("why", "pin_first_n unsupported or budget < 3 s")

    if lim is not None and marker_length(best) > lim:
        # retry phase: other insertion orders + more descent rounds (+ spyrrow again) until 1.5 x time_s
        t_end = t0 + 1.5 * budget
        rng = random.Random(int(seed) + 12345)
        pc = lambda i: instance.piece(marker.placements[i].size, marker.placements[i].piece_id)  # noqa: E731
        keys: list[tuple[str, Callable[[int], Any]]] = [
            ("height", lambda i: -get_shape(pc(i), 0).h), ("width", lambda i: -get_shape(pc(i), 0).w),
            ("size-major", lambda i: (marker.placements[i].set_id, -pc(i).area)),
            ("area-asc", lambda i: pc(i).area)]
        tries = 0
        while marker_length(best) > lim and time.perf_counter() < t_end - 0.05:
            if tries < len(keys):
                tag, fk = keys[tries]
            else:
                tag, perm = "shuffle", {i: rng.random() for i in range(n)}
                fk = perm.__getitem__
            tries += 1
            slot = max(0.3, 0.3 * budget)
            try:
                cand = _path_b(instance, marker, lk, mode, sep, min(t_end, time.perf_counter() + slot), set_angle,
                               custom, fk)
            except NestError:
                continue
            if not strict(cand):
                continue
            cand = _path_c(instance, cand, lk, mode, sep, min(t_end, time.perf_counter() + slot), set_angle,
                           custom, rounds=8)
            if marker_length(cand) < marker_length(best) - 1e-6 and strict(cand):
                best, info["engine"] = cand, f"retry-{tag}"
            if tries % 4 == 0 and marker_length(best) > lim:  # more descent on the incumbent
                again = _path_c(instance, best, lk, mode, sep, min(t_end, time.perf_counter() + slot), set_angle,
                                custom, rounds=8)
                if marker_length(again) < marker_length(best) - 1e-6 and strict(again):
                    best, info["engine"] = again, "retry-descent"
            if use_a and marker_length(best) > lim and t_end - time.perf_counter() >= 3.0:
                spyrrow_pass(best, t_end - time.perf_counter(), int(seed) + tries)
        info["retry_tries"] = tries
        if marker_length(best) > lim:
            raise NestError(f"không thể dàn các chi tiết còn lại trong max_len = {lim:.2f} mm: kết quả tốt nhất dài "
                            f"{marker_length(best):.2f} mm sau {tries} lần thử thêm (đã thử mọi cách)")

    best = list(best)
    for i in lk:  # copies with locked=True: the input marker's objects stay untouched, values bit-identical
        o = best[i]
        best[i] = Placement(o.marker_id, o.set_id, o.size, o.piece_id, o.angle, o.tx, o.ty,
                            [[x, y] for x, y in o.vertices], True)
    meta["renest"] = {**info, "time_s": time.perf_counter() - t0}
    return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), best, meta)
