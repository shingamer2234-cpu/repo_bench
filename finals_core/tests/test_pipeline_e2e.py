"""Pipeline E2E tests (owner: SA-5). cop/ and nesting/ are replaced by small fakes (monkeypatch) so the pipeline is
tested alone: exactness, >= 3 plans, fallback paths, limit stress, CLI, time allocation, progress events, licenses.
The last test runs the real modules and skips while they are still scaffold stubs."""
from __future__ import annotations

from functools import reduce
import json
import math
from pathlib import Path

import pytest

import threading
import time

from finals_core import checker, cop, nesting, pipeline
from finals_core import polish as polish_mod
from finals_core import selection as selection_mod
from finals_core.pipeline import (TIMING_KEYS, allocate_times, bbox_layout, concurrency_plan, nest_single_marker,
                                  solve_order, split_plies)
from finals_core.schema import (Limits, Marker, load_instance, make_placement, marker_length, ratio_key, ratio_str,
                                read_json)
from finals_core.tests.conftest import EX1_INPUT, EX2_INPUT
from finals_core.transparency import build_transparency, third_party_licenses


# ---------------------------------------------------------------------------------------------------------------
# fakes
# ---------------------------------------------------------------------------------------------------------------

class FakeSurrogate:
    def __init__(self, instance, mode, base_eff=None):
        self.instance, self.mode, self.real = instance, mode, {}

    def est_eff(self, ratio):
        return 0.9

    def est_len(self, ratio):
        return self.real.get(ratio_key(ratio), self.instance.ratio_area(ratio) / (self.instance.W * 0.9))

    def observe(self, ratio, length):
        self.real[ratio_key(ratio)] = float(length)


def fake_propose_limits(instance, user, mode, time_budget_s=None):
    prop = Limits(user.max_plies or 120, user.max_sets or 16, user.max_table_len)
    return prop, {"max_plies": "fake: 120", "max_sets": "fake: 16"}


def fake_plan(instance, strategy, limits, banned=frozenset()):
    """Exact plans of different shapes; ratios in `banned` are replaced by one-size markers."""
    D = {s: q for s, q in instance.order.items() if q > 0 and instance.pieces_of(s)}
    sizes = instance.sizes()
    maxs = limits.max_sets or 10 ** 6

    def est(r):
        return instance.ratio_area(r) / (instance.W * 0.9)

    def ok(r):
        return (ratio_key(r) not in banned and sum(r.values()) <= maxs
                and (limits.max_table_len is None or est(r) <= limits.max_table_len))

    def pm(r, H):
        return cop.PlanMarker(dict(r), H, split_plies(H, limits.max_plies), est(r))

    def singles(ss, taken):
        return [pm({s: 1}, D[s] - taken.get(s, 0)) for s in ss if D[s] - taken.get(s, 0) > 0]

    markers, taken = [], {}
    if strategy == "min_markers":
        g = reduce(math.gcd, D.values())
        r = {s: D[s] // g for s in sizes}
        if ok(r):
            markers.append(pm(r, g))
            taken = dict(D)
    elif strategy == "balanced_factory":
        H = min(D.values())
        r = {s: 1 for s in sizes}
        if ok(r):
            markers.append(pm(r, H))
            taken = {s: H for s in sizes}
    elif strategy == "max_synergy_long":
        H = min(D.values()) // 2
        r = {s: 2 for s in sizes}
        if H and ok(r):
            markers.append(pm(r, H))
            taken = {s: 2 * H for s in sizes}
    elif strategy == "high_eff_ratio":
        h = max(1, len(sizes) // 2)
        for grp in (sizes[:h], sizes[h:]):
            if grp:
                H = min(D[s] for s in grp)
                r = {s: 1 for s in grp}
                if ok(r):
                    markers.append(pm(r, H))
                    taken.update({s: H for s in grp})
    markers += singles(sizes, taken)
    return cop.CutPlan(strategy, markers, sum(m.plies * m.est_len for m in markers), 0.9)


class Env:
    """Counters / switches shared by the fakes of one test."""

    def __init__(self):
        self.nest_calls = []
        self.slp_calls = 0
        self.nest_sep = 3.0
        self.nest_raises = None
        self.shelf_raises = False
        self.plans_raise = False
        self.break_layout = False
        self.bad_plan = False
        # round 2 recorders / switches
        self.budget_seen = None
        self.build_calls = []
        self.replan_calls = []
        self.mo_calls = []
        self.k_calls = []
        self.polish_calls = []
        self.target_calls = []
        self.select_calls = []
        self.polish_mode = "none"        # none | better | longer | invalid_shorter | flipped | raise
        self.polish_hook = None
        self.select_raises = False
        self.classify = ("UNKNOWN", "fake: unknown")
        self.expl = []
        self.workers_seen = []
        self.nest_sleep = 0.0
        self.running = 0
        self.max_running = 0
        self.lock = threading.Lock()


def flip_layout(instance, placements):
    """Same boxes, every piece rotated by 180 degrees inside its own bounding box (valid iff the original is)."""
    out = []
    for p in placements:
        piece = instance.piece(p.size, p.piece_id)
        bx0, by0, bx1, by1 = piece.bbox
        out.append(make_placement(piece, 180, p.tx + bx0 + bx1, p.ty + by0 + by1, marker_id=p.marker_id,
                                  set_id=p.set_id))
    return out


@pytest.fixture
def env(monkeypatch):
    e = Env()

    def propose(instance, user, mode, *, time_budget_s=None):
        e.budget_seen = time_budget_s
        return fake_propose_limits(instance, user, mode, time_budget_s)

    def k_scales(instance, limits, *, time_budget_s=None):
        e.k_calls.append(time_budget_s)
        return [2, 4]

    def build_plans(instance, limits, surrogate, strategies=cop.STRATEGY_NAMES, *, k_caps=None):
        e.build_calls.append((tuple(strategies), k_caps))
        if e.plans_raise:
            raise RuntimeError("planner exploded")
        plans = [fake_plan(instance, s, limits) for s in strategies]
        if e.bad_plan:                                    # one plan that does not cut the exact order
            bad = fake_plan(instance, "single_size_baseline", limits)
            bad.strategy = "bad_total"
            bad.markers[0].spreads = [bad.markers[0].spreads[0] + 1]
            plans.append(bad)
        return plans

    def replan(instance, strategy, columns, limits, real_lengths, *, pessimism_pp=0.0, marker_cost_mm=None):
        e.replan_calls.append((strategy, pessimism_pp, marker_cost_mm, frozenset(real_lengths)))
        banned = {k for k, L in real_lengths.items() if limits.max_table_len and L > limits.max_table_len}
        return fake_plan(instance, strategy, limits, frozenset(banned))

    def measured_only(instance, columns, limits, real_lengths, *, marker_cost_mm=0.0, time_limit_s=0.5,
                      strategy="measured_only"):
        """Exact plan using ONLY columns that have a real length; the cheapest of the fake strategies."""
        e.mo_calls.append((strategy, frozenset(real_lengths)))
        best = None
        for s in cop.STRATEGY_NAMES:
            p = fake_plan(instance, s, limits)
            if not all(ratio_key(pm.ratio) in real_lengths for pm in p.markers):
                continue
            f = sum(pm.plies * real_lengths[ratio_key(pm.ratio)] for pm in p.markers)
            if best is None or f < best[0]:
                best = (f, p)
        if best is None:
            return None
        plan = cop.CutPlan(strategy, best[1].markers, best[0], 0.9)
        return plan

    def single_size(instance, limits, surrogate):
        if e.plans_raise:
            raise RuntimeError("planner exploded")
        return fake_plan(instance, "single_size_baseline", limits)

    def select_targets(plan_markers, *, max_targets=2, second_min_share=0.15):
        e.target_calls.append(max_targets)
        rows = sorted(plan_markers, key=lambda r: -(r[1] * r[2].length))
        tot = sum(r[1] * r[2].length for r in rows) or 1.0
        out = []
        for i, (ratio, plies, inc) in enumerate(rows[:max_targets]):
            if i == 1 and plies * inc.length / tot < second_min_share:
                break
            out.append(polish_mod.PolishTarget(ratio_key(ratio), dict(ratio), plies, inc, plies * inc.length))
        return out

    def polish_plan(instance, targets, target_mode, *, deadline, time_budget_s, total_workers, seed=0, deep=False,
                    sep_mm=0.02, max_len=None, custom_piece_angles=None, cache=None):
        e.polish_calls.append({"deadline": deadline, "time_budget_s": time_budget_s, "total_workers": total_workers,
                               "n_targets": len(targets), "mode": target_mode, "now": time.monotonic(),
                               "custom": custom_piece_angles, "max_len": max_len})
        if e.polish_hook:
            e.polish_hook()
        if e.polish_mode == "raise":
            raise RuntimeError("polish exploded")
        best, gains = {}, {}
        for t in targets:
            inc = t.incumbent
            pls = None
            if e.polish_mode == "better":
                pls = bbox_layout(instance, t.ratio, 0.5)
            elif e.polish_mode == "longer":
                pls = bbox_layout(instance, t.ratio, 400.0)
            elif e.polish_mode == "invalid_shorter":
                pls = [pipeline.replace(p) for p in inc.placements]
                if len(pls) > 1:
                    pls[1] = pipeline.replace(pls[0], set_id=pls[1].set_id)
                    pls = pls[: len(pls) // 2 + 1]
            elif e.polish_mode == "flipped":
                pls = flip_layout(instance, bbox_layout(instance, t.ratio, 0.5))
            if pls is None:
                best[t.key] = inc
                continue
            L = marker_length(pls)
            best[t.key] = nesting.NestResult(dict(t.ratio), "one_way", L, instance.ratio_area(t.ratio) / (L * instance.W),
                                             pls, True, 1.0, "fake-polish")
            gains[t.key] = max(0.0, inc.length - L)
        return polish_mod.PolishResult(best, gains, [{"fake": True, "targets": len(targets)}])

    def select_best(instance, candidates, mode, limits, custom_piece_angles=None, *, min_checked=3,
                    time_left_s=None):
        e.select_calls.append({"labels": [c[0] for c in candidates], "min_checked": min_checked,
                               "n_distinct": len({tuple(sorted((ratio_key(m.ratio), m.plies, round(m.length, 1))
                                                               for m in s.markers)) for _, s in candidates}),
                               "time_left_s": time_left_s})
        if e.select_raises:
            raise NotImplementedError
        rows, seen = [], set()
        for label, sol in candidates:
            sig = tuple(sorted((ratio_key(m.ratio), m.plies, round(m.length, 1)) for m in sol.markers))
            if sig in seen:
                continue
            seen.add(sig)
            rep = checker.check_solution(instance, sol.to_output_json(), mode, limits, custom_piece_angles,
                                         strict=True)
            fab = sum(m.plies * m.length for m in sol.markers)
            rows.append(selection_mod.Ranked(label, sol, fab, sum(len(m.spreads) for m in sol.markers),
                                             len(sol.markers), rep))
        ok = [r for r in rows if r.valid]
        fmin = min((r.fabric_mm for r in ok), default=0.0)
        ok.sort(key=lambda r: (0, r.n_spreads, r.n_markers, r.fabric_mm) if r.fabric_mm <= fmin + 10.0
                else (1, r.fabric_mm, 0, 0))
        return selection_mod.SelectionResult(ok[0] if ok else None, ok + [r for r in rows if not r.valid],
                                             len(rows), len(ok), len(rows))

    def classify(instance, limits, mode, custom_piece_angles=None, *, timed_out=False):
        return e.classify

    def nest(instance, req):
        e.nest_calls.append((ratio_key(req.ratio), req.time_s, req.mode, req.max_len))
        if e.nest_raises:
            raise e.nest_raises
        with e.lock:
            e.running += 1
            e.max_running = max(e.max_running, e.running)
            e.workers_seen.append(req.workers)
            e.expl.append(req.expl_frac)
        try:
            if e.nest_sleep:
                time.sleep(e.nest_sleep)
        finally:
            with e.lock:
                e.running -= 1
        pls = bbox_layout(instance, req.ratio, e.nest_sep)
        if e.break_layout and len(pls) > 1:               # invalid on purpose: the second piece sits on the first
            pls[1] = pipeline.replace(pls[0], set_id=pls[1].set_id)
        L = marker_length(pls)
        return nesting.NestResult(dict(req.ratio), req.mode, L, instance.ratio_area(req.ratio) / (L * instance.W), pls,
                                  req.max_len is None or L <= req.max_len, req.time_s, "fake-engine")

    def shelf(instance, req):
        if e.shelf_raises:
            raise RuntimeError("shelf exploded")
        pls = bbox_layout(instance, req.ratio, 0.5)
        L = marker_length(pls)
        return nesting.NestResult(dict(req.ratio), req.mode, L, instance.ratio_area(req.ratio) / (L * instance.W), pls,
                                  True, 0.0, "shelf-fallback")

    def slp(instance, marker, mode, *, time_s=5.0, target_gap=0.02, min_accept_gap=None, custom_piece_angles=None):
        e.slp_calls += 1
        pls = bbox_layout(instance, marker.ratio, 0.02)
        for p in pls:
            p.marker_id = marker.marker_id
        return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), pls)

    class Cache:
        def __init__(self):
            self.d = {}

        def get(self, key):
            return self.d.get(key)

        def put(self, key, result):
            self.d[key] = result

        def get_best(self, ratio, mode, **kw):
            return None

    monkeypatch.setattr(cop, "Surrogate", FakeSurrogate)
    monkeypatch.setattr(cop, "propose_limits", propose)
    monkeypatch.setattr(cop, "build_plans", build_plans)
    monkeypatch.setattr(cop, "replan_with_real", replan)
    monkeypatch.setattr(cop, "k_scales", k_scales)
    monkeypatch.setattr(cop, "plan_measured_only", measured_only)
    monkeypatch.setattr(cop, "single_size_plan", single_size)
    monkeypatch.setattr(polish_mod, "select_polish_targets", select_targets)
    monkeypatch.setattr(polish_mod, "polish_plan", polish_plan)
    monkeypatch.setattr(polish_mod, "polish_slots", polish_plan)     # round 3 default (extra kwargs are dropped)
    monkeypatch.setattr(selection_mod, "select_best", select_best)
    monkeypatch.setattr(selection_mod, "classify_no_solution", classify)
    monkeypatch.setattr(cop, "generate_columns", lambda *a, **k: [])
    monkeypatch.setattr(cop, "suggest_ratio", lambda instance, limits, surrogate: {s: 1 for s in instance.sizes()[:2]})
    monkeypatch.setattr(nesting, "nest_marker", nest)
    monkeypatch.setattr(nesting, "shelf_nest", shelf)
    monkeypatch.setattr(nesting, "compact_marker_slp", slp)
    monkeypatch.setattr(nesting, "NestCache", Cache)
    monkeypatch.setattr(nesting, "engine_info", lambda: {"module": "fake", "version": "0", "patched": False})
    return e


def strict_ok(instance, res, mode, limits=None, custom=None):
    """Independent strict check of the best plan's output document."""
    doc = res.best.solution.to_output_json()
    assert set(doc) == {"markers", "placements"}
    rep = checker.check_solution(instance, doc, mode, limits or res.effective_limits, custom, strict=True)
    assert rep.ok, [str(v) for v in rep.violations[:3]]
    return rep


# ---------------------------------------------------------------------------------------------------------------
# pure functions
# ---------------------------------------------------------------------------------------------------------------

def test_allocate_times_proportional_floor_cap_and_sum():
    t = allocate_times([8.0, 4.0, 2.0, 1.0], 15, floor_s=1)
    assert t == sorted(t, reverse=True) and sum(t) <= 15 and min(t) >= 1
    assert t[0] > t[1] > t[2] >= t[3]
    assert all(isinstance(x, int) for x in t)
    t2 = allocate_times([10.0, 0.1, 0.1], 10, floor_s=2, cap_s=6)
    assert t2[0] == 6 and t2[1] >= 2 and t2[2] >= 2 and sum(t2) <= 10
    assert allocate_times([], 10) == []


def test_allocate_times_drops_lightest_when_floors_do_not_fit():
    t = allocate_times([5.0, 1.0, 3.0, 0.5], 2, floor_s=1)
    assert t == [1, 0, 1, 0]                                   # only the two heaviest columns get time
    assert allocate_times([1.0, 2.0], 0.5) == [0, 0]
    t3 = allocate_times([1.0] * 6, 3, floor_s=1, concurrency=2)    # 6 worker-seconds for 6 columns
    assert t3 == [1] * 6


def test_allocate_times_is_deterministic_and_never_exceeds_pool():
    w = [3.3, 1.1, 7.7, 0.2, 5.5]
    for total in (3, 7, 11, 20.9):
        for conc in (1, 2, 3):
            a = allocate_times(w, total, floor_s=1, concurrency=conc)
            assert a == allocate_times(w, total, floor_s=1, concurrency=conc)
            assert sum(a) <= int(total * conc) and all(x >= 0 for x in a)


def test_split_plies_balanced_and_exact():
    assert split_plies(130, 50) == [44, 43, 43]
    assert split_plies(7, None) == [7] and split_plies(50, 50) == [50] and split_plies(0, 5) == []
    for H in (1, 49, 51, 200, 977):
        s = split_plies(H, 50)
        assert sum(s) == H and max(s) <= 50 and max(s) - min(s) <= 1


def test_bbox_layout_is_always_strictly_valid(ex2, datasets):
    inst, _ = ex2
    for ratio in ({"S": 1}, {"S": 2, "M": 1, "L": 3, "XL": 1}):
        pls = bbox_layout(inst, ratio)
        sol = pipeline.Solution([Marker(1, ratio, [1], [pipeline.replace(p, marker_id=1) for p in pls])])
        one = pipeline.replace(inst, order=dict(ratio))
        assert checker.check_solution(one, sol.to_output_json(), "one_way", strict=True).ok
    inst = datasets["228"]
    ratio = {"S": 1, "M": 1}
    pls = bbox_layout(inst, ratio)
    sol = pipeline.Solution([Marker(1, ratio, [2], [pipeline.replace(p, marker_id=1) for p in pls])])
    assert checker.check_solution(pipeline.replace(inst, order={"S": 2, "M": 2}), sol.to_output_json(), "free_180",
                                  strict=True).ok


# ---------------------------------------------------------------------------------------------------------------
# solve_order with fakes
# ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_exact_valid_and_at_least_three_plans(env, ex2, mode):
    inst, _ = ex2
    res = solve_order(inst, mode, time_budget_s=6, options={"workers": 2})
    rep = strict_ok(inst, res, mode)
    assert res.best.valid and len(res.plans) >= 3
    doc = res.best.solution.to_output_json()                          # exact order, counted from the document
    plies = {m["marker_id"]: sum(m["spreads"]) for m in doc["markers"]}
    for s, q in inst.order.items():
        assert sum(plies[pl["marker_id"]] for pl in doc["placements"] if pl["size"] == s and pl["piece_id"] == "R1") == q
    ids = [m.marker_id for m in res.best.solution.markers]
    assert ids == list(range(1, len(ids) + 1))
    assert all(p.valid and p.check.get("ok") for p in res.plans)
    assert res.best.check["method"] == "full"
    assert res.best.fabric_mm <= min(p.fabric_mm for p in res.plans) + pipeline.TIE_MM
    assert abs(rep.metrics["order_efficiency_pct"] - res.best.efficiency_pct) < 1e-6
    assert res.best.metrics["processing_time_min"] > 0 and res.timings["total_s"] > 0
    assert res.engine["limits"]["max_plies"]["source"] == "proposed"
    assert res.proposed_limits.max_sets == 16 and res.effective_limits.max_plies == 120


def test_user_limits_win(env, ex2):
    inst, _ = ex2
    res = solve_order(inst, "free_180", Limits(max_plies=30), time_budget_s=8, options={"workers": 2})
    assert res.effective_limits.max_plies == 30 and res.engine["limits"]["max_plies"]["source"] == "user"
    assert all(h <= 30 for m in res.best.solution.markers for h in m.spreads)
    strict_ok(inst, res, "free_180")


def test_slp_keeps_only_valid_improvements(env, datasets):
    inst = datasets["228"]
    env.nest_sep = 80.0                      # loose fake nests: the fake SLP (0.02 mm gaps) shortens them
    res = solve_order(inst, "free_180", Limits(max_sets=4), time_budget_s=8, options={"workers": 2})
    strict_ok(inst, res, "free_180")
    assert env.slp_calls > 0
    slp = [p for p in res.plans if p.strategy.endswith("+slp")]
    assert slp and res.best is res.plans[0]
    base = [p for p in res.plans if not p.strategy.endswith("+slp")]
    assert slp[0].fabric_mm < min(p.fabric_mm for p in base if p.strategy == slp[0].notes["base"]) + 1e-6
    assert slp[0].check["method"] == "full"


def test_slp_off_option(env, ex2):
    inst, _ = ex2
    res = solve_order(inst, "one_way", time_budget_s=6, options={"workers": 2, "slp": False})
    assert env.slp_calls == 0 and not res.best.strategy.endswith("+slp")


def test_nest_time_is_split_by_weight_and_ints(env, ex2):
    inst, _ = ex2
    solve_order(inst, "free_180", time_budget_s=20, options={"workers": 2, "slp": False, "feedback": False})
    assert env.nest_calls and all(float(t).is_integer() and t >= 1 for _, t, _, _ in env.nest_calls)
    by_weight = sorted(env.nest_calls, key=lambda c: -c[1])
    assert by_weight[0][1] >= by_weight[-1][1]


def test_fallback_when_nesting_raises(env, ex2):
    inst, _ = ex2
    env.nest_raises = nesting.NestError("spyrrow died")
    res = solve_order(inst, "free_180", time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "free_180")
    assert res.best.valid and len(res.plans) >= 3
    assert any("nest_marker" in e for e in res.engine["errors"])
    assert all(v["engine"] == "shelf-fallback" for v in res.engine["layouts"].values())
    env.nest_raises = ValueError("any other exception too")
    strict_ok(inst, solve_order(inst, "one_way", time_budget_s=6, options={"workers": 2}), "one_way")


def test_fallback_when_nesting_and_shelf_nest_both_raise(env, ex2):
    inst, _ = ex2
    env.nest_raises = RuntimeError("boom")
    env.shelf_raises = True
    res = solve_order(inst, "bundle_one_way", time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "bundle_one_way")
    assert all(v["engine"] == "bbox-shelf-pipeline" for v in res.engine["layouts"].values())


def test_trivial_plan_when_the_planner_fails(env, ex2):
    inst, _ = ex2
    env.plans_raise = True
    res = solve_order(inst, "free_180", Limits(max_plies=50), time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "free_180")
    assert res.engine["fallback_used"] and res.best.strategy == "trivial_one_size_per_marker"
    assert res.best.metrics["n_markers"] == len(inst.sizes())
    assert all(h <= 50 for m in res.best.solution.markers for h in m.spreads)


def test_engine_layout_that_fails_the_checker_is_replaced_by_shelf(env, ex2):
    inst, _ = ex2
    env.break_layout = True
    res = solve_order(inst, "one_way", time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "one_way")
    lay = res.engine["layouts"]
    assert lay and all(v["valid"] for v in lay.values())
    assert any(v["engine"] == "shelf-fallback" for v in lay.values())      # multi-set columns were replaced


def test_planner_plan_with_wrong_total_is_rejected(env, ex2):
    inst, _ = ex2
    env.bad_plan = True
    res = solve_order(inst, "free_180", time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "free_180")
    assert any(r["strategy"] == "bad_total" for r in res.engine["rejected_plans"])
    assert all(p.strategy != "bad_total" for p in res.plans)


def test_limit_stress_on_a_real_dataset(env, datasets):
    inst = datasets["228"]
    lim = Limits(max_plies=50, max_sets=6, max_table_len=8000)
    res = solve_order(inst, "free_180", lim, time_budget_s=10, options={"workers": 2})
    rep = strict_ok(inst, res, "free_180", lim)
    for m in res.best.solution.markers:
        assert m.n_sets <= 6 and max(m.spreads) <= 50 and m.length <= 8000
    assert rep.metrics["n_spreads"] >= 5                              # 245 pieces at <= 50 plies per spread
    assert all(p.valid for p in res.plans)


def test_overlong_columns_are_replanned_with_real_lengths(env, datasets):
    """The fake planner believes 90 % efficiency; bounding boxes are far worse, so the multi-set columns come out
    longer than max_table_len and only the feedback re-plan (columns banned) produces valid plans."""
    inst = datasets["228"]
    est = inst.ratio_area({s: 1 for s in inst.sizes()}) / (inst.W * 0.9)
    lim = Limits(max_sets=8, max_table_len=est * 1.02)
    res = solve_order(inst, "free_180", lim, time_budget_s=40, options={"workers": 2})
    strict_ok(inst, res, "free_180", lim)
    assert all(m.length <= lim.max_table_len for p in res.plans for m in p.solution.markers)
    too_long = [k for k, v in res.engine["layouts"].items() if v["length_mm"] > lim.max_table_len]
    assert too_long, "scenario must contain a column that is longer than the table"
    # the re-plan ran with the measured over-long columns, so every plan avoids them
    assert env.replan_calls
    told = {ratio_str(dict(k)) for c in env.replan_calls for k in c[3]}
    assert told and told & set(too_long)


def test_impossible_limit_returns_a_flagged_plan_not_an_exception(env, ex2):
    inst, _ = ex2
    res = solve_order(inst, "free_180", Limits(max_table_len=50), time_budget_s=5, options={"workers": 2})
    assert not res.best.valid and any("limit_length" in v for v in res.best.check["violations"])


def test_progress_events_and_jsonl_log(env, ex2, tmp_path):
    inst, _ = ex2
    events = []
    log = tmp_path / "events.jsonl"
    solve_order(inst, "free_180", time_budget_s=6, progress=events.append,
                options={"workers": 2, "log_path": str(log)})
    names = [e["event"] for e in events]
    assert names[0] == "start" and names[-1] == "done"
    assert {"limits", "plans", "nest_batch", "nest_done"} <= set(names)
    ts = [e["t"] for e in events]
    assert ts == sorted(ts)
    lines = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    assert [x["event"] for x in lines] == names


def test_a_failing_progress_callback_never_breaks_the_solve(env, ex2):
    inst, _ = ex2

    def boom(_):
        raise RuntimeError("ui gone")

    assert solve_order(inst, "one_way", time_budget_s=5, progress=boom, options={"workers": 2}).best.valid


def test_custom_piece_angles_reach_the_nester_only_in_free_180(env, ex2, monkeypatch):
    inst, _ = ex2
    seen = []
    orig = nesting.nest_marker

    def spy(instance, req):
        seen.append((req.mode, req.custom_piece_angles))
        return orig(instance, req)

    monkeypatch.setattr(nesting, "nest_marker", spy)
    solve_order(inst, "free_180", custom_piece_angles={"R1": 0}, time_budget_s=5, options={"workers": 2})
    solve_order(inst, "one_way", custom_piece_angles={"R1": 0}, time_budget_s=5, options={"workers": 2})
    assert {m: a for m, a in seen} == {"free_180": {"R1": 0}, "one_way": None}


def test_bad_arguments(env, ex2):
    inst, _ = ex2
    with pytest.raises(ValueError):
        solve_order(inst, "diagonal")
    with pytest.raises(ValueError):
        solve_order(inst, "free_180", profile="turbo")


# ---------------------------------------------------------------------------------------------------------------
# nest_single_marker, CLI, transparency
# ---------------------------------------------------------------------------------------------------------------

def test_nest_single_marker_user_ratio_and_suggested(env, ex2):
    inst, _ = ex2
    marker, info = nest_single_marker(inst, {"S": 2, "M": 1}, "free_180", time_s=2)
    assert info["suggested"] is False and info["ratio"] == {"S": 2, "M": 1} and info["valid"]
    assert info["length_m"] == pytest.approx(marker.length / 1000.0, abs=1e-6)
    assert 0 < info["efficiency_pct"] < 100 and marker.marker_id == 1 and marker.n_sets == 3
    one = pipeline.replace(inst, order={"S": 2, "M": 1})
    assert checker.check_solution(one, pipeline.Solution([marker]).to_output_json(), "free_180", strict=True).ok
    marker2, info2 = nest_single_marker(inst, None, "one_way", Limits(max_sets=1), time_s=2)
    assert info2["suggested"] is True and info2["ratio"] == {"S": 1, "M": 1} and info2["warnings"]
    with pytest.raises(ValueError):
        nest_single_marker(inst, {"XXL": 1}, "free_180")


def test_cli_writes_exactly_two_root_keys_and_a_full_report(env, tmp_path, capsys):
    src, out, rep = tmp_path / "in.json", tmp_path / "OUT.json", tmp_path / "REPORT.json"
    src.write_text(json.dumps(EX2_INPUT), encoding="utf-8")
    rc = pipeline.main([str(src), "--mode", "free_180", "--profile", "demo_fast", "--out", str(out),
                        "--report", str(rep), "--max-plies", "60", "--time-budget", "6", "--workers", "2",
                        "--seed", "7"])
    assert rc == 0
    doc = read_json(out)
    assert list(doc) == ["markers", "placements"]
    inst = load_instance(EX2_INPUT)
    assert checker.check_solution(inst, doc, "free_180", Limits(max_plies=60, max_sets=16), strict=True).ok
    r = read_json(rep)
    assert {"metrics", "plans", "limits", "timings", "transparency", "valid", "proposed_limits",
            "effective_limits"} <= set(r)
    assert r["valid"] and len(r["plans"]) >= 3 and r["limits"]["max_plies"]["effective"] == 60
    assert r["limits"]["max_plies"]["source"] == "user" and r["limits"]["max_sets"]["reason"]
    assert r["metrics"]["n_markers"] >= 1 and "processing_time_min" in r["metrics"]
    assert r["transparency"]["data_use"]["personal_data_stored"] is False
    assert "valid=True" in capsys.readouterr().out


def test_cli_options_json_and_env(env, tmp_path, monkeypatch):
    src = tmp_path / "in.json"
    src.write_text(json.dumps(EX2_INPUT), encoding="utf-8")
    base = [str(src), "--out", str(tmp_path / "o.json"), "--report", str(tmp_path / "r.json"), "--time-budget", "5"]
    assert pipeline.main(base + ["--options", '{"workers": 2, "slp": false, "strategies": ["min_markers", '
                                 '"balanced_factory", "high_eff_ratio"]}']) == 0
    r = read_json(tmp_path / "r.json")
    assert r["engine"]["slp"] is False and r["engine"]["strategies"] == ["min_markers", "balanced_factory",
                                                                           "high_eff_ratio"]
    assert env.slp_calls == 0
    monkeypatch.setenv("FINALS_OPTIONS", '{"workers": 2, "feedback": false}')
    assert pipeline.main(base) == 0
    assert read_json(tmp_path / "r.json")["engine"]["feedback"] is False
    for k in ("best_strategy", "plans", "proposed_limits", "effective_limits", "timings", "metrics"):
        assert k in r
    assert {"strategy", "valid", "efficiency_pct", "total_fabric_m", "n_markers", "n_spreads"} <= set(r["plans"][0])
    assert r["timings"]["total_s"] > 0 and isinstance(r["best_strategy"], str)
    with pytest.raises(SystemExit):
        pipeline.main(base + ["--options", "[1]"])


@pytest.mark.parametrize("status,code", [("INFEASIBLE", 2), ("UNKNOWN", 3)])
def test_cli_exit_codes_and_no_out_json_when_no_valid_plan_exists(env, tmp_path, status, code):
    src = tmp_path / "in.json"
    src.write_text(json.dumps(EX1_INPUT), encoding="utf-8")
    env.classify = (status, "ly do thử")
    rc = pipeline.main([str(src), "--out", str(tmp_path / "o.json"), "--report", str(tmp_path / "r.json"),
                        "--max-table-len", "20", "--time-budget", "4", "--workers", "2"])
    assert rc == code and not (tmp_path / "o.json").exists()           # never an OUT.json for an invalid best plan
    rep = read_json(tmp_path / "r.json")
    assert rep["valid"] is False and rep["status"] == status and rep["status_reason"] == "ly do thử"
    assert {"phases", "timings"} <= set(rep)


def test_transparency_and_licenses():
    lic = {x["name"]: x for x in third_party_licenses()}
    for name in ("spyrrow", "numpy", "scipy", "shapely"):
        assert lic[name]["version"] and lic[name]["license"] not in ("", "unknown", "not installed")
        assert len(lic[name]["license"]) <= 100                      # a license name, never a license text
    assert {"HiGHS", "jagua-rs", "sparrow"} <= set(lic)
    assert "MPL" in lic["jagua-rs"]["license"]
    t = build_transparency(engine={"module": "x"}, profile="deep", strategies=["a"])
    json.dumps(t, ensure_ascii=False)
    assert t["data_use"]["results_computed_from_upload_only"] and t["data_use"]["personal_data_stored"] is False
    assert t["determinism"]["deterministic_seed"] and t["human_control"]["can_override_limits"]
    assert t["human_control"]["can_lock_pieces"] and t["title_vi"] and t["title_en"]
    assert all(a["label_vi"] and a["label_en"] for a in t["automation"])
    assert t["engine"] == {"module": "x"} and t["profile"] == "deep" and t["strategies"] == ["a"]
    assert any(ord(c) > 127 for c in t["summary_vi"])                 # real Vietnamese diacritics


# ---------------------------------------------------------------------------------------------------------------
# round 2: phases, incumbents, checkpoint, threads, timings, status
# ---------------------------------------------------------------------------------------------------------------

def run_events(inst, mode="free_180", budget=20, limits=None, **opt):
    events = []
    options = {"workers": 2}
    options.update(opt)
    res = solve_order(inst, mode, limits, time_budget_s=budget, progress=events.append, options=options)
    return res, events


def test_phase_order_budgets_and_planner_contract(env, ex2):
    inst, _ = ex2
    t_before = time.monotonic()
    res, ev = run_events(inst, budget=20)
    assert not res.engine["errors"], res.engine["errors"]
    assert [e["name"] for e in ev if e["event"] == "phase"] == ["scout", "feedback", "polish", "slp", "select"]
    # the planner is asked with the budget, the K scales and DEFAULT_STRATEGIES
    assert env.budget_seen == 20 and env.k_calls == [20]
    assert env.build_calls == [(tuple(cop.DEFAULT_STRATEGIES), [2, 4])]
    ph = res.phases
    assert ph["scout"]["end_s"] - ph["scout"]["start_s"] <= 0.30 * 20 + 1e-6
    assert sum(ph["scout"]["times"]) <= int(0.30 * 20) * ph["scout"]["concurrency"]
    assert ph["polish"]["start_s"] >= ph["scout"]["start_s"]
    call = env.polish_calls[0]
    # integration (round 2): polish takes all the nest time left (>= ~50 % of the budget), up to nest_end - allow
    # (round 3: reserve 6 %, SLP 5 %)
    assert 0.5 * 20 <= call["time_budget_s"] <= 20 * (1 - 0.06 - 0.05) + 1e-6
    assert call["deadline"] - call["now"] == pytest.approx(call["time_budget_s"], abs=0.5)
    assert call["deadline"] <= t_before + 20 * (1 - 0.06 - 0.05) + 0.5                # shared absolute deadline
    assert call["total_workers"] == 2 and call["mode"] == "free_180" and call["n_targets"] >= 1
    # round 3 (polish_impl "slots"): every marker of the leading plan is a candidate target
    assert len(env.target_calls) == 1 and env.target_calls[0] >= 1
    assert res.phases["polish"]["impl"] == "slots"
    # feedback: ONE round, pessimism 2.5, marker cost only for high_eff_ratio, plus the measured-only plan
    strategies = [c[0] for c in env.replan_calls]
    assert sorted(strategies) == sorted(cop.DEFAULT_STRATEGIES)
    for strat, pess, mc, real in env.replan_calls:
        assert pess == 2.5
        assert (mc == pytest.approx(0.002 * inst.ideal_length_mm())) if strat == "high_eff_ratio" else mc is None
    measured = {k for k, *_ in env.nest_calls}
    assert env.mo_calls and all(set(real) <= measured for _, real in env.mo_calls)   # only engine-measured columns
    assert [c[0] for c in env.mo_calls] == ["measured_only", "measured_only_post"]   # feedback + post-polish re-MILP
    assert "measured_only" in ph["feedback"] and "best_fabric_before_mm" in ph["post_milp"]
    names = [e["event"] for e in ev]
    assert names.index("checkpoint") < [i for i, e in enumerate(ev) if e.get("name") == "polish"][0]
    assert res.best.valid and res.status == "OK" and res.status_reason


def test_timing_keys_and_wall_clock_include_everything(env, ex2):
    inst, _ = ex2
    res = solve_order(inst, "free_180", time_budget_s=8, options={"workers": 2}, t_start=time.perf_counter() - 2.0)
    assert set(TIMING_KEYS) <= set(res.timings) and all(res.timings[k] >= 0 for k in TIMING_KEYS)
    assert res.timings["init_s"] >= 2.0 and res.timings["total_s"] >= 2.0     # time before the call is counted
    parts = sum(res.timings[k] for k in TIMING_KEYS if k not in ("total_s", "init_s"))
    assert parts <= res.timings["total_s"] + 1e-6
    assert res.timings["plan_s"] > 0 and res.timings["check_s"] > 0 and res.timings["scout_s"] > 0
    assert res.best.metrics["processing_time_min"] >= 2.0 / 60.0 - 1e-3


def test_concurrency_plan_math():
    for w in range(1, 40):
        conc, per = concurrency_plan(w)
        assert conc == max(1, min(3, w // 4)) and per >= 1 and conc * per <= w
    assert concurrency_plan(12) == (3, 4) and concurrency_plan(2) == (1, 2) and concurrency_plan(8) == (2, 4)
    assert concurrency_plan(6, parallel=3) == (3, 2) and concurrency_plan(2, parallel=3) == (2, 1)


def test_threads_never_exceed_workers(env, ex2):
    inst, _ = ex2
    env.nest_sleep = 0.05
    solve_order(inst, "free_180", time_budget_s=20, options={"workers": 12, "slp": False})
    assert 2 <= env.max_running <= 3 and set(env.workers_seen) == {4}
    assert env.max_running * 4 <= 12
    assert env.polish_calls[0]["total_workers"] == 12


def test_incumbent_marker_never_lost_when_polish_is_worse_or_broken(env, datasets):
    inst = datasets["228"]
    env.nest_sep = 80.0
    base = solve_order(inst, "free_180", Limits(max_sets=4), time_budget_s=40, options={"workers": 2, "slp": False,
                                                                                         "polish": False})
    assert not env.polish_calls
    for mode in ("longer", "invalid_shorter", "raise"):
        env.polish_mode = mode
        res = solve_order(inst, "free_180", Limits(max_sets=4), time_budget_s=40,
                          options={"workers": 2, "slp": False})
        strict_ok(inst, res, "free_180", Limits(max_sets=4))
        assert env.polish_calls
        assert res.phases["polish"].get("adopted", []) == [], mode
        assert res.best.fabric_mm <= base.best.fabric_mm + 1e-6, mode
        if mode != "raise":
            assert res.phases["polish"]["rejected"], mode
        else:
            assert "polish exploded" in res.phases["polish"]["error"]


def test_polish_improvement_is_adopted_and_checkpointed(env, datasets):
    inst = datasets["228"]
    env.nest_sep = 80.0
    env.polish_mode = "better"
    got, at_polish = [], []
    env.polish_hook = lambda: at_polish.append(len(got))
    res = solve_order(inst, "free_180", Limits(max_sets=4), time_budget_s=40, checkpoint=got.append,
                      options={"workers": 2, "slp": False})
    strict_ok(inst, res, "free_180", Limits(max_sets=4))
    assert res.phases["polish"]["adopted"] and sum(res.phases["polish"]["gains_mm"].values()) > 0
    assert got and at_polish and at_polish[0] >= 1 and len(got) > at_polish[0]       # early + improving checkpoints
    assert all(p.valid for p in got)
    fabs = [p.fabric_mm for p in got]
    assert all(b < a for a, b in zip(fabs, fabs[1:]))                                  # overwrite only with better
    assert res.best.fabric_mm <= fabs[-1] + pipeline.TIE_MM
    base = solve_order(inst, "free_180", Limits(max_sets=4), time_budget_s=40,
                       options={"workers": 2, "slp": False, "polish": False})
    assert res.best.fabric_mm < base.best.fabric_mm


def test_layout_from_another_mode_needs_the_strict_check_in_the_target_mode(env, datasets):
    inst = datasets["228"]
    pid = inst.pieces_of(inst.sizes()[0])[0].id
    env.nest_sep = 80.0
    env.polish_mode = "flipped"          # shorter layout labelled one_way whose pieces are all rotated by 180
    lim = Limits(max_sets=4)
    res = solve_order(inst, "free_180", lim, custom_piece_angles={pid: 0}, time_budget_s=40,
                      options={"workers": 2, "slp": False})
    strict_ok(inst, res, "free_180", lim, {pid: 0})
    assert res.phases["polish"]["adopted"] == [] and res.phases["polish"]["rejected"]   # angle lock violated
    assert env.polish_calls[0]["custom"] == {pid: 0}
    res2 = solve_order(inst, "free_180", lim, time_budget_s=40, options={"workers": 2, "slp": False})
    strict_ok(inst, res2, "free_180", lim)
    assert res2.phases["polish"]["adopted"]                                              # same layout, no lock: fine


def test_selection_gets_three_distinct_plans_and_local_fallback_works(env, ex2):
    inst, _ = ex2
    res = solve_order(inst, "free_180", time_budget_s=8, options={"workers": 2})
    call = env.select_calls[-1]
    assert call["min_checked"] == 3 and call["n_distinct"] >= 3 and len(res.plans) >= 3
    assert res.phases["select"]["module"] == "selection" and res.phases["select"]["n_valid"] >= 3
    env.select_raises = True
    res2 = solve_order(inst, "free_180", time_budget_s=8, options={"workers": 2})
    strict_ok(inst, res2, "free_180")
    assert res2.phases["select"]["module"] == "local fallback" and len(res2.plans) >= 3
    assert res2.best.fabric_mm == pytest.approx(res.best.fabric_mm, abs=pipeline.TIE_MM)


def test_options_are_ablation_switches(env, ex2):
    inst, _ = ex2
    res, ev = run_events(inst, budget=20, polish=False, scout_frac=0.5, k_caps=[], expl_frac=0.7, slp=False,
                         feedback_marker_cost=0, pessimism_pp=1.0, race_n=5)
    assert not env.polish_calls and not [e for e in ev if e.get("name") == "polish"]
    assert [c[0] for c in env.mo_calls] == ["measured_only"]                         # no post-polish re-MILP
    assert env.build_calls == [(tuple(cop.DEFAULT_STRATEGIES), None)]
    assert set(env.expl) == {0.7} and {c[1] for c in env.replan_calls} == {1.0}
    assert all(c[2] is None for c in env.replan_calls)
    assert res.phases["scout"]["end_s"] - res.phases["scout"]["start_s"] <= 0.5 * 20 + 1e-6
    assert res.engine["options"]["scout_frac"] == 0.5 and res.engine["polish"] is False


def test_race_n_and_expl_frac_are_forwarded_when_polish_accepts_them(env, ex2, monkeypatch):
    inst, _ = ex2
    seen = {}

    def polish_kw(instance, targets, mode, **kw):
        seen.update(kw)
        return polish_mod.PolishResult({t.key: t.incumbent for t in targets}, {}, [])

    monkeypatch.setattr(polish_mod, "polish_plan", polish_kw)
    solve_order(inst, "free_180", time_budget_s=10, options={"workers": 4, "race_n": 5, "expl_frac": 0.6,
                                                              "polish_targets": 1, "polish_impl": "race"})
    assert seen["race_n"] == 5 and seen["expl_frac"] == 0.6 and seen["total_workers"] == 4 and seen["deep"] is False
    assert env.target_calls[-1] == 1
    solve_order(inst, "free_180", profile="deep", time_budget_s=10, options={"workers": 4, "polish_impl": "race"})
    assert seen["deep"] is True                                        # deep follows the profile, not the budget


def test_slots_polish_gets_concurrency_warm_and_own_frac(env, ex2, monkeypatch):
    inst, _ = ex2
    seen = {}

    def slots_kw(instance, targets, mode, **kw):
        seen.update(kw)
        seen["n_targets"] = len(targets)
        return polish_mod.PolishResult({t.key: t.incumbent for t in targets}, {}, [])

    monkeypatch.setattr(polish_mod, "polish_slots", slots_kw)
    res = solve_order(inst, "free_180", time_budget_s=10, options={"workers": 12, "expl_frac": 0.6, "warm": False,
                                                                    "polish_own_frac": 0.4})
    assert seen["conc"] == 3 and seen["total_workers"] == 12 and seen["warm"] is False
    assert seen["own_frac"] == 0.4 and seen["expl_frac"] == 0.6 and "race_n" not in seen
    assert seen["deadline"] > time.monotonic() - 10 and seen["n_targets"] >= 1
    assert res.phases["polish"]["impl"] == "slots"


def test_single_set_limit_and_single_size_orders_work(env, ex1, ex2):
    inst, _ = ex2
    res = solve_order(inst, "one_way", Limits(max_sets=1), time_budget_s=6, options={"workers": 2})
    strict_ok(inst, res, "one_way", Limits(max_sets=1))
    assert all(m.n_sets == 1 for m in res.best.solution.markers)
    one = load_instance({"W": 1500, "order": {"S": 60}, "pieces": [EX1_INPUT["pieces"][0]]}, "one-size")
    res = solve_order(one, "free_180", time_budget_s=6, options={"workers": 2})
    strict_ok(one, res, "free_180")
    assert res.best.valid and res.best.metrics["n_markers"] >= 1


def test_no_valid_plan_gets_status_from_classify(env, ex2):
    inst, _ = ex2
    env.classify = ("INFEASIBLE", "mảnh dài hơn bàn cắt")
    res = solve_order(inst, "free_180", Limits(max_table_len=50), time_budget_s=5, options={"workers": 2})
    assert not res.best.valid and res.status == "INFEASIBLE" and res.status_reason == "mảnh dài hơn bàn cắt"
    assert pipeline.exit_code(res) == 2
    env.classify = ("UNKNOWN", "hết thời gian")
    res = solve_order(inst, "free_180", Limits(max_table_len=50), time_budget_s=5, options={"workers": 2})
    assert res.status == "UNKNOWN" and pipeline.exit_code(res) == 3


def test_cli_out_json_exists_and_is_valid_before_polish_and_report_has_phases(env, tmp_path):
    src, out, rep = tmp_path / "in.json", tmp_path / "OUT.json", tmp_path / "REPORT.json"
    src.write_text(json.dumps(EX2_INPUT), encoding="utf-8")
    seen = {}

    def hook():
        seen["exists"] = out.exists()
        seen["doc"] = read_json(out) if out.exists() else None
        seen["files"] = sorted(p.name for p in tmp_path.iterdir())

    env.polish_hook = hook
    rc = pipeline.main([str(src), "--mode", "free_180", "--out", str(out), "--report", str(rep),
                        "--time-budget", "8", "--workers", "2"])
    assert rc == 0 and seen["exists"]                                  # early checkpoint written before the polish
    inst = load_instance(EX2_INPUT)
    assert checker.check_solution(inst, seen["doc"], "free_180", Limits(max_sets=16, max_plies=120), strict=True).ok
    assert list(seen["doc"]) == ["markers", "placements"]
    assert not [f for f in seen["files"] if f.endswith(".tmp")]       # atomic write leaves no temp file behind
    r = read_json(rep)
    assert r["status"] == "OK" and set(TIMING_KEYS) <= set(r["timings"]) and r["timings"]["write_s"] > 0
    assert {"polish", "scout", "feedback", "post_milp", "select", "checkpoints"} <= set(r["phases"])
    assert r["phases"]["threads"]["workers"] == 2 and r["timings"]["total_s"] >= r["timings"]["check_s"]
    assert checker.check_solution(inst, read_json(out), "free_180", Limits(max_sets=16, max_plies=120),
                                  strict=True).ok


# ---------------------------------------------------------------------------------------------------------------
# real modules (skips while cop/ and nesting/ are scaffold stubs)
# ---------------------------------------------------------------------------------------------------------------

def _real_modules_ready() -> bool:
    try:
        nesting.engine_info()
        cop.propose_limits(load_instance(EX2_INPUT), Limits(), "free_180")
        return True
    except NotImplementedError:
        return False


@pytest.mark.slow
@pytest.mark.skipif(not _real_modules_ready(), reason="cop/ and nesting/ are still scaffold stubs (runs after integration)")
@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_real_e2e_statement_example_2(mode):
    inst = load_instance(EX2_INPUT, "ex2")
    res = solve_order(inst, mode, Limits(max_plies=50), time_budget_s=12, options={"workers": 2})
    assert res.best.valid and len(res.plans) >= 3
    strict_ok(inst, res, mode)
