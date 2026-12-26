"""Tests of the COP planner (owner: SA-2): surrogate, columns, exact MILP, strategies, limits. Pure planning."""
from __future__ import annotations

import time

import pytest

from finals_core.cop import (STRATEGY_NAMES, Surrogate, build_plans, generate_columns, propose_limits,
                             replan_with_real, solve_cop_milp, split_spreads, suggest_ratio)
from finals_core.cop.milp_planner import plan_signature
from finals_core.schema import Limits, ratio_key

MODE = "free_180"
STRESS = Limits(max_plies=50, max_sets=6, max_table_len=8000.0)


def assert_exact(inst, plan, limits=None):
    """sum_m H_m c_ms == D_s for every size, spreads add up and respect the limits."""
    for s in inst.sizes():
        assert sum(m.plies * m.ratio.get(s, 0) for m in plan.markers) == inst.order[s], (plan.strategy, s)
    assert set(s for m in plan.markers for s in m.ratio) <= set(inst.sizes())
    for m in plan.markers:
        assert m.plies >= 1 and sum(m.spreads) == m.plies
        if limits is not None:
            if limits.max_plies:
                assert max(m.spreads) <= limits.max_plies
            if limits.max_sets:
                assert sum(m.ratio.values()) <= limits.max_sets
            if limits.max_table_len:
                assert m.est_len <= limits.max_table_len
    F = sum(m.plies * m.est_len for m in plan.markers)
    assert plan.est_fabric_mm == pytest.approx(F)
    assert plan.est_eff == pytest.approx(inst.order_area / (inst.W * F))


@pytest.fixture(scope="module")
def planned(datasets):
    """name -> (limits, plans, seconds) with the proposed limits; computed once."""
    out = {}
    for name, inst in datasets.items():
        lim, _ = propose_limits(inst, Limits(), MODE)
        sur = Surrogate(inst, MODE)
        t = time.perf_counter()
        plans = build_plans(inst, lim, sur)
        out[name] = (lim, plans, time.perf_counter() - t)
    return out


@pytest.fixture(scope="module")
def stressed(datasets):
    out = {}
    for name, inst in datasets.items():
        t = time.perf_counter()
        plans = build_plans(inst, STRESS, Surrogate(inst, MODE))
        out[name] = (plans, time.perf_counter() - t)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# split_spreads
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("H,mp,expect", [(130, 50, [44, 43, 43]), (130, None, [130]), (50, 50, [50]), (51, 50, [26, 25]),
                                         (100, 100, [100]), (1, 3, [1]), (7, 1, [1] * 7)])
def test_split_spreads(H, mp, expect):
    assert split_spreads(H, mp) == expect


def test_split_spreads_invariants():
    for H in range(1, 400, 7):
        for mp in (1, 7, 50, 100):
            sp = split_spreads(H, mp)
            assert sum(sp) == H and max(sp) <= mp
            assert len(sp) == -(-H // mp)                 # fewest spreads
            assert max(sp) - min(sp) <= 1                 # balanced


# ---------------------------------------------------------------------------------------------------------------------
# surrogate
# ---------------------------------------------------------------------------------------------------------------------
def test_surrogate_defaults(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    r4 = {"S": 1, "M": 1, "L": 1, "XL": 1}
    r8 = {"S": 2, "M": 2, "L": 2, "XL": 2}
    assert 0.81 < sur.est_eff(r4) < 0.84 and 0.81 < sur.est_eff(r8) < 0.84
    assert sur.est_eff({"M": 1}) < sur.est_eff({"M": 2}) < sur.est_eff(r4)           # end effects of small markers
    assert sur.est_len(r4) == pytest.approx(inst.ratio_area(r4) / (inst.W * sur.est_eff(r4)))
    e = {m: Surrogate(inst, m).est_eff(r4) for m in ("free_180", "bundle_one_way", "one_way")}
    assert e["free_180"] > e["bundle_one_way"] > e["one_way"]
    assert e["free_180"] - e["one_way"] == pytest.approx(0.03, abs=0.005)
    assert e["free_180"] - e["bundle_one_way"] == pytest.approx(0.01, abs=0.005)
    assert Surrogate(inst, "free_180", base_eff=0.7).est_eff(r4) == pytest.approx(0.7)


def test_surrogate_observe_and_refit(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    r4 = {"S": 1, "M": 1, "L": 1, "XL": 1}
    other = {"S": 3, "M": 3, "L": 2, "XL": 2}
    before = sur.est_len(other)
    sur.observe(r4, 3662.0)
    assert sur.est_len(r4) == 3662.0                                   # exact for the observed ratio
    assert sur.est_eff(r4) == pytest.approx(inst.ratio_area(r4) / (inst.W * 3662.0))
    sur.observe({"S": 2, "M": 2, "L": 2, "XL": 2}, 7361.0)
    sur2 = Surrogate(inst, "free_180")
    sur2.observe(r4, 3662.0)
    sur2.observe({"S": 2, "M": 2, "L": 2, "XL": 2}, 7361.0)
    assert sur.est_len(other) == sur2.est_len(other)                   # deterministic
    # observed worse than the prior: the others get longer, never an absurd efficiency
    bad = Surrogate(inst, "free_180")
    for r in (r4, {"S": 2, "M": 2, "L": 2, "XL": 2}, {"S": 2, "M": 1, "L": 1, "XL": 1}):
        bad.observe(r, inst.ratio_area(r) / (inst.W * 0.60))           # 60 % real
    assert bad.est_len(other) > before
    assert 0.45 <= bad.est_eff(other) < 0.82
    floor = Surrogate(inst, "free_180")
    for r in (r4, {"S": 2, "M": 2, "L": 2, "XL": 2}):
        floor.observe(r, inst.ratio_area(r) / (inst.W * 0.10))
    assert floor.est_eff(other) >= 0.45 and floor.est_eff({"M": 1}) >= 0.45


# ---------------------------------------------------------------------------------------------------------------------
# columns
# ---------------------------------------------------------------------------------------------------------------------
def test_columns_basic(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, Limits(), sur)
    assert len(cols) == 1000                                           # all 4-tuples with 1 <= sum <= 10, minus none
    assert len({c.key for c in cols}) == len(cols)
    for c in cols:
        assert 1 <= c.n_sets <= 10 and c.n_sets == sum(c.ratio.values())
        assert all(c.ratio[s] <= inst.order[s] for s in c.ratio)
        assert c.est_len == pytest.approx(c.area / (inst.W * c.est_eff))
        assert c.key == ratio_key(c.ratio) and c.length == c.est_len
    cols6 = generate_columns(inst, Limits(max_sets=6), sur)
    assert max(c.n_sets for c in cols6) == 6 and len(cols6) == 209
    assert len(generate_columns(inst, Limits(), sur, max_sets_cap=4)) == 69
    single = generate_columns(inst, Limits(), sur, single_size_only=True)
    assert single and all(len(c.ratio) == 1 for c in single)


def test_columns_table_and_cap(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, Limits(max_table_len=5000.0), sur)
    assert cols and all(c.est_len <= 0.97 * 5000.0 for c in cols)
    assert generate_columns(inst, Limits(max_table_len=500.0), sur) == []
    small = generate_columns(inst, Limits(), sur, max_columns=100)
    assert len(small) <= 120 and any(c.n_sets == 1 for c in small)
    big = generate_columns(inst, Limits(max_sets=30), sur)             # > 12 sets: structured subset, still bounded
    assert max(c.n_sets for c in big) == 30 and len(big) < 5000


def test_columns_gcd_proportional(datasets):
    inst = datasets["dev3-105-pcs"]                                    # one size, order 105 = 3 * 5 * 7
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, Limits(max_sets=10), sur)
    assert [c.n_sets for c in cols] == list(range(1, 11)) and all(set(c.ratio) == {"M"} for c in cols)
    cols = generate_columns(inst, Limits(max_sets=20), sur)
    assert max(c.n_sets for c in cols) == 20
    # a 3-size order whose D/g is small: the proportional ratio is a column even with a big cap
    from finals_core.schema import Instance
    base = datasets["228"]
    inst2 = Instance("p", base.W, {"S": 6, "M": 6, "L": 4, "XL": 2}, base.pieces)
    cols = generate_columns(inst2, Limits(max_sets=9), Surrogate(inst2, MODE))
    assert ratio_key({"S": 3, "M": 3, "L": 2, "XL": 1}) in {c.key for c in cols}


# ---------------------------------------------------------------------------------------------------------------------
# MILP
# ---------------------------------------------------------------------------------------------------------------------
def test_milp_examples(ex1, ex2):
    for inst, _ in (ex1, ex2):
        sur = Surrogate(inst, MODE)
        cols = generate_columns(inst, Limits(), sur)
        plan = solve_cop_milp(inst, cols, Limits(max_plies=50))
        assert plan is not None
        assert_exact(inst, plan, Limits(max_plies=50))


def test_milp_marker_cost_and_max_markers(datasets):
    inst = datasets["9968"]
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, Limits(), sur)
    free = solve_cop_milp(inst, cols, Limits(), marker_cost_mm=0.0)
    few = solve_cop_milp(inst, cols, Limits(), marker_cost_mm=0.05 * inst.ideal_length_mm())
    capped = solve_cop_milp(inst, cols, Limits(), max_markers=2)
    for p in (free, few, capped):
        assert_exact(inst, p)
    assert len(few.markers) <= len(free.markers)
    assert len(capped.markers) <= 2
    assert free.est_fabric_mm <= capped.est_fabric_mm * 1.0005


def test_milp_infeasible(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, MODE)
    one_set = sur.est_len({"XL": 1})
    assert solve_cop_milp(inst, generate_columns(inst, Limits(), sur), Limits(max_table_len=one_set * 0.5)) is None
    assert solve_cop_milp(inst, [], Limits()) is None
    # columns exist, but an exact cover does not: only 2-set markers for an odd order
    from finals_core.schema import Instance
    odd = Instance("odd", inst.W, {"S": 3}, inst.pieces)
    cols = [c for c in generate_columns(odd, Limits(), Surrogate(odd, MODE)) if c.n_sets == 2]
    assert cols and solve_cop_milp(odd, cols, Limits()) is None


# ---------------------------------------------------------------------------------------------------------------------
# strategies
# ---------------------------------------------------------------------------------------------------------------------
def test_strategy_names():
    assert STRATEGY_NAMES == ("min_markers", "max_synergy_long", "high_eff_ratio", "balanced_factory",
                              "single_size_baseline")


def test_plans_exact_all_datasets(datasets, planned):
    assert len(datasets) == 11
    for name, inst in datasets.items():
        lim, plans, _ = planned[name]
        assert [p.strategy for p in plans] == list(STRATEGY_NAMES), name
        for p in plans:
            assert p.feasible
            assert_exact(inst, p, lim)


def test_plans_distinct(datasets, planned):
    for name in datasets:
        sigs = {plan_signature(p) for p in planned[name][1]}
        assert len(sigs) >= 3, name
    sigs = {plan_signature(p) for p in planned["dev3-105-pcs"][1]}
    assert len(sigs) >= 3


def test_dev3_single_size(datasets, planned):
    inst = datasets["dev3-105-pcs"]
    lim, plans, _ = planned["dev3-105-pcs"]
    assert inst.sizes() == ["M"]
    assert len({(tuple(m.ratio.items()), m.plies) for p in plans for m in p.markers}) >= 3
    assert len({sum(m.ratio["M"] for m in p.markers) for p in plans}) >= 2 or len({p.n_spreads for p in plans}) >= 2


def test_strategy_character(datasets, planned):
    """high_eff_ratio is the minimum-fabric plan; min_markers has the fewest markers; baseline is single-size."""
    for name, inst in datasets.items():
        plans = {p.strategy: p for p in planned[name][1]}
        best = min(p.est_fabric_mm for p in plans.values())
        assert plans["high_eff_ratio"].est_fabric_mm <= best * 1.003, name
        assert all(len(m.ratio) == 1 for m in plans["single_size_baseline"].markers), name
        assert all(sum(m.ratio.values()) <= 6 for m in plans["balanced_factory"].markers), name
        assert len(plans["min_markers"].markers) <= len(plans["high_eff_ratio"].markers), name


def test_limits_respected_stress(datasets, stressed):
    for name, inst in datasets.items():
        plans, _ = stressed[name]
        assert len(plans) >= 3, name
        assert len({plan_signature(p) for p in plans}) >= 3, name
        for p in plans:
            assert_exact(inst, p, STRESS)
            assert all(m.est_len <= 0.97 * STRESS.max_table_len + 1e-6 for m in p.markers)


def test_infeasible_limits_return_none_or_empty(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, MODE)
    lim = Limits(max_plies=50, max_sets=6, max_table_len=sur.est_len({"XL": 1}) * 0.5)   # shorter than one set
    assert build_plans(inst, lim, sur) == []
    assert replan_with_real(inst, "high_eff_ratio", [], lim, {}) is None


def test_runtime_and_table(datasets, planned, stressed, capsys):
    rows = ["dataset            strategy               markers spreads  est F m  est eff"]
    for name in datasets:
        for p in planned[name][1]:
            rows.append("%-18s %-22s %7d %7d %8.1f %7.2f%%" % (name, p.strategy, len(p.markers), p.n_spreads,
                                                              p.est_fabric_mm / 1000, 100 * p.est_eff))
    with capsys.disabled():
        print("\n" + "\n".join(rows))
    for name, inst in datasets.items():
        secs = planned[name][2]
        if secs >= 2.0:                                               # shared laptop: allow one retry
            lim = planned[name][0]
            t = time.perf_counter()
            build_plans(inst, lim, Surrogate(inst, MODE))
            secs = time.perf_counter() - t
        assert secs < 2.0, (name, secs)
        assert stressed[name][1] < 2.5, (name, stressed[name][1])


# ---------------------------------------------------------------------------------------------------------------------
# propose_limits, replan_with_real, suggest_ratio
# ---------------------------------------------------------------------------------------------------------------------
def test_propose_limits(datasets):
    inst = datasets["228"]
    lim, why = propose_limits(inst, Limits(), MODE)
    assert 1 <= lim.max_sets <= 10 and lim.max_sets * 22 <= 250 + 22
    assert lim.max_plies == 100
    sur = Surrogate(inst, MODE)
    assert lim.max_table_len % 500 == 0 and lim.max_table_len > 3000
    assert set(why) == {"max_plies", "max_sets", "max_table_len"} and all(why.values())
    assert any(ch in "".join(why.values()) for ch in "ăâêôơưđạảãấầẩẫậắằẳẵặẹẻẽếềểễệ")      # Vietnamese text
    # user values are kept, the others proposed
    lim2, why2 = propose_limits(inst, Limits(max_plies=30, max_sets=4, max_table_len=9000.0), MODE)
    assert lim2 == Limits(30, 4, 9000.0) and "người dùng" in why2["max_sets"]
    lim3, _ = propose_limits(inst, Limits(max_sets=5), MODE)
    assert lim3.max_sets == 5 and lim3.max_plies == 100
    # the proposed table fits the proposed max_sets marker
    plans = build_plans(inst, lim, sur)
    assert plans


def test_propose_limits_small_orders(datasets):
    lim, why = propose_limits(datasets["dev3-105-pcs"], Limits(), MODE)
    assert lim.max_plies == 100 and "một bàn trải" not in why["max_plies"]
    from finals_core.schema import Instance
    inst = datasets["dev3-105-pcs"]
    tiny = Instance("tiny", inst.W, {"M": 40}, inst.pieces)
    lim, why = propose_limits(tiny, Limits(), MODE)
    assert lim.max_plies == 40 and "một bàn trải" in why["max_plies"]
    lim, _ = propose_limits(datasets["228"], Limits(max_table_len=4000.0), MODE)       # a short table limits n_sets
    assert lim.max_sets < 10


def test_replan_with_real(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, MODE)
    lim = Limits(max_plies=100, max_sets=8, max_table_len=9000.0)
    cols = generate_columns(inst, lim, sur)
    plan = build_plans(inst, lim, sur, ("high_eff_ratio",))[0]
    top = max(plan.markers, key=lambda m: m.plies * m.est_len)
    key = top.column.key
    n_cols = len(cols)
    # real length of the top marker is far longer than the table: that column must disappear
    p2 = replan_with_real(inst, "high_eff_ratio", cols, lim, {key: 9500.0})
    assert p2 is not None and key not in {m.column.key for m in p2.markers}
    assert_exact(inst, p2, lim)
    assert len(cols) == n_cols and all(c.real_len is None for c in cols)          # inputs not mutated
    # a real length shorter than the estimate is used as is
    real = {key: top.est_len * 0.9}
    p3 = replan_with_real(inst, "high_eff_ratio", cols, lim, real)
    assert p3 is not None
    assert_exact(inst, p3, lim)
    used = {m.column.key: m for m in p3.markers}
    if key in used:
        assert used[key].est_len == pytest.approx(real[key])
    # every strategy re-plans
    for name in STRATEGY_NAMES:
        p = replan_with_real(inst, name, cols, lim, {key: top.est_len * 1.02})
        assert p is not None and p.strategy == name
        assert_exact(inst, p, lim)


def test_suggest_ratio(datasets):
    for name in ("228", "dev3-105-pcs", "9968"):
        inst = datasets[name]
        sur = Surrogate(inst, MODE)
        lim, _ = propose_limits(inst, Limits(), MODE)
        r = suggest_ratio(inst, lim, sur)
        assert r and 1 <= sum(r.values()) <= lim.max_sets
        assert all(0 < c <= inst.order[s] for s, c in r.items())
        assert sur.est_len(r) <= lim.max_table_len
    # impossible limits still give a (proportional) ratio instead of crashing
    inst = datasets["228"]
    r = suggest_ratio(inst, Limits(max_sets=3, max_table_len=100.0), Surrogate(inst, MODE))
    assert sum(r.values()) >= 1
