"""Tests of finals_core.nesting (SA-3): bundle split (pure), item model (pure), cache, spyrrow nests (fast 1-3 s
nests on a small synthetic instance, slow ones on real data)."""
from __future__ import annotations

import os
import threading

import pytest

from finals_core.checker import check_solution
from finals_core.nesting import bundle_split
from finals_core.nesting.spyrrow_engine import (NestCache, NestError, NestRequest, NestResult, build_specs,
                                                budget_bucket, check_marker_strict, engine_info, expl_split,
                                                nest_best_phase, nest_marker, _solve_once)
from finals_core.schema import Instance, Marker, Piece, Solution, load_instance, size_sort_key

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


def test_phase_variants_are_distinct_valid_and_contain_default():
    r = {"S": 3, "M": 3, "L": 2, "XL": 1}
    vs = bundle_split.phase_variants(r, 8)
    assert bundle_split.default_k(r) in vs[:3]
    keys = [bundle_split.k_key(v) for v in vs]
    assert len(set(keys)) == len(keys) >= 4
    for v in vs:
        bundle_split.normalize_k(r, v)                       # all within 0..c_s
    odd_alt = vs[0]                                          # alternating(True) is the measured best, first
    assert odd_alt["S"] == 2 and odd_alt["M"] == 1 and odd_alt["XL"] == 1 and odd_alt["L"] == 1   # ceil, floor, ceil
    assert {"S": 3, "M": 3, "L": 2, "XL": 1} in vs and {"S": 0, "M": 0, "L": 0, "XL": 0} in vs
    assert len(bundle_split.phase_variants(r, 2)) == 2
    assert len(bundle_split.phase_variants({"M": 2}, 8)) == 3                # floor == ceil: only all-0/all-180 extra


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


# ------------------------------------------------------------------------------------- R2-G: expl_frac plumbing

class _FakeCfg:
    last = None

    def __init__(self, **kw):
        if kw.get("total_computation_time") is None and not (kw.get("exploration_time") and kw.get("compression_time")):
            raise ValueError("fake: need total or both phase times")
        if kw.get("total_computation_time") is not None and (kw.get("exploration_time") or kw.get("compression_time")):
            raise ValueError("fake: total and phase times together")
        self.kw = kw
        _FakeCfg.last = kw


class _FakeItem:
    def __init__(self, id, shape, demand, allowed_orientations):
        self.id, self.demand = id, demand


class _FakePlaced:
    def __init__(self, id, x):
        self.id, self.rotation, self.translation = id, 0.0, (x, 0.0)


class _FakeSol:
    def __init__(self, items):
        self.width, self.density = 1.0, 0.5
        self.placed_items = [_FakePlaced(it.id, 1000.0 * i + 10.0 * j) for i, it in enumerate(items) for j in range(it.demand)]


class _FakeInstance:
    def __init__(self, name, strip_height, items):
        self.items = items

    def solve(self, cfg, *a):
        return _FakeSol(self.items)


class _FakeSpyrrow:
    StripPackingConfig, Item, StripPackingInstance = _FakeCfg, _FakeItem, _FakeInstance


def test_expl_split_rules():
    assert expl_split(10, None) is None
    assert expl_split(10, 0.7) == (7, 3)
    assert expl_split(10, 0.5) == (5, 5)
    assert expl_split(10, 0.85) == (8, 2)          # round(8.5) = 8 (banker's) -> compression 2
    assert expl_split(1, 0.7) == (1, 1)            # both phases at least 1 s
    assert expl_split(2, 0.99) == (2, 1)
    for bad in (0.0, 1.0, -0.2, 1.5):
        with pytest.raises(ValueError):
            expl_split(10, bad)


def test_expl_frac_reaches_spyrrow_config(small):
    specs = build_specs(small, {"S": 1}, "one_way")
    base = dict(ratio={"S": 1}, mode="one_way", time_s=10.0, workers=1)
    _solve_once(_FakeSpyrrow, small, specs, NestRequest(**base), 0.02)
    assert _FakeCfg.last["total_computation_time"] == 10 and "exploration_time" not in _FakeCfg.last
    _, meta = _solve_once(_FakeSpyrrow, small, specs, NestRequest(expl_frac=0.7, **base), 0.02)
    kw = _FakeCfg.last
    assert kw["total_computation_time"] is None and (kw["exploration_time"], kw["compression_time"]) == (7, 3)
    assert meta["expl_compr_s"] == (7, 3)
    with pytest.raises(ValueError):
        _solve_once(_FakeSpyrrow, small, specs, NestRequest(expl_frac=1.0, **base), 0.02)


@pytest.mark.parametrize("frac", [None, 0.7])
def test_nest_expl_frac_real_1s(small, frac):
    res = nest_marker(small, NestRequest({"S": 2, "M": 1}, "free_180", 1.0, workers=1, expl_frac=frac))
    _check(small, res, "free_180")
    assert ("expl_compr_s" in res.meta) == (frac is not None)


# ------------------------------------------------------------------------------- R2-G: phase_variants coverage

@pytest.mark.parametrize("r", [{"S": 3, "M": 3, "L": 2, "XL": 1}, {"S": 1, "M": 2, "L": 2, "XL": 1}, {"S": 3, "M": 2}])
def test_named_variants_reachable(r):
    nv = bundle_split.named_variants(r)
    assert set(nv) == set(bundle_split.VARIANT_NAMES) and set(bundle_split.PHASE_ORDER) == set(nv)
    assert nv["floor"] == bundle_split.default_k(r)
    assert nv["all0"] == {s: c for s, c in r.items()} and set(nv["all180"].values()) == {0}
    for v in nv.values():
        bundle_split.normalize_k(r, v)
    # floor / alternating(True) / alternating(False) / all-0 all appear (all-0 with n large enough) in the order list
    got = [bundle_split.k_key(v) for v in bundle_split.phase_variants(r, 8)]
    for name in ("floor", "alt_true", "alt_false", "all0"):
        assert bundle_split.k_key(nv[name]) in got
    assert got[0] == bundle_split.k_key(nv["alt_true"])


def test_phase_variants_order_and_prefix():
    r = {"S": 3, "M": 3, "L": 2, "XL": 1}
    full = bundle_split.phase_variants(r, 12)
    assert bundle_split.phase_variants(r, 3) == full[:3]
    assert full[:3] == [bundle_split.named_variants(r)[n] for n in ("alt_true", "alt_false", "floor")]
    custom = bundle_split.phase_variants(r, 2, order=("all0", "floor"))
    assert custom == [bundle_split.named_variants(r)["all0"], bundle_split.default_k(r)]
    even = {"S": 2, "M": 4}                                   # floor == ceil == alternating: duplicates dropped
    assert len(bundle_split.phase_variants(even, 12)) == len({bundle_split.k_key(v) for v in bundle_split.phase_variants(even, 12)})
