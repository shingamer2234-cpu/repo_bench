"""Diverse cutting-plan strategies, limit proposals, feedback re-planning (owner: SA-2)."""
from __future__ import annotations

import dataclasses
import time
from math import ceil
from typing import Mapping

from ..schema import MODE_LABELS_VI, Instance, Limits
from .column_gen import (DEFAULT_MAX_SETS_CAP, TABLE_MARGIN, Column, _proportional, column_fits_table,
                         generate_columns)
from .milp_planner import CutPlan, plan_signature, solve_cop_milp
from .surrogate import Surrogate

STRATEGY_NAMES = ("min_markers", "max_synergy_long", "high_eff_ratio", "balanced_factory", "single_size_baseline")

PIECES_PER_MARKER = 250        # practical cap of pieces in one marker (nesting time / readability)
PRACTICAL_PLIES = 100
MILP_TIME_S = 0.3              # per MILP solve
BUILD_BUDGET_S = 1.4           # build_plans shares this many seconds between its MILP solves
MAX_DIVERSIFY = 6
Y_POOL = 60                    # columns kept (LP reduced cost) when a marker-count cost makes the MILP harder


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


def propose_limits(instance: Instance, user: Limits, mode: str) -> tuple[Limits, dict[str, str]]:
    """Proposed values for the limits the user left empty (+ a short reason per value). User values are kept."""
    sur = Surrogate(instance, mode)
    sizes = instance.sizes()
    total_sets = sum(int(instance.order[s]) for s in sizes) or 1
    per_set = max([instance.kit_pieces(s) for s in sizes] or [1])
    reasons: dict[str, str] = {}

    # --- max_sets: the n the surrogate says is most efficient, with <= ~250 pieces per marker -------------------
    if user.max_sets:
        max_sets = int(user.max_sets)
        reasons["max_sets"] = "Giữ giá trị người dùng nhập."
    else:
        n_pieces = max(1, PIECES_PER_MARKER // max(1, per_set))
        n_hi = max(1, min(n_pieces, DEFAULT_MAX_SETS_CAP, total_sets))
        n_fit = n_hi
        if user.max_table_len:                                  # the table limits how long a marker may be
            n_fit = 1
            for n in range(n_hi, 0, -1):
                if sur.est_len(_fit_sets(instance, sur, n)) <= TABLE_MARGIN * user.max_table_len:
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
        longest = sur.est_len(_fit_sets(instance, sur, max_sets))
        table = _round_up(longest / TABLE_MARGIN, 500.0)
        reasons["max_table_len"] = (f"Chiều dài ước tính của sơ đồ {max_sets} bộ dài nhất là {longest / 1000:.2f} m "
                                    f"(chế độ: {MODE_LABELS_VI.get(mode, mode)}), cộng biên an toàn và làm tròn lên "
                                    f"0,5 m thành {table / 1000:.1f} m.")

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


def _run(instance: Instance, strategy: str, columns: list[Column], limits: Limits, time_s: float) -> CutPlan | None:
    ideal = instance.ideal_length_mm()
    cap = _cap_of(limits, columns)
    sizes = instance.sizes()
    if strategy == "min_markers":
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=0.012 * ideal, time_limit_s=time_s, prune=Y_POOL,
                              strategy=strategy)
    if strategy == "high_eff_ratio":
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=0.0, time_limit_s=time_s,
                              strategy=strategy, mip_rel_gap=2e-4)
    if strategy == "max_synergy_long":
        w = {}
        for c in columns:
            f = 1.0
            if c.n_sets < cap - 1:
                f += 0.03 + 0.004 * (cap - 1 - c.n_sets)
            if len(sizes) > 1 and len(c.ratio) < min(len(sizes), 3):
                f += 0.02
            w[c.key] = f
        return solve_cop_milp(instance, columns, limits, marker_cost_mm=0.002 * ideal, time_limit_s=time_s, prune=Y_POOL,
                              strategy=strategy, weights=w)
    if strategy == "balanced_factory":
        small = [c for c in columns if c.n_sets <= min(cap, 6)]
        need = max(int(instance.order[s]) for s in sizes)
        for min_plies in (max(2, round(0.08 * need)), 1):
            p = solve_cop_milp(instance, small, limits, marker_cost_mm=0.003 * ideal, time_limit_s=time_s, prune=Y_POOL,
                               strategy=strategy, min_plies=min_plies)
            if p is not None:
                return p
        return None
    if strategy == "single_size_baseline":
        single = [c for c in columns if len(c.ratio) == 1]
        return solve_cop_milp(instance, single, limits, marker_cost_mm=0.001 * ideal, time_limit_s=time_s,
                              strategy=strategy)
    # unknown name: plain minimum fabric
    return solve_cop_milp(instance, columns, limits, time_limit_s=time_s, strategy=strategy)


def build_plans(instance: Instance, limits: Limits, surrogate: Surrogate,
                strategies: tuple[str, ...] = STRATEGY_NAMES) -> list[CutPlan]:
    """One feasible exact plan per strategy (>= 3 distinct plans for every dataset)."""
    t0 = time.perf_counter()
    columns = generate_columns(instance, limits, surrogate)
    by_name: dict[str, CutPlan] = {}
    seen: set[tuple] = set()
    # the pure minimum-fabric plan goes first, so the other strategies are the ones that get diversified
    order = sorted(dict.fromkeys(strategies), key=lambda s: s != "high_eff_ratio")

    def slot(k: int) -> float:       # time for one solve: an equal share of what is left for k more strategies
        return max(0.08, min(MILP_TIME_S, (BUILD_BUDGET_S - (time.perf_counter() - t0)) / max(1, k)))

    for idx, name in enumerate(order):
        plan = _run(instance, name, columns, limits, slot(len(order) - idx))
        if plan is None:
            continue
        plan.notes["n_columns"] = len(columns)
        tries = 0
        pool = columns
        while (plan_signature(plan) in seen and tries < MAX_DIVERSIFY
               and time.perf_counter() - t0 < BUILD_BUDGET_S - 0.15 * (len(order) - idx)):
            # same plan as an earlier strategy: forbid its biggest marker and re-solve
            top = max(plan.markers, key=lambda m: m.plies * m.est_len)
            pool = [c for c in pool if c.key != top.column.key] if top.column is not None else pool
            alt = _run(instance, name, pool, limits, slot(len(order) - idx))
            tries += 1
            if alt is None:
                break
            alt.notes["n_columns"] = len(pool)
            plan = alt
        sig = plan_signature(plan)
        plan.notes["distinct"] = sig not in seen
        plan.notes["diversify_tries"] = tries
        seen.add(sig)
        by_name[name] = plan
    return [by_name[n] for n in dict.fromkeys(strategies) if n in by_name]


def replan_with_real(instance: Instance, strategy: str, columns: list[Column], limits: Limits,
                     real_lengths: Mapping[tuple, float]) -> CutPlan | None:
    """Re-solve one strategy with the real nested lengths (columns longer than max_table_len dropped)."""
    cols: list[Column] = []
    for c in columns:
        L = real_lengths.get(c.key)
        c2 = dataclasses.replace(c, real_len=float(L)) if L else c
        if not column_fits_table(c2, limits.max_table_len):
            continue
        cols.append(c2)
    plan = _run(instance, strategy, cols, limits, 2 * MILP_TIME_S)
    if plan is not None:
        plan.notes["replanned"] = True
        plan.notes["n_real"] = sum(1 for c in cols if c.real_len is not None)
    return plan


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
