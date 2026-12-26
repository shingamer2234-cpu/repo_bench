"""Tests of finals_core.nesting (SA-3): bundle split (pure), item model (pure), cache, spyrrow nests (fast 1-3 s
nests on a small synthetic instance, slow ones on real data)."""
from __future__ import annotations

from dataclasses import replace
import os
import threading

import pytest

from finals_core.checker import check_solution
from finals_core.nesting import bundle_split
from finals_core.nesting.spyrrow_engine import (CONTINUE_SEP_FINE_STEP_MM, CONTINUE_SEP_FINE_THRESHOLD_MM,
                                                CONTINUE_SEP_MIN_MM, CONTINUE_SEP_STEP_MM, NestCache, NestError,
                                                NestRequest, NestResult, _config_kwargs, build_specs, budget_bucket,
                                                check_marker_strict, continuable, continue_sep_step, continue_seps,
                                                engine_info, nest_best_phase, nest_marker)
from finals_core.schema import Instance, Marker, Piece, Solution, load_instance

SMALL_ORDER = {"S": 4, "M": 4}


def _small_instance() -> Instance:
    def rect(w, h):
        return ((0.0, 0.0), (w, 0.0), (w, h), (0.0, h))

    pieces = (
        Piece("A", "S", 2, rect(120, 80)),
        Piece("B", "S", 1, ((0.0, 0.0), (100.0, 0.0), (100.0, 40.0), (30.0, 90.0), (0.0, 60.0))),   # asymmetric
        Piece("A", "M", 2, rect(130, 86)),
        Piece("B", "M", 1, ((0.0, 0.0), (108.0, 0.0), (108.0, 43.0), (32.0, 97.0), (0.0, 65.0))),
    )
    return Instance("small", 400.0, dict(SMALL_ORDER), pieces)


@pytest.fixture(scope="module")
def small():
    return _small_instance()


# ------------------------------------------------------------------------------------------ bundle split (pure)

def test_default_k_and_counts():
    r = {"S": 3, "M": 2, "L": 1, "XL": 0}
    assert bundle_split.default_k(r) == {"S": 1, "M": 1, "L": 0}
    assert bundle_split.split_counts(r) == {"S": (1, 2), "M": (1, 1), "L": (0, 1)}
    assert bundle_split.set_angles(r, {"S": 2}) == {"S": [0, 0, 180], "M": [0, 180], "L": [180]}
    with pytest.raises(ValueError):
        bundle_split.normalize_k(r, {"S": 4})


def test_phase_variants_are_distinct_valid_and_start_with_default():
    r = {"S": 3, "M": 3, "L": 2, "XL": 1}
    vs = bundle_split.phase_variants(r, 8)
    assert vs[0] == bundle_split.default_k(r)
    keys = [bundle_split.k_key(v) for v in vs]
    assert len(set(keys)) == len(keys) >= 4
    for v in vs:
        bundle_split.normalize_k(r, v)                       # all within 0..c_s
    odd_alt = vs[1]
    assert odd_alt["S"] == 2 and odd_alt["M"] == 1 and odd_alt["XL"] == 1 and odd_alt["L"] == 1   # ceil, floor, ceil
    assert {"S": 3, "M": 3, "L": 2, "XL": 1} in vs and {"S": 0, "M": 0, "L": 0, "XL": 0} in vs
    assert len(bundle_split.phase_variants(r, 2)) == 2
    assert len(bundle_split.phase_variants({"M": 2}, 8)) == 3                # floor == ceil: only all-0/all-180 extra
    assert bundle_split.phase_variants(r, 0) == []


def test_outer_inner_and_area_balanced_splits_on_real_datasets(data_path):
    r4 = {"S": 1, "M": 1, "L": 1, "XL": 1}
    r5 = {"S": 1, "M": 2, "L": 1, "XL": 1}
    vs4 = bundle_split.phase_variants(r4, 6)
    assert vs4[0] == {"S": 0, "M": 0, "L": 0, "XL": 0}
    assert vs4[1] == {"S": 1, "M": 0, "L": 1, "XL": 0}                       # alt_true
    assert vs4[2] == {"S": 1, "M": 0, "L": 0, "XL": 1}                       # outer_inner: S+XL vs M+L
    assert vs4[3] == {"S": 0, "M": 1, "L": 1, "XL": 0}                       # outer_inner_inv: M+L vs S+XL
    vs5 = bundle_split.phase_variants(r5, 5)
    assert {"S": 1, "M": 1, "L": 1, "XL": 0} in vs5                          # small_large included within n=5

    for name in ("228", "9968", "V3207-BLUE"):
        inst = load_instance(data_path / f"{name}.json")
        areas = {s: inst.kit_area(s) for s in inst.sizes()}

        nv4 = bundle_split.named_variants(r4, size_areas=areas)
        assert nv4["area_bal"] in (nv4["outer_inner"], nv4["outer_inner_inv"])
        assert bundle_split.split_area_imbalance(r4, nv4["area_bal"], areas) < (
            bundle_split.split_area_imbalance(r4, nv4["alt_true"], areas)
        )
        pv4_area = bundle_split.phase_variants(r4, 4, size_areas=areas)
        assert pv4_area[0] == bundle_split.default_k(r4)
        assert pv4_area[1] == nv4["area_bal"]
        assert pv4_area[2] == nv4["area_bal_inv"]

        bal5 = bundle_split.area_balanced_splits(r5, areas)
        assert len(bal5) == 3
        nv5 = bundle_split.named_variants(r5, size_areas=areas)
        assert bundle_split.split_area_imbalance(r5, nv5["area_bal"], areas) < (
            bundle_split.split_area_imbalance(r5, nv5["alt_true"], areas)
        )
        assert bundle_split.split_area_imbalance(r5, nv5["area_half"], areas) <= (
            bundle_split.split_area_imbalance(r5, nv5["area_bal"], areas)
        )


def test_phase_variants_custom_order_and_edge_cases():
    r_even = {"S": 2, "M": 2}
    areas = {"S": 100.0, "M": 110.0}
    bal_even = bundle_split.area_balanced_splits(r_even, areas)
    assert bal_even[0] == {"S": 1, "M": 1}
    assert bundle_split.split_area_imbalance(r_even, bal_even[0], areas) == pytest.approx(0.0)
    assert bal_even[1] in ({"S": 2, "M": 0}, {"S": 0, "M": 2})

    r4 = {"S": 1, "M": 1, "L": 1, "XL": 1}
    areas4 = {"S": 100.0, "M": 110.0, "L": 120.0, "XL": 130.0}
    custom = bundle_split.phase_variants(r4, 3, order=("area_bal", "area_bal_inv", "floor"), size_areas=areas4)
    assert custom == [{"S": 1, "M": 0, "L": 0, "XL": 1}, {"S": 0, "M": 1, "L": 1, "XL": 0}, {"S": 0, "M": 0, "L": 0, "XL": 0}]

    # Greedy fallback when |odd| > 12 stays fast and produces balanced valid splits
    many_ratio = {f"Z{i:02d}": 1 for i in range(14)}
    many_areas = {f"Z{i:02d}": 100.0 + i for i in range(14)}
    bal_many = bundle_split.area_balanced_splits(many_ratio, many_areas)
    assert len(bal_many) >= 2
    for v in bal_many:
        bundle_split.normalize_k(many_ratio, v)
    assert bundle_split.split_area_imbalance(many_ratio, bal_many[0], many_areas) <= 2.0


def test_continuation_seps_schedule_and_continuable():
    assert CONTINUE_SEP_MIN_MM == pytest.approx(0.0015)
    assert continue_sep_step(0.022) == pytest.approx(CONTINUE_SEP_STEP_MM)
    assert continue_sep_step(CONTINUE_SEP_FINE_THRESHOLD_MM) == pytest.approx(CONTINUE_SEP_FINE_STEP_MM)
    assert continue_seps(0.012) == [pytest.approx(0.0105), pytest.approx(0.009), pytest.approx(0.007)]
    assert continue_seps(0.022) == [pytest.approx(0.020), pytest.approx(0.019), pytest.approx(0.017), pytest.approx(0.016)]
    assert continue_seps(0.006) == [pytest.approx(0.0045), pytest.approx(0.003), pytest.approx(0.0015)]
    assert continue_seps(0.003) == [pytest.approx(0.0015)]
    assert continue_seps(0.0029) == []
    assert continue_seps(CONTINUE_SEP_MIN_MM) == []

    # Full primary schedule from FIRST_SEP_MM = 0.022 down to CONTINUE_SEP_MIN_MM = 0.0015 gives 12 continuations
    sep = 0.022
    chain = [sep]
    while True:
        res = NestResult({"S": 1}, "free_180", 500.0, 0.8, [], True, 1.0, "fake",
                         {"solution": object(), "sep_used": sep})
        if not continuable(res):
            break
        seps = continue_seps(sep)
        assert seps and seps[0] < sep
        sep = seps[0]
        chain.append(sep)
    assert len(chain) == 13                                                  # 1 fresh + 12 continuations
    assert chain[-1] == pytest.approx(CONTINUE_SEP_MIN_MM)
    assert not continuable(NestResult({"S": 1}, "free_180", 500.0, 0.8, [], True, 1.0, "fake", {}))


def test_config_kwargs_expl_frac():
    req_default = NestRequest({"S": 1}, "free_180", 10.0, seed=7, workers=2)
    kw, budget = _config_kwargs(req_default, 0.02)
    assert budget == 10 and kw["total_computation_time"] == 10
    assert "exploration_time" not in kw and "compression_time" not in kw

    req_split = NestRequest({"S": 1}, "free_180", 10.0, seed=7, workers=2, expl_frac=0.4)
    kw2, budget2 = _config_kwargs(req_split, 0.01)
    assert budget2 == 10 and kw2["total_computation_time"] is None
    assert kw2["exploration_time"] == 4 and kw2["compression_time"] == 6

    req_tiny = NestRequest({"S": 1}, "free_180", 1.0, expl_frac=0.4)
    kw3, budget3 = _config_kwargs(req_tiny, 0.01)
    assert budget3 == 1 and kw3["total_computation_time"] == 1 and "exploration_time" not in kw3

    req_override = NestRequest({"S": 1}, "free_180", 10.0, spyrrow_kwargs={"exploration_time": 3, "compression_time": 5})
    kw4, _ = _config_kwargs(req_override, 0.01)
    assert kw4["total_computation_time"] is None and kw4["exploration_time"] == 3 and kw4["compression_time"] == 5

    with pytest.raises(ValueError):
        _config_kwargs(NestRequest({"S": 1}, "free_180", 10.0, expl_frac=0.0), 0.01)
    with pytest.raises(ValueError):
        _config_kwargs(NestRequest({"S": 1}, "free_180", 10.0, expl_frac=1.0), 0.01)


# ------------------------------------------------------------------------------------------- item model (pure)

def test_build_specs_per_mode(small):
    r = {"S": 3, "M": 1}
    one = build_specs(small, r, "one_way")
    assert all(s.angles == [0] for s in one)
    assert {s.item_id: s.demand for s in one} == {"S:A": 6, "S:B": 3, "M:A": 2, "M:B": 1}
    free = build_specs(small, r, "free_180", {"S:B": 180, "A": 0})
    ang = {s.item_id: s.angles for s in free}
    assert ang["S:B"] == [180] and ang["S:A"] == [0] and ang["M:A"] == [0] and ang["M:B"] == [0, 180]
    b = build_specs(small, r, "bundle_one_way")                              # k = {S: 1, M: 0}
    d = {s.item_id: (s.demand, s.angles, s.sets) for s in b}
    assert d["S:A#s@0"] == (2, [0], [1])
    assert d["S:A#s@180"] == (4, [180], [2, 3])
    assert d["S:B#s@180"] == (2, [180], [2, 3])
    assert "M:A#s@0" not in d and d["M:A#s@180"] == (2, [180], [4])


# ------------------------------------------------------------------------------------------------------- cache

def _fake(length, ratio=None, mode="free_180"):
    return NestResult(ratio or {"S": 1}, mode, length, 0.8, [], True, 1.0, "fake")


def test_cache_put_keeps_shorter_and_get_best_over_buckets():
    c = NestCache()
    r = {"S": 1, "M": 2}
    k2 = NestCache.make_key(r, "free_180", 0.02, 2)
    k10 = NestCache.make_key(r, "free_180", 0.02, 10)
    assert k2 != k10 and budget_bucket(2.4) == 2 and budget_bucket(0.3) == 1 and budget_bucket(19) == 16
    c.put(k2, _fake(900.0))
    c.put(k2, _fake(950.0))
    assert c.get(k2).length == 900.0
    c.put(k2, _fake(880.0))
    assert c.get(k2).length == 880.0
    c.put(k10, _fake(870.0))
    assert c.get_best(r, "free_180").length == 870.0
    assert c.get_best(r, "free_180", time_s=10).length == 870.0
    assert c.get_best(r, "free_180", time_s=12) is None
    assert c.get_best(r, "free_180", time_s=20) is None                      # nothing computed with >= 20 s
    assert c.get_best(r, "free_180", sep_mm=0.005) is None
    assert c.get_best({"M": 2, "S": 1}, "free_180").length == 870.0         # key order independent
    assert c.get_best(r, "one_way") is None
    ka = NestCache.make_key(r, "free_180", 0.02, 10, {"S:A": 180})
    c.put(ka, _fake(500.0))
    assert c.get_best(r, "free_180").length == 870.0                         # other angles = other problem
    assert c.get_best(r, "free_180", custom_piece_angles={"S:A": 180}).length == 500.0


def test_cache_bundle_k_filter_and_threads():
    c = NestCache()
    r = {"S": 2, "M": 1}
    c.put(NestCache.make_key(r, "bundle_one_way", 0.02, 4, None, {"S": 1, "M": 0}), _fake(700.0, mode="bundle_one_way"))
    c.put(NestCache.make_key(r, "bundle_one_way", 0.02, 4, None, {"S": 2, "M": 0}), _fake(650.0, mode="bundle_one_way"))
    assert c.get_best(r, "bundle_one_way").length == 650.0
    assert c.get_best(r, "bundle_one_way", bundle_k={"S": 1}).length == 700.0       # M defaults to floor(1/2) = 0
    # default key == explicit default split
    assert NestCache.make_key(r, "bundle_one_way", 0.02, 4) == NestCache.make_key(r, "bundle_one_way", 0.02, 4, None, {"S": 1, "M": 0})

    def worker(i):
        for j in range(200):
            c.put(NestCache.make_key({"S": 1 + j % 5}, "one_way", 0.02, 1), _fake(1000.0 - i - j % 7, {"S": 1 + j % 5}, "one_way"))
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(c) == 2 + 5


# ---------------------------------------------------------------------------------------------- spyrrow nests

def test_engine_info():
    info = engine_info()
    assert info["available"] and info["version"] and isinstance(info["patched"], bool)
    assert info["patched"] == info["set_tuning"]


def _check(inst, res, mode, custom=None):
    assert check_marker_strict(inst, res.ratio, mode, res.placements, custom) == []
    sets = {}
    for p in res.placements:
        sets.setdefault(p.set_id, set()).add(p.size)
    assert sorted(sets) == list(range(1, sum(res.ratio.values()) + 1)) and all(len(v) == 1 for v in sets.values())
    assert min(x for p in res.placements for x, _ in p.vertices) == pytest.approx(0.0, abs=1e-9)
    assert res.efficiency == pytest.approx(inst.ratio_area(res.ratio) / (res.length * inst.W))


@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_nest_small_each_mode(small, mode):
    res = nest_marker(small, NestRequest({"S": 2, "M": 1}, mode, 1.0, workers=1, max_len=1e6))
    _check(small, res, mode)
    assert res.feasible and res.engine.startswith("spyrrow") and res.time_s > 0
    angles = {p.angle for p in res.placements}
    if mode == "one_way":
        assert angles == {0}


def test_nest_infeasible_flag(small):
    res = nest_marker(small, NestRequest({"S": 1}, "free_180", 1.0, workers=1, max_len=1.0))
    assert not res.feasible


def test_nest_custom_angles(small):
    custom = {"S:B": 180, "A": 0}
    res = nest_marker(small, NestRequest({"S": 2, "M": 1}, "free_180", 1.0, workers=1, custom_piece_angles=custom))
    _check(small, res, "free_180", custom)
    for p in res.placements:
        if (p.size, p.piece_id) == ("S", "B"):
            assert p.angle == 180
        if p.piece_id == "A":
            assert p.angle == 0


def test_nest_bundle_split_mapping(small):
    ratio = {"S": 3, "M": 2}
    res = nest_marker(small, NestRequest(ratio, "bundle_one_way", 2.0, workers=1))     # default k: S 1, M 1
    _check(small, res, "bundle_one_way")
    ang = {}
    for p in res.placements:
        ang.setdefault(p.set_id, set()).add(p.angle)
    assert all(len(a) == 1 for a in ang.values())
    per_size = {}
    for p in res.placements:
        per_size.setdefault(p.size, {})[p.set_id] = next(iter(ang[p.set_id]))
    for s, m in per_size.items():
        assert sorted(m.values()).count(0) == bundle_split.default_k(ratio)[s]
    res2 = nest_marker(small, NestRequest(ratio, "bundle_one_way", 1.0, workers=1, bundle_k={"S": 3, "M": 0}))
    _check(small, res2, "bundle_one_way")
    assert {p.angle for p in res2.placements if p.size == "S"} == {0}
    assert {p.angle for p in res2.placements if p.size == "M"} == {180}


def test_nest_best_phase_and_cache(small):
    cache = NestCache()
    res = nest_best_phase(small, NestRequest({"S": 1, "M": 1}, "bundle_one_way", 3.0, workers=1), n=3, cache=cache)
    _check(small, res, "bundle_one_way")
    assert len(res.meta["phases"]) == 3 and res.length == min(l for _, l in res.meta["phases"])
    assert len(cache) == 3


def test_bad_requests(small):
    with pytest.raises(NestError):
        nest_marker(small, NestRequest({"XL": 1}, "free_180", 1.0))
    with pytest.raises(NestError):
        nest_marker(small, NestRequest({}, "free_180", 1.0))
    with pytest.raises(ValueError):
        build_specs(small, {"S": 1}, "free_180", {"S:A": 90})


def test_checker_integration_two_markers_doc(small):
    """A nest embedded in a full Solution passes check_solution when order = ratio * plies."""
    res = nest_marker(small, NestRequest({"S": 1, "M": 1}, "free_180", 1.0, workers=1))
    inst = Instance(small.name, small.W, {"S": 3, "M": 3}, small.pieces)
    doc = Solution([Marker(1, res.ratio, [3], res.placements)]).to_output_json()
    assert check_solution(inst, doc, "free_180", strict=True).ok


# -------------------------------------------------------------------------------------------------- slow, real data

@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("FINALS_SLOW"), reason="slow real-data nests: set FINALS_SLOW=1")
@pytest.mark.parametrize("name,ratio", [("dev3-105-pcs", {"M": 4}), ("228", {"S": 1, "M": 1, "L": 1, "XL": 1}),
                                        ("9968", {"S": 1, "M": 1})])
@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_real_data_nests(data_path, name, ratio, mode):
    inst = load_instance(data_path / f"{name}.json")
    res = nest_marker(inst, NestRequest(ratio, mode, 5.0, workers=2))
    _check(inst, res, mode)
    assert 0.5 < res.efficiency < 0.95


def test_continue_a_layout_until_the_clearance_is_used_up(datasets):
    """The engine takes its own layout back, never makes it longer, and the angle rule may be relaxed on the way."""
    from finals_core.nesting.spyrrow_engine import CONTINUE_SEP_MIN_MM, check_marker_strict, continuable, nest_marker
    inst = datasets["PPJ-QJM-002-100CT"]
    req = NestRequest({"S": 1, "M": 1}, "bundle_one_way", 1, seed=1, workers=1, bundle_k={"S": 1, "M": 0},
                      sep_mm=0.01, spyrrow_kwargs={"poly_simpl_tolerance": 1e-4})
    res = nest_marker(inst, req)
    lengths = [res.length]
    while continuable(res):
        mode = "bundle_one_way" if len(lengths) < 3 else "free_180"
        res = nest_marker(inst, replace(req, mode=mode, seed=len(lengths) + 1, continue_from=res))
        assert not check_marker_strict(inst, res.ratio, mode, res.placements)
        lengths.append(res.length)
    assert len(lengths) >= 5 and lengths == sorted(lengths, reverse=True)
    assert CONTINUE_SEP_MIN_MM - 1e-9 <= res.meta["sep_used"] < CONTINUE_SEP_MIN_MM + CONTINUE_SEP_FINE_STEP_MM + 1e-9
    assert not continuable(res)
    with pytest.raises(NestError):
        nest_marker(inst, replace(req, continue_from=res))
