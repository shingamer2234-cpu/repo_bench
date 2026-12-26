"""The `max` profile: optimistic plan-and-nest search. The engine is replaced by the shelf nester (instant, always
valid) with an artificial seed-dependent shortfall, so the tests exercise the search and not spyrrow."""
from __future__ import annotations

import math
import threading
import time

import numpy as np
import pytest

from finals_core import nesting
from finals_core.checker import check_solution
from finals_core.cop.milp_planner import CutPlan, PlanMarker
from finals_core.nesting.spyrrow_engine import CONTINUE_SEP_STEP_MM, NestResult, build_specs, continuable, continue_sep_step
from finals_core.optimizer import FIRST_SEP_MM, SURVIVORS, Layout, LengthModel, Search, classify_archetype
from finals_core.pipeline import _Run, choose_theta, nest_single_marker, solve_order
from finals_core.schema import Limits, Solution, load_instance, ratio_key, rotate_instance
from finals_core.tests.conftest import EX1_INPUT, EX2_INPUT

SQUARE = [[0, 0], [100, 0], [100, 100], [0, 100]]
SHAPE = [[0, 0], [300, 0], [300, 40], [120, 90], [0, 60]]


def order(quantities, W=500.0, quantity=1):
    return load_instance({"W": W, "order": quantities, "pieces": [
        {"id": pid, "size": s, "quantity": q, "vertices": v}
        for s in quantities for pid, v, q in (("A", SQUARE, 1), ("B", SHAPE, quantity))]}, "toy")


@pytest.fixture
def fake_engine(monkeypatch):
    """Counts the calls; every call sleeps a little like a real nest."""
    calls = []

    def nest(instance, req):
        calls.append(req)
        time.sleep(0.02)
        return nesting.shelf_nest(instance, req)

    monkeypatch.setattr(nesting, "nest_marker", nest)
    return calls


def solve(inst, mode="free_180", limits=None, budget=3.0, **kw):
    return solve_order(inst, mode, limits, profile="max", time_budget_s=budget, options={"workers": 4, "slp": False}, **kw)


@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
@pytest.mark.parametrize("quantities", [{"M": 105}, {"S": 7}, {"S": 1}, {"S": 13, "M": 29, "XL": 1},
                                        {"S": 245, "M": 245, "L": 190, "XL": 130}])
def test_exact_order_in_every_mode(fake_engine, mode, quantities):
    inst = order(quantities)
    res = solve(inst, mode)
    assert fake_engine
    for plan in res.plans:
        assert check_solution(inst, plan.solution.to_output_json(), mode, Limits(max_plies=100)).ok


def test_limits_are_hard_and_missing_ones_come_from_the_best_plan(fake_engine):
    inst = order({"S": 200, "M": 275, "L": 250, "XL": 200})
    user = Limits(max_plies=30, max_sets=3)
    res = solve(inst, limits=user)
    assert res.best.valid and all(h <= 30 for m in res.best.solution.markers for h in m.spreads)
    assert all(m.n_sets <= 3 for m in res.best.solution.markers)
    assert (res.effective_limits.max_plies, res.effective_limits.max_sets) == (30, 3)
    longest = max(m.length for m in res.best.solution.markers)
    assert longest <= res.proposed_limits.max_table_len < longest + 10.0 + 1e-6
    assert check_solution(inst, res.best.solution.to_output_json(), "free_180", res.effective_limits).ok


def test_one_set_per_marker(fake_engine):
    inst = order({"S": 5, "M": 3})
    res = solve(inst, limits=Limits(max_sets=1), budget=3.0)
    assert res.best.valid and all(m.n_sets == 1 for m in res.best.solution.markers)


def test_impossible_table_is_reported_not_hidden(fake_engine):
    res = solve(order({"S": 5}), limits=Limits(max_table_len=50.0), budget=3.0)
    assert not res.best.valid


def test_three_different_plans(fake_engine):
    res = solve(order({"S": 60, "M": 90, "L": 45}))
    shapes = {tuple(sorted((tuple(sorted(m.ratio.items())), m.plies) for m in p.solution.markers)) for p in res.plans}
    assert len(shapes) == len(res.plans) >= 3
    assert res.best.fabric_mm == min(p.fabric_mm for p in res.plans)


def test_custom_angles_only_use_the_free_engine(fake_engine):
    inst = order({"S": 20, "M": 20})
    res = solve(inst, custom_piece_angles={"A": 180}, budget=3.0)
    assert {r.mode for r in fake_engine} == {"free_180"}
    assert check_solution(inst, res.best.solution.to_output_json(), "free_180", None, {"A": 180}).ok


def test_every_incumbent_is_a_complete_valid_plan_and_shrinks(fake_engine):
    inst = order({"S": 60, "M": 90, "L": 45})
    seen = []
    solve(inst, progress=lambda ev: seen.append(ev) if ev["event"] == "incumbent" else None)
    assert seen and seen[0]["t"] < 1.5
    for ev in seen:
        assert check_solution(inst, Solution(ev["markers"]).to_output_json(), "free_180").ok
    assert all(b["fabric_m"] < a["fabric_m"] for a, b in zip(seen, seen[1:]))


def test_base_angle_is_exact_and_only_found_on_request(fake_engine):
    tall = [[0, 0], [100, 0], [100, 150], [0, 150]]            # upright 4 x 100 mm, lying 2 x 150 mm for four sets
    inst = load_instance({"W": 210, "order": {"S": 8}, "pieces": [{"id": "A", "size": "S", "quantity": 1, "vertices": tall}]})
    assert rotate_instance(inst, 0) is inst and rotate_instance(inst, 360) is inst
    assert rotate_instance(inst, 90).pieces[0].vertices[2] == (-150, 100)
    theta, start = choose_theta(inst, "one_way", time_s=4.0)
    assert theta == 90.0 and len(start) == 2
    lying = rotate_instance(inst, theta)
    first = solve(lying, "one_way", start=start)
    assert first.best.valid and all(p.angle == 0 for m in first.best.solution.markers for p in m.placements)
    res = solve(inst, "one_way")
    assert all(p.angle == 0 for m in res.best.solution.markers for p in m.placements)
    assert check_solution(inst, res.best.solution.to_output_json(), "one_way").ok
    turned = rotate_instance(inst, 90)
    out = solve(turned, "one_way").best.solution.to_output_json()
    assert check_solution(turned, out, "one_way").ok and not check_solution(inst, out, "free_180").ok


def test_single_marker_tries_many_seeds(fake_engine):
    marker, info = nest_single_marker(order({"S": 20, "M": 20}), {"S": 2, "M": 1}, "free_180", time_s=2.0, workers=4)
    assert info["valid"] and marker.n_sets == 3 and len({r.seed for r in fake_engine}) == len(fake_engine) > 2


def test_stop_returns_complete_plans_at_once(monkeypatch):
    stop = threading.Event()

    def slow(instance, req):
        time.sleep(0.1 if req.seed < 12 else 5.0)
        return nesting.shelf_nest(instance, req)

    monkeypatch.setattr(nesting, "nest_marker", slow)
    threading.Timer(1.5, stop.set).start()
    t = time.perf_counter()
    res = solve(order({"S": 60, "M": 90, "L": 45}), budget=60.0, stop=stop)
    assert time.perf_counter() - t < 4.0
    assert len(res.plans) >= 3 and all(p.valid for p in res.plans)


def test_engine_failure_still_gives_a_valid_plan(monkeypatch):
    def broken(instance, req):
        raise nesting.NestError("no engine")

    monkeypatch.setattr(nesting, "nest_marker", broken)
    t = time.perf_counter()
    res = solve(order({"S": 12, "M": 30}), budget=2.0)
    assert res.best.valid and time.perf_counter() - t < 6.0


@pytest.mark.parametrize("doc, mode, budget", [(EX1_INPUT, "bundle_one_way", 6.0), (EX2_INPUT, "free_180", 14.0)])
def test_real_engine_on_the_statement_examples(doc, mode, budget):
    """Tiny kits: a good marker needs dozens of sets to fill the fabric width."""
    inst = load_instance(doc, "example")
    t = time.perf_counter()
    res = solve_order(inst, mode, profile="max", time_budget_s=budget, options={"workers": 2})
    assert time.perf_counter() - t < budget + 2.0
    assert res.best.valid and res.best.efficiency_pct > 80.0


def _make_search(inst, mode="free_180", *, limits=None, budget=240.0, workers=4, custom_piece_angles=None):
    run = _Run(inst, mode, limits, profile="max", seed=0, custom_piece_angles=custom_piece_angles,
               time_budget_s=budget, progress=None, options={"workers": workers, "slp": False})
    return Search(run, budget)


def test_length_model_features_fit_and_stability():
    inst = order({"S": 60, "M": 60, "L": 60}, W=500.0)
    m_bundle = LengthModel(inst, "bundle_one_way")
    k_single = ratio_key({"S": 2})
    k_mixed_even = ratio_key({"S": 2, "M": 2})
    k_mixed_odd = ratio_key({"S": 1, "M": 1, "L": 1})

    f_single = m_bundle.features(k_single)
    f_even = m_bundle.features(k_mixed_even)
    f_odd = m_bundle.features(k_mixed_odd)
    # [1, 1/(1+metres), pieces/100, log1p(sets), is_mixed, entropy, odd_sets_frac, unique_types/100, width_slack, *shares]
    assert len(f_single) == 9 + len(inst.sizes())
    assert f_single[4] == 0.0 and f_single[5] == 0.0 and f_single[6] == 0.0
    assert f_even[4] == 1.0 and f_even[5] > 0.5 and f_even[6] == 0.0
    assert f_odd[4] == 1.0 and math.isclose(f_odd[5], 1.0, rel_tol=1e-6) and math.isclose(f_odd[6], 1.0, rel_tol=1e-6)
    assert math.isclose(f_even[3], math.log1p(4), rel_tol=1e-9)

    # Fit on synthetic lengths: mixed even markers more efficient than odd / single
    samples = {}
    for ratio, eff in (({"S": 1}, 0.74), ({"M": 1}, 0.75), ({"L": 1}, 0.74),
                       ({"S": 2}, 0.80), ({"S": 2, "M": 2}, 0.86), ({"S": 1, "M": 1}, 0.82),
                       ({"S": 2, "M": 2, "L": 2}, 0.88), ({"S": 3, "M": 1}, 0.83)):
        k = ratio_key(ratio)
        samples[k] = inst.ratio_area(ratio) / (inst.W * eff)
    m_bundle.fit(samples)
    assert 0.004 <= m_bundle.error <= 0.03
    assert np.all(np.isfinite(m_bundle.coef))
    for k, true_len in samples.items():
        pred = m_bundle.length(k)
        assert pred > inst.ratio_area(dict(k)) / inst.W
        assert abs(pred - true_len) / true_len < 0.05

    # Single-size instance edge case: entropy is 0, no NaNs
    inst1 = order({"S": 20})
    m1 = LengthModel(inst1, "one_way")
    assert m1.features(ratio_key({"S": 3}))[5] == 0.0
    assert math.isfinite(m1.length(ratio_key({"S": 3})))


def test_mode_aware_column_cap_and_gcd_complementary_columns():
    # Toy SHAPE has A/BB=0.72 -> "width_locked" (free_180 cap = 185 -> 185 // 22 = 8)
    inst22 = order({"S": 100, "M": 100, "L": 100}, W=1500.0, quantity=21)
    assert inst22.kit_pieces("S") == 22
    s_one = _make_search(inst22, "one_way")
    s_bundle = _make_search(inst22, "bundle_one_way")
    s_free = _make_search(inst22, "free_180")
    s_capped = _make_search(inst22, "one_way", limits=Limits(max_sets=7))
    assert s_one.max_sets == 10
    assert s_bundle.max_sets == 10
    assert s_free.max_sets == 8
    assert s_capped.max_sets == 7

    # Exact GCD complementary column injection: remove a target complement and verify re-injection
    inst = order({"S": 60, "M": 90, "L": 45}, W=500.0)
    s = _make_search(inst, "free_180", limits=Limits(max_sets=8))
    a_key = ratio_key({"S": 2, "M": 3, "L": 1})
    b_key = ratio_key({"S": 2, "M": 3, "L": 2})  # 15*a + 15*b = (60, 90, 45)
    s.columns.pop(b_key, None)
    s._gcd_injected.discard(a_key)
    added = s.inject_complementary_columns(a_key)
    assert b_key in added and b_key in s.columns


def test_subset_mode_variants_bandit_and_cross_mode_continuation():
    inst = order({"S": 40, "M": 40}, W=500.0)
    s_one = _make_search(inst, "one_way")
    s_bundle = _make_search(inst, "bundle_one_way")
    s_free = _make_search(inst, "free_180")
    s_custom = _make_search(inst, "free_180", custom_piece_angles={"A": 180})

    assert s_one.variants() == ("one",)
    assert s_bundle.variants() == ("bundle", "one")
    assert s_free.variants() == ("free",)
    assert s_custom.variants() == ("free",)

    # LCB bandit: warm-up covers all variants, then strongly prefers the winning subset mode
    picks = []
    for _ in range(4):
        v = s_bundle.choose_variant()
        picks.append(v)
        s_bundle.variant_scores[v].append(0.97 if v == "one" else 1.03)
    assert picks.count("bundle") == 2 and picks.count("one") == 2
    post = [s_bundle.choose_variant() for _ in range(10)]
    for v in post:
        s_bundle.variant_scores[v].append(0.97 if v == "one" else 1.03)
    assert post.count("one") >= 8

    # Cross-mode continuation specs must match spyrrow_engine.build_specs item IDs exactly
    ratio = {"S": 2, "M": 1}
    bk = {"S": 1, "M": 0}
    res_one = NestResult(ratio, "one_way", 500.0, 0.80, [], True, 1.0, "mock",
                         {"solution": object(), "sep_used": FIRST_SEP_MM, "bundle_k": None})
    res_bundle = NestResult(ratio, "bundle_one_way", 495.0, 0.81, [], True, 1.0, "mock",
                            {"solution": object(), "sep_used": FIRST_SEP_MM, "bundle_k": bk})

    # Verify FIRST_SEP_MM allows >= 8 continuations under adaptive continue_sep_step
    sep = FIRST_SEP_MM
    steps = 0
    while continuable(NestResult(ratio, "one_way", 500.0, 0.80, [], True, 1.0, "mock",
                                 {"solution": object(), "sep_used": sep})):
        steps += 1
        sep = round(sep - continue_sep_step(sep), 9)
    assert steps >= 8

    mode_map = {"free": "free_180", "bundle": "bundle_one_way", "one": "one_way"}
    # one -> free
    v, k = s_free._continuation_spec(Layout(res_one))
    assert (v, k) == ("free", None)
    assert ([sp.item_id for sp in build_specs(inst, ratio, "one_way")]
            == [sp.item_id for sp in build_specs(inst, ratio, mode_map[v], bundle_k=k)])
    # bundle -> free
    v, k = s_free._continuation_spec(Layout(res_bundle))
    assert (v, k) == ("free", bk)
    assert ([sp.item_id for sp in build_specs(inst, ratio, "bundle_one_way", bundle_k=bk)]
            == [sp.item_id for sp in build_specs(inst, ratio, mode_map[v], bundle_k=k)])
    # one inside bundle_one_way stays one_way (item IDs without #s@ suffix)
    v, k = s_bundle._continuation_spec(Layout(res_one))
    assert (v, k) == ("one", None)
    assert ([sp.item_id for sp in build_specs(inst, ratio, "one_way")]
            == [sp.item_id for sp in build_specs(inst, ratio, mode_map[v], bundle_k=k)])
    # bundle inside bundle_one_way preserves bundle_k
    v, k = s_bundle._continuation_spec(Layout(res_bundle))
    assert (v, k) == ("bundle", bk)
    assert ([sp.item_id for sp in build_specs(inst, ratio, "bundle_one_way", bundle_k=bk)]
            == [sp.item_id for sp in build_specs(inst, ratio, mode_map[v], bundle_k=k)])


def test_progressive_deepening_and_final_quarter_focus():
    inst = order({"S": 60, "M": 60}, W=500.0, quantity=9)  # 10 pieces per set
    s = _make_search(inst, "free_180", budget=240.0, workers=4)
    k = ratio_key({"S": 3, "M": 3})  # 60 pieces -> base nest_seconds = 12.0s
    base = s.nest_seconds(k)
    assert math.isclose(base, 12.0, rel_tol=1e-6)

    # Fresh screening (e.runs < 2): ~0.55x base
    t_screen = s.make_task(k)
    assert t_screen is not None and t_screen.parent is None
    assert 4.0 <= t_screen.time_s <= 0.60 * base

    # Populate SURVIVORS elite layouts and advance into deep focus (share = 0.80 >= 0.68)
    e = s.entry(k)
    e.runs = 4
    for i in range(SURVIVORS + 2):
        res = NestResult(dict(k), "free_180", 900.0 - 5.0 * i, 0.84, [], True, 1.0, "mock",
                         {"solution": object(), "sep_used": FIRST_SEP_MM, "bundle_k": None})
        e.alive = sorted([*e.alive, Layout(res)], key=lambda a: a.result.length)[:SURVIVORS]
    assert len(e.alive) == SURVIVORS

    s.run.elapsed = lambda: 192.0  # share = 0.80 >= 0.68
    t_cont = s.make_task(k)
    assert t_cont is not None and t_cont.parent is not None
    assert t_cont.time_s >= math.floor(1.15 * base)

    # Final 25% focus: strictly picks incumbent's highest recoverable-waste marker
    k_lo_waste = ratio_key({"S": 2, "M": 2})
    k_hi_waste = ratio_key({"S": 1, "M": 1})
    ideal_lo = inst.ratio_area(dict(k_lo_waste)) / inst.W
    ideal_hi = inst.ratio_area(dict(k_hi_waste)) / inst.W
    s.entry(k_lo_waste).length = ideal_lo + 20.0   # 10 plies * 20 = 200 waste
    s.entry(k_lo_waste).runs = 4
    s.entry(k_hi_waste).length = ideal_hi + 200.0  # 40 plies * 200 = 8000 waste
    s.entry(k_hi_waste).runs = 4
    s.incumbent = CutPlan("max_efficiency", [
        PlanMarker(dict(k_lo_waste), 10, [10], s.entry(k_lo_waste).length, s.columns[k_lo_waste]),
        PlanMarker(dict(k_hi_waste), 40, [40], s.entry(k_hi_waste).length, s.columns[k_hi_waste]),
    ], 10000.0, 0.80)
    assert s.next_key() == k_hi_waste


def test_pair_exchange_discovers_unmeasured_pair():
    inst = order({"S": 40, "M": 40}, W=500.0)
    s = _make_search(inst, "free_180", budget=240.0, workers=4)
    ka = ratio_key({"S": 2})
    kb = ratio_key({"M": 2})
    kc = ratio_key({"S": 1, "M": 1})  # 2 * kc = ka + kb
    # Make single-size incumbent markers artificially long so balanced (kc, kc) saves fabric
    s.entry(ka).length = s.model.length(ka) * 1.25
    s.entry(ka).runs = 3
    s.entry(kb).length = s.model.length(kb) * 1.25
    s.entry(kb).runs = 3
    s.incumbent = CutPlan("max_efficiency", [
        PlanMarker(dict(ka), 20, [20], s.entry(ka).length, s.columns[ka]),
        PlanMarker(dict(kb), 20, [20], s.entry(kb).length, s.columns[kb]),
    ], 20 * (s.entry(ka).length + s.entry(kb).length), 0.70)
    stakes = s._pair_exchange_stakes()
    assert kc in stakes and stakes[kc] > 0.0


def test_multicore_slots_scaling():
    inst = order({"S": 40, "M": 40}, W=500.0)
    for workers, exp_slots in ((2, 1), (4, 2), (8, 4), (16, 8), (32, 16)):
        s = _make_search(inst, "free_180", workers=workers)
        assert s.slots == exp_slots
        assert s.threads == 2


def test_bolt51_area_balanced_splits_expl_frac_and_dual_pricing(monkeypatch, datasets):
    inst = datasets["228"]
    s = _make_search(inst, "bundle_one_way", limits=Limits(max_sets=8), budget=240.0, workers=4)

    # 1. Exact area-balanced bundle_k chosen FIRST for S1-M1-L1-XL1
    k4 = ratio_key({"S": 1, "M": 1, "L": 1, "XL": 1})
    s.variant_scores["bundle"] = [0.95, 0.95]
    s.variant_scores["one"] = [1.05, 1.05]
    t0 = s.make_task(k4)
    t1 = s.make_task(k4)
    assert t0 is not None and t1 is not None
    assert t0.bundle_k in ({"S": 1, "M": 0, "L": 0, "XL": 1}, {"S": 0, "M": 1, "L": 1, "XL": 0})
    assert t1.bundle_k in ({"S": 1, "M": 0, "L": 0, "XL": 1}, {"S": 0, "M": 1, "L": 1, "XL": 0})
    assert t0.bundle_k != t1.bundle_k

    # 2. Precise 1e-4 Sparrow kwargs + early_termination=False + expl_frac schedule
    seen_reqs = []
    monkeypatch.setattr(nesting, "nest_marker", lambda i, req: (seen_reqs.append(req), NestResult(req.ratio, req.mode, 1000.0, 0.85, [], True, 0.1, "mock"))[1])
    p_early = Layout(NestResult(dict(k4), "bundle_one_way", 1000.0, 0.85, [], True, 0.1, "mock", {"sep_used": 0.020, "solution": object()}))
    p_fine = Layout(NestResult(dict(k4), "bundle_one_way", 990.0, 0.86, [], True, 0.1, "mock", {"sep_used": 0.010, "solution": object()}))
    s.nest(inst, k4, 12.0, 1, "bundle", t1.bundle_k, parent=None)
    s.nest(inst, k4, 12.0, 2, "bundle", t1.bundle_k, parent=p_early)
    s.nest(inst, k4, 6.0, 3, "bundle", t1.bundle_k, parent=p_fine)
    s.nest(inst, k4, 12.0, 4, "bundle", t1.bundle_k, parent=p_fine)
    assert [r.expl_frac for r in seen_reqs] == [None, 0.78, None, 0.72]
    assert seen_reqs[0].spyrrow_kwargs["poly_simpl_tolerance"] == 1e-4
    assert seen_reqs[0].spyrrow_kwargs["early_termination"] is False
    assert "narrow_concavity_cutoff" not in seen_reqs[0].spyrrow_kwargs
    assert seen_reqs[1].spyrrow_kwargs["poly_simpl_tolerance"] == 1e-4
    assert seen_reqs[1].spyrrow_kwargs["early_termination"] is False

    # 3. Gilmore-Gomory LP dual pricing surfaces negative-reduced-cost unmeasured candidates
    s2 = _make_search(order({"S": 40, "M": 40}, W=500.0), "free_180", limits=Limits(max_sets=6), budget=240.0)
    for single in ({"S": 1}, {"M": 1}):
        ks = ratio_key(single)
        e = s2.entry(ks)
        e.length = s2.inst.ratio_area(single) / (s2.inst.W * 0.70)
        e.best = NestResult(single, "free_180", e.length, 0.70, [], True, 0.1, "mock")
        e.runs = 2
    s2.update_incumbent()
    dp_stakes = s2._dual_pricing_stakes()
    assert dp_stakes and all(v > 0.0 for v in dp_stakes.values())
    assert all(k not in {ratio_key({"S": 1}), ratio_key({"M": 1})} for k in dp_stakes)


def test_new_finals_rules_w1450_plies80_table8m(datasets, monkeypatch):
    """Verify table-aware column capping, first_ratios, and hard compliance under W=1450, max_plies=80, max_table_len=8000."""
    from dataclasses import replace as dc_replace
    inst447 = dc_replace(datasets["44720"], W=1450.0)
    lim = Limits(max_plies=80, max_table_len=8000.0)
    s = _make_search(inst447, "one_way", limits=lim, budget=240.0, workers=4)
    # At W=1450 and 8m table, 44720 (~1.57-1.93 m2/kit) fits <= 7 sets; impossible 10-set markers are excluded
    assert 4 <= s.max_sets <= 8
    fr = s.first_ratios()
    assert fr and all(sum(c for _, c in k) == 1 or s._surrogate.est_len(dict(k)) <= 1.04 * 8000.0 for k in fr)

    # Full solve with deterministic shelf fallback on a compact order under the exact new Finals rules
    inst_small = order({"S": 180, "M": 180, "L": 140, "XL": 100}, W=1450.0)
    monkeypatch.setattr(nesting, "nest_marker", lambda i, req: nesting.shelf_nest(i, req))
    res = solve(inst_small, "free_180", limits=Limits(max_plies=80, max_table_len=8000.0), budget=3.0)
    assert res.best.valid and len(res.plans) >= 3
    for p in res.plans:
        assert check_solution(inst_small, p.solution.to_output_json(), "free_180", Limits(max_plies=80, max_table_len=8000.0), strict=True).ok
        assert all(max(m.spreads) <= 80 and m.length <= 8000.0 + 1e-6 for m in p.solution.markers)

    # Tight fixed L guard: if a 1-set shelf seed exceeds L, first_ratios() must include that 1-set ratio
    s_tight = _make_search(inst_small, "free_180", limits=Limits(max_plies=80, max_table_len=500.0), budget=240.0)
    k_xl = ratio_key({"XL": 1})
    s_tight.entry(k_xl).length = 550.0
    assert k_xl in s_tight.first_ratios()


def test_bolt8_archetype_classification_family_bandit_and_diverse_basins(datasets):
    """Verify automatic scale-free archetype classification, online family adaptation, and diverse-basin survivors."""
    assert classify_archetype(datasets["9968"]).name == "tapered"
    assert classify_archetype(datasets["228"]).name == "tapered"
    assert classify_archetype(datasets["V3207-BLUE"]).name == "tapered"
    assert classify_archetype(datasets["232161"]).name == "width_locked"
    assert classify_archetype(datasets["PPJ-QJM-002-100CT"]).name == "width_locked"
    assert classify_archetype(datasets["Z80252"]).name == "boxy"
    assert classify_archetype(datasets["282626"]).name == "boxy"
    assert classify_archetype(datasets["44720"]).name == "boxy"

    # Online ratio-family adaptation boosts winning family and penalizes weaker family smoothly
    inst = order({"S": 60, "M": 60, "L": 60, "XL": 60}, W=500.0)
    s = _make_search(inst, "free_180", budget=240.0, workers=4)
    s._family_effs["single"] = {ratio_key({"S": 4}): 0.88, ratio_key({"M": 4}): 0.87}
    s._family_effs["multi"] = {ratio_key({"S": 1, "M": 1, "L": 1, "XL": 1}): 0.80}
    assert s._family_factor(ratio_key({"L": 4})) < 1.0
    assert s._family_factor(ratio_key({"S": 2, "M": 2, "L": 1, "XL": 1})) > 1.0

    # Diverse-basin survivor pool: 5 continuations of basin 1 MUST NOT evict basin 2
    s_b = _make_search(inst, "bundle_one_way", budget=240.0, workers=4)
    k = ratio_key({"S": 2, "M": 2})
    for step, L in enumerate((1000.0, 998.0, 996.0, 994.0, 992.0)):
        r = NestResult(dict(k), "bundle_one_way", L, 0.85, [], True, 1.0, "mock", {"solution": object(), "sep_used": 0.014 - 0.001 * step})
        s_b.learn(k, r, fresh=(step == 0), basin_id=101)
    r_b2 = NestResult(dict(k), "one_way", 995.0, 0.85, [], True, 1.0, "mock", {"solution": object(), "sep_used": 0.014})
    s_b.learn(k, r_b2, fresh=True, basin_id=202)
    e = s_b.entry(k)
    assert len(e.alive) == 2
    assert {a.basin_id for a in e.alive} == {101, 202}
    assert next(a for a in e.alive if a.basin_id == 101).result.length == 992.0


def test_bolt9_pingpong_table_fill_and_boxy_recovery(datasets):
    """Verify BOLT-9 upgrades:
    1. Boxy archetype restores full exploration (fresh_nests=4, explore_until=0.60, focus_from=0.68).
    2. Compact non-tapered kits lift free_180 cap to fill 8m table (Z80252=10, 232161=12, 54304=10),
       while tapered orders stay strictly at 180 pcs (V3207-BLUE=10).
    3. Ping-Pong 180-deg continuation alternates Forward -> Rev180 -> Forward on patched engine and
       stays disabled for custom_piece_angles.
    4. Exact flip_180_placements preserves strict feasibility and involutes cleanly.
    """
    from dataclasses import replace as dc_replace
    from finals_core.nesting.spyrrow_engine import flip_180_placements

    # 1. Boxy exploration recovery
    p_boxy = classify_archetype(datasets["Z80252"])
    assert p_boxy.name == "boxy"
    assert (p_boxy.fresh_nests, p_boxy.fresh_every, p_boxy.explore_until, p_boxy.focus_from) == (4, 6, 0.60, 0.68)

    # 2. Compact-kit dynamic table-fill cap under W=1450, L=8000
    lim = Limits(max_plies=80, max_table_len=8000.0)
    s_z = _make_search(dc_replace(datasets["Z80252"], W=1450.0), "free_180", limits=lim)
    s_232 = _make_search(dc_replace(datasets["232161"], W=1450.0), "free_180", limits=lim)
    s_543 = _make_search(dc_replace(datasets["54304"], W=1450.0), "free_180", limits=lim)
    s_v32 = _make_search(dc_replace(datasets["V3207-BLUE"], W=1450.0), "free_180", limits=lim)
    assert s_z.max_sets == 10
    assert s_232.max_sets == 12
    assert s_543.max_sets == 10
    assert s_v32.max_sets == 10  # tapered stays at 180 // 18 = 10

    # 3. Ping-Pong alternation: Forward (cont=0, tries=0) -> Rev180 (cont=1, tries=0 or cont=0, tries=1) -> Forward
    inst = order({"S": 40, "M": 40}, W=500.0)
    s = _make_search(inst, "free_180", budget=240.0, workers=4)
    s._patched = True
    k = ratio_key({"S": 2, "M": 2})
    shelf_res = nesting.shelf_nest(inst, nesting.NestRequest(ratio=dict(k), mode="free_180", time_s=1.0))
    res_mock = NestResult(dict(k), "free_180", shelf_res.length, 0.80, shelf_res.placements, True, 1.0, "mock",
                          {"solution": object(), "sep_used": FIRST_SEP_MM})
    e = s.entry(k)
    e.runs = 5
    e.alive = [Layout(res_mock, tries=0, basin_id=1, cont_steps=0)]
    t0 = s.make_task(k)
    assert t0 is not None and t0.parent is not None and t0.rev_180 is False  # 1st cont is Forward
    t1 = s.make_task(k)
    assert t1 is not None and t1.parent is not None and t1.rev_180 is True   # stalled -> Rev180!
    e.alive = [Layout(res_mock, tries=0, basin_id=1, cont_steps=1)]
    t2 = s.make_task(k)
    assert t2 is not None and t2.parent is not None and t2.rev_180 is True   # odd cont_step -> Rev180!
    e.alive = [Layout(res_mock, tries=0, basin_id=1, cont_steps=2)]
    t3 = s.make_task(k)
    assert t3 is not None and t3.parent is not None and t3.rev_180 is False  # even cont_step -> Forward!

    # Custom piece angles must NEVER enable rev_180
    s_cust = _make_search(inst, "free_180", budget=240.0, workers=4, custom_piece_angles={"A": 180})
    s_cust._patched = True
    ec = s_cust.entry(k)
    ec.runs = 5
    ec.alive = [Layout(res_mock, tries=1, basin_id=1, cont_steps=1)]
    tc = s_cust.make_task(k)
    assert tc is not None and tc.rev_180 is False

    # 4. Exact 180-deg flip produces strictly valid placements and preserves length
    flipped = flip_180_placements(inst, shelf_res.placements)
    assert len(flipped) == len(shelf_res.placements)
    assert math.isclose(max(x for p in flipped for x, _ in p.vertices), shelf_res.length, abs_tol=1e-4)
    assert all(p.angle == 180 for p in flipped)
    back = flip_180_placements(inst, flipped)
    assert all(p.angle == 0 for p in back)
