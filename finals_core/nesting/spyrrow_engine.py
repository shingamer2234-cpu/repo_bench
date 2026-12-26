"""spyrrow (sparrow / jagua-rs) marker nesting (owner: SA-3).

Auto-detects the engine: PyPI spyrrow==0.10.0 by default; the patched build (has `set_tuning`, overrides such as
`pin_first_n`) when importable (env FINALS_SPYRROW_DIR may point at its folder, inserted first on sys.path before
the first import of spyrrow).

One marker = one spyrrow strip-packing instance (strip height W, length minimised). Items: one per
(size, piece id, orientation group) with demand = sets * quantity. Placements come back with exact 0 / 180 degree
rotations and are rebuilt with `schema.make_placement`; copies are then dealt out to complete sets.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
import math
import sys
import threading
import time
from typing import Any, Mapping

from ..checker import check_solution
from ..schema import (DEFAULT_SEP_MM, Instance, Marker, Placement, Solution, make_placement, marker_length,
                      normalize_left, ratio_key, ratio_str, size_sort_key)
from . import bundle_split

# Distance kept between every vertex and the strip borders y = 0 / y = W, on top of the engine separation (mm).
# spyrrow translations are float32 (error ~1e-4 mm at 1500), the strict checker allows 1e-6 mm.
Y_SAFETY_MM = 0.001
RETRY_SEP_FACTOR = 4.0
RETRY_SEP_MIN_MM = 0.05
# Continuing a layout: pieces sit exactly `sep` apart, and the float32 round trip (about 0.0005 mm at 7 m) makes some of
# those pairs look too close. Asking for a slightly smaller clearance each time makes the start feasible again; once
# clearance drops to <= 0.012 mm, use a finer adaptive step (0.0015 mm) down to 0.0015 mm for more continuation rounds.
CONTINUE_SEP_STEP_MM = 0.002
CONTINUE_SEP_FINE_STEP_MM = 0.0015
CONTINUE_SEP_FINE_THRESHOLD_MM = 0.012
CONTINUE_SEP_MIN_MM = 0.0015


class NestError(RuntimeError):
    """The engine could not produce a layout (the caller falls back to `fallback.shelf_nest`)."""


@dataclass
class NestRequest:
    ratio: dict[str, int]                          # sets per size on this marker
    mode: str                                      # one_way | bundle_one_way | free_180
    time_s: float                                  # wall budget for this nest
    seed: int = 0
    sep_mm: float = DEFAULT_SEP_MM                 # clearance between pieces (and from the fabric edges)
    workers: int = 2
    max_len: float | None = None                   # max_table_len; result.feasible = length <= max_len
    custom_piece_angles: dict[str, int] | None = None  # free_180 only: "piece_id" or "size:piece_id" -> 0 | 180
    bundle_k: dict[str, int] | None = None         # bundle_one_way: sets at 0 degrees per size (None = engine choice)
    warm_start: list[Placement] | None = None      # optional initial layout of the same pieces
    spyrrow_kwargs: dict[str, Any] | None = None   # extra StripPackingConfig arguments (ablations), e.g.
    #                                                {"poly_simpl_tolerance": 0.0002, "early_termination": False}
    continue_from: "NestResult | None" = None      # earlier result of the same ratio and bundle_k: the engine keeps
    #                                                shrinking it (the stock build takes back its own solutions, it only
    #                                                cannot build one from placements)
    expl_frac: float | None = None                 # optional exploration share in (0, 1) when total budget >= 2 s


@dataclass
class NestResult:
    ratio: dict[str, int]
    mode: str
    length: float                  # mm, max x (left edge at x = 0)
    efficiency: float              # 0..1 = ratio_area / (length * W)
    placements: list[Placement]    # marker_id = 0; set_id 1..n_sets, one size per set, complete sets
    feasible: bool                 # length <= max_len (True when no max_len)
    time_s: float
    engine: str                    # "spyrrow-pypi-0.10.0" | "spyrrow-patched" | "shelf-fallback" | ...
    meta: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------------------------- engine detection

_SP: Any = None
_SP_LOCK = threading.Lock()


def _load_spyrrow() -> Any:
    """Import spyrrow once; FINALS_SPYRROW_DIR (read at the first call) goes first on sys.path."""
    global _SP
    with _SP_LOCK:
        if _SP is None:
            import os
            d = os.environ.get("FINALS_SPYRROW_DIR", "").strip()
            if d and os.path.isdir(d):
                if d in sys.path:
                    sys.path.remove(d)
                sys.path.insert(0, d)
            try:
                import spyrrow
            except Exception as exc:  # pragma: no cover - depends on the install
                raise NestError(f"spyrrow is not importable: {exc!r}") from exc
            _SP = spyrrow
    return _SP


def engine_info() -> dict[str, Any]:
    """{"module": path, "version": str, "patched": bool, "set_tuning": bool, "pin_first_n": bool, "available": bool}."""
    try:
        sp = _load_spyrrow()
    except NestError as exc:
        return {"module": None, "version": None, "patched": False, "set_tuning": False, "pin_first_n": False,
                "available": False, "error": str(exc)}
    try:
        from importlib.metadata import version
        ver = version("spyrrow")
    except Exception:
        ver = str(getattr(sp, "__version__", "unknown"))
    set_tuning = hasattr(sp, "set_tuning")
    sig = getattr(sp.StripPackingInstance.solve, "__text_signature__", None) or ""
    return {"module": getattr(sp, "__file__", None), "version": ver, "patched": bool(set_tuning),
            "set_tuning": bool(set_tuning), "pin_first_n": "overrides" in sig, "available": True}


def _engine_tag() -> str:
    info = engine_info()
    return "spyrrow-patched" if info["patched"] else f"spyrrow-pypi-{info['version']}"


# --------------------------------------------------------------------------------------------------- item model

@dataclass
class _Spec:
    """One spyrrow item: copies of one piece in one orientation group, serving a list of set indices."""

    item_id: str
    size: str
    piece_id: str
    angles: list[int]          # allowed orientations
    demand: int
    sets: list[int]            # global set ids (1-based) served by this item; demand = len(sets) * quantity


def _angle_rule(custom: Mapping[str, int] | None, size: str, piece_id: str) -> int | None:
    """Same lookup as the checker: "size:piece_id" first, then "piece_id"."""
    if not custom:
        return None
    for k in (f"{size}:{piece_id}", piece_id):
        if k in custom:
            a = int(custom[k])
            if a not in (0, 180):
                raise ValueError(f"custom angle for {k!r} must be 0 or 180, got {a}")
            return a
    return None


def _clean_ratio(instance: Instance, ratio: Mapping[str, int]) -> dict[str, int]:
    out = {s: int(c) for s, c in ratio.items() if int(c) > 0}
    if not out:
        raise NestError("empty ratio")
    for s in out:
        if not instance.pieces_of(s):
            raise NestError(f"size {s!r} has no pieces in instance {instance.name!r}")
    return dict(sorted(out.items(), key=lambda t: size_sort_key(t[0])))


def build_specs(instance: Instance, ratio: Mapping[str, int], mode: str,
                custom: Mapping[str, int] | None = None, bundle_k: Mapping[str, int] | None = None) -> list[_Spec]:
    """The spyrrow items of one marker (pure; see module docstring)."""
    ratio = {s: int(c) for s, c in ratio.items() if int(c) > 0}
    specs: list[_Spec] = []
    base = 0
    kk = (bundle_split.normalize_k(ratio, bundle_k)
          if mode == "bundle_one_way" or (mode == "free_180" and bundle_k is not None and not custom) else None)
    for size in sorted(ratio, key=size_sort_key):
        c = ratio[size]
        all_sets = list(range(base + 1, base + c + 1))
        for p in instance.pieces_of(size):
            iid = f"{size}:{p.id}"
            if mode == "one_way":
                specs.append(_Spec(iid, size, p.id, [0], c * p.quantity, all_sets))
            elif mode == "free_180" and kk is not None:         # same items as the bundle split, but free to turn:
                k0 = kk[size]                                      # a bundle layout can be continued without its rule
                for name, n, sets in (("0", k0, all_sets[:k0]), ("180", c - k0, all_sets[k0:])):
                    if n > 0:
                        specs.append(_Spec(f"{iid}#s@{name}", size, p.id, [0, 180], n * p.quantity, sets))
            elif mode == "free_180":
                a = _angle_rule(custom, size, p.id)
                specs.append(_Spec(iid, size, p.id, [0, 180] if a is None else [a], c * p.quantity, all_sets))
            elif mode == "bundle_one_way":
                k0 = kk[size]
                if k0 > 0:
                    specs.append(_Spec(f"{iid}#s@0", size, p.id, [0], k0 * p.quantity, all_sets[:k0]))
                if c - k0 > 0:
                    specs.append(_Spec(f"{iid}#s@180", size, p.id, [180], (c - k0) * p.quantity, all_sets[k0:]))
            else:
                raise ValueError(f"unknown mode {mode!r}")
        base += c
    return specs


def _rotation_to_angle(rot: float) -> int:
    r = float(rot) % 360.0
    if min(r, 360.0 - r) < 1e-6:
        return 0
    if abs(r - 180.0) < 1e-6:
        return 180
    raise NestError(f"spyrrow returned a rotation of {rot} degrees (only 0 / 180 are allowed)")


def assign_sets(instance: Instance, specs: list[_Spec], placed: Mapping[str, list[tuple[float, float, int]]],
                y_shift: float) -> list[Placement]:
    """Map spyrrow copies (item id -> [(tx, ty, angle)]) to complete sets: copy i of an item goes to its set
    i mod n_sets (copies sorted by x, then y), so each set gets `quantity` copies of every piece."""
    out: list[Placement] = []
    left = {k: list(v) for k, v in placed.items()}
    for sp in specs:
        copies = sorted(left.pop(sp.item_id, []), key=lambda t: (t[0], t[1]))
        if len(copies) != sp.demand:
            raise NestError(f"item {sp.item_id}: spyrrow placed {len(copies)} copies, demand {sp.demand}")
        piece = instance.piece(sp.size, sp.piece_id)
        for i, (tx, ty, ang) in enumerate(copies):
            if ang not in sp.angles:
                raise NestError(f"item {sp.item_id}: angle {ang} not in {sp.angles}")
            out.append(make_placement(piece, ang, tx, ty + y_shift, marker_id=0, set_id=sp.sets[i % len(sp.sets)]))
    if left:
        raise NestError(f"spyrrow returned unknown items: {sorted(left)[:5]}")
    pidx = {(p.size, p.id): i for i, p in enumerate(instance.pieces)}
    out.sort(key=lambda p: (p.set_id, pidx[(p.size, p.piece_id)], p.tx, p.ty))
    return out


# -------------------------------------------------------------------------------------------------- self check

def check_marker_strict(instance: Instance, ratio: Mapping[str, int], mode: str, placements: list[Placement],
                        custom: Mapping[str, int] | None = None) -> list[str]:
    """Strict-checker messages for one marker alone (instance copy with order = ratio, 1 ply); [] = valid."""
    inst = replace(instance, order={s: int(c) for s, c in ratio.items() if int(c) > 0})
    pls = [replace(p, marker_id=1) for p in placements]
    doc = Solution([Marker(1, dict(ratio), [1], pls)]).to_output_json()
    rep = check_solution(inst, doc, mode, custom_piece_angles=custom if mode == "free_180" else None, strict=True)
    return [f"{v.code}: {v.message}" for v in rep.violations]


# --------------------------------------------------------------------------------------------------- warm start

def _warm_solution(sp: Any, specs: list[_Spec], warm: list[Placement], y_shift: float, sep: float):
    """Build a spyrrow initial solution from placements; None (with a reason) if unsupported or inconsistent."""
    by_key: dict[tuple[str, str, int], str] = {}
    for s in specs:
        for a in s.angles:
            by_key[(s.size, s.piece_id, a)] = s.item_id
    count: dict[str, int] = defaultdict(int)
    items = []
    x_off = 2.0 * sep + 0.01
    wmax = 0.0
    for w in warm:
        iid = by_key.get((w.size, w.piece_id, int(w.angle)))
        if iid is None:
            return None, f"placement {w.size}:{w.piece_id}@{w.angle} has no item"
        count[iid] += 1
        items.append((iid, w.tx + x_off, w.ty - y_shift, float(w.angle)))
        wmax = max(wmax, max(x for x, _ in w.vertices))
    for s in specs:
        if count.get(s.item_id, 0) != s.demand:
            return None, f"item {s.item_id}: warm start has {count.get(s.item_id, 0)} copies, demand {s.demand}"
    try:
        sol = sp.StripPackingSolution(wmax + x_off + 2.0 * sep + 0.01,
                                      [sp.PlacedItem(i, (x, y), a) for i, x, y, a in items])
    except Exception as exc:
        return None, f"StripPackingSolution not constructible in this build: {type(exc).__name__}"
    return sol, "used"


# ---------------------------------------------------------------------------------------------------- nesting

def _config_kwargs(req: NestRequest, sep: float) -> tuple[dict[str, Any], int]:
    """Build StripPackingConfig keyword arguments (pure) and effective integer time budget."""
    budget = max(1, int(round(req.time_s)))
    kw: dict[str, Any] = dict(min_items_separation=float(sep), total_computation_time=budget,
                              num_workers=max(1, int(req.workers)), seed=int(req.seed))
    if req.expl_frac is not None:
        ef = float(req.expl_frac)
        if not (0.0 < ef < 1.0):
            raise ValueError(f"expl_frac must be in (0, 1), got {req.expl_frac!r}")
        if budget >= 2:
            expl = max(1, min(budget - 1, int(round(ef * budget))))
            kw["total_computation_time"] = None
            kw["exploration_time"] = expl
            kw["compression_time"] = budget - expl
    if req.spyrrow_kwargs:
        kw.update(req.spyrrow_kwargs)
        if (("exploration_time" in req.spyrrow_kwargs or "compression_time" in req.spyrrow_kwargs)
                and "total_computation_time" not in req.spyrrow_kwargs):
            kw["total_computation_time"] = None
    return kw, budget


def _solve_once(sp: Any, instance: Instance, specs: list[_Spec], req: NestRequest, sep: float,
                custom_warm: bool = True) -> tuple[list[Placement], dict[str, Any]]:
    safety = Y_SAFETY_MM
    items = [sp.Item(s.item_id, [tuple(v) for v in instance.piece(s.size, s.piece_id).vertices], s.demand,
                     [float(a) for a in s.angles]) for s in specs]
    inst = sp.StripPackingInstance(f"{instance.name}:{ratio_str(req.ratio)}", float(instance.W) - 2.0 * safety, items)
    kw, budget = _config_kwargs(req, sep)
    cfg = sp.StripPackingConfig(**kw)
    meta: dict[str, Any] = {"spyrrow_budget_s": budget}
    if "exploration_time" in kw:
        meta["exploration_time"] = kw["exploration_time"]
        meta["compression_time"] = kw["compression_time"]
    init = req.continue_from.meta["solution"] if req.continue_from else None
    if init is None and req.warm_start and custom_warm:
        init, why = _warm_solution(sp, specs, req.warm_start, safety, sep)
        meta["warm_start"] = why
    t0 = time.perf_counter()
    try:
        sol = inst.solve(cfg, None, init) if init is not None else inst.solve(cfg)
    except BaseException as exc:  # pyo3 PanicException derives from BaseException
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        raise NestError(f"spyrrow failed: {type(exc).__name__}: {exc}") from exc
    meta["spyrrow_s"] = time.perf_counter() - t0
    meta["spyrrow_width"] = float(sol.width)
    meta["solution"] = sol
    meta["spyrrow_density"] = float(sol.density)
    placed: dict[str, list[tuple[float, float, int]]] = defaultdict(list)
    for pi in sol.placed_items:
        tx, ty = pi.translation
        placed[pi.id].append((float(tx), float(ty), _rotation_to_angle(pi.rotation)))
    pls = assign_sets(instance, specs, placed, safety)
    return normalize_left(pls), meta


def continue_sep_step(sep_mm: float) -> float:
    """Adaptive clearance step when continuing from `sep_mm`: finer step once clearance <= 0.012 mm."""
    return CONTINUE_SEP_FINE_STEP_MM if float(sep_mm) <= CONTINUE_SEP_FINE_THRESHOLD_MM + 1e-12 else CONTINUE_SEP_STEP_MM


def continue_seps(had: float) -> list[float]:
    """Candidate clearances to try when continuing a layout previously solved at `had` mm.

    Uses the adaptive primary step (`0.002` above `0.012 mm`, `0.0015` at/below `0.012 mm`) followed by progressive
    fallback steps (`had - 0.003`, `had - 0.005`, ...) so float32 round-trip refusals rarely waste a continuation.
    """
    had = float(had)
    step = continue_sep_step(had)
    if step < CONTINUE_SEP_STEP_MM:
        deltas = (CONTINUE_SEP_FINE_STEP_MM, 2.0 * CONTINUE_SEP_FINE_STEP_MM, 0.005)
    else:
        deltas = (CONTINUE_SEP_STEP_MM, 0.003, 0.005, 3.0 * CONTINUE_SEP_STEP_MM)
    out: list[float] = []
    for d in deltas:
        s = round(had - d, 9)
        if s >= CONTINUE_SEP_MIN_MM - 1e-12:
            s = max(CONTINUE_SEP_MIN_MM, s)
            if not out or abs(s - out[-1]) > 1e-12:
                out.append(s)
    if out and out[-1] > CONTINUE_SEP_MIN_MM + 1e-12 and had - 0.005 < CONTINUE_SEP_MIN_MM and had - CONTINUE_SEP_MIN_MM >= 0.003 - 1e-12:
        out.append(CONTINUE_SEP_MIN_MM)
    return out


def flip_180_placements(instance: Instance, placements: list[Placement], *, marker_id: int = 0) -> list[Placement]:
    """Rotate an entire strip layout 180 degrees around (L/2, W/2) and left-normalize.

    Exact rigid transformation (angle -> (angle + 180) % 360) that converts the frozen left wall x=0
    into the compressible right boundary x=L for Ping-Pong warm-start continuation.
    """
    if not placements:
        return []
    L0 = marker_length(placements)
    W = float(instance.W)
    flipped = [
        make_placement(
            instance.piece(p.size, p.piece_id),
            (int(p.angle) + 180) % 360,
            L0 - p.tx,
            W - p.ty,
            marker_id=marker_id,
            set_id=p.set_id,
            locked=p.locked,
        )
        for p in placements
    ]
    return normalize_left(flipped)


def continuable(result: NestResult) -> bool:
    """True when a layout can be continued (either via native `continue_from` solution or patched `warm_start`)."""
    if "sep_used" not in result.meta:
        return False
    has_native = "solution" in result.meta
    has_warm = bool(result.meta.get("warm_continuable")) and bool(result.placements)
    if not (has_native or has_warm):
        return False
    return bool(continue_seps(float(result.meta["sep_used"])))


def nest_marker(instance: Instance, req: NestRequest) -> NestResult:
    """Nest one marker. The returned placements must pass finals_core.checker in strict mode (as one marker)."""
    t_start = time.perf_counter()
    ratio = _clean_ratio(instance, req.ratio)
    mode = req.mode
    custom = req.custom_piece_angles if mode == "free_180" else None
    kk = bundle_split.normalize_k(ratio, req.bundle_k) if mode == "bundle_one_way" or req.bundle_k is not None else None
    specs = build_specs(instance, ratio, mode, custom, kk)
    sp = _load_spyrrow()
    tag = _engine_tag()
    seps = [float(req.sep_mm), max(float(req.sep_mm) * RETRY_SEP_FACTOR, RETRY_SEP_MIN_MM)]
    if req.continue_from:
        had = float(req.continue_from.meta["sep_used"])
        seps = continue_seps(had)
    problems: list[str] = []
    for attempt, sep in enumerate(seps):
        try:
            pls, meta = _solve_once(sp, instance, specs, req, sep)
        except NestError as exc:
            problems.append(f"attempt {attempt} (sep {sep}): {exc}")
            continue
        bad = check_marker_strict(instance, ratio, mode, pls, custom)
        if bad:
            problems.append(f"attempt {attempt} (sep {sep}): strict checker: {bad[:3]}")
            continue
        length = marker_length(pls)
        area = instance.ratio_area(ratio)
        meta.update({"sep_used": sep, "attempts": attempt + 1, "workers": req.workers, "seed": req.seed,
                     "n_pieces": len(pls), "n_sets": sum(ratio.values()), "requested_time_s": req.time_s,
                     "bundle_k": kk, "engine_info": engine_info()})
        return NestResult(ratio=ratio, mode=mode, length=length, efficiency=area / (length * instance.W),
                          placements=pls, feasible=req.max_len is None or length <= req.max_len,
                          time_s=time.perf_counter() - t_start, engine=tag, meta=meta)
    raise NestError(f"nest_marker failed for {instance.name} {ratio_str(ratio)} {mode}: " + " | ".join(problems))


# ------------------------------------------------------------------------------------------ bundle phase search

def nest_best_phase(instance: Instance, req: NestRequest, n: int = 3, time_each: float | None = None,
                    refine_time_s: float | None = None, cache: "NestCache | None" = None) -> NestResult:
    """bundle_one_way: nest the first `n` phase variants of the 0 / 180 split with short budgets (`time_each`,
    default req.time_s / n) and keep the shortest; optionally re-nest the winner with `refine_time_s`
    (a different seed, kept only if shorter). meta["phases"] lists (k, length) for every variant tried."""
    if req.mode != "bundle_one_way":
        raise ValueError("nest_best_phase is for bundle_one_way")
    ratio = _clean_ratio(instance, req.ratio)
    t_each = max(1.0, time_each if time_each is not None else req.time_s / max(1, n))
    best: NestResult | None = None
    tried: list[tuple[dict[str, int], float]] = []
    size_areas = {s: instance.kit_area(s) for s in ratio}
    for k in bundle_split.phase_variants(ratio, n, size_areas=size_areas):
        r = replace(req, bundle_k=k, time_s=t_each)
        res = cached_nest_marker(cache, instance, r) if cache is not None else nest_marker(instance, r)
        tried.append((k, res.length))
        if best is None or res.length < best.length:
            best = res
    assert best is not None
    if refine_time_s:
        r = replace(req, bundle_k=best.meta.get("bundle_k"), time_s=refine_time_s, seed=req.seed + 1)
        res = cached_nest_marker(cache, instance, r) if cache is not None else nest_marker(instance, r)
        if res.length < best.length:
            best = res
    best.meta = dict(best.meta, phases=tried)
    return best


# ------------------------------------------------------------------------------------------------------ cache

BUDGET_LADDER = (1, 2, 3, 4, 6, 8, 10, 12, 16, 20, 25, 30, 40, 50, 60, 80, 100, 120, 160, 200, 300, 400, 600)


def budget_bucket(time_s: float) -> int:
    """Largest ladder value <= time_s (1 for anything below 2 s)."""
    b = BUDGET_LADDER[0]
    for v in BUDGET_LADDER:
        if v <= time_s + 1e-9:
            b = v
    return b


def _angles_key(custom: Mapping[str, int] | None) -> tuple | None:
    return tuple(sorted((str(k), int(v)) for k, v in custom.items())) if custom else None


class NestCache:
    """Thread-safe cache shared by all strategies: key (ratio_key, mode, sep_mm, budget_bucket, angles, bundle_k).

    One cache serves one instance (the key has no instance name). get_best(ratio, mode, ...) returns the shortest
    result already computed for that ratio (any budget >= asked).
    """

    def __init__(self) -> None:
        self._d: dict[tuple, NestResult] = {}
        self._lock = threading.RLock()

    # key helpers -------------------------------------------------------------------------------------------
    @staticmethod
    def make_key(ratio: Mapping[str, int], mode: str, sep_mm: float = DEFAULT_SEP_MM, time_s: float = 1.0,
                 custom_piece_angles: Mapping[str, int] | None = None,
                 bundle_k: Mapping[str, int] | None = None) -> tuple:
        bk = None
        if mode == "bundle_one_way":
            bk = bundle_split.k_key(bundle_split.normalize_k(ratio, bundle_k))
        angles = _angles_key(custom_piece_angles) if mode == "free_180" else None
        return (ratio_key(ratio), mode, round(float(sep_mm), 6), budget_bucket(time_s), angles, bk)

    @staticmethod
    def key_for(req: NestRequest) -> tuple:
        return NestCache.make_key(req.ratio, req.mode, req.sep_mm, req.time_s, req.custom_piece_angles, req.bundle_k)

    # storage -----------------------------------------------------------------------------------------------
    def get(self, key: tuple) -> NestResult | None:
        with self._lock:
            return self._d.get(key)

    def put(self, key: tuple, result: NestResult) -> None:
        """Store `result`; an existing entry is replaced only by a shorter one."""
        with self._lock:
            old = self._d.get(key)
            if old is None or result.length < old.length:
                self._d[key] = result

    def get_best(self, ratio: Mapping[str, int], mode: str, **kw: Any) -> NestResult | None:
        """Shortest cached result for (ratio, mode). Keyword filters: sep_mm (default DEFAULT_SEP_MM, None = any),
        time_s (only budgets >= its bucket; default any), custom_piece_angles (must match; default none),
        bundle_k (must match when given; None = any split)."""
        sep_mm = kw.get("sep_mm", DEFAULT_SEP_MM)
        time_s = kw.get("time_s")
        angles = _angles_key(kw.get("custom_piece_angles")) if mode == "free_180" else None
        bk = None
        if mode == "bundle_one_way" and kw.get("bundle_k") is not None:
            bk = bundle_split.k_key(bundle_split.normalize_k(ratio, kw["bundle_k"]))
        rk = ratio_key(ratio)
        min_bucket = budget_bucket(time_s) if time_s is not None else 0
        best = None
        with self._lock:
            for (k_r, k_m, k_sep, k_bucket, k_ang, k_bk), res in self._d.items():
                if k_r != rk or k_m != mode or k_bucket < min_bucket or k_ang != angles:
                    continue
                if sep_mm is not None and abs(k_sep - round(float(sep_mm), 6)) > 1e-9:
                    continue
                if bk is not None and k_bk != bk:
                    continue
                if best is None or res.length < best.length:
                    best = res
        return best

    def __len__(self) -> int:
        with self._lock:
            return len(self._d)


def cached_nest_marker(cache: NestCache | None, instance: Instance, req: NestRequest) -> NestResult:
    """nest_marker through a cache: a cached result for the same key (or a longer budget) is returned as is."""
    if cache is None:
        return nest_marker(instance, req)
    hit = cache.get_best(req.ratio, req.mode, sep_mm=req.sep_mm, time_s=req.time_s,
                         custom_piece_angles=req.custom_piece_angles, bundle_k=req.bundle_k)
    if hit is not None:
        return hit
    res = nest_marker(instance, req)
    cache.put(NestCache.key_for(req), res)
    return res
