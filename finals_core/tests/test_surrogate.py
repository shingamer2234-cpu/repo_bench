"""Tests of the surrogate learning curve (owner: R2-N): monotone in time, bounds, observe exactness, old call style."""
from __future__ import annotations

import pytest

from finals_core.cop.surrogate import DEFAULT_TIME_S, EFF_CEIL, EFF_FLOOR, Surrogate
from finals_core.schema import ratio_key

MODES = ("free_180", "bundle_one_way", "one_way")
TIMES = (0.0, 0.5, 1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 90, 300, 1e6)
R1 = {"S": 1, "M": 1, "L": 1, "XL": 1}
R6 = {"S": 2, "M": 2, "L": 1, "XL": 1}
R10 = {"S": 3, "M": 3, "L": 2, "XL": 2}
RATIOS = ({"M": 1}, {"S": 1, "XL": 1}, R1, R6, R10)


@pytest.mark.parametrize("name", ["228", "9968", "V3207-BLUE"])
@pytest.mark.parametrize("mode", MODES)
def test_monotone_in_time(datasets, name, mode):
    sur = Surrogate(datasets[name], mode)
    for r in RATIOS:
        effs = [sur.est_eff(r, time_s=t) for t in TIMES]
        assert effs == sorted(effs)                                    # non-decreasing
        assert effs[-1] > effs[2]                                      # and it really learns
        lens = [sur.est_len(r, time_s=t) for t in TIMES]
        assert lens == sorted(lens, reverse=True)                      # est_len = area / (W eff): non-increasing


def test_monotone_after_observe(datasets):
    sur = Surrogate(datasets["228"], "free_180")
    sur.observe(R1, datasets["228"].ratio_area(R1) / (datasets["228"].W * 0.70), time_s=2)
    sur.observe(R6, datasets["228"].ratio_area(R6) / (datasets["228"].W * 0.90), time_s=20)
    effs = [sur.est_eff(R10, time_s=t) for t in TIMES]
    assert effs == sorted(effs)


@pytest.mark.parametrize("mode", MODES)
def test_bounds(datasets, mode):
    for name in ("228", "9968", "IN51"):
        inst = datasets[name]
        sur = Surrogate(inst, mode)
        for r in RATIOS:
            for t in (None, 0, -5, 0.1, 2, 90, 1e9):
                assert EFF_FLOOR <= sur.est_eff(r, t) <= EFF_CEIL
        # a terrible real nest drags the others down but never below the floor; a great one never above the ceiling
        bad = Surrogate(inst, mode)
        bad.observe(R1, inst.ratio_area(R1) / (inst.W * 0.10), 5)
        assert bad.est_eff(R10, 5) >= EFF_FLOOR and bad.est_eff({"M": 1}, 5) >= EFF_FLOOR
        good = Surrogate(inst, mode)
        good.observe(R1, inst.ratio_area(R1) / (inst.W * 0.99), 5)
        assert good.est_eff(R10, 90) <= EFF_CEIL


def test_old_call_style(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    assert sur.est_eff(R1) == sur.est_eff(R1, None) == sur.est_eff(R1, DEFAULT_TIME_S) == sur.est_eff(R1, time_s=8)
    assert sur.est_len(R1) == pytest.approx(inst.ratio_area(R1) / (inst.W * sur.est_eff(R1)))
    assert sur.est_len(R1, 20) == pytest.approx(inst.ratio_area(R1) / (inst.W * sur.est_eff(R1, 20)))
    sur.observe(R1, 3000.0)                                             # no time_s
    assert sur.est_len(R1) == 3000.0
    assert sur.kit_area("M") == inst.kit_area("M") and sur.ratio_area(R1) == inst.ratio_area(R1)
    assert Surrogate(inst, "free_180", base_eff=None).est_eff(R1) == Surrogate(inst, "free_180").est_eff(R1)


def test_base_eff_anchors_reference_marker(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180", base_eff=0.7)
    assert sur.est_eff(R1) == pytest.approx(0.7)                        # one set of every size at the default time
    assert sur.est_eff(R1, 30) > 0.7                                    # still a learning curve
    assert sur.est_eff(R6) < sur.est_eff(R6, 60)


def test_observe_is_exact_and_keeps_best(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    sur.observe(R1, 3500.0, time_s=3)
    for t in (None, 1, 3, 90):                                          # exact whatever time is asked
        assert sur.est_len(R1, t) == 3500.0
        assert sur.est_eff(R1, t) == pytest.approx(inst.ratio_area(R1) / (inst.W * 3500.0))
    assert sur.real[ratio_key(R1)] == 3500.0
    sur.observe(R1, 3600.0, time_s=1)                                   # worse: ignored
    assert sur.est_len(R1) == 3500.0
    sur.observe(R1, 3400.0, time_s=10)                                  # better: kept
    assert sur.est_len(R1) == 3400.0
    sur.observe(R1, 0.0)                                                # junk: ignored
    sur.observe({}, 100.0)
    sur.observe(R1, -3.0)
    assert sur.est_len(R1) == 3400.0 and len(sur.real) == 1


def test_observe_refits_the_others_and_is_deterministic(datasets):
    inst = datasets["228"]
    sur = Surrogate(inst, "free_180")
    before = sur.est_len(R10, 10)
    sur.observe(R1, inst.ratio_area(R1) / (inst.W * 0.70), time_s=10)   # real nests 8 pp worse than the prior
    assert sur.est_len(R10, 10) > before
    assert sur.est_eff(R10, 10) < Surrogate(inst, "free_180").est_eff(R10, 10)
    other = Surrogate(inst, "free_180")
    other.observe(R1, inst.ratio_area(R1) / (inst.W * 0.70), time_s=10)
    assert other.est_len(R10, 10) == sur.est_len(R10, 10)               # deterministic
    # a nest observed at the model's own value changes nothing
    same = Surrogate(inst, "free_180")
    same.observe(R6, inst.ratio_area(R6) / (inst.W * same.est_eff(R6, 10)), time_s=10)
    assert same.est_len(R10, 10) == pytest.approx(Surrogate(inst, "free_180").est_len(R10, 10))
    # observing at a short time and asking for a long time: the correction does not lower efficiency
    assert sur.est_eff(R10, 90) >= sur.est_eff(R10, 10)


def test_more_pieces_hurt_at_short_times(datasets):
    sur = Surrogate(datasets["228"], "free_180")
    assert sur.est_eff(R10, 1) < sur.est_eff(R6, 1)                     # 220 pieces vs 132 with 1 s each
    gap_short = sur.est_eff(R6, 1) - sur.est_eff(R10, 1)
    gap_long = sur.est_eff(R6, 90) - sur.est_eff(R10, 90)
    assert gap_short > gap_long                                         # the penalty fades with time


def test_small_markers_pay_end_losses(datasets):
    sur = Surrogate(datasets["228"], "free_180")
    assert sur.est_eff({"M": 1}) < sur.est_eff({"M": 2}) < sur.est_eff(R1)


def test_mode_and_instance_levels(datasets):
    e = {m: Surrogate(datasets["228"], m).est_eff(R6, 20) for m in MODES}
    assert e["free_180"] > e["bundle_one_way"] > e["one_way"]
    assert 0.01 < e["free_180"] - e["one_way"] < 0.05
    # rectangular pieces nest better than curvy ones: bbox fill of IN51 > 228 > 9968
    lvl = {n: Surrogate(datasets[n], "free_180").est_eff(R6, 20) for n in ("IN51", "228", "9968")}
    assert lvl["IN51"] > lvl["228"] > lvl["9968"]


def test_tiny_instances_and_unknown_mode(ex1, ex2):
    inst, _ = ex1                                                        # 2 sizes, 1 rectangle each, 4 vertices
    sur = Surrogate(inst, "free_180")
    for t in (None, 0, 1, 90):
        assert EFF_FLOOR <= sur.est_eff({"S": 1}, t) <= EFF_CEIL
        assert EFF_FLOOR <= sur.est_eff({"S": 5, "M": 5}, t) <= EFF_CEIL
    assert Surrogate(inst, "weird_mode").est_eff({"S": 2}) == sur.est_eff({"S": 2})   # unknown mode = free_180
    inst2, _ = ex2
    s2 = Surrogate(inst2, "one_way")
    assert s2.est_eff({"S": 2, "M": 1}, 5) <= s2.est_eff({"S": 2, "M": 1}, 50)
    assert s2.est_len({"S": 2, "M": 1}) > 0
