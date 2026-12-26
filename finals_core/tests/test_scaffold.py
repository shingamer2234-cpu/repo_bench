"""Smoke tests of the scaffold (owner: integration): schema + checker v0 on the statement examples and the data."""
from __future__ import annotations

import copy

from finals_core.checker import check_solution, rigid_match
from finals_core.schema import Limits, transform


def test_examples_valid_in_the_right_modes(ex1, ex2):
    inst1, out1 = ex1
    assert check_solution(inst1, out1, "free_180").ok
    assert check_solution(inst1, out1, "bundle_one_way").ok
    assert not check_solution(inst1, out1, "one_way").ok          # set 2 is at 180 degrees
    inst2, out2 = ex2
    for mode in ("one_way", "bundle_one_way", "free_180"):
        rep = check_solution(inst2, out2, mode)
        assert rep.ok, rep.violations[:3]
    assert rep.metrics["n_markers"] == 4 and rep.metrics["n_spreads"] == 4


def test_example1_kpis(ex1):
    inst, out = ex1
    m = check_solution(inst, out, "free_180").metrics
    assert abs(m["marker_length_m"][1] - 0.184) < 1e-9
    assert abs(m["total_fabric_m"] - 0.184 * 30) < 1e-9


def test_overlap_order_and_limits_are_caught(ex2):
    inst, out = ex2
    bad = copy.deepcopy(out)
    bad["placements"][1]["vertices"] = [[0, 70], [60, 70], [60, 150], [0, 150]]    # overlaps set 1 by 10 mm
    assert any(v.code == "overlap" for v in check_solution(inst, bad, "free_180").violations)
    bad2 = copy.deepcopy(out)
    bad2["markers"][3]["spreads"] = [26]
    assert any(v.code == "order" for v in check_solution(inst, bad2, "free_180").violations)
    rep = check_solution(inst, out, "free_180", Limits(max_plies=50, max_sets=4, max_table_len=70))
    codes = {v.code for v in rep.violations}
    assert {"limit_plies", "limit_sets", "limit_length"} <= codes


def test_rigid_match_rejects_a_mirror():
    local = [(0.0, 0.0), (100.0, 0.0), (100.0, 30.0), (20.0, 50.0)]
    rot = transform(local, 180, 500.0, 300.0)
    assert rigid_match(local, rot)[0] == 180 and rigid_match(local, rot)[3] < 1e-9
    mirror = [[500.0 - x, 300.0 + y] for x, y in local]
    assert rigid_match(local, mirror)[3] > 1.0


def test_all_datasets_load(datasets):
    assert len(datasets) == 11
    assert datasets["9968"].W == 1390
    assert datasets["dev3-105-pcs"].sizes() == ["M"]
    for inst in datasets.values():
        assert inst.order_area > 0 and all(p.area > 0 for p in inst.pieces)
