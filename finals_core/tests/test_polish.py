"""polish.py: target selection, time split, incumbent preservation, deadline, exceptions (fakes only)."""
from __future__ import annotations

import time

import pytest

from finals_core import polish
from finals_core.nesting.race import RaceBranch, RaceOutcome
from finals_core.nesting.spyrrow_engine import NestResult
from finals_core.polish import (PolishTarget, polish_gain_estimate, polish_plan, select_polish_targets)
from finals_core.schema import ratio_key


def nr(length: float, ratio=None, *, feasible: bool = True, placements=("p",)) -> NestResult:
    return NestResult(ratio=dict(ratio or {"S": 1}), mode="one_way", length=length, efficiency=0.8,
                      placements=list(placements), feasible=feasible, time_s=1.0, engine="fake")


def rat(i: int) -> dict[str, int]:
    return {"S": i, "M": 1}


def target(i: int, plies: int, length: float) -> PolishTarget:
    r = rat(i)
    inc = nr(length, r)
    return PolishTarget(ratio_key(r), r, plies, inc, plies * length)


# ------------------------------------------------------------------------------------------ select_polish_targets

def test_select_heaviest_and_second_by_share():
    plan = [(rat(1), 10, nr(1000)), (rat(2), 30, nr(2000)), (rat(3), 5, nr(500)), (rat(4), 20, nr(1000))]
    # weights: 10000, 60000, 2500, 20000 -> total 92500; shares: .108, .649, .027, .216
    got = select_polish_targets(plan)
    assert [t.key for t in got] == [ratio_key(rat(2)), ratio_key(rat(4))]
    assert got[0].weight == 60000 and got[0].plies == 30 and got[0].incumbent is plan[1][2]


def test_select_second_below_share_dropped_and_threshold_is_inclusive():
    plan = [(rat(1), 10, nr(1000)), (rat(2), 10, nr(8500))]  # second share = 10000 / 95000 = .105
    assert len(select_polish_targets(plan)) == 1
    plan = [(rat(1), 1, nr(15)), (rat(2), 1, nr(85))]  # shares exactly .15 / .85
    assert len(select_polish_targets(plan, second_min_share=0.15)) == 2
    assert len(select_polish_targets(plan, second_min_share=0.16)) == 1


def test_select_one_marker_plan_and_empty_plan():
    plan = [(rat(1), 7, nr(1234))]
    got = select_polish_targets(plan)
    assert len(got) == 1 and got[0].weight == 7 * 1234
    assert select_polish_targets([]) == []


def test_select_ties_keep_plan_order_and_max_targets():
    plan = [(rat(1), 10, nr(1000)), (rat(2), 10, nr(1000)), (rat(3), 10, nr(1000))]
    assert [t.key for t in select_polish_targets(plan)] == [ratio_key(rat(1)), ratio_key(rat(2))]
    assert [t.key for t in select_polish_targets(plan, max_targets=1)] == [ratio_key(rat(1))]
    assert len(select_polish_targets(plan, max_targets=3)) == 3
    assert select_polish_targets(plan, max_targets=0) == []


def test_select_ignores_empty_markers_and_merges_duplicates():
    plan = [(rat(1), 0, nr(1000)), (rat(2), 5, nr(100)), (rat(2), 5, nr(90))]
    got = select_polish_targets(plan)
    assert len(got) == 1 and got[0].plies == 10 and got[0].incumbent.length == 90


# ------------------------------------------------------------------------------------------------ time split

@pytest.mark.parametrize("weights,total,want", [
    ([3.0, 1.0], 8, [6, 2]),
    ([1.0, 1.0], 5, [3, 2]),            # remainder goes to the first on a tie
    ([99.0, 1.0], 10, [10, 0]),
    ([2.0, 1.0], 10, [7, 3]),           # 6.67 / 3.33 -> largest remainder
    ([5.0], 9, [9]),
    ([1.0, 1.0], 0, [0, 0]),
])
def test_split_seconds(weights, total, want):
    got = polish._split_seconds(weights, total)
    assert got == want and sum(got) in (total, 0)


# ------------------------------------------------------------------------------------- polish_plan with fakes

class FakeRace:
    """Records calls; `plan` maps ratio_key -> callable(incumbent, time_s) -> RaceOutcome (or raises)."""

    def __init__(self, plan):
        self.plan = plan
        self.variant_calls: list[dict] = []
        self.nest_calls: list[dict] = []

    def race_variants(self, instance, ratio, target_mode, **kw):
        self.variant_calls.append({"ratio": dict(ratio), "mode": target_mode, **kw})
        return [RaceBranch("seed+0", target_mode, kw.get("seed", 0)), RaceBranch("seed+17", target_mode, 17)]

    def race_nests(self, instance, ratio, target_mode, branches, **kw):
        self.nest_calls.append({"ratio": dict(ratio), "branches": branches, **kw})
        return self.plan[ratio_key(ratio)](kw["incumbent"], kw["time_s"])


@pytest.fixture
def fake(monkeypatch):
    def install(plan):
        f = FakeRace(plan)
        monkeypatch.setattr(polish._race, "race_variants", f.race_variants)
        monkeypatch.setattr(polish._race, "race_nests", f.race_nests)
        return f
    return install


def outcome(best, inc, lengths=(900.0, 950.0)):
    improved = best is not None and best.length < inc.length
    return RaceOutcome(best=best, improved=improved, branches=[
        {"label": "seed+0", "mode": "one_way", "seed": 0, "length": lengths[0], "valid": True, "time_s": 1.0},
        {"label": "seed+17", "mode": "one_way", "seed": 17, "length": lengths[1], "valid": True, "time_s": 1.0}])


def far_deadline(s=100.0):
    return time.monotonic() + s


def test_polish_improves_and_logs(fake):
    t1, t2 = target(1, 30, 2000), target(2, 10, 1000)
    f = fake({t1.key: lambda inc, ts: outcome(nr(1900, t1.ratio), inc, (1900.0, 1950.0)),
              t2.key: lambda inc, ts: outcome(inc, inc)})
    dl = far_deadline()
    res = polish_plan(object(), [t1, t2], "one_way", deadline=dl, time_budget_s=8, total_workers=2, seed=5,
                      deep=True, max_len=8000, custom_piece_angles={"R1": 0})
    assert res.best[t1.key].length == 1900 and res.best[t2.key] is t2.incumbent
    assert res.gains_mm == {t1.key: 100.0, t2.key: 0.0}
    # weights 60000 : 10000 -> 6.86 : 1.14 s of 8 -> largest remainder 7 + 1
    assert [c["time_s"] for c in f.nest_calls] == [7, 1]
    assert all(c["deadline"] == dl and c["total_workers"] == 2 and c["max_len"] == 8000 for c in f.nest_calls)
    assert all(c["incumbent"] is t.incumbent for c, t in zip(f.nest_calls, [t1, t2]))
    assert all(c["deep"] is True and c["seed"] == 5 and c["custom_piece_angles"] == {"R1": 0}
               for c in f.variant_calls)
    e1, e2 = res.log
    assert e1["winner"] == "seed+0" and e1["gain_mm"] == 100.0 and e1["improved"] and len(e1["branches"]) == 2
    assert e1["time_alloc_s"] == 7 and e1["time_given_s"] == 7
    assert e2["winner"] == "incumbent" and e2["gain_mm"] == 0.0 and not e2["improved"]


def test_polish_one_target_gets_all_time(fake):
    t1 = target(1, 30, 2000)
    f = fake({t1.key: lambda inc, ts: outcome(inc, inc)})
    polish_plan(object(), [t1], "one_way", deadline=far_deadline(), time_budget_s=12.9, total_workers=4)
    assert [c["time_s"] for c in f.nest_calls] == [12]


@pytest.mark.parametrize("bad", [
    lambda t: nr(t.incumbent.length + 50, t.ratio),                        # longer
    lambda t: nr(t.incumbent.length, t.ratio),                             # equal: not strictly shorter
    lambda t: nr(t.incumbent.length - 100, t.ratio, feasible=False),       # shorter but over max_len
    lambda t: nr(float("nan"), t.ratio),                                   # garbage length
    lambda t: nr(0.0, t.ratio),
    lambda t: nr(t.incumbent.length - 100, t.ratio, placements=()),        # no placements
    lambda t: None,                                                        # race found nothing
])
def test_incumbent_survives_bad_results(fake, bad):
    t1 = target(1, 30, 2000)
    fake({t1.key: lambda inc, ts: outcome(bad(t1), inc)})
    res = polish_plan(object(), [t1], "one_way", deadline=far_deadline(), time_budget_s=4, total_workers=2)
    assert res.best[t1.key] is t1.incumbent and res.gains_mm[t1.key] == 0.0
    assert res.log[0]["winner"] == "incumbent" and not res.log[0]["improved"]


def test_shorter_result_is_adopted_and_gain_non_negative(fake):
    t1 = target(1, 30, 2000)
    fake({t1.key: lambda inc, ts: outcome(nr(1999.5, t1.ratio), inc, (1999.5, 2100.0))})
    res = polish_plan(object(), [t1], "one_way", deadline=far_deadline(), time_budget_s=4, total_workers=2)
    assert res.best[t1.key].length == 1999.5 and res.gains_mm[t1.key] == pytest.approx(0.5)
    assert all(g >= 0 for g in res.gains_mm.values())


def test_exception_in_one_target_keeps_incumbent_and_continues(fake):
    t1, t2 = target(1, 30, 2000), target(2, 25, 2000)

    def boom(inc, ts):
        raise RuntimeError("spyrrow died")

    fake({t1.key: boom, t2.key: lambda inc, ts: outcome(nr(1800, t2.ratio), inc, (1800.0, 1900.0))})
    res = polish_plan(object(), [t1, t2], "one_way", deadline=far_deadline(), time_budget_s=10, total_workers=2)
    assert res.best[t1.key] is t1.incumbent and res.best[t2.key].length == 1800
    assert "RuntimeError" in res.log[0]["error"] and res.log[1]["error"] is None


def test_exception_in_race_variants_is_contained(monkeypatch):
    t1 = target(1, 30, 2000)

    def boom(*a, **k):
        raise ValueError("no branches")

    monkeypatch.setattr(polish._race, "race_variants", boom)
    res = polish_plan(object(), [t1], "one_way", deadline=far_deadline(), time_budget_s=4, total_workers=2)
    assert res.best[t1.key] is t1.incumbent and "ValueError" in res.log[0]["error"]


def test_deadline_respected(fake):
    t1, t2 = target(1, 30, 2000), target(2, 30, 2000)
    f = fake({t1.key: lambda inc, ts: outcome(inc, inc), t2.key: lambda inc, ts: outcome(inc, inc)})
    # budget 100 s but only ~5.5 s to the deadline: split of floor(5.x) = 5 s -> 3 + 2
    polish_plan(object(), [t1, t2], "one_way", deadline=time.monotonic() + 5.6, time_budget_s=100,
                total_workers=2)
    assert sum(c["time_s"] for c in f.nest_calls) <= 5
    assert [c["time_s"] for c in f.nest_calls] == [3, 2]


def test_second_target_clamped_when_first_overruns(fake, monkeypatch):
    t1, t2 = target(1, 30, 2000), target(2, 30, 2000)
    clock = {"now": 1000.0}
    f = fake({t1.key: lambda inc, ts: (clock.__setitem__("now", 1009.0), outcome(inc, inc))[1],
              t2.key: lambda inc, ts: outcome(inc, inc)})
    monkeypatch.setattr(polish, "time", type("T", (), {"monotonic": staticmethod(lambda: clock["now"])}))
    res = polish_plan(object(), [t1, t2], "one_way", deadline=1010.0, time_budget_s=10, total_workers=2)
    # 10 s -> 5 + 5; first run "takes" 9 s, only 1 s left for the second
    assert [c["time_s"] for c in f.nest_calls] == [5, 1]
    assert res.log[1]["time_given_s"] == 1


def test_no_time_left_skips_everything(fake):
    t1 = target(1, 30, 2000)
    f = fake({t1.key: lambda inc, ts: outcome(nr(1, t1.ratio), inc)})
    res = polish_plan(object(), [t1], "one_way", deadline=time.monotonic() - 1, time_budget_s=10, total_workers=2)
    assert f.nest_calls == [] and res.best[t1.key] is t1.incumbent and res.log[0]["error"].startswith("skipped")
    res = polish_plan(object(), [t1], "one_way", deadline=far_deadline(), time_budget_s=0, total_workers=2)
    assert f.nest_calls == [] and res.gains_mm[t1.key] == 0.0


def test_no_targets():
    res = polish_plan(object(), [], "one_way", deadline=far_deadline(), time_budget_s=10, total_workers=2)
    assert res.best == {} and res.gains_mm == {} and res.log == []


# --------------------------------------------------------------------------------------- polish_gain_estimate

def test_gain_estimate():
    t1, t2 = target(1, 30, 2000), target(2, 10, 1000)
    assert polish_gain_estimate([t1, t2], {t1.key: 100.0, t2.key: 20.0}) == 30 * 100 + 10 * 20
    assert polish_gain_estimate([t1, t2], {t1.key: 100.0}) == 3000
    assert polish_gain_estimate([t1], {t1.key: -5.0}) == 0.0
    assert polish_gain_estimate([], {}) == 0.0
