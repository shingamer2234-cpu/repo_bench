"""Tests of the COP planner (owner: SA-2): surrogate, columns, exact MILP, strategies, limits. Pure planning."""
from __future__ import annotations

import time

import pytest

from finals_core.cop import (DEFAULT_STRATEGIES, STRATEGY_NAMES, Surrogate, build_plans, generate_columns, k_scales,
                             plan_measured_only, propose_limits, replan_with_real, single_size_plan, solve_cop_milp,
                             split_spreads, suggest_ratio)
from finals_core.cop import strategies as strat_mod
from finals_core.cop.milp_planner import plan_signature
from finals_core.schema import Instance, Limits, ratio_key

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
    # round 2 (R2-N learning curve fitted on 790 V1 nests + SA-3): 228 is a low-fill dataset, ~79-80 % at 8 s
    assert 0.76 < sur.est_eff(r4) < 0.84 and 0.76 < sur.est_eff(r8) < 0.84
    assert sur.est_eff({"M": 1}) < sur.est_eff({"M": 2}) < sur.est_eff(r4)           # end effects of small markers
    assert sur.est_len(r4) == pytest.approx(inst.ratio_area(r4) / (inst.W * sur.est_eff(r4)))
    e = {m: Surrogate(inst, m).est_eff(r4) for m in ("free_180", "bundle_one_way", "one_way")}
    assert e["free_180"] > e["bundle_one_way"] > e["one_way"]
    assert 0.015 <= e["free_180"] - e["one_way"] <= 0.04
    assert 0.004 <= e["free_180"] - e["bundle_one_way"] <= 0.02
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
    # with the round-2 learning-curve surrogate HiGHS needs more than the default 2 s to prove a 2-marker cover
    capped = solve_cop_milp(inst, cols, Limits(), max_markers=2, time_limit_s=10.0)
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


# ---------------------------------------------------------------------------------------------------------------------
# round 2 (R2-B): propose_limits(time_budget_s), k_scales, build_plans(k_caps), replan_with_real(pessimism),
# plan_measured_only, single_size_plan
# ---------------------------------------------------------------------------------------------------------------------
def _pieces_per_set(inst):
    return max(inst.kit_pieces(s) for s in inst.sizes())


def test_propose_limits_time_budget(datasets):
    for name, inst in datasets.items():
        pcs = _pieces_per_set(inst)
        short, why = propose_limits(inst, Limits(), MODE, time_budget_s=20)
        long_, _ = propose_limits(inst, Limits(), MODE, time_budget_s=90)
        assert short.max_sets * pcs <= 160 or short.max_sets == 4, name          # <= ~150-160 pieces per marker
        if pcs > 8:
            assert 6 <= short.max_sets <= 8, name
            assert 10 <= long_.max_sets <= 14, name
        else:                                                                    # few pieces per set: larger K kept
            assert 8 < short.max_sets <= 16 and 14 < long_.max_sets <= 28, name
        prev = 0
        for t in (10, 20, 25, 30, 40, 50, 60, 90, 300):                          # never shrinks with more time
            lim, why = propose_limits(inst, Limits(), MODE, time_budget_s=t)
            assert lim.max_sets >= prev, (name, t)
            prev = lim.max_sets
            assert lim.max_plies and lim.max_table_len and all(why.values())
        mid, _ = propose_limits(inst, Limits(), MODE, time_budget_s=42)
        assert short.max_sets <= mid.max_sets <= long_.max_sets
        assert "giây" in why["max_sets"] and any(ch in why["max_sets"] for ch in "ăâêôơưđạảãấầ")


def test_propose_limits_time_budget_user_and_table(datasets):
    inst = datasets["228"]
    lim, why = propose_limits(inst, Limits(max_sets=5), MODE, time_budget_s=90)
    assert lim.max_sets == 5 and "người dùng" in why["max_sets"]
    free, _ = propose_limits(inst, Limits(), MODE, time_budget_s=90)
    tight, why = propose_limits(inst, Limits(max_table_len=5000.0), MODE, time_budget_s=90)
    assert tight.max_sets < free.max_sets and "bàn cắt" in why["max_sets"]
    assert Surrogate(inst, MODE).est_len({"S": tight.max_sets}) > 0
    # the proposed table fits the proposed marker, and plans exist
    plans = build_plans(inst, free, Surrogate(inst, MODE))
    assert plans and all(m.est_len <= free.max_table_len for p in plans for m in p.markers)
    # a tiny order cannot have more sets than it has
    tiny = Instance("tiny", inst.W, {"S": 3, "M": 2}, inst.pieces)
    lim, _ = propose_limits(tiny, Limits(), MODE, time_budget_s=90)
    assert lim.max_sets <= 5
    # no budget: the V1 rule is unchanged
    assert propose_limits(inst, Limits(), MODE)[0] == propose_limits(inst, Limits(), MODE, time_budget_s=None)[0]


def test_k_scales(datasets):
    for name, inst in datasets.items():
        for t in (20, 90):
            lim, _ = propose_limits(inst, Limits(), MODE, time_budget_s=t)
            ks = k_scales(inst, lim, time_budget_s=t)
            assert ks == sorted(set(ks)) and 2 <= len(ks) <= 3, (name, t, ks)
            assert all(1 <= k <= lim.max_sets for k in ks) and ks[-1] == lim.max_sets, (name, t, ks)
            assert ks[0] >= 4
        k20 = k_scales(inst, Limits(100, 10, None), time_budget_s=20)         # user max_sets 10 at 20 s: not blindly 10
        k90 = k_scales(inst, Limits(100, 10, None), time_budget_s=90)
        assert max(k20) <= (8 if _pieces_per_set(inst) > 8 else 10) and max(k20) <= max(k90) <= 10, name
    inst = datasets["228"]
    assert k_scales(inst, Limits(max_sets=1), time_budget_s=60) == [1]
    assert k_scales(inst, Limits(max_sets=3), time_budget_s=60) == [3]
    assert k_scales(inst, Limits(max_sets=5), time_budget_s=60) == [4, 5]
    assert k_scales(inst, Limits(), time_budget_s=60)[-1] >= 10                # max_sets empty: the budget decides
    assert k_scales(inst, Limits(max_sets=14), time_budget_s=None) == k_scales(inst, Limits(max_sets=14), time_budget_s=60)
    short_table = k_scales(inst, Limits(max_sets=14, max_table_len=5000.0), time_budget_s=90)
    assert short_table[-1] < k_scales(inst, Limits(max_sets=14), time_budget_s=90)[-1]
    # a bigger piece / vertex load gives smaller K at the same budget
    dense = {n: k_scales(d, Limits(max_sets=14), time_budget_s=20)[-1] for n, d in datasets.items()}
    assert dense["9968"] < dense["PPJ-QJM-002-100CT"]


@pytest.fixture(scope="module")
def k_planned(datasets):
    """name -> (limits, k scales, plans, seconds) for the 20 s budget."""
    out = {}
    for name, inst in datasets.items():
        lim, _ = propose_limits(inst, Limits(), MODE, time_budget_s=20)
        ks = k_scales(inst, lim, time_budget_s=20)
        sur = Surrogate(inst, MODE)
        t = time.perf_counter()
        plans = build_plans(inst, lim, sur, DEFAULT_STRATEGIES, k_caps=ks)
        out[name] = (lim, ks, plans, time.perf_counter() - t)
    return out


def test_build_plans_k_caps_exact_and_bounded(datasets, k_planned):
    for name, inst in datasets.items():
        lim, ks, plans, _ = k_planned[name]
        assert 3 <= len(plans) <= strat_mod.MAX_PLANS, name
        assert len({plan_signature(p) for p in plans}) == len(plans) or len({plan_signature(p) for p in plans}) >= 3
        labels = [(p.strategy, p.notes["k_cap"]) for p in plans]
        assert len(set(labels)) == len(labels), name
        assert {p.notes["k_cap"] for p in plans} <= set(ks) and ks[-1] in {p.notes["k_cap"] for p in plans}
        assert {p.strategy for p in plans} <= set(DEFAULT_STRATEGIES)
        for p in plans:
            cap_lim = Limits(lim.max_plies, p.notes["k_cap"], lim.max_table_len)
            assert_exact(inst, p, cap_lim)                                       # every marker has <= its K cap sets
            assert all(sum(m.ratio.values()) <= p.notes["k_cap"] for m in p.markers)
        # plans of smaller caps were deduplicated against the larger ones
        small = [p for p in plans if p.notes["k_cap"] != ks[-1]]
        big = {plan_signature(p) for p in plans if p.notes["k_cap"] == ks[-1]}
        assert all(plan_signature(p) not in big for p in small), name
        assert len({p.notes["k_cap"] for p in plans}) >= (2 if len(ks) > 1 and name != "dev3-105-pcs" else 1), name


def test_build_plans_k_caps_runtime(datasets, k_planned):
    for name, inst in datasets.items():
        lim, ks, _, secs = k_planned[name]
        if secs >= 2.5:                                                          # shared laptop: allow one retry
            t = time.perf_counter()
            build_plans(inst, lim, Surrogate(inst, MODE), DEFAULT_STRATEGIES, k_caps=ks)
            secs = time.perf_counter() - t
        assert secs < 2.5, (name, secs)


def test_build_plans_k_caps_other_budgets(datasets):
    """90 s scales, the stress limits and max_plans."""
    for name in ("228", "9968", "dev3-105-pcs"):
        inst = datasets[name]
        sur = Surrogate(inst, MODE)
        lim, _ = propose_limits(inst, Limits(), MODE, time_budget_s=90)
        ks = k_scales(inst, lim, time_budget_s=90)
        plans = build_plans(inst, lim, sur, k_caps=ks)
        assert len(plans) >= 3 and all(p.notes["k_cap"] in ks for p in plans)
        for p in plans:
            assert_exact(inst, p, Limits(lim.max_plies, p.notes["k_cap"], lim.max_table_len))
        few = build_plans(inst, lim, sur, DEFAULT_STRATEGIES, k_caps=ks, max_plans=3)
        assert 1 <= len(few) <= 3
        t = time.perf_counter()
        st = build_plans(inst, STRESS, sur, DEFAULT_STRATEGIES, k_caps=[4, 5, 6, 12])    # 12 > max_sets is ignored
        assert time.perf_counter() - t < 2.5
        assert {p.notes["k_cap"] for p in st} <= {4, 5, 6} and len(st) >= 3
        for p in st:
            assert_exact(inst, p, STRESS)


def test_build_plans_without_k_caps_unchanged(datasets, planned):
    inst = datasets["228"]
    lim, plans, _ = planned["228"]
    assert [p.notes["k_cap"] for p in plans] == [None] * len(plans)


def test_high_eff_plan_is_compact(datasets, planned):
    """The minimum-fabric plan must not shatter into dozens of markers (a time-limited MILP incumbent did)."""
    for name in datasets:
        p = {p.strategy: p for p in planned[name][1]}["high_eff_ratio"]
        assert len(p.markers) <= 12, (name, len(p.markers))


def _plan_with_real(inst, lim, factor=1.0):
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, lim, sur)
    plan = build_plans(inst, lim, sur, ("high_eff_ratio",))[0]
    real = {m.column.key: m.est_len * factor for m in plan.markers}
    return cols, plan, real


def test_plan_measured_only_uses_only_measured_columns(datasets):
    inst = datasets["228"]
    lim = Limits(100, 7, 9000.0)
    cols, plan, real = _plan_with_real(inst, lim, 1.01)
    p = plan_measured_only(inst, cols, lim, real)
    assert p is not None and p.strategy == "measured_only" and p.notes["measured_only"]
    assert_exact(inst, p, lim)
    assert {m.column.key for m in p.markers} <= set(real)
    for m in p.markers:
        assert m.est_len == pytest.approx(real[m.column.key])                    # real lengths, no estimate
    assert p.est_fabric_mm <= plan.est_fabric_mm * 1.0101                        # the plan's own markers are feasible
    assert all(c.real_len is None for c in cols)                                 # inputs not mutated
    # Column.real_len alone (not in real_lengths) also counts as measured
    import dataclasses
    cols2 = [dataclasses.replace(c, real_len=real[c.key]) if c.key in real else c for c in cols]
    p2 = plan_measured_only(inst, cols2, lim, {})
    assert p2 is not None and {m.column.key for m in p2.markers} <= set(real)
    # a measured ratio that is not among the columns is still usable
    p3 = plan_measured_only(inst, [], lim, real)
    assert p3 is not None and {m.column.key for m in p3.markers} <= set(real)
    # nothing measured, or the measured columns cannot cover the order exactly: None
    assert plan_measured_only(inst, cols, lim, {}) is None
    one = {next(iter(real)): 5000.0}
    assert plan_measured_only(inst, cols, lim, one) is None or len(one) == 1 and inst.sizes() == list(dict(next(iter(one))))
    # real lengths longer than the table are dropped
    assert plan_measured_only(inst, cols, lim, {k: 9500.0 for k in real}) is None
    # marker cost: fewer markers
    cost = plan_measured_only(inst, cols, lim, real, marker_cost_mm=0.05 * inst.ideal_length_mm())
    assert cost is not None and len(cost.markers) <= len(p.markers)


def test_plan_measured_only_all_datasets_strategies_caps(datasets, k_planned):
    """Measuring every marker of a plan makes that plan reproducible from measured columns only."""
    for name, inst in datasets.items():
        lim, ks, plans, _ = k_planned[name]
        for plan in plans[:4]:
            real = {m.column.key: m.est_len * 1.02 for m in plan.markers}
            p = plan_measured_only(inst, [], lim, real)
            assert p is not None, (name, plan.strategy)
            assert_exact(inst, p, lim)
            assert {m.column.key for m in p.markers} <= set(real)
            assert p.est_fabric_mm <= plan.est_fabric_mm * 1.0201 + 1e-6


def test_pessimism_changes_the_plan(datasets):
    """Measured markers are 1 % longer than estimated. Without pessimism the MILP trades them for an unmeasured plan
    that looks 1 % better; with 2.5 pp it keeps the measured markers."""
    inst = datasets["228"]
    lim = Limits(100, 7, 9000.0)
    cols, plan, real = _plan_with_real(inst, lim, 1.01)
    # generous MILP limits: under a loaded machine the default limit can stop HiGHS early (flaky in the full suite)
    plain = replan_with_real(inst, "high_eff_ratio", cols, lim, real, time_limit_s=3.0)
    pess = replan_with_real(inst, "high_eff_ratio", cols, lim, real, pessimism_pp=2.5, time_limit_s=3.0)
    assert plain is not None and pess is not None
    assert_exact(inst, plain, lim)
    assert_exact(inst, pess, lim)
    assert pess.notes["pessimism_pp"] == 2.5 and plain.notes["pessimism_pp"] == 0.0
    assert {m.column.key for m in pess.markers} <= set(real)                     # only measured markers
    assert {m.column.key for m in plain.markers} - set(real)                      # optimistic plan used unmeasured ones
    assert plan_signature(plain) != plan_signature(pess)
    # the penalty is on unmeasured columns only: lengths of unmeasured markers are longer by about eff / (eff - pp)
    pm = replan_with_real(inst, "min_markers", cols, lim, {}, pessimism_pp=2.5)
    base = {c.key: c for c in cols}
    for m in pm.markers:
        c = base[m.column.key]
        assert m.est_len == pytest.approx(c.est_len * c.est_eff / (c.est_eff - 0.025))
    assert all(c.real_len is None for c in cols)
    # pessimism 0 reproduces the V1 behaviour (plan identical to the one without the argument)
    a = replan_with_real(inst, "high_eff_ratio", cols, lim, real, time_limit_s=3.0)
    b = replan_with_real(inst, "high_eff_ratio", cols, lim, real, pessimism_pp=0.0, time_limit_s=3.0)
    assert plan_signature(a) == plan_signature(b)


def test_replan_marker_cost_override(datasets):
    inst = datasets["9968"]
    lim = Limits(100, 10, 12000.0)
    cols = generate_columns(inst, lim, Surrogate(inst, MODE))
    free = replan_with_real(inst, "high_eff_ratio", cols, lim, {}, marker_cost_mm=0.0)
    few = replan_with_real(inst, "high_eff_ratio", cols, lim, {}, marker_cost_mm=0.05 * inst.ideal_length_mm())
    assert_exact(inst, free, lim)
    assert_exact(inst, few, lim)
    assert len(few.markers) <= len(free.markers) and few.est_fabric_mm >= free.est_fabric_mm * 0.999
    # the pipeline value 0.002 * ideal: exact and fast
    t = time.perf_counter()
    p = replan_with_real(inst, "high_eff_ratio", cols, lim, {}, pessimism_pp=2.5, marker_cost_mm=0.002 * inst.ideal_length_mm())
    assert time.perf_counter() - t < 1.0
    assert_exact(inst, p, lim)


def test_replan_keeps_measured_columns_in_pool(datasets):
    """A measured column that is bad for the LP must still be available (the pool is LP-pruned)."""
    inst = datasets["228"]
    lim = Limits(100, 10, 12000.0)
    cols = generate_columns(inst, lim, Surrogate(inst, MODE))
    tag = [c for c in cols if c.n_sets == 3][0]
    p = replan_with_real(inst, "min_markers", cols, lim, {tag.key: 10.0})        # absurdly good real length
    assert p is not None and tag.key in {m.column.key for m in p.markers}
    assert_exact(inst, p, lim)


def test_single_size_plan(datasets):
    for name, inst in datasets.items():
        for lim in (Limits(), Limits(max_plies=50, max_sets=1), Limits(max_plies=50, max_sets=3), STRESS,
                    Limits(100, 14, 20000.0)):
            plan = single_size_plan(inst, lim, Surrogate(inst, MODE))
            assert plan is not None, (name, lim)
            assert_exact(inst, plan, lim)
            assert plan.strategy == "single_size_baseline"
            assert all(len(m.ratio) == 1 for m in plan.markers)
            if lim.max_sets == 1:
                assert all(sum(m.ratio.values()) == 1 for m in plan.markers)
                assert len(plan.markers) == len(inst.sizes())


def test_single_size_plan_dev3_and_gcd1(datasets):
    dev3 = datasets["dev3-105-pcs"]
    plan = single_size_plan(dev3, Limits(max_sets=1), Surrogate(dev3, MODE))
    assert [(m.ratio, m.plies) for m in plan.markers] == [({"M": 1}, 105)]
    plan = single_size_plan(dev3, Limits(max_plies=50, max_sets=7), Surrogate(dev3, MODE))
    assert_exact(dev3, plan, Limits(max_plies=50, max_sets=7))
    base = datasets["228"]
    odd = Instance("odd", base.W, {"S": 7, "M": 11, "L": 13, "XL": 17}, base.pieces)      # gcd 1, primes
    for lim in (Limits(max_sets=1), Limits(max_sets=4), Limits(max_plies=5)):
        p = single_size_plan(odd, lim, Surrogate(odd, MODE))
        assert_exact(odd, p, lim)
    # a table shorter than one set: nothing to return
    assert single_size_plan(base, Limits(max_table_len=100.0), Surrogate(base, MODE)) is None
    assert single_size_plan(Instance("none", base.W, {}, base.pieces), Limits(), Surrogate(base, MODE)) is None


def test_single_size_plan_closed_form_fallback(datasets, monkeypatch):
    """When the MILP gives nothing, the best-divisor cover is exact and respects the limits."""
    monkeypatch.setattr(strat_mod, "_run", lambda *a, **k: None)
    for name in ("228", "dev3-105-pcs", "9968"):
        inst = datasets[name]
        for lim in (Limits(max_plies=50, max_sets=1), Limits(max_plies=50, max_sets=6, max_table_len=8000.0)):
            plan = single_size_plan(inst, lim, Surrogate(inst, MODE))
            assert plan is not None and plan.notes["single_size_fallback"]
            assert_exact(inst, plan, lim)


# ---------------------------------------------------------------------------------------------------------------------
# integrator bug (R2-L): the proposed table must hold the longest piece
# ---------------------------------------------------------------------------------------------------------------------
WIDE_INPUT = {"W": 1500, "order": {"M": 3}, "pieces": [
    {"id": "WIDE", "size": "M", "quantity": 1, "vertices": [[0, 0], [1499, 0], [1499, 40], [0, 40]]},
    {"id": "SQ", "size": "M", "quantity": 2, "vertices": [[0, 0], [150, 0], [150, 100], [0, 100]]}]}


@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
@pytest.mark.parametrize("budget", [None, 4, 20, 90])
def test_proposed_table_holds_longest_piece(mode, budget):
    from finals_core.schema import load_instance
    inst = load_instance(WIDE_INPUT, "wide")
    lim, why = propose_limits(inst, Limits(), mode, time_budget_s=budget)
    assert lim.max_table_len >= 1499.0 / strat_mod.TABLE_MARGIN - 1e-6 and lim.max_table_len % 500 == 0
    assert lim.max_sets <= 3 and all(why.values())
    sur = Surrogate(inst, mode)
    cols = generate_columns(inst, lim, sur)
    assert cols and all(1499.0 <= c.est_len <= lim.max_table_len for c in cols)          # estimate floors at the piece
    assert all(c.est_len * c.est_eff * inst.W == pytest.approx(c.area) for c in cols)
    ks = k_scales(inst, lim, time_budget_s=budget or 4)
    assert ks and ks[-1] == lim.max_sets
    plans = build_plans(inst, lim, sur, k_caps=ks)
    assert plans
    for p in plans:
        assert_exact(inst, p, lim)
        assert all(m.est_len >= 1499.0 for m in p.markers)
    assert single_size_plan(inst, lim, sur) is not None
    # an explicit user table keeps being respected; one that is too short never yields an empty scale list
    short = Limits(3, 3, 1000.0)
    assert k_scales(inst, short, time_budget_s=4) == [1]
    assert generate_columns(inst, short, sur) == [] and build_plans(inst, short, sur) == []


def test_columns_relax_margin_when_everything_is_dropped():
    from finals_core.schema import load_instance
    inst = load_instance(WIDE_INPUT, "wide")
    sur = Surrogate(inst, MODE)
    cols = generate_columns(inst, Limits(3, 3, 1510.0), sur)         # 1499 > 97 % of 1510, but it does fit the table
    assert cols and all(c.est_len <= 1510.0 for c in cols)


def test_proposed_table_all_datasets_holds_piece_and_one_set(datasets):
    from finals_core.cop.column_gen import piece_extents
    for name, inst in datasets.items():
        ext = piece_extents(inst)
        for t in (None, 4, 20, 90):
            lim, _ = propose_limits(inst, Limits(), MODE, time_budget_s=t)
            assert lim.max_table_len >= max(ext[s] for s in inst.sizes()), (name, t)
            assert generate_columns(inst, lim, Surrogate(inst, MODE)), (name, t)
