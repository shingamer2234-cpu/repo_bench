"""Race tests (owner: R2-C): fast fakes for nest_marker + one small real race (1 s branches)."""
from __future__ import annotations

import threading
import time
from dataclasses import replace

import pytest

from finals_core.nesting import race as race_mod
from finals_core.nesting.race import RaceBranch, race_nests, race_variants
from finals_core.nesting.spyrrow_engine import NestCache, NestResult
from finals_core.schema import load_instance, make_placement, marker_length

from .conftest import EX1_INPUT

RATIO = {"S": 2, "M": 1}                       # 3 sets of the rectangle instance (S 60x80, M 64x84, W 1500)
EDGE = 5.0


def _inst():
    return load_instance(EX1_INPUT, "ex1")


def fake_layout(inst, ratio, mode="one_way", bundle_k=None, gap=0.0, overlap=False, angle_all=None):
    """Valid rectangle layout: sets side by side along x (angle per set from mode / bundle_k), `gap` extra mm
    between sets (to tune the length); overlap=True stacks everything at x = 0 (invalid)."""
    sizes = sorted(ratio, key={"S": 0, "M": 1}.get)
    angles = []
    for s in sizes:
        k = ratio[s] // 2 if bundle_k is None else bundle_k.get(s, ratio[s] // 2)
        angles += ([0] * k + [180] * (ratio[s] - k)) if mode == "bundle_one_way" else [angle_all or 0] * ratio[s]
    pls, x, sid, i = [], 0.0, 0, 0
    for s in sizes:
        for _ in range(ratio[s]):
            piece = inst.pieces_of(s)[0]
            ang = angles[i]
            i += 1
            sid += 1
            w = max(v[0] for v in piece.vertices)
            h = max(v[1] for v in piece.vertices)
            x0 = 0.0 if overlap else x
            pls.append(make_placement(piece, ang, x0 + (w if ang == 180 else 0), h if ang == 180 else 0,
                                      marker_id=0, set_id=sid))
            x += w + EDGE + gap
    return pls


def make_result(inst, ratio, mode, req_gap=0.0, **kw):
    pls = fake_layout(inst, ratio, mode, gap=req_gap, **kw)
    length = marker_length(pls)
    return NestResult(dict(ratio), mode, length, inst.ratio_area(ratio) / (length * inst.W), pls, True, 0.01,
                      "fake", {})


class Fake:
    """nest_marker stand-in. gaps maps (mode, seed) or label-less key -> extra gap; records every request."""

    def __init__(self, inst, gaps=None, sleep=0.0, bad=(), boom=(), overlap=()):
        self.inst, self.gaps, self.sleep, self.bad, self.boom, self.overlap = inst, gaps or {}, sleep, bad, boom, overlap
        self.reqs, self.live, self.peak = [], 0, 0
        self.lock = threading.Lock()

    def __call__(self, instance, req):
        with self.lock:
            self.reqs.append(req)
            self.live += 1
            self.peak = max(self.peak, self.live)
        try:
            if self.sleep:
                time.sleep(self.sleep)
            key = (req.mode, req.seed)
            if key in self.boom:
                raise RuntimeError("engine exploded")
            gap = self.gaps.get(key, 10.0)
            res = make_result(self.inst, req.ratio, req.mode, gap, bundle_k=req.bundle_k,
                              overlap=key in self.overlap)
            return replace(res, feasible=req.max_len is None or res.length <= req.max_len)
        finally:
            with self.lock:
                self.live -= 1


def run(fake, monkeypatch, target, branches, **kw):
    monkeypatch.setattr(race_mod, "nest_marker", fake)
    args = dict(time_s=3, deadline=time.monotonic() + 60, total_workers=12, margin_s=0.0)
    args.update(kw)
    return race_nests(fake.inst, RATIO, target, branches, **args)


# ------------------------------------------------------------------------------------------------ race_variants

def test_variants_one_way_seeds():
    bs = race_variants(_inst(), RATIO, "one_way", seed=5)
    assert [(b.label, b.mode, b.seed) for b in bs] == [("seed+0", "one_way", 5), ("seed+17", "one_way", 22),
                                                       ("seed+37", "one_way", 42)]
    assert len(race_variants(_inst(), RATIO, "one_way", n=5)) == 5
    assert len(race_variants(_inst(), RATIO, "one_way", n=12)) == 12      # seeds stay distinct beyond the table
    assert len({b.seed for b in race_variants(_inst(), RATIO, "one_way", n=12)}) == 12


def test_variants_bundle_odd_sizes_and_all0():
    inst = _inst()
    ratio = {"S": 3, "M": 3}                                  # two odd sizes: floor, alt0, alt1 differ
    bs = race_variants(inst, ratio, "bundle_one_way")
    # integration (R2-G): phase_variants is now ordered best-first (alt_true measured ~1.5 % shorter than floor)
    got = {b.label: b.bundle_k for b in bs}
    assert got == {"bundle:floor": {"S": 1, "M": 1}, "bundle:alt0": {"S": 2, "M": 1},
                   "bundle:alt1": {"S": 1, "M": 2}, "bundle:all0": {"S": 3, "M": 3}}
    assert bs[0].label == "bundle:alt0" and bs[-1].label == "bundle:all0"
    assert all(b.mode == "bundle_one_way" for b in bs)
    big = {"S": 3, "M": 4}                                   # 7 sets: all-0 only when deep
    assert "bundle:all0" not in [b.label for b in race_variants(inst, big, "bundle_one_way")]
    assert "bundle:all0" in [b.label for b in race_variants(inst, big, "bundle_one_way", deep=True)]


def test_variants_bundle_dedup_when_all_even():
    bs = race_variants(_inst(), {"S": 2, "M": 4}, "bundle_one_way")     # alternates collapse into floor
    assert [b.label for b in bs] == ["bundle:floor", "bundle:all0", "bundle:floor+17"]   # padded to n = 3 with a seed
    assert [b.seed for b in bs] == [0, 0, 17]
    bs = race_variants(_inst(), {"S": 4, "M": 4}, "bundle_one_way")     # 8 sets, not deep: floor + 2 seeds
    assert [b.label for b in bs] == ["bundle:floor", "bundle:floor+17", "bundle:floor+37"]


def test_variants_free_180_and_custom_skip():
    inst = _inst()
    bs = race_variants(inst, RATIO, "free_180")
    assert [b.mode for b in bs] == ["free_180", "free_180", "bundle_one_way"]
    assert bs[2].label == "bundle:alt0"
    bs = race_variants(inst, RATIO, "free_180", custom_piece_angles={"R1": 0})
    assert [b.mode for b in bs] == ["free_180", "free_180"]


# ------------------------------------------------------------------------------------------------ race_nests

def test_thread_math_and_worker_split(monkeypatch):
    inst = _inst()
    bs = race_variants(inst, RATIO, "one_way", n=6)
    f = Fake(inst, sleep=0.15)
    run(f, monkeypatch, "one_way", bs, total_workers=12, max_conc=3)
    assert {r.workers for r in f.reqs} == {4} and f.peak == 3 and len(f.reqs) == 6
    f = Fake(inst, sleep=0.15)
    run(f, monkeypatch, "one_way", bs, total_workers=8, max_conc=3)          # 8 // 4 = 2 threads, 4 workers each
    assert {r.workers for r in f.reqs} == {4} and f.peak == 2
    f = Fake(inst, sleep=0.05)
    run(f, monkeypatch, "one_way", bs[:2], total_workers=4)                  # 4 // 4 = 1 thread, 4 workers
    assert {r.workers for r in f.reqs} == {4} and f.peak == 1
    f = Fake(inst, sleep=0.05)
    run(f, monkeypatch, "one_way", bs[:2], total_workers=2)                  # never below one thread / worker
    assert {r.workers for r in f.reqs} == {2} and f.peak == 1
    f = Fake(inst, sleep=0.15)
    run(f, monkeypatch, "one_way", bs[:5], total_workers=48, max_conc=8)     # threads never exceed branches
    assert f.peak == 5 and {r.workers for r in f.reqs} == {9}
    f = Fake(inst, sleep=0.15)
    run(f, monkeypatch, "one_way", bs[:3], total_workers=4, min_workers=2)   # optional: 2 threads x 2 workers
    assert {r.workers for r in f.reqs} == {2} and f.peak == 2


def test_best_is_shortest_valid_and_branches_listed_in_order(monkeypatch):
    inst = _inst()
    gaps = {("one_way", 0): 30.0, ("one_way", 17): 5.0, ("one_way", 37): 20.0}
    f = Fake(inst, gaps)
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"))
    assert out.improved and out.best.meta["race_label"] == "seed+17" and out.best.mode == "one_way"
    assert [r["label"] for r in out.branches] == ["seed+0", "seed+17", "seed+37"]
    assert all(r["valid"] and r["length"] and r["error"] is None for r in out.branches)
    assert out.best.length == min(r["length"] for r in out.branches)


def test_incumbent_wins_ties_and_when_nothing_is_better(monkeypatch):
    inst = _inst()
    inc = make_result(inst, RATIO, "one_way", 10.0)
    f = Fake(inst, {("one_way", s): 10.0 for s in (0, 17, 37)})              # exactly the incumbent's length
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"), incumbent=inc)
    assert out.best is inc and not out.improved
    f = Fake(inst, {("one_way", s): 50.0 for s in (0, 17, 37)})              # all worse
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"), incumbent=inc)
    assert out.best is inc and not out.improved
    f = Fake(inst, {("one_way", 0): 50.0, ("one_way", 17): 2.0, ("one_way", 37): 50.0})
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"), incumbent=inc)
    assert out.improved and out.best is not inc and out.best.length < inc.length
    assert inc.meta == {}                                                    # the incumbent object is untouched


def test_no_branches_or_no_incumbent_never_raises(monkeypatch):
    inst = _inst()
    out = run(Fake(inst), monkeypatch, "one_way", [])
    assert out.best is None and not out.improved
    inc = make_result(inst, RATIO, "one_way")
    out = run(Fake(inst), monkeypatch, "one_way", [], incumbent=inc)
    assert out.best is inc and not out.improved


def test_invalid_layout_rejected_even_if_shorter(monkeypatch):
    inst = _inst()
    inc = make_result(inst, RATIO, "one_way", 10.0)
    f = Fake(inst, {("one_way", 0): 0.0}, overlap=[("one_way", 0)])          # overlapping pieces, shortest by far
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[:1], incumbent=inc)
    assert out.best is inc and not out.improved
    row = out.branches[0]
    assert row["valid"] is False and "overlap" in row["error"].lower()


def test_branch_exception_is_recorded_others_continue(monkeypatch):
    inst = _inst()
    f = Fake(inst, {("one_way", 37): 1.0}, boom=[("one_way", 0)])
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"))
    assert out.branches[0]["valid"] is False and "exploded" in out.branches[0]["error"]
    assert out.improved and out.best.meta["race_label"] == "seed+37"


def test_never_raises_on_garbage(monkeypatch):
    inst = _inst()
    out = race_nests(inst, RATIO, "one_way", None, time_s=1, deadline=time.monotonic() + 5, total_workers=4,
                     incumbent=None)
    assert out.best is None and not out.improved and out.branches[0]["error"]


def test_deadline_whole_second_budgets_and_later_waves(monkeypatch):
    inst = _inst()
    bs = race_variants(inst, RATIO, "one_way", n=4)
    f = Fake(inst, sleep=0.3)
    t0 = time.monotonic()
    # one thread: branches run one after the other; deadline 1.5 s: the first two start with >= 1 s left,
    # the third at ~0.6 s has 0.9 s left and is skipped, and so is the fourth.
    out = run(f, monkeypatch, "one_way", bs, total_workers=4, time_s=5, deadline=t0 + 1.5)
    assert len(f.reqs) == 2
    assert [r.time_s for r in f.reqs] == [1.0, 1.0] and all(float(r.time_s).is_integer() for r in f.reqs)
    skipped = [r for r in out.branches if r["error"]]
    assert len(skipped) == 2 and all("whole second" in r["error"] for r in skipped)
    assert [r["budget_s"] for r in out.branches] == [1, 1, 0, 0]


def test_budget_capped_by_time_s_and_margin(monkeypatch):
    inst = _inst()
    f = Fake(inst)
    run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[:1], time_s=2.9,
        deadline=time.monotonic() + 100)
    assert f.reqs[0].time_s == 2.0                                           # whole seconds, rounded down
    f = Fake(inst)
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[:1], time_s=10,
              deadline=time.monotonic() + 4.5, margin_s=1.0)
    assert f.reqs[0].time_s == 3.0
    f = Fake(inst)
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[:1], time_s=10,
              deadline=time.monotonic() - 1)                                 # already past the deadline
    assert not f.reqs and not out.improved and out.best is None


def test_request_carries_options(monkeypatch):
    inst = _inst()
    bs = [RaceBranch("x", "bundle_one_way", 9, {"S": 1, "M": 0}, {"early_termination": False})]
    f = Fake(inst)
    run(f, monkeypatch, "bundle_one_way", bs, sep_mm=0.3, max_len=5000.0, total_workers=4)
    r = f.reqs[0]
    assert (r.seed, r.mode, r.sep_mm, r.max_len, r.bundle_k) == (9, "bundle_one_way", 0.3, 5000.0, {"S": 1, "M": 0})
    assert r.spyrrow_kwargs == {"early_termination": False} and r.ratio == RATIO


def test_bundle_branch_wins_in_free_180_only_after_the_check(monkeypatch):
    inst = _inst()
    bs = race_variants(inst, RATIO, "free_180")
    f = Fake(inst, {("free_180", 0): 40.0, ("free_180", 17): 40.0, ("bundle_one_way", 0): 1.0})
    out = run(f, monkeypatch, "free_180", bs)
    assert out.improved and out.best.mode == "free_180"
    assert out.best.meta["race_nest_mode"] == "bundle_one_way" and out.best.meta["race_label"] == "bundle:alt0"
    # the same shorter layout, but overlapping: rejected, the free_180 branch wins
    f = Fake(inst, {("free_180", 0): 40.0, ("free_180", 17): 30.0, ("bundle_one_way", 0): 1.0},
             overlap=[("bundle_one_way", 0)])
    out = run(f, monkeypatch, "free_180", bs)
    assert out.best.meta["race_label"] == "seed+17"
    assert [r["valid"] for r in out.branches] == [True, True, False]


def test_custom_angles_skip_bundle_and_reject_wrong_angles(monkeypatch):
    inst = _inst()
    # a bundle branch handed to race_nests with custom angles is skipped without calling the engine
    bs = [RaceBranch("bundle:alt0", "bundle_one_way", 0, {"S": 1, "M": 0})]
    f = Fake(inst)
    out = run(f, monkeypatch, "free_180", bs, custom_piece_angles={"R1": 0})
    assert not f.reqs and "custom_piece_angles" in out.branches[0]["error"] and out.best is None
    # a free_180 layout that puts R1 at 180 while R1 is pinned to 0 fails the checker, even though it is shorter
    inc = make_result(inst, RATIO, "free_180", 20.0)
    mon = [RaceBranch("seed+0", "free_180", 0)]

    def nest_180(instance, req):
        return make_result(inst, req.ratio, "free_180", 0.0, angle_all=180)
    monkeypatch.setattr(race_mod, "nest_marker", nest_180)
    out = race_nests(inst, RATIO, "free_180", mon, time_s=2, deadline=time.monotonic() + 30, total_workers=4,
                     custom_piece_angles={"R1": 0}, incumbent=inc, margin_s=0.0)
    assert out.best is inc and not out.improved and out.branches[0]["valid"] is False
    # without the pin the same layout is fine
    out = race_nests(inst, RATIO, "free_180", mon, time_s=2, deadline=time.monotonic() + 30, total_workers=4,
                     incumbent=inc, margin_s=0.0)
    assert out.improved and out.best.length < inc.length


def test_incompatible_branch_mode_skipped(monkeypatch):
    inst = _inst()
    f = Fake(inst)
    out = run(f, monkeypatch, "one_way", [RaceBranch("b", "bundle_one_way", 0, {"S": 1, "M": 0}),
                                          RaceBranch("s", "one_way", 0)])
    assert [r.mode for r in f.reqs] == ["one_way"] and "cannot serve" in out.branches[0]["error"]
    assert out.best.meta["race_label"] == "s"


def test_one_way_layout_may_serve_bundle_target(monkeypatch):
    inst = _inst()
    f = Fake(inst, {("one_way", 0): 1.0})
    out = run(f, monkeypatch, "bundle_one_way", [RaceBranch("s", "one_way", 0)])
    assert out.improved and out.best.mode == "bundle_one_way"


def test_max_len_ranking(monkeypatch):
    inst = _inst()
    short = make_result(inst, RATIO, "one_way", 0.0)
    long_inc = make_result(inst, RATIO, "one_way", 200.0)
    cap = (short.length + long_inc.length) / 2
    long_inc = replace(long_inc, feasible=False)
    # a candidate within max_len beats an incumbent beyond it; one beyond it but shorter still beats the incumbent
    f = Fake(inst, {("one_way", 0): 0.0, ("one_way", 17): 100.0})
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[:2], incumbent=long_inc, max_len=cap)
    assert out.best.length == short.length and out.best.feasible
    f = Fake(inst, {("one_way", 17): 100.0})
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[1:2], incumbent=long_inc,
              max_len=cap)
    assert out.improved and out.best.length < long_inc.length and out.branches[0]["valid"]
    # an infeasible candidate never beats a feasible incumbent, shorter or not (it cannot be shorter here)
    feas_inc = replace(short, feasible=True)
    f = Fake(inst, {("one_way", 17): 100.0})
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way")[1:2], incumbent=feas_inc,
              max_len=cap)
    assert out.best is feas_inc and not out.improved


def test_cache_receives_valid_results_and_keeps_shorter(monkeypatch):
    inst = _inst()
    cache = NestCache()
    f = Fake(inst, {("one_way", 0): 30.0, ("one_way", 17): 5.0, ("one_way", 37): 99.0}, overlap=[("one_way", 37)])
    out = run(f, monkeypatch, "one_way", race_variants(inst, RATIO, "one_way"), cache=cache, time_s=3)
    got = cache.get_best(RATIO, "one_way")
    assert got is not None and got.length == out.best.length and len(cache) == 1   # same key, shorter kept


# ---------------------------------------------------------------------------------------------- real engine

def test_real_race_small(data_path):
    pytest.importorskip("spyrrow")
    inst = load_instance(data_path / "228.json")
    ratio = {"S": 1, "M": 1, "L": 1}
    cache = NestCache()
    t0 = time.monotonic()
    deadline = t0 + 6.0
    bs = race_variants(inst, ratio, "free_180")
    out = race_nests(inst, ratio, "free_180", bs, time_s=1, deadline=deadline, total_workers=4, min_workers=2,
                     cache=cache)
    wall = time.monotonic() - t0
    assert out.best is not None and out.improved and wall < 6.0
    assert out.best.mode == "free_180" and out.best.length > 0
    assert any(r["valid"] for r in out.branches) and len(out.branches) == 3
    assert race_mod._check_target(inst, out.best, "free_180", None, None)[0]
    assert len(cache) >= 1
