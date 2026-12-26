"""Round 3: polish.plan_slots (pure schedule), polish.polish_slots (fakes) and the spyrrow warm start."""
from __future__ import annotations

import random
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

from finals_core import polish
from finals_core.nesting import spyrrow_engine as se
from finals_core.nesting.spyrrow_engine import NestRequest, NestResult, RawSolution
from finals_core.polish import PolishTarget, plan_slots, polish_slots
from finals_core.schema import load_instance, ratio_key

DATA = Path(__file__).resolve().parents[2] / "finals_data"


# ------------------------------------------------------------------------------------------------ plan_slots

def test_one_heavy_marker_gets_every_slot():
    assert plan_slots([1.0], 3, 9.0, overhead_s=0.6) == [[(0, 8)], [(0, 8)], [(0, 8)]]


def test_54304_like_plan_two_own_slots_and_one_for_the_second_marker():
    # 110 x 4.32 m, 40 x 5.04 m, 65 x 0.80 m: shares .65 / .28 / .07 -> demands 1.96 / .83 / .21 slots
    w = [110 * 4319.0, 40 * 5042.0, 65 * 799.0]
    assert plan_slots(w, 3, 8.13, overhead_s=0.6) == [[(0, 7)], [(0, 7)], [(1, 7)]]


def test_light_markers_share_a_pool_slot_in_weight_order():
    got = plan_slots([0.5, 0.2, 0.15, 0.1, 0.05], 3, 9.0, overhead_s=0.6)
    assert got[0] == [(0, 8)] and got[1] == [(1, 8)]
    assert [i for i, _ in got[2]] == [2, 3, 4]
    assert got[2] == [(2, 4), (3, 2), (4, 1)]            # 3.9 -> 3 (+1 left over), 2.4 -> 2, floor 1


def test_pool_with_enough_weight_gets_a_slot_from_the_most_served_marker():
    assert plan_slots([0.9, 0.1], 3, 8.0, overhead_s=0.6) == [[(0, 7)], [(0, 7)], [(1, 7)]]
    assert plan_slots([0.7, 0.2, 0.1], 3, 8.0, overhead_s=0.6) == [[(0, 7)], [(1, 7)], [(2, 7)]]
    # below pool_min_share the heavy marker keeps its slots; conc 1 never donates
    assert plan_slots([0.95, 0.05], 3, 8.0, overhead_s=0.6) == [[(0, 7)], [(0, 7)], [(0, 7)]]
    assert plan_slots([0.9, 0.1], 3, 8.0, overhead_s=0.6, pool_min_share=0.2) == [[(0, 7)]] * 3
    assert plan_slots([0.9, 0.1], 1, 8.0, overhead_s=0.6) == [[(0, 7)]]


def test_window_too_short_or_nothing_to_do():
    assert plan_slots([1.0, 2.0], 3, 1.2, overhead_s=0.6) == [[], [], []]
    assert plan_slots([], 3, 10.0) == []
    assert plan_slots([1.0], 0, 10.0) == []
    assert plan_slots([0.0, 0.0], 2, 10.0) == [[], []]


def test_equal_markers_more_than_slots_heaviest_index_first():
    got = plan_slots([1.0] * 5, 3, 6.0, overhead_s=0.5)
    assert got == [[(0, 5)], [(1, 5)], [(2, 5)]]           # the 4th / 5th keep their incumbents


@pytest.mark.parametrize("seed", range(40))
def test_random_schedules_fit_the_window(seed):
    rng = random.Random(seed)
    n = rng.randint(1, 8)
    w = [rng.random() ** 3 * 1000 for _ in range(n)]
    conc = rng.randint(1, 4)
    win = rng.uniform(0.5, 60.0)
    ov = rng.choice([0.0, 0.3, 0.6, 1.0])
    got = plan_slots(w, conc, win, overhead_s=ov)
    assert len(got) == conc
    for jobs in got:
        assert sum(t + ov for _, t in jobs) <= win + 1e-6
        assert all(t >= 1 and isinstance(t, int) for _, t in jobs)
    used = [i for jobs in got for i, _ in jobs]
    if used:
        assert max(range(n), key=lambda i: (w[i], -i)) in used     # the heaviest marker is always polished


# ---------------------------------------------------------------------------------------- polish_slots (fakes)

def nr(length: float, ratio=None, **kw) -> NestResult:
    return NestResult(ratio=dict(ratio or {"S": 1}), mode="one_way", length=length, efficiency=0.8,
                      placements=["p"], feasible=kw.get("feasible", True), time_s=1.0, engine="fake",
                      meta=dict(kw.get("meta", {})))


def tgt(ratio, plies, length) -> PolishTarget:
    return PolishTarget(ratio_key(ratio), dict(ratio), plies, nr(length, ratio), plies * length)


class FakeEngine:
    def __init__(self, monkeypatch, lengths, *, valid=True, raise_for=None, feasible=True):
        self.lengths = lengths            # ratio_key -> list of lengths returned in order
        self.calls: list[NestRequest] = []
        self.lock = threading.Lock()
        self.valid, self.raise_for, self.feasible = valid, raise_for, feasible
        monkeypatch.setattr(polish, "nest_marker", self.nest)
        monkeypatch.setattr(polish._race, "_check_target", self.check)

    def nest(self, instance, req):
        with self.lock:
            self.calls.append(req)
            k = ratio_key(req.ratio)
            if self.raise_for is not None and k == self.raise_for:
                raise RuntimeError("engine exploded")
            L = self.lengths[k].pop(0)
        return nr(L, req.ratio, meta={"warm": "used" if req.warm_from is not None else "cold"},
                  feasible=self.feasible)

    def check(self, instance, res, mode, custom, max_len):
        feas = max_len is None or res.length <= max_len
        return self.valid, feas, ([] if self.valid else ["overlap: fake"])


def test_polish_slots_keeps_the_shortest_valid_and_warm_starts(monkeypatch):
    a, b = {"S": 2, "M": 1}, {"L": 2}
    ta, tb = tgt(a, 100, 4000.0), tgt(b, 60, 3000.0)          # shares .69 / .31 -> slots 2 / 1
    eng = FakeEngine(monkeypatch, {ratio_key(a): [3900.0, 3950.0], ratio_key(b): [3100.0]})
    res = polish_slots(object(), [ta, tb], "free_180", deadline=time.monotonic() + 6.0, total_workers=12, conc=3,
                       overhead_s=0.5)
    assert res.best[ta.key].length == 3900.0 and res.gains_mm[ta.key] == pytest.approx(100.0)
    assert res.best[tb.key] is tb.incumbent and res.gains_mm[tb.key] == 0.0          # longer: incumbent kept
    assert res.best[ta.key].mode == "free_180" and res.best[ta.key].meta["polish_label"].startswith("warm+")
    assert all(r.warm_from is not None for r in eng.calls)                           # warm everywhere
    assert {r.seed for r in eng.calls if ratio_key(r.ratio) == ta.key} == {1, 18}    # two slots, two seeds
    assert all(r.workers == 4 for r in eng.calls)
    rows = [x for x in res.log if "slot" in x]
    assert len(rows) == 3 and all(x["warm"] == "used" for x in rows)


def test_polish_slots_never_adopts_invalid_or_too_long(monkeypatch):
    a = {"S": 2, "M": 1}
    ta = tgt(a, 100, 4000.0)
    FakeEngine(monkeypatch, {ratio_key(a): [3000.0] * 3}, valid=False)
    res = polish_slots(object(), [ta], "one_way", deadline=time.monotonic() + 4.0, total_workers=12, conc=3,
                       overhead_s=0.5)
    assert res.best[ta.key] is ta.incumbent and res.gains_mm[ta.key] == 0.0
    FakeEngine(monkeypatch, {ratio_key(a): [3000.0] * 3})
    res = polish_slots(object(), [ta], "one_way", deadline=time.monotonic() + 4.0, total_workers=12, conc=3,
                       overhead_s=0.5, max_len=2500.0)
    assert res.best[ta.key] is ta.incumbent                                          # beyond max_len


def test_polish_slots_survives_engine_errors_and_no_time(monkeypatch):
    a, b = {"S": 2, "M": 1}, {"L": 2}
    ta, tb = tgt(a, 100, 4000.0), tgt(b, 60, 3000.0)
    FakeEngine(monkeypatch, {ratio_key(a): [3800.0] * 3, ratio_key(b): [2900.0] * 3}, raise_for=ratio_key(a))
    res = polish_slots(object(), [ta, tb], "one_way", deadline=time.monotonic() + 4.0, total_workers=12, conc=3,
                       overhead_s=0.5)
    assert res.best[ta.key] is ta.incumbent and res.best[tb.key].length == 2900.0
    assert any("engine exploded" in (x.get("error") or "") for x in res.log)
    eng = FakeEngine(monkeypatch, {ratio_key(a): [1.0]})
    res = polish_slots(object(), [ta], "one_way", deadline=time.monotonic() + 0.5, total_workers=12, conc=3)
    assert res.best[ta.key] is ta.incumbent and not eng.calls
    assert polish_slots(object(), [], "one_way", deadline=time.monotonic() + 5, total_workers=4).best == {}


def test_bundle_slots_warm_on_the_incumbent_split_and_cold_on_the_next(monkeypatch):
    a = {"S": 3, "M": 1}
    k_inc = se.bundle_split.normalize_k(a, se.bundle_split.phase_variants(a, 1)[0])
    ta = PolishTarget(ratio_key(a), dict(a), 100, nr(4000.0, a, meta={"bundle_k": dict(k_inc)}), 400000.0)
    eng = FakeEngine(monkeypatch, {ratio_key(a): [3990.0, 3980.0, 3970.0]})
    polish_slots(object(), [ta], "bundle_one_way", deadline=time.monotonic() + 4.0, total_workers=12, conc=3,
                 overhead_s=0.5)
    by_seed = {r.seed: r for r in eng.calls}
    warm = [r for r in eng.calls if r.warm_from is not None]
    cold = [r for r in eng.calls if r.warm_from is None]
    assert len(warm) == 2 and len(cold) == 1 and len(by_seed) >= 2
    assert all(se.bundle_split.k_key(r.bundle_k) == se.bundle_split.k_key(k_inc) for r in warm)
    assert se.bundle_split.k_key(cold[0].bundle_k) != se.bundle_split.k_key(k_inc)


# --------------------------------------------------------------------------------------------- warm start

def test_warm_signature_and_raw_matching():
    inst = load_instance(DATA / "dev3-105-pcs.json")
    specs = se.build_specs(inst, {"M": 2}, "free_180")
    sig = se.warm_signature(inst, specs, 0.02)
    assert sig != se.warm_signature(inst, specs, 0.05)
    assert sig != se.warm_signature(inst, se.build_specs(inst, {"M": 3}, "free_180"), 0.02)
    assert sig != se.warm_signature(inst, se.build_specs(inst, {"M": 2}, "one_way"), 0.02)
    req = NestRequest({"M": 2}, "free_180", 1.0)
    assert se._warm_raw(req, sig) == (None, "")
    plain = nr(100.0, {"M": 2})
    assert se._warm_raw(replace(req, warm_from=plain), sig) == (None, "no engine solution")
    other = replace(plain, raw=RawSolution(object(), ("x",)))
    assert se._warm_raw(replace(req, warm_from=other), sig) == (None, "different items / strip / separation")
    token = object()
    good = replace(plain, raw=RawSolution(token, sig))
    assert se._warm_raw(replace(req, warm_from=good), sig) == (token, "used")


@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_real_warm_start_is_used_valid_and_not_longer(mode):
    inst = load_instance(DATA / "dev3-105-pcs.json")
    ratio = {"M": 3}
    first = se.nest_marker(inst, NestRequest(dict(ratio), mode, 1.0, seed=3, workers=2))
    assert first.raw is not None and first.raw.sig[1] == pytest.approx(first.meta["sep_used"])
    warm = se.nest_marker(inst, NestRequest(dict(ratio), mode, 1.0, seed=4, workers=2, warm_from=first,
                                            bundle_k=first.meta.get("bundle_k")))
    why = warm.meta.get("warm", "")
    assert why == "used" or why.startswith("refused")           # a refused start falls back to a cold nest
    assert not se.check_marker_strict(inst, ratio, mode, warm.placements)
    if why == "used":
        assert warm.length <= first.length + 1.0                 # the engine never widens a feasible start
    cold_other = se.nest_marker(inst, NestRequest({"M": 2}, mode, 1.0, seed=4, workers=2, warm_from=first))
    assert cold_other.meta.get("warm") == "different items / strip / separation"
