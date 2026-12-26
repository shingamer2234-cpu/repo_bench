"""Unit tests for LP-aware MILP pruning, Gilmore-Gomory LP dual pricing, exact few-marker plans,
and high-synergy column generation (finals_bolt5)."""
from __future__ import annotations

from dataclasses import replace
import math
import time

import numpy as np
import pytest
from scipy.optimize import linprog

from finals_core.cop import Surrogate, generate_columns, solve_cop_milp
from finals_core.cop.column_gen import Column, FULL_ENUM_SETS, _even_proportional, _proportional
from finals_core.cop import milp_planner
from finals_core.cop.milp_planner import (
    _prune_by_reduced_cost,
    lp_dual_prices,
    rank_by_reduced_cost,
    top_reduced_cost_columns,
)
from finals_core.schema import Instance, Limits, Piece, ratio_key


def _assert_exact(inst: Instance, plan, limits: Limits | None = None) -> None:
    assert plan is not None and plan.feasible
    for s in inst.sizes():
        assert sum(m.plies * m.ratio.get(s, 0) for m in plan.markers) == inst.order[s], (plan.strategy, s)
    for m in plan.markers:
        assert m.plies >= 1 and sum(m.spreads) == m.plies
        if limits is not None:
            if limits.max_plies:
                assert max(m.spreads) <= limits.max_plies
            if limits.max_sets:
                assert sum(m.ratio.values()) <= limits.max_sets
            if limits.max_table_len:
                assert m.est_len <= limits.max_table_len + 1e-6
    F = sum(m.plies * m.est_len for m in plan.markers)
    assert plan.est_fabric_mm == pytest.approx(F)
    assert plan.est_eff == pytest.approx(inst.order_area / (inst.W * F))


# ---------------------------------------------------------------------------------------------------------------------
# 1. LP-aware pruning
# ---------------------------------------------------------------------------------------------------------------------
def test_pruning_preserves_vital_low_efficiency_residual_column(datasets):
    """A vital low-efficiency residual column completing an optimal 2-marker plan must NOT be pruned away."""
    base = datasets["228"]
    # Exact 2-marker order: 40 * (2, 2, 2, 1) + 1 * (1, 1, 0, 1) == (81, 81, 80, 41).
    # Remainder (1, 1, 0, 1) cannot use any larger multi-set column, so (1, 1, 0, 1) is the unique
    # low-efficiency residual partner completing the optimal 2-marker plan.
    inst = Instance("resid_2m", base.W, {"S": 81, "M": 81, "L": 80, "XL": 41}, base.pieces)
    sur = Surrogate(inst, "free_180")
    cols = generate_columns(inst, Limits(max_sets=10), sur)
    assert len(cols) >= 500

    anchor_key = ratio_key({"S": 2, "M": 2, "L": 2, "XL": 1})   # U = 40
    resid_key = ratio_key({"S": 1, "M": 1, "XL": 1})            # completes 40*a + 1*b == D

    # Construct lengths so every generic column has high eff (~0.83), anchor `a` is ultra-efficient (0.91),
    # and vital residual `b` has deliberately LOW efficiency (0.71) so naive reduced-cost/eff pruning drops it.
    modified: list[Column] = []
    for c in cols:
        if c.key == anchor_key:
            eff = 0.91
            L = c.area / (inst.W * eff)
            modified.append(replace(c, est_len=L, est_eff=eff, real_len=None, meta={"tag": ""}))
        elif c.key == resid_key:
            eff = 0.71
            L = c.area / (inst.W * eff)
            modified.append(replace(c, est_len=L, est_eff=eff, real_len=None, meta={"tag": ""}))
        else:
            eff = 0.83 if c.n_sets >= 4 else (0.78 if c.n_sets >= 2 else 0.65)
            L = c.area / (inst.W * eff)
            modified.append(replace(c, est_len=L, est_eff=eff, real_len=None, meta={"tag": ""}))

    sizes = inst.sizes()
    D = np.array([inst.order[s] for s in sizes], dtype=float)
    cc = [(c, min(inst.order[s] // k for s, k in c.ratio.items())) for c in modified]

    pruned = _prune_by_reduced_cost(sizes, D, cc, None, 0.01 * inst.ideal_length_mm(), keep=40, W=inst.W)
    pruned_keys = {c.key for c, _ in pruned}
    assert anchor_key in pruned_keys
    assert resid_key in pruned_keys, "Vital low-efficiency residual column was pruned away!"

    # Solve with prune=40: must recover the exact optimal 2-marker plan 40*a + 1*b
    plan = solve_cop_milp(inst, modified, Limits(max_sets=10), marker_cost_mm=0.01 * inst.ideal_length_mm(), prune=40)
    _assert_exact(inst, plan, Limits(max_sets=10))
    assert len(plan.markers) == 2
    used = {m.column.key: m.plies for m in plan.markers}
    assert used == {anchor_key: 40, resid_key: 1}
    assert plan.est_eff > 0.89


def test_pruning_never_discards_measured_real_len_columns(datasets):
    """Columns with measured `real_len` must NEVER be discarded when mixed with unmeasured columns."""
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    cols = generate_columns(inst, Limits(max_sets=10), sur)
    assert len(cols) == 1000

    # Mark 5 columns as measured: 3 mediocre/terrible real_len, 2 strong real_len
    measured_keys = {
        ratio_key({"S": 1, "XL": 1}),
        ratio_key({"S": 2, "M": 1}),
        ratio_key({"L": 3, "XL": 2}),
        ratio_key({"S": 3, "M": 3, "L": 2, "XL": 2}),
        ratio_key({"S": 2, "M": 2, "L": 2, "XL": 1}),
    }
    bad_keys = {ratio_key({"S": 1, "XL": 1}), ratio_key({"S": 2, "M": 1})}

    mixed: list[Column] = []
    for c in cols:
        if c.key in bad_keys:
            # Deliberately terrible measured length (50% efficiency)
            mixed.append(replace(c, real_len=c.area / (inst.W * 0.50)))
        elif c.key in measured_keys:
            mixed.append(replace(c, real_len=c.area / (inst.W * 0.87)))
        else:
            mixed.append(c)

    sizes = inst.sizes()
    D = np.array([inst.order[s] for s in sizes], dtype=float)
    cc = [(c, min(inst.order[s] // k for s, k in c.ratio.items())) for c in mixed]
    pruned = _prune_by_reduced_cost(sizes, D, cc, None, 0.0, keep=40, W=inst.W)
    pruned_keys = {c.key for c, _ in pruned}
    assert measured_keys <= pruned_keys

    # Also verify solve_cop_milp uses the ultra-efficient measured column
    plan = solve_cop_milp(inst, mixed, Limits(max_sets=10), prune=40)
    _assert_exact(inst, plan, Limits(max_sets=10))
    assert plan.est_eff > 0.85


def test_pruning_never_discards_single_size_cover_columns(datasets):
    """Single-size cover columns (len(c.key) == 1) needed for exact feasibility must survive pruning."""
    base = datasets["228"]
    # Case 1: standard n_sets == 1 single-size cover columns
    sur = Surrogate(base, "free_180")
    cols = generate_columns(base, Limits(max_sets=10), sur)
    sizes = base.sizes()
    D = np.array([base.order[s] for s in sizes], dtype=float)
    cc = [(c, min(base.order[s] // k for s, k in c.ratio.items())) for c in cols]
    pruned = _prune_by_reduced_cost(sizes, D, cc, None, 0.0, keep=30, W=base.W)
    pruned_keys = {c.key for c, _ in pruned}
    for s in sizes:
        assert ratio_key({s: 1}) in pruned_keys

    # Case 2: only 2-set single-size covers exist (no n_sets==1), order is even
    inst_even = Instance("even", base.W, {"S": 20, "M": 20, "L": 20, "XL": 20}, base.pieces)
    cols_no1 = [c for c in generate_columns(inst_even, Limits(max_sets=8), Surrogate(inst_even, "free_180"))
                if c.n_sets >= 2]
    cc2 = [(c, min(inst_even.order[s] // k for s, k in c.ratio.items())) for c in cols_no1]
    pruned2 = _prune_by_reduced_cost(sizes, np.array([20.0] * 4), cc2, None, 0.0, keep=25, W=base.W)
    pruned2_keys = {c.key for c, _ in pruned2}
    for s in sizes:
        assert ratio_key({s: 2}) in pruned2_keys
    plan = solve_cop_milp(inst_even, cols_no1, Limits(max_sets=8), prune=25)
    _assert_exact(inst_even, plan, Limits(max_sets=8))


def test_large_fully_measured_pool_and_single_size_columns_survive(datasets):
    instance = datasets["228"]
    limits = Limits(max_sets=10)
    columns = generate_columns(instance, limits, Surrogate(instance, "free_180"))
    sizes, pool = milp_planner._filter_columns(instance, columns, limits)
    measured = [(replace(column, real_len=column.length), upper) for column, upper in pool]
    demand = np.array([instance.order[size] for size in sizes])
    assert len(measured) > 120
    assert _prune_by_reduced_cost(sizes, demand, measured, None, 0.0, 40) == measured
    retained = _prune_by_reduced_cost(sizes, demand, pool, None, 0.0, 40)
    assert {c.key for c, _ in pool if len(c.key) == 1} <= {c.key for c, _ in retained}


def test_two_markers_can_both_be_single_size(datasets):
    base = datasets["228"]
    instance = Instance("two_sizes", base.W, {"S": 25, "M": 37}, base.pieces)
    limits = Limits(max_sets=4)
    columns = generate_columns(instance, limits, Surrogate(instance, "free_180"), single_size_only=True)
    plan = solve_cop_milp(instance, columns, limits, max_markers=2)
    _assert_exact(instance, plan, limits)
    assert len(plan.markers) == 2


def test_pruning_keeps_lp_basic_columns_and_is_deterministic(datasets):
    """All positive LP basic columns survive pruning, and repeated calls return identical column order."""
    inst = datasets["9968"]
    sur = Surrogate(inst, "free_180")
    cols = generate_columns(inst, Limits(max_sets=10), sur)
    sizes = inst.sizes()
    D = np.array([inst.order[s] for s in sizes], dtype=float)
    cc = [(c, min(inst.order[s] // k for s, k in c.ratio.items())) for c in cols]

    # Solve continuous LP directly to identify basic columns
    A = np.array([[c.ratio.get(s, 0) for c, _ in cc] for s in sizes], dtype=float)
    L = np.array([c.length for c, _ in cc], dtype=float)
    U = [float(u) for _, u in cc]
    lp = linprog(L, A_eq=A, b_eq=D, bounds=[(0.0, u) for u in U], method="highs")
    assert lp.status == 0
    basic_keys = {cc[j][0].key for j in range(len(cc)) if lp.x[j] > 1e-9}
    assert basic_keys

    p1 = _prune_by_reduced_cost(sizes, D, cc, None, 0.0, keep=50, W=inst.W)
    p2 = _prune_by_reduced_cost(sizes, D, cc, None, 0.0, keep=50, W=inst.W)
    assert [c.key for c, _ in p1] == [c.key for c, _ in p2]
    assert basic_keys <= {c.key for c, _ in p1}


# ---------------------------------------------------------------------------------------------------------------------
# 2. Exact LP-dual pricing (lp_dual_prices & rank_by_reduced_cost)
# ---------------------------------------------------------------------------------------------------------------------
def test_lp_dual_prices_strong_duality_and_economics(datasets):
    """Dual prices satisfy strong LP duality sum(pi[s]*D[s]) == LP_opt and dual feasibility L_j >= a_j . pi."""
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    all_cols = generate_columns(inst, Limits(max_sets=10), sur)
    # Use a realistic measured subset (single-size + several mixed ratios with distinct measured lengths)
    measured_ratios = [
        {"S": 1}, {"M": 1}, {"L": 1}, {"XL": 1},
        {"S": 1, "M": 1, "L": 1, "XL": 1},
        {"S": 2, "M": 2, "L": 1, "XL": 1},
        {"S": 2, "M": 2, "L": 2, "XL": 1},
    ]
    key_set = {ratio_key(r) for r in measured_ratios}
    measured = [replace(c, real_len=c.est_len * (0.98 if c.n_sets >= 4 else 1.02))
                for c in all_cols if c.key in key_set]

    pi = lp_dual_prices(inst, measured, Limits(max_sets=10))
    assert pi is not None
    assert set(pi.keys()) == set(inst.sizes())
    assert all(v > 0.0 and math.isfinite(v) for v in pi.values())

    # Strong duality: sum_s pi[s] * D[s] == primal LP optimal fabric
    sizes = inst.sizes()
    D = np.array([inst.order[s] for s in sizes], dtype=float)
    A = np.array([[c.ratio.get(s, 0) for c in measured] for s in sizes], dtype=float)
    L = np.array([c.length for c in measured], dtype=float)
    lp = linprog(L, A_eq=A, b_eq=D, bounds=(0.0, None), method="highs")
    assert lp.status == 0
    dual_obj = sum(pi[s] * inst.order[s] for s in sizes)
    assert dual_obj == pytest.approx(lp.fun, rel=1e-6)

    # Dual feasibility: reduced cost >= 0 for every column in the measured LP
    for c in measured:
        rc = c.length - sum(pi[s] * k for s, k in c.ratio.items())
        assert rc >= -1e-6


def test_rank_by_reduced_cost_identifies_improving_candidates(datasets):
    """Unmeasured candidates with negative reduced cost are ranked most-negative first."""
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    all_cols = generate_columns(inst, Limits(max_sets=10), sur)

    # Measured pool: only small 1-set and 2-set markers (low efficiency ~0.71 - 0.76)
    measured = [replace(c, real_len=c.est_len) for c in all_cols if c.n_sets <= 2]
    measured_keys = {c.key for c in measured}
    pi = lp_dual_prices(inst, measured, Limits(max_sets=10))
    assert pi is not None

    # Inject one super-short candidate that must rank #1
    star_key = ratio_key({"S": 3, "M": 3, "L": 2, "XL": 2})
    cands = [
        replace(c, est_len=c.area / (inst.W * 0.92), est_eff=0.92) if c.key == star_key else c
        for c in all_cols
    ]

    ranked = rank_by_reduced_cost(inst, cands, measured, Limits(max_sets=10), top_k=15)
    assert len(ranked) == 15
    assert top_reduced_cost_columns(inst, cands, measured, Limits(max_sets=10), top_k=15) == ranked

    # Unmeasured only, sorted ascending (most negative first), exact formula match
    prev_rc = -math.inf
    for col, rc in ranked:
        assert col.key not in measured_keys
        expected_rc = col.est_len - sum(pi[s] * k for s, k in col.ratio.items())
        assert rc == pytest.approx(expected_rc, abs=1e-6)
        assert rc >= prev_rc - 1e-12
        prev_rc = rc

    assert ranked[0][0].key == star_key
    assert ranked[0][1] < -500.0

    # only_negative filter returns strictly negative reduced costs
    neg_only = rank_by_reduced_cost(inst, cands, measured, Limits(max_sets=10), top_k=50, only_negative=True)
    assert neg_only and all(rc < 0.0 for _, rc in neg_only)


def test_lp_dual_prices_and_ranking_guards(datasets, monkeypatch):
    """Graceful None / [] returns on empty pool, infeasible LP, or missing SciPy/HiGHS."""
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    cols = generate_columns(inst, Limits(max_sets=6), sur)

    # Empty measured columns
    assert lp_dual_prices(inst, [], Limits()) is None
    assert rank_by_reduced_cost(inst, cols, [], Limits(), top_k=10) == []
    assert rank_by_reduced_cost(inst, cols, cols[:10], Limits(), top_k=0) == []

    # Infeasible measured columns (size XL missing completely)
    no_xl = [c for c in cols if "XL" not in c.ratio]
    assert lp_dual_prices(inst, no_xl, Limits()) is None
    assert rank_by_reduced_cost(inst, cols, no_xl, Limits(), top_k=10) == []

    # Guard when scipy / HiGHS is absent
    monkeypatch.setattr(milp_planner, "_HAS_SCIPY", False)
    assert lp_dual_prices(inst, cols, Limits()) is None
    assert rank_by_reduced_cost(inst, cols, cols[:10], Limits(), top_k=10) == []
    # Pruning also degrades gracefully without scipy
    sizes = inst.sizes()
    D = np.array([inst.order[s] for s in sizes], dtype=float)
    cc = [(c, min(inst.order[s] // k for s, k in c.ratio.items())) for c in cols]
    pruned = _prune_by_reduced_cost(sizes, D, cc, None, 0.0, keep=30, W=inst.W)
    assert len(pruned) >= 30


# ---------------------------------------------------------------------------------------------------------------------
# 3. Exact order satisfaction & fast exact max_markers <= 2
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", ["9968", "228", "V3207-BLUE", "PPJ-QJM-002-100CT"])
def test_exact_max_markers_two_fast(datasets, name):
    """max_markers=2 finds exact optimal 2-marker plans fast without HiGHS big-M timeout."""
    inst = datasets[name]
    sur = Surrogate(inst, "free_180")
    cols = generate_columns(inst, Limits(max_sets=10), sur)
    t0 = time.perf_counter()
    plan = solve_cop_milp(inst, cols, Limits(max_sets=10), max_markers=2, time_limit_s=1.0)
    elapsed = time.perf_counter() - t0
    _assert_exact(inst, plan, Limits(max_sets=10))
    assert len(plan.markers) <= 2
    assert elapsed < 0.8


def test_exact_order_satisfaction_adversarial_orders(datasets):
    """Exactness on coprime/prime orders, heavily skewed orders, tight max_plies, and min_plies."""
    base = datasets["228"]
    cases = [
        ("primes", {"S": 17, "M": 23, "L": 19, "XL": 13}, Limits(max_plies=7, max_sets=8), 1),
        ("skewed", {"S": 200, "XL": 3}, Limits(max_plies=40, max_sets=10), 1),
        ("min_plies", {"S": 60, "M": 75, "L": 45, "XL": 30}, Limits(max_plies=30, max_sets=8), 5),
    ]
    for name, order, lim, mp in cases:
        inst = Instance(name, base.W, order, base.pieces)
        sur = Surrogate(inst, "free_180")
        cols = generate_columns(inst, lim, sur)
        plan = solve_cop_milp(inst, cols, lim, min_plies=mp, prune=60)
        _assert_exact(inst, plan, lim)
        for m in plan.markers:
            U = min(inst.order[s] // k for s, k in m.ratio.items())
            assert m.plies >= min(mp, U)

    # Infeasible max_markers=1 on coprime 2-size order
    coprime = Instance("coprime2", base.W, {"S": 17, "M": 23}, base.pieces)
    cols_c = generate_columns(coprime, Limits(max_sets=10), Surrogate(coprime, "free_180"))
    assert solve_cop_milp(coprime, cols_c, Limits(max_sets=10), max_markers=1) is None


# ---------------------------------------------------------------------------------------------------------------------
# 4. High-cap synergy column generation
# ---------------------------------------------------------------------------------------------------------------------
def test_generate_columns_high_cap_ppj_and_v3207(datasets):
    """High-cap generation (cap > FULL_ENUM_SETS) includes proportional multiples, even-parity ratios,
    balanced S+XL / M+L pairs, and exact GCD residual ratios."""
    ppj = datasets["PPJ-QJM-002-100CT"]
    sur_ppj = Surrogate(ppj, "free_180")
    cap = 16
    assert cap > FULL_ENUM_SETS
    cols = generate_columns(ppj, Limits(max_sets=cap), sur_ppj)
    keys = {c.key for c in cols}
    assert len(cols) < 5000
    assert max(c.n_sets for c in cols) == cap
    assert len(keys) == len(cols)

    sizes = ppj.sizes()
    D = [ppj.order[s] for s in sizes]
    # Proportional ratios & even-parity ratios at high n_sets > 12
    for n in (14, 15, 16):
        prop_v = _proportional(D, n)
        assert ratio_key({s: c for s, c in zip(sizes, prop_v) if c}) in keys
    for n in (14, 16):
        ev_v = _even_proportional(D, n)
        assert ev_v is not None
        assert ratio_key({s: c for s, c in zip(sizes, ev_v) if c}) in keys
        # Balanced S+XL and M+L pairs at high set counts
        assert ratio_key({"S": n // 2, "XL": n // 2}) in keys
        assert ratio_key({"M": n // 2, "L": n // 2}) in keys
    # Odd high set count includes both (7, 8) and (8, 7) S+XL pairs
    assert ratio_key({"S": 7, "XL": 8}) in keys
    assert ratio_key({"S": 8, "XL": 7}) in keys

    # V3207-BLUE: gcd=40, D/40 = (5, 7, 8, 7) (sum 27 > cap=14) -> exact 2-part decomposition in columns
    v32 = datasets["V3207-BLUE"]
    cols_v = generate_columns(v32, Limits(max_sets=14), Surrogate(v32, "free_180"))
    keys_v = {c.key for c in cols_v}
    # 40*(3, 4, 4, 3) + 40*(2, 3, 4, 4) = (200, 280, 320, 280)
    assert ratio_key({"S": 3, "M": 4, "L": 4, "XL": 3}) in keys_v
    assert ratio_key({"S": 2, "M": 3, "L": 4, "XL": 4}) in keys_v
    plan_v = solve_cop_milp(v32, cols_v, Limits(max_sets=14), max_markers=2)
    _assert_exact(v32, plan_v, Limits(max_sets=14))
    assert len(plan_v.markers) == 2


def test_generate_columns_cap_columns_preserves_synergy_and_residuals(datasets):
    """When max_columns trims the pool, high-synergy proportional ratios & balanced pairs survive."""
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    small = generate_columns(inst, Limits(max_sets=10), sur, max_columns=100)
    keys = {c.key for c in small}
    assert len(small) <= 120
    sizes = inst.sizes()
    D = [inst.order[s] for s in sizes]
    # Single-size covers protected
    for s in sizes:
        assert ratio_key({s: 1}) in keys
    # High-synergy proportional 10-set ratio (S3, M3, L2, XL2) survives trimming
    p10 = _proportional(D, 10)
    assert ratio_key({s: c for s, c in zip(sizes, p10) if c}) in keys
    # Balanced S+XL pair at n=10 survives trimming
    assert ratio_key({"S": 5, "XL": 5}) in keys


def test_generate_columns_many_sizes_bounded():
    """Orders with >= 6 sizes stay fast and bounded under cap=12 while remaining exact-MILP feasible."""
    sizes = ["XS", "S", "M", "L", "XL", "XXL"]
    order = {s: 20 + 5 * i for i, s in enumerate(sizes)}
    pieces = tuple(
        Piece("P1", s, 1, ((0.0, 0.0), (100.0 + 10.0 * i, 0.0), (100.0 + 10.0 * i, 120.0), (0.0, 120.0)))
        for i, s in enumerate(sizes)
    )
    inst = Instance("six_sizes", 1500.0, order, pieces)
    sur = Surrogate(inst, "free_180")
    t0 = time.perf_counter()
    cols = generate_columns(inst, Limits(max_sets=12), sur)
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5
    assert 0 < len(cols) <= 5000
    assert max(c.n_sets for c in cols) == 12
    plan = solve_cop_milp(inst, cols, Limits(max_sets=12), prune=80)
    _assert_exact(inst, plan, Limits(max_sets=12))
