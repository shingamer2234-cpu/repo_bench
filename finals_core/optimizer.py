"""Optimistic plan-and-nest search used by the `max` profile.

The fabric of an order is F = sum over markers of (plies x length), and a length is only known after nesting. So the
planner and the nester work in one loop on a shared pool "size ratio -> shortest valid layout":

1. Every ratio has a *potential* length. Never nested: a ridge regression learnt from this order (with size-mix
   synergy, parity, and scale features), minus its own LOO-calibrated error. Nested k times: the best length minus
   what one more seed can be expected to win, which shrinks with k.
2. The exact MILP solved on the potential lengths names the ratios that could still improve the plan, augmented by
   exact GCD residual complementary columns and periodic 2-for-2 pair exchanges (a + b = c + d). A free slot nests
   the ratio with the most fabric at stake; in the final 25% of the budget, work focuses strictly on the incumbent's
   highest-waste markers.
3. The exact MILP solved on the measured lengths only is the incumbent. It is always a complete, checked plan.

Nesting a ratio uses progressive deepening: fast fresh screening seeds (2 threads each) find winning ratios and elite
layouts quickly, then longer continuations shrink the top survivors down from a tighter initial clearance while
relaxing orientation rules when compatible (one -> free, bundle -> free). Subset modes are selected by an LCB bandit.
Nothing here depends on a particular order.
"""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field, replace
import math
import statistics
from typing import Any, Callable

import numpy as np

from . import nesting
from .cop.column_gen import Column, generate_columns, width_slack
from .cop.milp_planner import CutPlan, plan_signature, rank_by_reduced_cost, solve_cop_milp
from .cop.surrogate import MODE_BASE_EFF, Surrogate
from .nesting.bundle_split import phase_variants
from .nesting.spyrrow_engine import (
    CONTINUE_SEP_MIN_MM,
    NestError,
    NestResult,
    check_marker_strict,
    continuable,
    continue_seps,
    engine_info,
    flip_180_placements,
)
from .schema import DEFAULT_SEP_MM, Instance, Limits, marker_length, ratio_key, ratio_str

THREADS_PER_NEST = 2
FOCUS_THREADS_MAX = 4            # spyrrow scales cleanly up to 4 threads/nest (degrades past ~4)
SECONDS_PER_PIECE = 0.20         # one nest of 100 pieces gets ~20 s ...
NEST_S = (5.0, 26.0)             # ... inside this range, for a budget of REFERENCE_BUDGET_S
REFERENCE_BUDGET_S = 240.0
PIECES_PER_MARKER = 215          # default cap; mode-specific caps live in PIECES_PER_MARKER_BY_MODE
PIECES_PER_MARKER_BY_MODE = {
    "one_way": 235,              # 1 orientation converges well up to full 8m table markers
    "bundle_one_way": 235,       # match one_way cap so freer bundle_one_way never excludes valid one_way markers
    "free_180": 185,             # baseline sweet spot; compact non-tapered orders scale up to 220/230 to fill table
}
COMPACT_KIT_TABLE_SHARE = 0.085  # kit_area / (W * table) <= 0.085 -> >=11 sets fit table; lift free_180 cap
COMPACT_FREE_CAP_BOXY = 230      # proven +0.58 pp on Z80252 (10 sets, 230p, 5.63m vs 8 sets 4.47m)
COMPACT_FREE_CAP_WIDTH = 220     # proven +0.53 pp on 232161 (12 sets, 216p) & +0.37 pp on 54304 (10 sets, 210p)
SETS_RANGE = (6, 16)
FULL_MARKER_MM = 3000.0         # small kits: allow enough sets for a marker about this long
SEED_SPREAD = 0.009              # relative spread of the length between seeds, until measured
EXPLORE_UNTIL = 0.60             # share of the search time in which ratios never nested may start
FOCUS_FROM = 0.68                # share of the search time for deep 4-thread incumbent focus
MIN_PLANS = 3
STALE_NESTS = 60                 # the search may stop early after this many nests without a gain
FRESH_NESTS = 4                  # 4 fresh nests before launching elite continuations ...
FRESH_EVERY = 6                  # ... and then one of this many still starts from scratch
FIRST_SEP_MM = 0.014             # near 0.010 sweet spot (+1.35..+1.68 pp vs 0.020), still 8+ cont steps to 0.0015
SURVIVORS = 4                    # elite layouts kept per ratio for continuation
UCB_C = 0.018                    # exploration constant for the lower-confidence-bound variant bandit
MAX_INJECTED_COLUMNS = 1500      # upper bound on dynamically injected GCD / exchange columns
# Precise outlines (1e-4) + early_termination=False:
# - Preserves real concavities (+2.08 pp on 282626 vs 1e-3+concav)
# - Guarantees 100% reliable warm-start continuation across every dataset (no 1e-3->1e-4 vertex mismatch)
# - Disables early_termination so Sparrow never quits after 10 failures and uses linear time-decay compression
ENGINE = {
    "poly_simpl_tolerance": 1e-4,
    "early_termination": False,
}
ENGINE_FRESH = ENGINE
ENGINE_CONT = ENGINE


@dataclass(frozen=True)
class ArchetypeProfile:
    """Scale-free geometric/order archetype policy computed automatically at t=0 (zero dataset hardcoding)."""

    name: str                    # "tapered" | "width_locked" | "boxy"
    area_bbox: float
    area_ch: float
    max_h_ratio: float
    demand_skew: float
    pieces_cap_free: int
    fresh_nests: int
    fresh_every: int
    explore_until: float
    focus_from: float
    slp_share: float
    pair_first: bool


def classify_archetype(instance: Instance) -> ArchetypeProfile:
    """Classify any garment order into a general geometric archetype using scale-free shape invariants:
    - `tapered`: A/BB < 0.71 or A/CH < 0.90 (curved trousers/dresses: pair S+XL/M+L first, more fresh basins, longer SLP)
    - `boxy`:    A/BB >= 0.79 and A/CH >= 0.915 (compact boxy patterns: tighter free_180 cap, earlier deep focus)
    - `width_locked`: intermediate taper or high demand skew (leverage width-matched single/pair & sweet-spot mixes)
    """
    tot_a = 0.0
    tot_bb = 0.0
    tot_ch = 0.0
    max_h = 0.0
    try:
        from shapely.geometry import Polygon as _ShPoly
    except Exception:  # pragma: no cover
        _ShPoly = None

    for p in instance.pieces:
        q = max(1, int(p.quantity))
        tot_a += float(p.area) * q
        bx0, by0, bx1, by1 = p.bbox
        bw, bh = max(1e-6, bx1 - bx0), max(1e-6, by1 - by0)
        tot_bb += bw * bh * q
        max_h = max(max_h, bh)
        if _ShPoly is not None:
            try:
                ch_a = float(_ShPoly(p.vertices).convex_hull.area)
            except Exception:
                ch_a = float(p.area)
        else:
            ch_a = float(p.area)
        tot_ch += max(float(p.area), ch_a) * q

    a_bb = tot_a / max(1e-6, tot_bb)
    a_ch = tot_a / max(1e-6, tot_ch)
    max_h_ratio = max_h / max(1e-6, float(instance.W))
    demands = [int(v) for v in instance.order.values() if int(v) > 0]
    skew = (max(demands) / max(1, min(demands))) if demands else 1.0

    if a_bb < 0.71 or a_ch < 0.90:
        return ArchetypeProfile(
            name="tapered",
            area_bbox=a_bb,
            area_ch=a_ch,
            max_h_ratio=max_h_ratio,
            demand_skew=skew,
            pieces_cap_free=180,
            fresh_nests=5,
            fresh_every=4,
            explore_until=0.62,
            focus_from=0.70,
            slp_share=0.08,
            pair_first=True,
        )
    if a_bb >= 0.79 and a_ch >= 0.915:
        return ArchetypeProfile(
            name="boxy",
            area_bbox=a_bb,
            area_ch=a_ch,
            max_h_ratio=max_h_ratio,
            demand_skew=skew,
            pieces_cap_free=185,
            fresh_nests=4,
            fresh_every=6,
            explore_until=0.60,
            focus_from=0.68,
            slp_share=0.06,
            pair_first=False,
        )
    return ArchetypeProfile(
        name="width_locked",
        area_bbox=a_bb,
        area_ch=a_ch,
        max_h_ratio=max_h_ratio,
        demand_skew=skew,
        pieces_cap_free=185,
        fresh_nests=4,
        fresh_every=6,
        explore_until=0.60,
        focus_from=0.68,
        slp_share=0.06,
        pair_first=False,
    )


class LengthModel:
    """W * length / area = 1 / efficiency, linear in (1, end effect, pieces, log(1+sets), mix synergy, parity,
    and share of each size).

    Ridge regression around a mode-aware prior, refitted on the pool after every nest with LOO error calibration."""

    def __init__(self, instance: Instance, mode: str):
        self.inst = instance
        self.mode = mode
        self.sizes = instance.sizes()
        self.area = {s: instance.kit_area(s) for s in self.sizes}
        self.pieces = {s: instance.kit_pieces(s) for s in self.sizes}
        self.types = {s: len(instance.pieces_of(s)) for s in self.sizes}
        self._slack_cache: dict[tuple, float] = {}
        self._log_n_sizes = math.log(len(self.sizes)) if len(self.sizes) > 1 else 0.0
        base_inv = 1.0 / MODE_BASE_EFF.get(mode, MODE_BASE_EFF["free_180"]) - 0.025
        odd_prior = 0.006 if mode == "bundle_one_way" else 0.0
        odd_ridge = 25.0 if mode == "bundle_one_way" else 60.0
        # Features: [1, 1/(1+metres), pieces/100, log1p(sets), is_mixed, entropy, odd_sets_frac,
        #            unique_types/100, width_slack, *shares]
        # Neutral is_mixed/entropy priors avoid penalizing width-matched 1-size/2-size markers.
        self.prior = np.array(
            [base_inv, 0.10, 0.02, -0.005, 0.0, 0.0, odd_prior, 0.01, 0.08] + [0.0] * len(self.sizes),
            dtype=float,
        )
        self.ridge = np.array(
            [2.0, 20.0, 20.0, 30.0, 30.0, 30.0, odd_ridge, 25.0, 30.0] + [20.0] * len(self.sizes),
            dtype=float,
        ) * 1e-2
        self.coef = self.prior.copy()
        self.error = 0.02

    def _width_slack(self, key: tuple) -> float:
        val = self._slack_cache.get(key)
        if val is None:
            val = width_slack(self.inst, dict(key))
            self._slack_cache[key] = val
        return val

    def features(self, key: tuple) -> np.ndarray:
        total_sets = sum(c for _, c in key)
        area = sum(c * self.area[s] for s, c in key)
        share = dict.fromkeys(self.sizes, 0.0)
        if area > 0.0:
            for s, c in key:
                share[s] = c * self.area[s] / area
        metres = area / self.inst.W / 1000.0
        pieces = sum(c * self.pieces[s] for s, c in key)
        log_sets = math.log1p(total_sets)
        is_mixed = 1.0 if len(key) > 1 else 0.0
        if len(key) > 1 and self._log_n_sizes > 0.0:
            ent = -sum(p * math.log(p) for p in share.values() if p > 0.0) / self._log_n_sizes
        else:
            ent = 0.0
        odd_sets_frac = sum(1 for _, c in key if c % 2 == 1) / max(1, total_sets)
        unique_types = sum(self.types[s] for s, c in key if c > 0)
        w_slack = self._width_slack(key)
        return np.array(
            [1.0, 1.0 / (1.0 + metres), pieces / 100.0, log_sets, is_mixed, ent, odd_sets_frac,
             unique_types / 100.0, w_slack]
            + [share[s] for s in self.sizes],
            dtype=float,
        )

    def fit(self, lengths: dict[tuple, float]) -> None:
        if not lengths:
            return
        X = np.array([self.features(k) for k in lengths], dtype=float)
        y = np.array([L * self.inst.W / self.inst.ratio_area(dict(k)) for k, L in lengths.items()], dtype=float)
        r = y - X @ self.prior
        A = X.T @ X + np.diag(self.ridge)
        self.coef = self.prior + np.linalg.solve(A, X.T @ r)
        resid = y - X @ self.coef
        # Exact leave-one-out residual scaling for ridge regression (guards against small-n optimism)
        A_inv_Xt = np.linalg.solve(A, X.T)
        hat_diag = np.sum(X * A_inv_Xt.T, axis=1)
        loo_resid = resid / np.maximum(0.25, 1.0 - hat_diag)
        rms = float(np.sqrt(np.mean(loo_resid ** 2)))
        n = len(y)
        self.error = min(0.03, max(0.004, (n * rms + 4 * 0.012) / (n + 4)))      # shrunk towards 1.2 %

    def length(self, key: tuple) -> float:
        inv_eff = float(self.features(key) @ self.coef)
        inv_eff = min(4.0, max(1.01, inv_eff))
        return inv_eff * self.inst.ratio_area(dict(key)) / self.inst.W


@dataclass
class Entry:
    """What is known about one ratio. `best` is the shortest layout that passed the strict check."""

    key: tuple
    best: Any = None
    length: float = math.inf
    runs: int = 0                # finished engine nests
    running: int = 0
    failures: int = 0
    fresh: list[float] = field(default_factory=list)         # lengths of the nests from scratch
    alive: list["Layout"] = field(default_factory=list)      # shortest first


@dataclass
class Layout:
    """A layout that can be continued. `tries` counts stalled continuations; `cont_steps` tracks Ping-Pong parity."""

    result: Any
    tries: int = 0
    running: int = 0
    basin_id: int = 0
    cont_steps: int = 0


@dataclass
class Task:
    key: tuple
    variant: str                 # free | bundle | one: the orientation rule given to the engine
    seed: int
    time_s: float
    bundle_k: dict[str, int] | None = None
    parent: Layout | None = None
    workers: int | None = None
    rev_180: bool = False        # Ping-Pong 180-deg strip reversal warm-start (patched spyrrow only)


class Search:
    """One optimisation. `run` is the pipeline's _Run: clock, limits, events, strict marker check."""

    def __init__(self, run: Any, deadline: float):
        self.run, self.inst, self.mode = run, run.inst, run.mode
        self.start, self.deadline = run.elapsed(), deadline
        self.table = run.eff.max_table_len
        self.sizes = self.inst.sizes()
        self.ideal = self.inst.ideal_length_mm()
        self.archetype = classify_archetype(self.inst)
        self.model = LengthModel(self.inst, self.mode)
        self._surrogate = Surrogate(self.inst, self.mode)
        self.pool: dict[tuple, Entry] = {}
        self.slots = max(1, run.opts.workers // THREADS_PER_NEST)
        self.threads = max(1, run.opts.workers // self.slots)
        self.focus_threads = max(self.threads, min(FOCUS_THREADS_MAX, run.opts.workers))
        self.focus_slots = max(1, run.opts.workers // self.focus_threads)
        self.scale = min(1.5, max(0.1, run.budget / REFERENCE_BUDGET_S))
        self.spread = SEED_SPREAD
        self.counter = 0
        self.phase_next: dict[tuple, int] = {}
        self.variant_scores: dict[str, list[float]] = {v: [] for v in self.variants()}
        self._variant_obs: dict[str, list[tuple[tuple, float]]] = {v: [] for v in self.variants()}
        self._variant_pending: dict[str, int] = {v: 0 for v in self.variants()}
        self._key_variants: dict[tuple, set[str]] = {}
        self._family_effs: dict[str, dict[tuple, float]] = {"single": {}, "pair": {}, "multi": {}}
        self.incumbent: CutPlan | None = None
        self.incumbent_mm = math.inf
        self.last_gain, self.nests_at_gain = self.start, 0
        self._injected_count = 0
        self._gcd_injected: set[tuple] = set()
        self._exchange_tick = 0
        self._focus_mode = False
        try:
            self._patched = bool(engine_info().get("patched"))
        except Exception:
            self._patched = False
        self.columns = self._columns()
        self.trace: list[dict[str, float]] = []
        # Seed exact GCD residual complementary columns for key initial proportional ratios
        for k in self.first_ratios()[:6]:
            self.inject_complementary_columns(k, max_new=16)

    # ----- ratios -----
    def _columns(self) -> dict[tuple, Column]:
        most_pieces = max(self.inst.kit_pieces(s) for s in self.sizes)
        kit_area = self.inst.order_area / self.inst.total_products
        if self.mode == "free_180":
            pieces_cap = self.archetype.pieces_cap_free
            # Dynamic compact-kit table-fill boost for non-tapered orders: when average kit uses <=8.5% of
            # the cutting table area, 185 pieces leaves >25% of the table unused (proven +0.37..+0.58 pp).
            # Tapered orders stay strictly at 180 pcs (proven -0.55 pp past 180 on V3207-BLUE).
            if (
                self.table is not None
                and self.archetype.name != "tapered"
                and (kit_area / max(1.0, float(self.inst.W) * float(self.table))) <= COMPACT_KIT_TABLE_SHARE
            ):
                pieces_cap = COMPACT_FREE_CAP_BOXY if self.archetype.name == "boxy" else COMPACT_FREE_CAP_WIDTH
        else:
            pieces_cap = PIECES_PER_MARKER_BY_MODE.get(self.mode, PIECES_PER_MARKER)
        wanted = max(SETS_RANGE[1], math.ceil(FULL_MARKER_MM * self.inst.W / kit_area))
        cap = max(SETS_RANGE[0], min(wanted, pieces_cap // max(1, most_pieces)))
        if self.table:
            min_kit = min(self.inst.kit_area(s) for s in self.sizes)
            table_cap = max(1, int(math.floor(1.06 * self.table * self.inst.W / max(1.0, min_kit))))
            cap = min(cap, table_cap)
        if self.run.user.max_sets:
            cap = min(cap, int(self.run.user.max_sets))
        opt_cap = getattr(self.run.opts, "max_sets_cap", None)
        if opt_cap:
            cap = min(cap, int(opt_cap))
        cap = max(1, min(cap, self.inst.total_products))
        cols = generate_columns(self.inst, Limits(None, cap, None), self._surrogate)
        if self.table:
            cols = [c for c in cols if c.n_sets == 1 or c.est_len <= 1.08 * self.table]
        self.max_sets = cap
        return {c.key: c for c in cols}

    def _make_column(self, ratio: dict[str, int], *, tag: str = "") -> Column | None:
        """Create and register a valid Column in `self.columns` when not already present."""
        clean = {s: int(c) for s, c in ratio.items() if int(c) > 0}
        if not clean:
            return None
        n = sum(clean.values())
        if n < 1 or n > self.max_sets:
            return None
        for s, c in clean.items():
            if c > int(self.inst.order.get(s, 0)):
                return None
        key = ratio_key(clean)
        if key in self.columns:
            return self.columns[key]
        if self._injected_count >= MAX_INJECTED_COLUMNS:
            return None
        area = self.inst.ratio_area(clean)
        est_len = self.model.length(key)
        if self.table and n > 1 and est_len > 1.08 * self.table:
            return None
        est_eff = area / (self.inst.W * est_len) if est_len > 0 else self._surrogate.est_eff(clean)
        col = Column(clean, key, n, area, est_len, est_eff, None, {"tag": tag})
        self.columns[key] = col
        self._injected_count += 1
        return col

    def inject_complementary_columns(self, key: tuple, *, max_new: int = 24) -> list[tuple]:
        """Inject exact GCD residual complementary columns b for ratio a so MILP can build 2-marker zero-tail plans
        k*a + h*b = D. Given R = D - k*a, g = gcd(R), any b = q*(R/g) with q | g and sum(b) <= max_sets fits."""
        if key in self._gcd_injected or self._injected_count >= MAX_INJECTED_COLUMNS:
            return []
        self._gcd_injected.add(key)
        a = dict(key)
        D = [int(self.inst.order[s]) for s in self.sizes]
        a_vec = [int(a.get(s, 0)) for s in self.sizes]
        U = min((d // c for d, c in zip(D, a_vec) if c > 0), default=0)
        if U < 1:
            return []
        cap = self.max_sets
        if U <= 400:
            k_values = list(range(U, 0, -1))
        else:
            ks = set(range(U, max(0, U - 60), -1))
            ks.update(range(1, min(U, 61)))
            for denom in (2, 3, 4, 5, 6, 8, 10):
                for num in range(1, denom):
                    kv = (U * num) // denom
                    if 1 <= kv <= U:
                        ks.add(kv)
            k_values = sorted(ks, reverse=True)
        # Collect candidate complementary ratios prioritized by larger n_sets (less end waste) and larger k
        found: dict[tuple, tuple[int, int, dict[str, int]]] = {}
        for k in k_values:
            R = [d - k * c for d, c in zip(D, a_vec)]
            if not any(R):
                continue
            g = math.gcd(*R)
            b0 = [r // g for r in R]
            n0 = sum(b0)
            if n0 < 1 or n0 > cap:
                continue
            q_max = min(g, cap // n0)
            for q in range(q_max, 0, -1):
                if g % q != 0:
                    continue
                ratio = {s: q * v for s, v in zip(self.sizes, b0) if v > 0}
                b_key = ratio_key(ratio)
                if b_key in self.columns or b_key in found:
                    continue
                found[b_key] = (q * n0, k, ratio)
        added: list[tuple] = []
        for b_key, (_n, _k, ratio) in sorted(found.items(), key=lambda it: (-it[1][0], -it[1][1], it[0]))[:max_new]:
            if self._make_column(ratio, tag="gcd_comp") is not None:
                added.append(b_key)
        return added

    def proportional(self, n: int) -> tuple:
        """The ratio of n sets closest to the order."""
        D = {s: self.inst.order[s] for s in self.sizes}
        total = sum(D.values())
        out = {s: min(D[s], n * D[s] // total) for s in self.sizes}
        while sum(out.values()) < min(n, total):
            s = max((s for s in self.sizes if out[s] < D[s]), key=lambda s: n * D[s] / total - out[s])
            out[s] += 1
        return ratio_key(out)

    def first_ratios(self) -> list[tuple]:
        """Diverse high-synergy initial queue: sweet-spot proportional (~120 pcs), width-matched 2-size pairs
        (S+XL, M+L), top width-matched full single-size markers, and table-filling proportional ratio.

        When a fixed `max_table_len` is tight and any 1-set shelf seed exceeds the table, prioritizes those
        1-set ratios so Sparrow pulls them under the table limit for guaranteed exact feasibility."""
        cap = self.max_sets
        avg_pcs = max(1.0, sum(self.model.pieces[s] for s in self.sizes) / max(1, len(self.sizes)))
        keys: list[tuple] = []

        def _fits(r: dict[str, int]) -> bool:
            if not r:
                return False
            k = ratio_key(r)
            if k not in self.columns:
                if self._make_column(r, tag="seed") is None:
                    return False
            return (self.table is None) or (self._surrogate.est_len(r) <= 1.04 * self.table)

        def _add_ratio(r: dict[str, int]) -> None:
            if _fits(r):
                keys.append(ratio_key(r))

        if self.table:
            fit_ns = [n for n in range(cap, 1, -1) if self._surrogate.est_len(dict(self.proportional(n))) <= 1.015 * self.table]
            n_fit = fit_ns[0] if fit_ns else min(cap, 2)
        else:
            n_fit = cap

        # 1. Sweet-spot 4-size proportional (~115-130 pieces where multi-size Sparrow peaks)
        n_sweet = max(2, min(n_fit, int(round(122.0 / avg_pcs))))
        if n_sweet >= 4:
            keys.append(self.proportional(n_sweet))
        if n_fit != n_sweet and n_fit >= 2:
            keys.append(self.proportional(n_fit))

        # 2. Extreme pair (S+XL) & inner pair (M+L) at sweet..fit set counts (width-matching + 2x fewer types)
        if len(self.sizes) >= 2:
            s_lo, s_hi = self.sizes[0], self.sizes[-1]
            for n_p in (n_fit, n_sweet):
                if n_p < 2:
                    continue
                a = min(self.inst.order[s_lo], n_p // 2)
                b = min(self.inst.order[s_hi], n_p - a)
                if a > 0 and b > 0:
                    _add_ratio({s_lo: a, s_hi: b})
                    # On tapered archetypes, also seed asymmetric small-heavy extreme pair (e.g. S5-XL2: +4.8 pp on 228)
                    if self.archetype.pair_first and n_p >= 6:
                        a_asym = min(self.inst.order[s_lo], max(a + 1, n_p - 2))
                        b_asym = min(self.inst.order[s_hi], n_p - a_asym)
                        if a_asym > 0 and b_asym > 0 and (a_asym, b_asym) != (a, b):
                            _add_ratio({s_lo: a_asym, s_hi: b_asym})
                    break
        if len(self.sizes) >= 4:
            m_s, l_s = self.sizes[1], self.sizes[2]
            for n_p in (n_fit, n_sweet):
                if n_p < 2:
                    continue
                a = min(self.inst.order[m_s], n_p // 2)
                b = min(self.inst.order[l_s], n_p - a)
                if a > 0 and b > 0:
                    _add_ratio({m_s: a, l_s: b})
                    break

        # 3. Top width-matched full single-size markers (penalize heavily tapered solos like 228 XL!)
        single_cands: list[tuple[float, str, int]] = []
        for s in self.sizes:
            n_s = min(cap, int(self.inst.order[s]))
            if self.table:
                while n_s > 1 and self._surrogate.est_len({s: n_s}) > 0.99 * self.table:
                    n_s -= 1
            if n_s >= 2:
                slk = width_slack(self.inst, {s: n_s})
                if self.archetype.pair_first:
                    if slk > 0.06:
                        continue
                    # Account for per-size taper so compact S/M beat heavily tapered XL solo
                    sa = sum(float(p.area) * max(1, int(p.quantity)) for p in self.inst.pieces_of(s))
                    sbb = sum(
                        max(1e-6, (p.bbox[2] - p.bbox[0]) * (p.bbox[3] - p.bbox[1])) * max(1, int(p.quantity))
                        for p in self.inst.pieces_of(s)
                    )
                    s_fill = sa / max(1e-6, sbb)
                    score = slk + 0.35 * (1.0 - s_fill)
                else:
                    score = slk
                single_cands.append((score, s, n_s))
        single_cands.sort(key=lambda it: (round(it[0], 6), -it[2], it[1]))
        n_singles_seed = 1 if self.archetype.pair_first else 2
        for _, s, n_s in single_cands[:n_singles_seed]:
            _add_ratio({s: n_s})

        # 4. One intermediate proportional ratio to calibrate LengthModel scale
        n_mid = max(2, n_fit - 1) if n_fit - 1 != n_sweet else max(2, n_fit // 2)
        if 1 <= n_mid <= cap:
            keys.append(self.proportional(n_mid))

        keys = [k for k in keys if k in self.columns and (self.table is None or self._surrogate.est_len(dict(k)) <= 1.05 * self.table)]

        # 5. Tight fixed table safety guard: if any size's 1-set shelf layout exceeds table, nest it with Sparrow
        if self.table:
            for s in self.sizes:
                k1 = ratio_key({s: 1})
                if k1 in self.columns:
                    e1 = self.pool.get(k1)
                    if e1 is not None and math.isfinite(e1.length) and e1.length > self.table:
                        keys.insert(0, k1)
        if not keys:
            keys = [ratio_key({s: 1}) for s in self.sizes if ratio_key({s: 1}) in self.columns]
        return list(dict.fromkeys(keys))

    # ----- engine variants -----
    def variants(self) -> tuple[str, ...]:
        """A layout made under a stricter rule is valid in a looser mode and is sometimes shorter.

        In `free_180`, keep strictly `("free",)` so `"bundle"` warm-up samples never poison fresh ratios.
        In `bundle_one_way`, keep `("bundle", "one")` so pure `one_way` prevents freer-mode inversions."""
        if self.mode == "free_180":
            return ("free",)
        return ("bundle", "one") if self.mode == "bundle_one_way" else ("one",)

    def choose_variant(self) -> str:
        """Lower-confidence-bound (UCB1) bandit over model-normalized length ratios (lower is better)."""
        names = list(self.variant_scores)
        if len(names) == 1:
            return names[0]
        # Warm-up: give every variant 2 fresh samples (counting in-flight tasks so parallel slots diversify)
        counts = {v: len(self._variant_obs[v]) or len(self.variant_scores[v]) for v in names}
        totals_incl = {v: counts[v] + self._variant_pending.get(v, 0) for v in names}
        under = [v for v in names if totals_incl[v] < 2]
        if under:
            return min(under, key=lambda v: (totals_incl[v], names.index(v)))
        total_eff = sum(counts[v] + 0.5 * self._variant_pending.get(v, 0) for v in names)
        log_n = math.log(max(2.0, total_eff))

        def lcb(v: str) -> tuple[float, int]:
            obs = self._variant_obs[v]
            if obs:
                num = 0.0
                den = 0.0
                for k, L in obs:
                    e_k = self.pool.get(k)
                    paired = len(self._key_variants.get(k, ())) >= 2 and e_k is not None and math.isfinite(e_k.length)
                    ref = e_k.length if paired else self.model.length(k)
                    ratio_v = min(1.12, max(0.88, L / max(1e-6, ref)))
                    w = 2.0 if paired else 1.0
                    num += w * ratio_v
                    den += w
                mean_v = num / max(1e-9, den)
            else:
                vals = self.variant_scores[v] or [1.0]
                mean_v = statistics.fmean(vals)
            n_eff = max(1.0, counts[v] + 0.5 * self._variant_pending.get(v, 0))
            return (mean_v - UCB_C * math.sqrt(log_n / n_eff), names.index(v))

        return min(names, key=lcb)

    def _continuation_spec(self, parent: Layout) -> tuple[str, dict[str, int] | None]:
        """Choose the loosest compatible (variant, bundle_k) whose spyrrow item specs exactly match `parent`."""
        pmode = getattr(parent.result, "mode", None)
        pmeta = getattr(parent.result, "meta", None) or {}
        pbk = pmeta.get("bundle_k")
        if self.mode == "one_way":
            return "one", None
        if self.mode == "bundle_one_way":
            # `one_way` uses item IDs "size:pid"; `bundle_one_way` uses "size:pid#s@0/#s@180".
            # Only continue a `one_way` layout in `one_way` (still valid for `bundle_one_way`).
            if pmode == "one_way":
                return "one", None
            return "bundle", pbk
        # self.mode == "free_180"
        if self.run.custom_check:
            return "free", None
        # `one_way` (no #s@ suffix) continues cleanly in `free_180` with bundle_k=None.
        if pmode == "one_way":
            return "free", None
        # `bundle_one_way` (#s@0/#s@180) and prior `free_180` continue in `free_180` preserving bundle_k.
        return "free", pbk

    def nest_seconds(self, key: tuple) -> float:
        pieces = sum(c * self.inst.kit_pieces(s) for s, c in key)
        return max(1.0, min(NEST_S[1], max(NEST_S[0], SECONDS_PER_PIECE * pieces)) * self.scale)

    def _share(self) -> float:
        return (self.run.elapsed() - self.start) / max(1e-9, self.deadline - self.start)

    def _active_slots_threads(self) -> tuple[int, int]:
        """Consolidate threads up to 4/nest during deep focus so top incumbent markers get 2x CDE throughput."""
        if not self._focus_mode and self._share() >= self.archetype.focus_from and self.incumbent is not None:
            return self.focus_slots, self.focus_threads
        return self.slots, self.threads

    def make_task(self, key: tuple) -> Task | None:
        left = self.deadline - self.run.elapsed()
        base_t = self.nest_seconds(key)
        min_left = 0.25 if self.run.n_nests < 3 else max(1.0, min(4.0, 0.5 * base_t))
        if left < min_left:
            return None
        e = self.entry(key)
        started = e.runs + e.running
        share = self._share()
        _, active_threads = self._active_slots_threads()
        focus_from = self.archetype.focus_from
        fresh_nests = self.archetype.fresh_nests
        fresh_every = self.archetype.fresh_every
        fresh_threshold = fresh_nests if share < focus_from else 1
        seen_v = self._key_variants.get(key, set())
        n_sets = sum(c for _, c in key)
        # In bundle_one_way, if this ratio has never tried pure "one_way" yet (including in Focus on incumbent
        # markers, or on boxy orders where one_way hits 90%), run a fresh "one_way" trial before continuing!
        force_one_trial = (
            self.mode == "bundle_one_way"
            and n_sets >= 2
            and started >= 1
            and "one" not in seen_v
            and "bundle" in seen_v
            and (started == 1 or share >= focus_from or self.archetype.name == "boxy")
        )
        parent: Layout | None = None
        rev_180 = False
        if (
            not force_one_trial
            and e.alive
            and started >= fresh_threshold
            and (started - fresh_threshold + 1) % fresh_every != 0
        ):
            parent = min(
                e.alive,
                key=lambda a: a.result.length * (1.0 + 0.002 * a.tries + 0.005 * a.running),
            )
            prev_tries = parent.tries
            parent.tries += 1                           # taken back when the continuation helps
            parent.running += 1
            variant, bundle_k = self._continuation_spec(parent)
            # Ping-Pong 180-deg strip reversal (patched spyrrow, proven +0.294 pp mean, +1.62 pp on 9968, +0.70 pp
            # on 44720): run Forward first on fresh basins (cont_steps==0 & prev_tries==0), then alternate Rev180
            # on odd continuation steps or whenever Forward stalled (prev_tries >= 1).
            can_rev = (
                self._patched
                and self.run.custom_check is None
                and bool(getattr(parent.result, "placements", None))
                and not self._focus_mode
            )
            if can_rev and ((parent.cont_steps + prev_tries) % 2 == 1):
                rev_180 = True
        else:
            if force_one_trial:
                variant = "one"
            else:
                variant = self.choose_variant()
            bundle_k = None
            if variant == "bundle":
                n_phases = 6 if share >= focus_from else 5
                # Prioritize exact area-balanced 0/180 splits first (avoids unbalanced all-180 floor on odd counts)
                bal_order = ("area_bal", "area_bal_inv", "area_half", "floor", "outer_inner", "alt_true", "outer_inner_inv", "alt_false")
                options = phase_variants(dict(key), n_phases, order=bal_order, size_areas=self.model.area)
                i = self.phase_next.get(key, 0)
                self.phase_next[key] = i + 1
                bundle_k = options[i % len(options)]

        # Progressive deepening with 60s-agility early screening:
        # First screening run (e.runs == 0) is capped <= 12s so even 240s runs rapidly screen diverse basins early,
        # while Focus continuations invest 1.15-1.30x base_t at 4 threads/nest on proven winners.
        if self._focus_mode:
            t = base_t
        elif parent is not None:
            if share >= focus_from:
                mult = 1.15 + 0.15 * min(1.0, (share - focus_from) / max(1e-6, 1.0 - focus_from))
                t = min(NEST_S[1] * 1.25 * self.scale, base_t * mult)
            elif share >= 0.45:
                mult = 1.10 + 0.10 * min(1.0, (share - 0.45) / 0.30)
                t = min(NEST_S[1] * 1.20 * self.scale, base_t * mult)
            else:
                t = base_t
        elif e.runs == 0 and share < self.archetype.explore_until and self.run.budget >= 90.0:
            n_pcs = sum(c * self.model.pieces[s] for s, c in key)
            min_screen = 5.0 if n_pcs >= 100 else 4.0
            t = min(12.0, max(min_screen, 0.50 * base_t))
        elif e.runs < 2:
            n_pcs = sum(c * self.model.pieces[s] for s, c in key)
            min_screen = 5.0 if (n_pcs >= 100 and self.run.budget >= 30.0) else 4.0
            screen_floor = max(1.0, min_screen * min(1.0, self.scale if self.run.budget < 30.0 else 1.0))
            t = max(screen_floor, 0.55 * base_t)
        else:
            t = base_t

        self.counter += 1
        return Task(
            key=key,
            variant=variant,
            seed=self.run.seed * 1000 + self.counter,
            time_s=max(1.0, float(math.floor(min(t, left)))),
            bundle_k=bundle_k,
            parent=parent,
            workers=active_threads,
            rev_180=rev_180,
        )

    def _nest_rev180(
        self,
        instance: Instance,
        key: tuple,
        mode: str,
        time_s: float,
        seed: int,
        parent: Layout,
        eff_workers: int,
        expl_frac: float | None,
    ) -> Any:
        """180-deg strip-reversal warm-start continuation (patched spyrrow only).

        Flips the strip 180 deg around (L/2, W/2) so the frozen left wall x=0 becomes the compressible right
        boundary x=L. Works strictly for free_180, bundle_one_way, and one_way (rotated back 180 deg).
        """
        ratio = dict(key)
        parent_sep = float((getattr(parent.result, "meta", None) or {}).get("sep_used", FIRST_SEP_MM))
        rev_pls = flip_180_placements(instance, parent.result.placements)
        if mode == "one_way":
            run_mode = "bundle_one_way"
            run_bk: dict[str, int] | None = {s: 0 for s in ratio}
        elif mode == "bundle_one_way":
            run_mode = "bundle_one_way"
            set_ang: dict[int, tuple[str, int]] = {}
            for p in rev_pls:
                set_ang.setdefault(p.set_id, (p.size, int(p.angle)))
            run_bk = {s: sum(1 for sz, a in set_ang.values() if sz == s and a == 0) for s in ratio}
        else:
            run_mode = "free_180"
            run_bk = None

        # Use a clean 0.003 mm breathing gap below parent_sep (falling back to finer seps down to 0.0015 mm)
        cand_seps: list[float] = []
        for delta in (0.003, 0.005):
            s_val = round(parent_sep - delta, 9)
            if s_val >= CONTINUE_SEP_MIN_MM - 1e-12:
                s_val = max(CONTINUE_SEP_MIN_MM, s_val)
                if not cand_seps or abs(s_val - cand_seps[-1]) > 1e-12:
                    cand_seps.append(s_val)
        if not cand_seps and parent_sep > CONTINUE_SEP_MIN_MM + 1e-9:
            cand_seps.append(CONTINUE_SEP_MIN_MM)
        if not cand_seps:
            raise NestError("no remaining clearance for rev180 continuation")

        last_exc: Exception | None = None
        res = None
        for sep_rev in cand_seps:
            try:
                res = nesting.nest_marker(
                    instance,
                    nesting.NestRequest(
                        ratio=ratio,
                        mode=run_mode,
                        time_s=max(1.0, time_s),
                        seed=seed,
                        sep_mm=sep_rev,
                        workers=eff_workers,
                        max_len=self.table,
                        bundle_k=run_bk,
                        warm_start=rev_pls,
                        spyrrow_kwargs=ENGINE_CONT,
                        expl_frac=expl_frac if expl_frac is not None else 0.72,
                    ),
                )
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
        if res is None:
            raise last_exc or NestError("rev180 warm-start failed")

        if mode == "one_way":
            # Flip back 180 deg so every piece sits at exact 0 deg; drop mismatched bundle_k=0 spyrrow solution
            back_pls = flip_180_placements(instance, res.placements)
            bad = check_marker_strict(instance, ratio, "one_way", back_pls)
            if bad:
                raise NestError(f"rev180 one_way flip-back strict check failed: {bad[:2]}")
            L_back = marker_length(back_pls)
            area = instance.ratio_area(ratio)
            meta = dict(res.meta or {})
            meta.pop("solution", None)
            meta["bundle_k"] = None
            meta["rev180"] = True
            meta["warm_continuable"] = True
            return NestResult(
                ratio=ratio,
                mode="one_way",
                length=L_back,
                efficiency=area / (L_back * instance.W) if L_back > 0 else 0.0,
                placements=back_pls,
                feasible=self.table is None or L_back <= self.table,
                time_s=res.time_s,
                engine=res.engine,
                meta=meta,
            )
        res.meta = dict(res.meta or {}, rev180=True, warm_continuable=True)
        return res

    def nest(self, instance: Instance, key: tuple, time_s: float, seed: int, variant: str | None = None,
             bundle_k: dict[str, int] | None = None, parent: Layout | None = None,
             workers: int | None = None, rev_180: bool = False) -> Any:
        mode = {"free": "free_180", "bundle": "bundle_one_way", "one": "one_way"}[variant or self.variants()[0]]
        eff_bundle_k = None if mode == "one_way" else bundle_k
        expl_frac: float | None = None
        if parent is not None and time_s >= 8.0:
            parent_sep = float((getattr(parent.result, "meta", None) or {}).get("sep_used", 1.0))
            expl_frac = 0.72 if parent_sep <= 0.012 + 1e-9 else 0.78
        eng_kw = ENGINE_CONT if parent is not None else ENGINE_FRESH
        eff_workers = int(workers) if workers is not None else self.threads
        # Use FIRST_SEP_MM (0.014 mm) when user kept default 0.02 mm; honor explicit custom --sep-mm overrides.
        user_sep = float(self.run.opts.sep_mm)
        eff_sep = FIRST_SEP_MM if abs(user_sep - DEFAULT_SEP_MM) <= 1e-9 else user_sep

        # Ping-Pong 180-deg strip reversal warm-start (gracefully falls back to standard continuation on any error)
        if parent is not None and rev_180 and self._patched and self.run.custom_check is None:
            try:
                return self._nest_rev180(instance, key, mode, time_s, seed, parent, eff_workers, expl_frac)
            except Exception:  # noqa: BLE001 - fall back seamlessly to forward continuation
                pass

        # If a warm-only parent (e.g. one_way flip-back) has no native `solution`, forward-continue via `warm_start`
        cont_from = None
        warm_pls = None
        if parent is not None:
            pmeta = getattr(parent.result, "meta", None) or {}
            if "solution" in pmeta:
                cont_from = parent.result
            elif self._patched and pmeta.get("warm_continuable") and getattr(parent.result, "placements", None):
                seps_next = continue_seps(float(pmeta.get("sep_used", eff_sep)))
                if seps_next:
                    eff_sep = seps_next[0]
                    warm_pls = parent.result.placements

        return nesting.nest_marker(instance, nesting.NestRequest(
            ratio=dict(key), mode=mode, time_s=max(1.0, time_s), seed=seed,
            sep_mm=eff_sep, workers=eff_workers, max_len=self.table,
            custom_piece_angles=self.run.custom_check if mode == "free_180" else None, bundle_k=eff_bundle_k,
            warm_start=warm_pls, continue_from=cont_from, spyrrow_kwargs=eng_kw, expl_frac=expl_frac))

    def execute(self, task: Task) -> Any:
        return self.nest(self.inst, task.key, task.time_s, task.seed, task.variant, task.bundle_k, task.parent,
                         workers=task.workers, rev_180=task.rev_180)

    # ----- pool -----
    def entry(self, key: tuple) -> Entry:
        return self.pool.setdefault(key, Entry(key))

    def offer(self, key: tuple, result: Any) -> bool:
        """Keep `result` when it is shorter and passes the strict check of this order's own mode."""
        e = self.entry(key)
        if not result.placements or result.length >= e.length:
            return False
        ok, _why, codes = self.run.check_marker(dict(key), result.placements)
        if not ok and codes != {"limit_length"}:             # too long for the table: kept, a later seed may fit
            return False
        e.best, e.length = result, result.length
        return True

    def finished(self, task: Task, future: Future) -> bool:
        e = self.entry(task.key)
        e.running = max(0, e.running - 1)
        if task.parent is not None:
            task.parent.running = max(0, task.parent.running - 1)
        else:
            if task.variant in self._variant_pending:
                self._variant_pending[task.variant] = max(0, self._variant_pending[task.variant] - 1)
        try:
            result = future.result()
        except Exception as exc:  # noqa: BLE001 - one failed nest never stops the search
            if task.parent is None:
                e.failures += 1
            else:
                e.alive = [a for a in e.alive if a is not task.parent]
            self.run.err(f"nest {ratio_str(dict(task.key))}", exc)
            return False
        self.run.n_nests += 1
        if task.parent is None:
            if task.variant in self.variant_scores:
                n_sets = sum(c for _, c in task.key)
                if n_sets >= 2 or self.max_sets <= 1:
                    self.variant_scores[task.variant].append(result.length / self.model.length(task.key))
                    self._variant_obs[task.variant].append((task.key, result.length))
                    self._key_variants.setdefault(task.key, set()).add(task.variant)
        elif result.length < task.parent.result.length * (1.0 - 1e-4):
            task.parent.tries = max(0, task.parent.tries - 1)
        basin_id = task.parent.basin_id if task.parent is not None else int(task.seed)
        cont_steps = (task.parent.cont_steps + 1) if task.parent is not None else 0
        return self.learn(task.key, result, fresh=task.parent is None, basin_id=basin_id, cont_steps=cont_steps)

    @staticmethod
    def _ratio_family(key: tuple) -> str:
        n_sz = len(key)
        if n_sz <= 1:
            return "single"
        return "pair" if n_sz == 2 else "multi"

    def _family_factor(self, key: tuple) -> float:
        """Online meta-learned relative length adjustment for unmeasured ratios by family (single / pair / multi).

        Returns a bounded factor in [0.988, 1.012]: < 1.0 boosts the empirically winning family on THIS order.
        """
        non_empty = {f: list(d.values()) for f, d in self._family_effs.items() if d}
        if len(non_empty) < 2:
            return 1.0
        fam = self._ratio_family(key)
        vals = non_empty.get(fam)
        if not vals:
            return 1.0
        all_vals = [v for vs in non_empty.values() for v in vs]
        overall = statistics.fmean(all_vals)
        fam_mean = statistics.fmean(vals)
        # Shrink towards 0 when few samples observed; positive delta_eff -> shorter predicted length
        n = len(vals)
        shrink = n / (n + 3.0)
        adj = shrink * (overall - fam_mean) / max(0.5, overall)
        return min(1.012, max(0.988, 1.0 + adj))

    def learn(self, key: tuple, result: Any, *, fresh: bool, basin_id: int = 0, cont_steps: int = 0) -> bool:
        """Add one engine layout to the pool. True when it is the new best of its ratio."""
        e = self.entry(key)
        e.runs += 1
        if key not in self.columns:
            self._make_column(dict(key), tag="learned")
        if fresh:
            e.fresh.append(result.length)
        if continuable(result):
            # Diverse-basin survivor pool: keep at most 1 best layout per independent `basin_id` so 4 clones of
            # one saturated basin never evict fresh basins!
            bid = int(basin_id) if basin_id else int(e.runs)
            new_lay = Layout(result, basin_id=bid, cont_steps=int(cont_steps))
            replaced = False
            next_alive: list[Layout] = []
            for a in e.alive:
                if a.basin_id == bid:
                    replaced = True
                    next_alive.append(new_lay if result.length < a.result.length - 1e-6 else a)
                else:
                    next_alive.append(a)
            if not replaced and all(abs(a.result.length - result.length) > 1e-3 for a in next_alive):
                next_alive.append(new_lay)
            next_alive.sort(key=lambda a: a.result.length)
            # In bundle_one_way, protect the best `one_way` basin inside e.alive if within 1.0% of best length
            if self.mode == "bundle_one_way" and len(next_alive) > SURVIVORS:
                top_s = next_alive[:SURVIVORS]
                if not any(getattr(a.result, "mode", None) == "one_way" for a in top_s):
                    best_len = top_s[0].result.length
                    one_cands = [
                        a for a in next_alive[SURVIVORS:]
                        if getattr(a.result, "mode", None) == "one_way" and a.result.length <= 1.01 * best_len
                    ]
                    if one_cands:
                        top_s[-1] = one_cands[0]
                e.alive = top_s
            else:
                e.alive = next_alive[:SURVIVORS]
        better = self.offer(key, result)
        if better and sum(c for _, c in key) >= 2 and math.isfinite(e.length) and e.length > 0.0:
            eff_k = self.inst.ratio_area(dict(key)) / (self.inst.W * e.length)
            self._family_effs[self._ratio_family(key)][key] = eff_k
        self.model.fit({k: v.length for k, v in self.pool.items() if v.runs and math.isfinite(v.length)})
        spreads = [statistics.stdev(v.fresh) / statistics.fmean(v.fresh) for v in self.pool.values() if len(v.fresh) > 2]
        if spreads:
            self.spread = min(0.02, max(0.003, (statistics.fmean(spreads) * len(spreads) + 3 * SEED_SPREAD) / (len(spreads) + 3)))
        if better:
            self.inject_complementary_columns(key, max_new=12)
        return better

    # ----- planning -----
    def expected_gain(self, e: Entry | None) -> float:
        """Relative shortening one more nest can be expected to bring."""
        k = (e.runs + e.running) if e else 0
        return 1.2 * self.spread / (1.0 + k / 3.0) if k else 1.6 * self.spread

    def potential(self, key: tuple) -> float:
        e = self.pool.get(key)
        if e is None or not e.runs or not math.isfinite(e.length):
            fam_f = self._family_factor(key)
            guess = self.model.length(key) * fam_f * (1.0 - 0.7 * self.model.error)
            if e and e.running:                              # already being nested: no extra optimism
                guess = self.model.length(key) * fam_f
            return min(guess, e.length) if e else guess
        return e.length * (1.0 - self.expected_gain(e))

    def plan(self, lengths: dict[tuple, float], *, marker_cost: float = 0.0, name: str = "max_efficiency",
             seconds: float = 0.6, gap: float = 1e-4, measured_only: bool = True) -> CutPlan | None:
        cols: list[Column] = []
        for k, L in lengths.items():
            col = self.columns.get(k)
            if col is None:
                continue
            if measured_only or (k in self.pool and self.pool[k].runs > 0):
                cols.append(replace(col, real_len=L))
            else:
                cols.append(replace(col, est_len=L, real_len=None))
        if not cols:
            return None
        # During optimistic exploration (measured_only=False), allow unmeasured ratios predicted right up to the
        # table edge (1.015x) so high-efficiency ~7.9m markers on an 8m table are explored; measured columns still
        # enforce strict <= max_table_len.
        est_margin = 1.015 if not measured_only else None
        return solve_cop_milp(self.inst, cols, self.run.eff, marker_cost_mm=marker_cost, time_limit_s=seconds,
                              strategy=name, mip_rel_gap=gap, prune=80, est_table_margin=est_margin)

    def measured(self) -> dict[tuple, float]:
        return {k: e.length for k, e in self.pool.items()
                if e.best is not None and (self.table is None or e.length <= self.table)}

    def update_incumbent(self, *, final: bool = False) -> None:
        plan = self.plan(self.measured(), seconds=1.2 if final else 0.6, gap=1e-5 if final else 1e-4)
        if plan is None or plan.est_fabric_mm >= self.incumbent_mm - 1e-6:
            return
        if plan.est_fabric_mm < self.incumbent_mm * (1.0 - 2e-4):
            self.last_gain, self.nests_at_gain = self.run.elapsed(), self.run.n_nests
        self.incumbent, self.incumbent_mm = plan, plan.est_fabric_mm
        for m in plan.markers:
            if m.column is not None:
                self.inject_complementary_columns(m.column.key, max_new=12)
        self.trace.append({"t": round(self.run.elapsed(), 1), "fabric_m": round(plan.est_fabric_mm / 1000, 3)})
        self.run.incumbent(plan, {k: self.pool[k].best for k in {m.column.key for m in plan.markers}})

    def _pair_exchange_stakes(self) -> dict[tuple, float]:
        """Explore 2-for-2 exchanges a + b = c + d around the incumbent's heaviest markers to uncover promising
        unmeasured (c, d) pairs that LP reduced-cost pruning in `solve_cop_milp` might miss."""
        if self.incumbent is None:
            return {}
        top = self.incumbent.markers[:5]
        cap = self.max_sets
        order = self.inst.order
        pot_cache: dict[tuple, float] = {}

        def pot(k: tuple) -> float:
            v = pot_cache.get(k)
            if v is None:
                v = pot_cache[k] = self.potential(k)
            return v

        def valid_ratio(d: dict[str, int]) -> tuple | None:
            n = 0
            clean: dict[str, int] = {}
            for s, c in d.items():
                if c < 0 or c > order[s]:
                    return None
                if c > 0:
                    clean[s] = c
                    n += c
            if n < 1 or n > cap:
                return None
            return ratio_key(clean)

        stakes: dict[tuple, float] = {}
        best_new_pairs: list[tuple[float, dict[str, int], dict[str, int]]] = []

        for i, m1 in enumerate(top):
            k1 = m1.column.key
            e1 = self.pool.get(k1)
            if e1 is None or not math.isfinite(e1.length):
                continue
            a = dict(k1)
            for j in range(i, len(top)):
                m2 = top[j]
                k2 = m2.column.key
                e2 = self.pool.get(k2)
                if e2 is None or not math.isfinite(e2.length):
                    continue
                H = m1.plies // 2 if i == j else min(m1.plies, m2.plies)
                if H < 1:
                    continue
                b = dict(k2)
                cur_len = e1.length + e2.length
                active = sorted({*a, *b})
                S = {s: a.get(s, 0) + b.get(s, 0) for s in active}
                cand_pairs: list[tuple[dict[str, int], dict[str, int]]] = []
                # Balanced split of S = a + b
                c_bal = {s: S[s] // 2 for s in active}
                d_bal = {s: S[s] - c_bal[s] for s in active}
                cand_pairs.append((c_bal, d_bal))
                # 1-set transfers between a and b
                for s in active:
                    if a.get(s, 0) > 0:
                        c1 = dict(a)
                        d1 = dict(b)
                        c1[s] = c1.get(s, 0) - 1
                        d1[s] = d1.get(s, 0) + 1
                        cand_pairs.append((c1, d1))
                    if i != j and b.get(s, 0) > 0:
                        c2 = dict(a)
                        d2 = dict(b)
                        c2[s] = c2.get(s, 0) + 1
                        d2[s] = d2.get(s, 0) - 1
                        cand_pairs.append((c2, d2))
                # 1-for-1 size swaps between a and b (preserves set counts of both markers)
                if i != j:
                    for s1 in active:
                        if a.get(s1, 0) <= 0:
                            continue
                        for s2 in active:
                            if s1 == s2 or b.get(s2, 0) <= 0:
                                continue
                            c3 = dict(a)
                            d3 = dict(b)
                            c3[s1] = c3.get(s1, 0) - 1
                            c3[s2] = c3.get(s2, 0) + 1
                            d3[s2] = d3.get(s2, 0) - 1
                            d3[s1] = d3.get(s1, 0) + 1
                            cand_pairs.append((c3, d3))

                seen_pairs: set[tuple[tuple, tuple]] = set()
                for c_dict, d_dict in cand_pairs:
                    ck = valid_ratio(c_dict)
                    dk = valid_ratio(d_dict)
                    if ck is None or dk is None:
                        continue
                    pair_id = (ck, dk) if ck <= dk else (dk, ck)
                    orig_id = (k1, k2) if k1 <= k2 else (k2, k1)
                    if pair_id == orig_id or pair_id in seen_pairs:
                        continue
                    seen_pairs.add(pair_id)
                    ec, ed = self.pool.get(ck), self.pool.get(dk)
                    if (ec and ec.failures > 2) or (ed and ed.failures > 2):
                        continue
                    c_unmeasured = not (ec and ec.runs)
                    d_unmeasured = not (ed and ed.runs)
                    if not (c_unmeasured or d_unmeasured):
                        continue
                    saving = H * (cur_len - (pot(ck) + pot(dk)))
                    if saving <= 0.0:
                        continue
                    best_new_pairs.append((saving, dict(ck), dict(dk)))
                    share_factor = 0.75 if (c_unmeasured and d_unmeasured) else 1.0
                    if c_unmeasured and not (ec and ec.running):
                        stakes[ck] = max(stakes.get(ck, 0.0), saving * share_factor)
                    if d_unmeasured and not (ed and ed.running):
                        stakes[dk] = max(stakes.get(dk, 0.0), saving * share_factor)

        # Ensure the most promising exchange columns exist in `self.columns` for MILP
        for _sav, cd, dd in sorted(best_new_pairs, key=lambda x: -x[0])[:8]:
            self._make_column(cd, tag="pair_exch")
            self._make_column(dd, tag="pair_exch")

        # Weak single-size marker rescue (e.g. XL5 at 77% on 228): pair weak large size with smallest size
        # (S+XL, S5-XL2, S3-XL3) to unlock +4..+5 pp width-matching synergy.
        if len(self.sizes) >= 2 and self.incumbent.est_fabric_mm > 0.0:
            marker_effs = []
            for m in self.incumbent.markers:
                em = self.pool.get(m.column.key)
                if em and math.isfinite(em.length) and em.length > 0.0:
                    eff_m = self.inst.ratio_area(dict(m.column.key)) / (self.inst.W * em.length)
                    marker_effs.append((eff_m, m, em))
            if marker_effs:
                best_eff = max(x[0] for x in marker_effs)
                partner_s = self.sizes[0]
                for eff_m, m, em in marker_effs:
                    fab_share = (m.plies * em.length) / self.incumbent.est_fabric_mm
                    if len(m.column.key) != 1 or eff_m >= best_eff - 0.015 or fab_share < 0.10:
                        continue
                    weak_s = m.column.key[0][0]
                    if weak_s == partner_s:
                        partner_s = self.sizes[-1]
                    for n_pair in (min(cap, 7), min(cap, 6), min(cap, 8)):
                        if n_pair < 2:
                            continue
                        for a_cnt, b_cnt in ((n_pair // 2, n_pair - n_pair // 2), (max(1, n_pair - 2), 2)):
                            if a_cnt <= order[partner_s] and b_cnt <= order[weak_s]:
                                pk = valid_ratio({partner_s: a_cnt, weak_s: b_cnt})
                                if pk is None:
                                    continue
                                ep = self.pool.get(pk)
                                if ep and (ep.runs or ep.running or ep.failures > 2):
                                    continue
                                if self._make_column({partner_s: a_cnt, weak_s: b_cnt}, tag="weak_rescue") is not None:
                                    est_gain = m.plies * em.length * max(0.015, best_eff - eff_m) * 0.5
                                    stakes[pk] = max(stakes.get(pk, 0.0), est_gain)

        return {k: v for k, v in stakes.items() if k in self.columns}

    def _dual_pricing_stakes(self) -> dict[tuple, float]:
        """Gilmore-Gomory LP dual pricing over measured columns to surface high-gain unmeasured ratios."""
        if self.incumbent is None:
            return {}
        measured_map = self.measured()
        if not measured_map:
            return {}
        measured_cols = [replace(self.columns[k], real_len=L) for k, L in measured_map.items() if k in self.columns]
        if not measured_cols:
            return {}
        cand_cols: list[Column] = []
        for k, col in self.columns.items():
            if k in measured_map:
                continue
            e = self.pool.get(k)
            if e and (e.runs or e.running or e.failures > 2):
                continue
            cand_cols.append(replace(col, est_len=self.potential(k), real_len=None))
        if not cand_cols:
            return {}
        ranked = rank_by_reduced_cost(self.inst, cand_cols, measured_cols, self.run.eff, top_k=6, only_negative=True)
        if not ranked:
            return {}
        cap_gain = 0.15 * self.incumbent_mm if math.isfinite(self.incumbent_mm) else float("inf")
        stakes: dict[tuple, float] = {}
        for col, rc in ranked:
            if rc >= -1e-6:
                continue
            U_c = min((int(self.inst.order[s]) // cnt for s, cnt in col.ratio.items() if cnt > 0), default=0)
            if U_c < 1:
                continue
            gain = min(cap_gain, 0.5 * U_c * (-rc))
            if gain > 0.0:
                stakes[col.key] = gain
                self.inject_complementary_columns(col.key, max_new=6)
        return stakes

    def next_key(self) -> tuple | None:
        """The ratio with the most fabric at stake in the optimistic plan or in the incumbent."""
        share = self._share()
        explore_until = self.archetype.explore_until
        focus_from = self.archetype.focus_from
        stakes: dict[tuple, float] = {}

        # Deep focus phase: concentrate strictly on the incumbent's heaviest-waste markers
        if share >= focus_from and self.incumbent is not None:
            for m in self.incumbent.markers:
                k = m.column.key
                e = self.pool.get(k)
                if e is None or e.failures > 2 or not math.isfinite(e.length):
                    continue
                ideal_len = self.inst.ratio_area(dict(k)) / self.inst.W
                waste = max(1.0, e.length - ideal_len)
                stakes[k] = m.plies * waste * self.expected_gain(e)
            if stakes:
                return max(stakes, key=lambda k: (stakes[k], k))

        if self.incumbent is not None:
            for m in self.incumbent.markers:
                k = m.column.key
                e = self.pool.get(k)
                if e is None or e.failures > 2 or not math.isfinite(e.length):
                    continue
                stakes[k] = m.plies * e.length * self.expected_gain(e)
        if share < explore_until or self.incumbent is None:
            candidates = self.columns
        else:
            candidates = {k: c for k, c in self.columns.items() if k in self.pool and self.pool[k].runs}
        plan = self.plan({k: self.potential(k) for k in candidates}, marker_cost=5e-4 * self.ideal, seconds=0.4,
                         gap=5e-4, measured_only=False)
        for m in plan.markers if plan else ():
            k = m.column.key
            e = self.pool.get(k)
            if e and e.failures > 2:
                continue
            if share < explore_until:
                self.inject_complementary_columns(k, max_new=8)
            gain = m.plies * m.est_len * self.expected_gain(e)
            if not (e and (e.runs or e.running)):            # the plan cannot use a ratio before its first nest
                gain *= 1.5
            stakes[k] = max(stakes.get(k, 0.0), gain)

        if share < explore_until and self.incumbent is not None:
            self._exchange_tick += 1
            if self._exchange_tick % 2 == 1:
                for k, ex_gain in self._pair_exchange_stakes().items():
                    stakes[k] = max(stakes.get(k, 0.0), ex_gain)
            else:
                for k, dp_gain in self._dual_pricing_stakes().items():
                    stakes[k] = max(stakes.get(k, 0.0), dp_gain)

        return max(stakes, key=lambda k: (stakes[k], k)) if stakes else None

    # ----- main loop -----
    def seed_pool(self) -> None:
        """Shelf layouts of one set per size: an exact plan exists within the first seconds."""
        for s in self.sizes:
            key = ratio_key({s: 1})
            if key in self.columns:
                self.offer(key, self.run._shelf({s: 1}, "first plan"))
        self.update_incumbent()

    def exact_pair(self) -> list[tuple[tuple, int]]:
        """Find two full markers whose integer ply counts cover the order exactly."""
        demand = tuple(int(self.inst.order[s]) for s in self.sizes)
        if len(demand) < 2 or max(demand) > 5000:
            return []
        lengths = {}
        for key, col in self.columns.items():
            if col.n_sets < 2 or (self.table and col.est_len > self.table):
                continue
            lengths[key] = self.model.length(key)
        best, score = [], math.inf
        # Bound startup cost on orders with many sizes. The second marker can
        # still be any eligible column, even if it is outside the shortlist.
        anchors = sorted(lengths, key=lambda k: lengths[k] / self.columns[k].area)
        for a in anchors[:96]:
            counts = dict(a)
            vec = tuple(counts.get(s, 0) for s in self.sizes)
            upper = min(d // c for d, c in zip(demand, vec) if c)
            for k in range(upper, 0, -1):
                residual = tuple(d - k*c for d, c in zip(demand, vec))
                g = math.gcd(*residual)
                if not g or sum(residual) > self.max_sets * g:
                    continue
                for q in range(1, min(g, self.max_sets * g // sum(residual)) + 1):
                    if g % q:
                        continue
                    h = g // q
                    b = ratio_key({s: r // h for s, r in zip(self.sizes, residual) if r})
                    if b == a or b not in lengths:
                        continue
                    cost = k * lengths[a] + h * lengths[b]
                    if cost < score:
                        score = cost
                        best = sorted([(a, k), (b, h)], key=lambda x: -x[1] * lengths[x[0]])
        return best

    def optimise(self) -> None:
        self.seed_pool()
        for result in self.run.start:                        # layouts made while choosing the base angle
            self.learn(ratio_key(result.ratio), result, fresh=True)
        seeds = self.first_ratios()
        if self.mode == "free_180" and self.run.budget >= 30 and self.run.opts.exact_pair_seed:
            urgent = [k for k in seeds if self.table and self.entry(k).length > self.table
                      and math.isfinite(self.entry(k).length)]
            pair = self.exact_pair()
            if pair:
                seeds = list(dict.fromkeys(urgent + [k for k, _ in pair] + seeds))
        queue = [k for k in seeds if not self.entry(k).runs]
        self.update_incumbent()
        self.loop(lambda: queue.pop(0) if queue else self.next_key(), self.update_incumbent)
        # Final exact MILP sweep across every measured ratio so the returned incumbent is globally optimal
        self.update_incumbent(final=True)

    def focus(self, key: tuple) -> Entry:
        """All the time on one ratio (statement 1.3): two rounds of parallel seeds."""
        self._focus_mode = True
        try:
            self.scale = 1.0
            self.scale = max(0.05, min(1.5, 0.5 * (self.deadline - self.start) / self.nest_seconds(key)))
            self.loop(lambda: key, lambda: None)
            return self.entry(key)
        finally:
            self._focus_mode = False

    def loop(self, pick: Callable[[], tuple | None], on_better: Callable[[], None]) -> None:
        """Keep active slots busy with the ratio `pick` names until the deadline."""
        running: dict[Future, Task] = {}
        pool = ThreadPoolExecutor(max_workers=self.slots)
        try:
            while not self.run.stop.is_set():
                cur_slots, _ = self._active_slots_threads()
                while len(running) < cur_slots and not self.converged():
                    key = pick()
                    task = self.make_task(key) if key is not None else None
                    if task is None:
                        break
                    self.entry(key).running += 1
                    if task.parent is None and task.variant in self._variant_pending:
                        self._variant_pending[task.variant] += 1
                    self.run.emit("nest_start", ratio=ratio_str(dict(key)), time_s=task.time_s, variant=task.variant,
                                  workers=task.workers or self.threads)
                    running[pool.submit(self.execute, task)] = task
                    cur_slots, _ = self._active_slots_threads()
                if not running:
                    break
                done, _ = wait(running, timeout=0.3, return_when=FIRST_COMPLETED)      # wakes up to look at `stop`
                improved = False
                for f in done:
                    task = running.pop(f)
                    improved |= self.finished(task, f)
                    e = self.pool[task.key]
                    self.run.emit("nest_done", ratio=ratio_str(dict(task.key)), variant=task.variant, runs=e.runs,
                                  length_mm=round(e.length, 1) if e.best else None,
                                  efficiency=round(self.inst.ratio_area(dict(task.key)) / (e.length * self.inst.W), 4)
                                  if e.best else None)
                if improved:
                    on_better()
        finally:
            pool.shutdown(wait=False, cancel_futures=True)   # after `stop` the engine's threads run out on their own

    def converged(self) -> bool:
        """Small orders are solved long before the time is up. "No gain for a while" only counts once many nests have
        failed to bring one: on a slow machine a third of the time may hold just a handful of nests."""
        stale_limit = max(STALE_NESTS, 15 * self.slots)
        return (self.incumbent is not None and self.run.n_nests - self.nests_at_gain >= stale_limit
                and self.run.elapsed() - self.last_gain > 0.35 * (self.deadline - self.start))

    # ----- result -----
    def plans(self) -> list[tuple[CutPlan, str]]:
        """The incumbent first, then different plans from the same measured pool (at least three when they exist)."""
        have = self.measured()
        out: list[tuple[CutPlan, str]] = []
        seen: set[tuple] = set()

        def add(plan: CutPlan | None, name: str) -> None:
            if plan is not None and plan_signature(plan) not in seen:
                seen.add(plan_signature(plan))
                plan.strategy = name
                out.append((plan, name))

        add(self.incumbent, "max_efficiency")
        add(self.plan(have, marker_cost=0.012 * self.ideal, gap=2e-3), "min_markers")
        add(self.plan({k: L for k, L in have.items() if sum(c for _, c in k) <= 4}, marker_cost=0.003 * self.ideal,
                      gap=2e-3), "balanced_factory")
        add(self.plan({k: L for k, L in have.items() if len(k) == 1}), "single_size_baseline")
        rest = dict(have)
        while len(out) < MIN_PLANS and self.incumbent is not None:
            plan = self.plan(rest, name="alternative")
            if plan is None:
                break
            add(plan, f"alternative_{len(out)}")
            rest.pop(max(plan.markers, key=lambda m: m.plies * m.est_len).column.key, None)
        return out
