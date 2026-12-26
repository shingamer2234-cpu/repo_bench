"""Diverse cutting-plan strategies, limit proposals, feedback re-planning (owner: SA-2)."""
from __future__ import annotations

import dataclasses
import time
from math import ceil
from typing import Mapping

from ..schema import MODE_LABELS_VI, Instance, Limits
from .column_gen import (DEFAULT_MAX_SETS_CAP, FULL_ENUM_SETS, TABLE_MARGIN, Column, _proportional,
                         column_fits_table, generate_columns, make_column, piece_extents)
from .milp_planner import CutPlan, PlanMarker, plan_signature, solve_cop_milp, split_spreads
from .surrogate import Surrogate

STRATEGY_NAMES = ("min_markers", "max_synergy_long", "high_eff_ratio", "balanced_factory", "single_size_baseline")
# round 2: solve_order's default list (single_size_baseline stays available for ablations and as the fallback)
DEFAULT_STRATEGIES = ("min_markers", "high_eff_ratio", "max_synergy_long", "balanced_factory")

PIECES_PER_MARKER = 250        # practical cap of pieces in one marker (nesting time / readability)
PRACTICAL_PLIES = 100
MILP_TIME_S = 0.3              # per MILP solve
BUILD_BUDGET_S = 1.4           # build_plans shares this many seconds between its MILP solves
MAX_DIVERSIFY = 6
Y_POOL = 60                    # columns kept (LP reduced cost) when a marker-count cost makes the MILP harder
# round 4.5: cap pieces/marker in Sparrow's fast-convergence sweet spot (~195-210 pcs, 6-10 sets)
# Proven by R4_deep 33-case data: 320-piece (14-set) markers failed to converge on Z80252 (-2.42 pp) & 228 (-2.14 pp)!
BUDGET_LOW_S, BUDGET_HIGH_S = 25.0, 90.0
PIECES_LOW, PIECES_HIGH = 155, 235       # pieces per marker at <= 25 s / >= 90 s (sweet spot: 10-12 sets, <= 235 pcs)
VERTS_LOW, VERTS_HIGH = 5000, 10500      # total polygon vertices per marker
SETS_LOW, SETS_HIGH = 8, 12              # hard cap of sets per marker (stays inside test_cop's 10..14 band)
LIGHT_PIECES, LIGHT_FACTOR = 8, 2        # <= 8 pieces per set: the sets cap may grow up to 2x (short markers, e.g. dev3)
K_FLOOR = 4                              # markers of < 4 sets lose 2.5-11 pp to end effects (surrogate prior)
K_DEFAULT_BUDGET_S = 60.0                # k_scales without a budget
BUILD_BUDGET_K_S = 1.6                   # build_plans budget when k_caps is given (<= 2.5 s per dataset incl. columns)
MAX_PLANS = 10                           # plans returned with k_caps (each needs nesting time)
REPLAN_TIME_S = 0.3                      # one MILP solve in replan_with_real
COST_PER_IDEAL = {"min_markers": 0.012, "high_eff_ratio": 0.0002, "max_synergy_long": 0.002, "balanced_factory": 0.003,
                  "single_size_baseline": 0.001}
# round 2: sets per marker by time budget (a marker must converge in the nesting time it gets)
REPLAN_POOL = 120                        # columns kept (LP reduced cost + every measured one) in replan_with_real
EFF_MIN = 0.05                           # floor of a pessimistic efficiency


def _round_up(x: float, step: float) -> float:
    return ceil(x / step - 1e-9) * step


def _fit_sets(instance: Instance, surrogate: Surrogate, n: int) -> dict[str, int]:
    """The longest ratio of n sets that the order allows: fill with the largest-area sizes first."""
    ratio: dict[str, int] = {}
    left = n
    for s in sorted(instance.sizes(), key=lambda s: -surrogate.kit_area(s)):
        c = min(left, int(instance.order[s]))
        if c > 0:
            ratio[s] = c
            left -= c
        if left <= 0:
            break
    return ratio


def _est_len(instance: Instance, sur: Surrogate, ratio: Mapping[str, int], ext: Mapping[str, float]) -> float:
    """Surrogate length of a ratio, never shorter than its longest piece (a long thin piece makes the area-based
    estimate tiny)."""
    return max(sur.est_len(ratio), max([ext.get(s, 0.0) for s, c in ratio.items() if c] or [0.0]))


def _min_table(instance: Instance, sur: Surrogate, ext: Mapping[str, float]) -> float:
    """Shortest sensible table: the longest piece of an ordered size and the estimated 1-set markers, with the
    estimate margin, rounded up to 0.5 m (a marker can never be shorter than its longest piece)."""
    need = max([_est_len(instance, sur, {s: 1}, ext) for s in instance.sizes()] +
               [ext.get(s, 0.0) for s in instance.sizes()] or [0.0])
    return _round_up(need / TABLE_MARGIN, 500.0)


def _per_set_stats(instance: Instance) -> tuple[int, int]:
    """(pieces, vertices) of the biggest set (largest over the sizes to cut)."""
    sizes = instance.sizes()
    pieces = max([instance.kit_pieces(s) for s in sizes] or [1])
    verts = max([sum(p.quantity * len(p.vertices) for p in instance.pieces_of(s)) for s in sizes] or [1])
    return max(1, pieces), max(1, verts)


def _budget_caps(time_budget_s: float) -> tuple[int, int, int]:
    """(pieces cap, vertices cap, max sets) of one marker for a time budget: the nest of a marker must still
    converge. <= 25 s: ~155 pieces, <= 8 sets; >= 60 s: ~300 pieces, <= 14 sets; linear in between."""
    w = min(1.0, max(0.0, (float(time_budget_s) - BUDGET_LOW_S) / (BUDGET_HIGH_S - BUDGET_LOW_S)))
    return (round(PIECES_LOW + w * (PIECES_HIGH - PIECES_LOW)), round(VERTS_LOW + w * (VERTS_HIGH - VERTS_LOW)),
            round(SETS_LOW + w * (SETS_HIGH - SETS_LOW)))


def _k_target(instance: Instance, sur: Surrogate, time_budget_s: float, max_table_len: float | None) -> tuple[int, int]:
    """(K, K before the table limit): the largest number of sets per marker the budget supports, bounded by pieces,
    total vertices, the order and (when set) the table; never below K_FLOOR unless the order is smaller."""
    pcs, verts = _per_set_stats(instance)
    pieces_cap, verts_cap, sets_cap = _budget_caps(time_budget_s)
    total_sets = sum(int(instance.order[s]) for s in instance.sizes()) or 1
    if pcs <= LIGHT_PIECES:          # few pieces per set: markers stay short, a hard cap on sets only costs efficiency
        sets_cap = max(sets_cap, min(pieces_cap // pcs, LIGHT_FACTOR * sets_cap))
    k = min(sets_cap, pieces_cap // pcs, verts_cap // verts)
    k = max(1, min(total_sets, max(K_FLOOR, k)))
    k_fit = k
    if max_table_len:
        ext = piece_extents(instance)
        k_fit = 1
        for n in range(k, 0, -1):
            if _est_len(instance, sur, _fit_sets(instance, sur, n), ext) <= TABLE_MARGIN * max_table_len:
                k_fit = n
                break
    return k_fit, k


def propose_limits(instance: Instance, user: Limits, mode: str, *,
                   time_budget_s: float | None = None) -> tuple[Limits, dict[str, str]]:
    """Proposed values for the limits the user left empty (+ a short reason per value). User values are kept.
    Round 2 (R2-B): with time_budget_s, max_sets depends on the budget (<= 25 s: about 6-8 sets / <= ~155 pieces;
    >= 60 s: 10-14 sets / <= ~300 pieces; linear in between) and on pieces per set, total vertices and max_table_len.
    Without time_budget_s the V1 rule (surrogate optimum, <= ~250 pieces, <= 10 sets) applies."""
    sur = Surrogate(instance, mode)
    sizes = instance.sizes()
    total_sets = sum(int(instance.order[s]) for s in sizes) or 1
    per_set = max([instance.kit_pieces(s) for s in sizes] or [1])
    reasons: dict[str, str] = {}

    # --- max_sets ---------------------------------------------------------------------------------------------------
    if user.max_sets:
        max_sets = int(user.max_sets)
        reasons["max_sets"] = "Giữ giá trị người dùng nhập."
    elif time_budget_s is not None and time_budget_s > 0:
        pcs, verts = _per_set_stats(instance)
        max_sets, k_free = _k_target(instance, sur, float(time_budget_s), user.max_table_len)
        why = (f"Với thời gian {time_budget_s:.0f} giây, mỗi sơ đồ nên có khoảng {max_sets} bộ "
               f"(~{max_sets * pcs} chi tiết, ~{max_sets * verts} đỉnh) để xếp kịp và hội tụ; sơ đồ nhỏ hơn "
               f"thường xếp gọn hơn khi thời gian ngắn, sơ đồ lớn hơn chỉ có lợi khi có nhiều thời gian.")
        if max_sets < k_free:
            why += f" Bị giới hạn bởi chiều dài bàn cắt {user.max_table_len / 1000:.1f} m."
        reasons["max_sets"] = why
    else:
        n_pieces = max(1, PIECES_PER_MARKER // max(1, per_set))
        n_hi = max(1, min(n_pieces, DEFAULT_MAX_SETS_CAP, total_sets))
        n_fit = n_hi
        if user.max_table_len:                                  # the table limits how long a marker may be
            ext = piece_extents(instance)
            n_fit = 1
            for n in range(n_hi, 0, -1):
                if _est_len(instance, sur, _fit_sets(instance, sur, n), ext) <= TABLE_MARGIN * user.max_table_len:
                    n_fit = n
                    break
        max_sets = max(range(1, n_fit + 1), key=lambda n: (round(sur.est_eff(_fit_sets(instance, sur, n)), 6), -n))
        why = (f"Mô hình ước lượng hiệu suất cao nhất ở {max_sets} bộ/sơ đồ; mỗi sơ đồ khoảng "
               f"{max_sets * per_set} chi tiết (giữ dưới ~{PIECES_PER_MARKER}) để xếp sơ đồ nhanh và gọn.")
        if user.max_table_len and n_fit < n_hi:
            why += f" Bị giới hạn bởi chiều dài bàn cắt {user.max_table_len / 1000:.1f} m."
        reasons["max_sets"] = why

    # --- max_table_len: estimated length of the longest max_sets marker, rounded up to 0.5 m ------------------
    if user.max_table_len:
        table = float(user.max_table_len)
        reasons["max_table_len"] = "Giữ giá trị người dùng nhập."
    else:
        ext = piece_extents(instance)
        longest = _est_len(instance, sur, _fit_sets(instance, sur, max_sets), ext)
        table = _round_up(longest / TABLE_MARGIN, 500.0)
        reasons["max_table_len"] = (f"Chiều dài ước tính của sơ đồ {max_sets} bộ dài nhất là {longest / 1000:.2f} m "
                                    f"(chế độ: {MODE_LABELS_VI.get(mode, mode)}), cộng biên an toàn và làm tròn lên "
                                    f"0,5 m thành {table / 1000:.1f} m.")
        floor = _min_table(instance, sur, ext)
        if floor > table:
            table = floor
            reasons["max_table_len"] = (f"Chi tiết dài nhất của đơn hàng là {max(ext.get(s, 0.0) for s in sizes) / 1000:.2f} m "
                                        f"và sơ đồ 1 bộ dài nhất ước tính {longest / 1000:.2f} m; bàn cắt phải dài hơn các giá "
                                        f"trị đó (cộng biên an toàn, làm tròn lên 0,5 m) nên chọn {table / 1000:.1f} m.")

    # --- max_plies ------------------------------------------------------------------------------------------------
    if user.max_plies:
        plies = int(user.max_plies)
        reasons["max_plies"] = "Giữ giá trị người dùng nhập."
    else:
        need = max([int(instance.order[s]) for s in sizes] or [1])
        plies = min(PRACTICAL_PLIES, need)
        if need < PRACTICAL_PLIES:
            reasons["max_plies"] = f"Số lớp lớn nhất cần dùng chỉ là {need}, nên một bàn trải là đủ."
        else:
            reasons["max_plies"] = (f"Giá trị thực tế {PRACTICAL_PLIES} lớp/bàn trải; đơn hàng cần tới {need} lớp "
                                    f"nên sẽ chia thành nhiều bàn trải cân đối.")
    return Limits(plies, max_sets, table), reasons


# --------------------------------------------------------------------------------------------------------------------
# strategies
# --------------------------------------------------------------------------------------------------------------------
def _cap_of(limits: Limits, columns: list[Column]) -> int:
    if limits.max_sets:
        return int(limits.max_sets)
    return max([c.n_sets for c in columns] or [DEFAULT_MAX_SETS_CAP])


def _run(instance: Instance, strategy: str, columns: list[Column], limits: Limits, time_s: float, *,
         marker_cost_mm: float | None = None, max_markers: int | None = None, protect: set | None = None,
         force_prune: int | None = None) -> CutPlan | None:
    """One strategy's MILP. marker_cost_mm overrides the strategy's marker cost; max_markers caps the number of
    markers; protect = column keys the LP pruning must keep; force_prune prunes every strategy to that pool."""
    ideal = instance.ideal_length_mm()
    cap = _cap_of(limits, columns)
    sizes = instance.sizes()
    mc = float(marker_cost_mm) if marker_cost_mm is not None else COST_PER_IDEAL.get(strategy, 0.0) * ideal
    common = dict(time_limit_s=time_s, strategy=strategy, max_markers=max_markers, protect=protect)

    def pool(default: int | None) -> dict:
        p = force_prune or default
        return {"prune": p} if p else {}

    if strategy == "min_markers":
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=mc, **pool(Y_POOL), **common)
    if strategy == "high_eff_ratio":
        # LP-pruned pool + a tiny marker cost: 0.04 s and +0.035 % fabric vs the 5 s optimum (the V1 unpruned
        # 2e-4 gap hit the time limit and returned 88-118-marker incumbents on some datasets)
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=mc, mip_rel_gap=2e-3,
                              **pool(Y_POOL), **common)
    if strategy == "max_synergy_long":
        w = {}
        for c in columns:
            f = 1.0
            if c.n_sets < cap - 1:
                f += 0.03 + 0.004 * (cap - 1 - c.n_sets)
            if len(sizes) > 1 and len(c.ratio) < min(len(sizes), 3):
                f += 0.02
            w[c.key] = f
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=mc, weights=w, **pool(Y_POOL), **common)
    if strategy == "balanced_factory":
        small = [c for c in columns if c.n_sets <= min(cap, 6)]
        need = max(int(instance.order[s]) for s in sizes)
        for min_plies in (max(2, round(0.08 * need)), 1):
            p = solve_cop_milp(instance, small, limits, marker_cost_mm=mc, min_plies=min_plies, **pool(Y_POOL),
                               **common)
            if p is not None:
                return p
        return None
    if strategy == "single_size_baseline":
        single = [c for c in columns if len(c.ratio) == 1]
        return solve_cop_milp(instance, single, limits, marker_cost_mm=mc, **pool(None), **common)
    # unknown name: plain minimum fabric
    return solve_cop_milp(instance, columns, limits, marker_cost_mm=mc, **pool(None), **common)


def _norm_caps(k_caps: list[int] | None, limits: Limits) -> list[int | None]:
    """Distinct K caps within limits.max_sets, largest first ([None] = no cap, the V1 behaviour)."""
    if not k_caps:
        return [None]
    top = int(limits.max_sets) if limits.max_sets else None
    caps = sorted({int(k) for k in k_caps if int(k) >= 1 and (top is None or int(k) <= top)}, reverse=True)
    return caps or [None]


def build_plans(instance: Instance, limits: Limits, surrogate: Surrogate,
                strategies: tuple[str, ...] = STRATEGY_NAMES, *, k_caps: list[int] | None = None,
                max_plans: int = MAX_PLANS) -> list[CutPlan]:
    """One feasible exact plan per strategy (>= 3 distinct plans for every dataset).
    Round 2 (R2-B): with k_caps (e.g. from k_scales), plans per (strategy, K cap) within limits.max_sets. A plan
    of a smaller cap that equals an earlier plan (same markers and plies) is dropped, at most `max_plans` plans are
    returned (each needs nesting time), the largest cap first; plan.notes["k_cap"] holds the cap, plan.strategy
    stays a strategy name (replan_with_real(..., strategy) keeps working)."""
    t0 = time.perf_counter()
    caps = _norm_caps(k_caps, limits)
    budget = BUILD_BUDGET_K_S if caps != [None] else BUILD_BUDGET_S
    gen_limits = dataclasses.replace(limits, max_sets=caps[0]) if caps[0] is not None else limits
    columns = generate_columns(instance, gen_limits, surrogate)
    by_key: dict[tuple[str, int | None], CutPlan] = {}
    seen: set[tuple] = set()
    # the pure minimum-fabric plan goes first, so the other strategies are the ones that get diversified
    order = sorted(dict.fromkeys(strategies), key=lambda s: s != "high_eff_ratio")
    tasks = [(cap, name) for cap in caps for name in order]

    def slot(k: int) -> float:       # time for one solve: an equal share of what is left for k more solves
        return max(0.06, min(MILP_TIME_S, (budget - (time.perf_counter() - t0)) / max(1, k)))

    n_fit: dict[int | None, int] = {}                  # high_eff_ratio's marker count per cap
    for idx, (cap, name) in enumerate(tasks):
        if len(by_key) >= max_plans or (idx and cap is not None and time.perf_counter() - t0 > budget):
            break
        left = len(tasks) - idx
        lim = limits if cap is None else dataclasses.replace(limits, max_sets=cap)
        cols = columns if cap is None else [c for c in columns if c.n_sets <= cap]
        cap_n = n_fit.get(cap) if name == "min_markers" else None
        plan = _run(instance, name, cols, lim, slot(left), max_markers=cap_n)
        if plan is None:
            continue
        plan.notes["n_columns"] = len(cols)
        tries = 0
        pool = cols
        first = cap == caps[0]                         # only the largest cap is diversified (V1 behaviour)
        while (first and plan_signature(plan) in seen and tries < MAX_DIVERSIFY
               and time.perf_counter() - t0 < budget - 0.15 * left):
            # same plan as an earlier strategy: forbid its biggest marker and re-solve
            top = max(plan.markers, key=lambda m: m.plies * m.est_len)
            pool = [c for c in pool if c.key != top.column.key] if top.column is not None else pool
            alt = _run(instance, name, pool, lim, slot(left), max_markers=cap_n)
            tries += 1
            if alt is None:
                break
            alt.notes["n_columns"] = len(pool)
            plan = alt
        sig = plan_signature(plan)
        if sig in seen and not first:
            continue
        plan.notes["distinct"] = sig not in seen
        plan.notes["diversify_tries"] = tries
        plan.notes["k_cap"] = cap
        seen.add(sig)
        if name == "high_eff_ratio":
            n_fit[cap] = len(plan.markers)
        by_key[(name, cap)] = plan
    return [by_key[(n, c)] for n in dict.fromkeys(strategies) for c in caps if (n, c) in by_key]


def _pessimistic(c: Column, pessimism: float) -> Column:
    """Column with est_eff lowered by `pessimism` (a fraction) and est_len scaled accordingly."""
    eff = max(EFF_MIN, c.est_eff - pessimism)
    return dataclasses.replace(c, est_eff=eff, est_len=c.est_len * c.est_eff / eff)


def replan_with_real(instance: Instance, strategy: str, columns: list[Column], limits: Limits,
                     real_lengths: Mapping[tuple, float], *, pessimism_pp: float = 0.0,
                     marker_cost_mm: float | None = None, time_limit_s: float = REPLAN_TIME_S) -> CutPlan | None:
    """Re-solve one strategy with the real nested lengths (columns longer than max_table_len dropped).
    Round 2 (R2-B): unmeasured columns get est_eff - pessimism_pp / 100 (est_len scaled accordingly; the pipeline
    passes 2.5) so the MILP does not trade a measured big marker for several unmeasured small ones; marker_cost_mm
    overrides the strategy's marker cost (e.g. 0.002 * ideal for high_eff_ratio in feedback). The measured columns
    always stay in the (LP-pruned) pool."""
    pess = max(0.0, float(pessimism_pp)) / 100.0
    cols: list[Column] = []
    measured: set[tuple] = set()
    for c in columns:
        L = real_lengths.get(c.key)
        if L:
            c2 = dataclasses.replace(c, real_len=float(L))
        elif c.real_len is not None:
            c2 = c
        else:
            c2 = _pessimistic(c, pess) if pess > 0 else c
        if not column_fits_table(c2, limits.max_table_len):
            continue
        if c2.real_len is not None:
            measured.add(c2.key)
        cols.append(c2)
    plan = _run(instance, strategy, cols, limits, time_limit_s, marker_cost_mm=marker_cost_mm, protect=measured,
                force_prune=REPLAN_POOL)
    if plan is not None:
        plan.notes["replanned"] = True
        plan.notes["n_real"] = sum(1 for c in cols if c.real_len is not None)
        plan.notes["pessimism_pp"] = float(pessimism_pp)
    return plan


def k_scales(instance: Instance, limits: Limits, *, time_budget_s: float | None = None,
             surrogate: Surrogate | None = None, mode: str = "free_180") -> list[int]:
    """Round 2 (R2-B): small / medium / large K (max sets per marker) to try, ascending, within limits.max_sets.
    The large K is what the time budget supports (pieces, vertices, order, table; see propose_limits); small is half
    of it (never below K_FLOOR) and medium three quarters. Bigger is not assumed better: V1 stress (K 6) beat
    V1 (K 10) at 20 s. Without a budget K_DEFAULT_BUDGET_S is assumed. A large K <= K_FLOOR gives one scale."""
    sur = surrogate or Surrogate(instance, mode)
    t = float(time_budget_s) if time_budget_s and time_budget_s > 0 else K_DEFAULT_BUDGET_S
    large, _ = _k_target(instance, sur, t, limits.max_table_len)
    if limits.max_sets:
        large = max(1, min(large, int(limits.max_sets)))
    if large <= K_FLOOR:
        return [large]
    small = max(K_FLOOR, int(large / 2 + 0.5))
    medium = int(0.75 * large + 0.5)
    if medium <= small:
        medium = small + 1
    return sorted({small, medium, large}) if medium < large else sorted({small, large})


def _measured_columns(instance: Instance, columns: list[Column], limits: Limits,
                      real_lengths: Mapping[tuple, float]) -> list[Column]:
    """Columns with a real length (from real_lengths or Column.real_len) that fit the table; measured ratios that
    are not in `columns` are added (their real length is all the planner needs)."""
    out: dict[tuple, Column] = {}
    sizes = set(instance.sizes())
    for c in columns:
        L = real_lengths.get(c.key)
        if L:
            c = dataclasses.replace(c, real_len=float(L), est_len=float(L))
        if c.real_len is not None and column_fits_table(c, limits.max_table_len):
            out[c.key] = c
    for key, L in real_lengths.items():
        if key in out or not L or L <= 0:
            continue
        ratio = {s: int(k) for s, k in key}
        if not ratio or any(s not in sizes or k < 1 for s, k in ratio.items()):
            continue
        area = instance.ratio_area(ratio)
        c = Column(ratio, key, sum(ratio.values()), area, float(L), area / (instance.W * float(L)), float(L),
                   {"tag": "measured"})
        if column_fits_table(c, limits.max_table_len):
            out[key] = c
    return [out[k] for k in sorted(out)]


def plan_measured_only(instance: Instance, columns: list[Column], limits: Limits, real_lengths: Mapping[tuple, float],
                       *, marker_cost_mm: float = 0.0, time_limit_s: float = 0.5,
                       strategy: str = "measured_only") -> CutPlan | None:
    """Round 2 (R2-B): exact plan using ONLY columns with a real nested length (zero optimism). None when the
    measured columns cannot cover the order exactly within the limits (max_sets, max_table_len)."""
    cols = _measured_columns(instance, columns, limits, real_lengths)
    if not cols:
        return None
    plan = solve_cop_milp(instance, cols, limits, marker_cost_mm=marker_cost_mm, time_limit_s=time_limit_s,
                          strategy=strategy, mip_rel_gap=2e-4)
    if plan is not None:
        plan.notes["measured_only"] = True
        plan.notes["n_real"] = len(cols)
    return plan


def single_size_plan(instance: Instance, limits: Limits, surrogate: Surrogate) -> CutPlan | None:
    """Round 2 (R2-B): one-size-per-marker exact plan; always available (max_sets = 1, single-size orders, orders
    whose quantities have gcd 1). One-set markers always cover any quantity, so only a table shorter than one set
    (or an empty order) gives None. MILP first, a closed-form cover (best divisor per size) when it fails."""
    sizes = instance.sizes()
    if not sizes:
        return None
    cap = int(limits.max_sets) if limits.max_sets else DEFAULT_MAX_SETS_CAP
    cols: list[Column] = []
    ext = piece_extents(instance)
    for s in sizes:
        D = int(instance.order[s])
        top = max(1, min(cap, D))
        ns = set(range(1, min(top, FULL_ENUM_SETS) + 1)) | {n for n in range(1, top + 1) if D % n == 0}
        for n in sorted(ns):
            c = make_column(instance, surrogate, {s: n}, "", ext)
            if column_fits_table(c, limits.max_table_len):
                cols.append(c)
    if not cols:
        return None
    plan = _run(instance, "single_size_baseline", cols, limits, 0.5)
    if plan is not None:
        plan.notes["single_size_fallback"] = False
        return plan
    markers: list[PlanMarker] = []                      # closed form: one marker per size, n | D, least fabric
    for s in sizes:
        D = int(instance.order[s])
        divs = [c for c in cols if set(c.ratio) == {s} and D % c.n_sets == 0]
        if not divs:
            return None
        c = min(divs, key=lambda c: (c.length / c.n_sets, -c.n_sets))
        h = D // c.n_sets
        markers.append(PlanMarker(dict(c.ratio), h, split_spreads(h, limits.max_plies), c.length, c))
    markers.sort(key=lambda pm: (-pm.plies * pm.est_len, tuple(sorted(pm.ratio.items()))))
    fabric = sum(pm.plies * pm.est_len for pm in markers)
    eff = instance.order_area / (instance.W * fabric) if fabric > 0 else 0.0
    return CutPlan("single_size_baseline", markers, fabric, eff, True,
                   {"n_columns": len(cols), "single_size_fallback": True})


def suggest_ratio(instance: Instance, limits: Limits, surrogate: Surrogate) -> dict[str, int]:
    """Statement 1.3 'phần mềm gợi ý': sets per size for one marker (the dominant marker of the best plan)."""
    columns = generate_columns(instance, limits, surrogate)
    plan = _run(instance, "high_eff_ratio", columns, limits, MILP_TIME_S)
    if plan is not None and plan.markers:
        top = max(plan.markers, key=lambda m: m.plies * m.est_len)
        return dict(top.ratio)
    # fallback: proportional to the order, as many sets as the limits allow
    cap = int(limits.max_sets or DEFAULT_MAX_SETS_CAP)
    sizes = instance.sizes()
    D = [int(instance.order[s]) for s in sizes]
    for n in range(cap, 0, -1):
        v = _proportional(D, n)
        ratio = {s: c for s, c in zip(sizes, v) if c}
        if ratio and (not limits.max_table_len or surrogate.est_len(ratio) <= TABLE_MARGIN * limits.max_table_len):
            return ratio
    return {sizes[0]: 1} if sizes else {}
