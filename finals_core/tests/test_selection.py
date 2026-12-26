"""Tests for finals_core.selection (R2-F): plan_fabric_mm, plan_signature, select_best, classify_no_solution."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from finals_core import selection
from finals_core.checker import CheckReport, check_solution
from finals_core.schema import (Instance, Limits, Marker, Piece, Solution, load_instance, make_placement, read_json)
from finals_core.selection import (TIE_MM, classify_no_solution, plan_fabric_mm, plan_signature, select_best)

W = 100.0
RECT = ((0.0, 0.0), (10.0, 0.0), (10.0, 20.0), (0.0, 20.0))        # 10 long (x), 20 across (y)


def _inst(order=None, piece_vertices=RECT, W_=W):
    order = {"S": 4} if order is None else order
    return Instance("t", W_, order, (Piece("R1", "S", 1, tuple(map(tuple, piece_vertices))),))


def _marker(inst, mid, spreads, xs, angle=0):
    """One marker with one set (one piece) per x offset in `xs`; length = max(xs) + 10."""
    piece = inst.piece("S", "R1")
    ty = 20.0 if angle == 180 else 0.0
    pls = [make_placement(piece, angle, (x + 10.0) if angle == 180 else x, ty, marker_id=mid, set_id=i + 1)
           for i, x in enumerate(xs)]
    return Marker(mid, {"S": len(xs)}, list(spreads), pls)


def _sol(*markers):
    return Solution(list(markers))


def _one_marker(inst, spreads, length_pad=0.0, mid=1):
    """S1 marker, plies = sum(spreads); length 10 + length_pad."""
    return _sol(_marker(inst, mid, spreads, [length_pad]))


# --- fabric / signature -------------------------------------------------------------------------------------

def test_plan_fabric_and_signature():
    inst = _inst()
    s = _sol(_marker(inst, 1, [3], [0.0]), _marker(inst, 2, [1], [0.0, 10.04]))
    assert plan_fabric_mm(s) == pytest.approx(3 * 10 + 1 * 20.04)
    assert plan_signature(s) == tuple(sorted([((("S", 1),), 3, 10.0), ((("S", 2),), 1, 20.0)]))
    assert s.total_fabric_mm == pytest.approx(plan_fabric_mm(s))


def test_signature_ignores_marker_order_and_ids():
    inst = _inst()
    a = _sol(_marker(inst, 1, [3], [0.0]), _marker(inst, 2, [1], [5.0]))
    b = _sol(_marker(inst, 7, [1], [5.0]), _marker(inst, 3, [3], [0.0]))
    assert plan_signature(a) == plan_signature(b)
    assert plan_signature(a) != plan_signature(_sol(_marker(inst, 1, [3], [0.0]), _marker(inst, 2, [1], [5.2])))


# --- select_best: validity -----------------------------------------------------------------------------------

def test_valid_beats_cheaper_invalid():
    inst = _inst()
    good = _one_marker(inst, [4], 0.0)                                   # F = 40, valid
    overlap = _sol(_marker(inst, 1, [2], [0.0, 0.0]))                    # F = 20, two sets stacked: overlap
    wrong_order = _one_marker(inst, [3], 0.0)                            # F = 30, 3 products instead of 4
    res = select_best(inst, [("good", good), ("overlap", overlap), ("order", wrong_order)], "free_180", None)
    assert res.best is not None and res.best.label == "good"
    assert res.n_checked == 3 and res.n_valid == 1 and res.n_distinct == 3
    assert [r.label for r in res.ranked] == ["good", "overlap", "order"]            # valid first, then invalid by fabric
    by = {r.label: r for r in res.ranked}
    assert "overlap" in by["overlap"].report.codes() and not by["overlap"].valid
    assert "order" in by["order"].report.codes()
    assert by["good"].valid and by["good"].fabric_mm == pytest.approx(40.0)


def test_no_valid_candidate_gives_none():
    inst = _inst()
    res = select_best(inst, [("a", _one_marker(inst, [3])), ("b", _one_marker(inst, [5]))], "one_way", None)
    assert res.best is None and res.n_valid == 0 and res.n_checked == 2
    assert all(r.report.violations for r in res.ranked)


def test_empty_candidates():
    res = select_best(_inst(), [], "free_180", None)
    assert res.best is None and res.ranked == [] and res.n_checked == 0 and res.n_distinct == 0


def test_mode_is_judged_by_the_checker():
    inst = _inst()
    rotated = _sol(_marker(inst, 1, [4], [0.0], angle=180))
    assert select_best(inst, [("r", rotated)], "free_180", None).best is not None
    res = select_best(inst, [("r", rotated)], "one_way", None)
    assert res.best is None and "orientation" in res.ranked[0].report.codes()
    res = select_best(inst, [("r", rotated)], "free_180", None, {"R1": 0})
    assert res.best is None


def test_limits_are_passed_to_the_checker():
    inst = _inst()
    res = select_best(inst, [("a", _one_marker(inst, [4]))], "free_180", Limits(max_plies=3))
    assert res.best is None and "limit_plies" in res.ranked[0].report.codes()


# --- select_best: ranking --------------------------------------------------------------------------------------

def test_least_real_fabric_wins_outside_the_tie_band():
    inst = _inst()
    cheap = _one_marker(inst, [2, 2], 0.0)                               # F = 40, 2 spreads
    dear = _one_marker(inst, [4], TIE_MM + 5.0)                          # F = 4 * 25 = 100, 1 spread
    res = select_best(inst, [("dear", dear), ("cheap", cheap)], "free_180", None)
    assert res.best.label == "cheap" and [r.label for r in res.ranked] == ["cheap", "dear"]


def test_tie_prefers_fewer_spreads():
    inst = _inst()
    cheaper_more_spreads = _one_marker(inst, [2, 2], 0.0)                # F = 40, 2 spreads
    dearer_one_spread = _one_marker(inst, [4], 2.0)                      # F = 48, 1 spread: |dF| = 8 <= 10
    res = select_best(inst, [("a", cheaper_more_spreads), ("b", dearer_one_spread)], "free_180", None)
    assert res.best.label == "b" and res.best.n_spreads == 1
    assert [r.label for r in res.ranked] == ["b", "a"]


def test_tie_band_is_inclusive_and_ends_at_ten_mm():
    inst = _inst()
    a = _one_marker(inst, [2, 2], 0.0)                                   # F = 40
    at_edge = _one_marker(inst, [4], TIE_MM / 4)                         # F = 4 * 12.5 = 50: dF = 10 -> tie
    past = _one_marker(inst, [4], TIE_MM / 4 + 0.1)                      # F = 50.4: dF > 10 -> cheaper wins
    assert select_best(inst, [("a", a), ("e", at_edge)], "free_180", None).best.label == "e"
    assert select_best(inst, [("a", a), ("p", past)], "free_180", None).best.label == "a"


def test_tie_then_fewer_markers():
    inst = _inst()
    two_markers = _sol(_marker(inst, 1, [2], [0.0]), _marker(inst, 2, [2], [0.0]))   # F = 40, 2 spreads, 2 markers
    one_marker = _one_marker(inst, [2, 2], 1.0)                                      # F = 44, 2 spreads, 1 marker
    res = select_best(inst, [("two", two_markers), ("one", one_marker)], "free_180", None)
    assert res.best.label == "one" and res.best.n_markers == 1


def test_tie_band_is_anchored_at_the_minimum():
    """a=40, b=48, c=56: b ties with a, c does not (dF to the minimum = 16): chain a-b-c must not pull c in."""
    inst = _inst()
    a = _one_marker(inst, [2, 2], 0.0)                                   # F = 40, 2 spreads
    b = _one_marker(inst, [2, 2], 2.0)                                   # F = 48, 2 spreads
    c = _one_marker(inst, [4], 4.0)                                      # F = 56, 1 spread
    assert select_best(inst, [("a", a), ("b", b), ("c", c)], "free_180", None).best.label == "a"


def test_invalid_marker_penalty_never_enters():
    """Fabric alone decides among valid plans, regardless of marker count when outside the tie band."""
    inst = _inst()
    many = _sol(*[_marker(inst, i + 1, [1], [0.0]) for i in range(4)])    # F = 40, 4 spreads, 4 markers
    one = _one_marker(inst, [4], 6.0)                                     # F = 64
    assert select_best(inst, [("one", one), ("many", many)], "free_180", None).best.label == "many"


# --- select_best: distinctness, min_checked, time ------------------------------------------------------------------

def _variants(inst, n):
    return [(f"c{i}", _one_marker(inst, [4], 0.5 * i)) for i in range(n)]       # n distinct lengths, F = 40 + 2 i


def test_duplicates_are_checked_once(monkeypatch):
    inst = _inst()
    calls = []
    real = selection.check_solution
    monkeypatch.setattr(selection, "check_solution", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    cands = [("x1", _one_marker(inst, [4])), ("x2", _one_marker(inst, [4])), ("x3", _one_marker(inst, [2, 2])),
             ("y", _one_marker(inst, [4], 3.0))]
    res = select_best(inst, cands, "free_180", None, min_checked=10)
    assert res.n_distinct == 2 and res.n_checked == 2 and len(calls) == 2 and len(res.ranked) == 2
    assert res.best.label == "x1"                                            # the first of the duplicates is kept


def test_same_signature_but_invalid_first_falls_back_to_the_next_duplicate():
    inst = _inst()
    piece = inst.piece("S", "R1")
    bad = _one_marker(inst, [4], 0.0)
    bad.markers[0].placements[0] = make_placement(piece, 0, 0.0, W, marker_id=1, set_id=1)   # above the fabric edge
    good = _one_marker(inst, [4], 0.0)
    assert plan_signature(bad) == plan_signature(good)
    res = select_best(inst, [("bad", bad), ("good", good)], "free_180", None)
    assert res.best.label == "good" and res.n_distinct == 1 and res.n_checked == 1 and len(res.ranked) == 1
    res = select_best(inst, [("bad", bad), ("bad2", bad)], "free_180", None)
    assert res.best is None and res.ranked[0].label == "bad" and "bounds" in res.ranked[0].report.codes()


def test_checks_cheapest_first_and_honours_min_checked(monkeypatch):
    inst = _inst()
    monkeypatch.setattr(selection, "check_solution", lambda *a, **k: CheckReport(True, []))
    cands = list(reversed(_variants(inst, 6)))                              # most expensive first
    res = select_best(inst, cands, "free_180", None, min_checked=3, time_left_s=0.0)
    assert res.n_checked == 3 and res.n_distinct == 6 and res.n_valid == 3
    assert [r.label for r in res.ranked[:3]] == ["c0", "c1", "c2"]            # cheapest were the ones checked
    assert [r.report is None for r in res.ranked] == [False] * 3 + [True] * 3
    assert all(not r.valid for r in res.ranked[3:])
    assert res.best.label == "c0"


def test_min_checked_also_beats_a_tiny_time_budget(monkeypatch):
    inst = _inst()
    monkeypatch.setattr(selection, "check_solution", lambda *a, **k: (time.sleep(0.03), CheckReport(True, []))[1])
    res = select_best(inst, _variants(inst, 6), "free_180", None, min_checked=4, time_left_s=0.001)
    assert res.n_checked == 4


def test_stops_before_the_time_runs_out(monkeypatch):
    inst = _inst()
    monkeypatch.setattr(selection, "check_solution", lambda *a, **k: (time.sleep(0.05), CheckReport(True, []))[1])
    t0 = time.perf_counter()
    res = select_best(inst, _variants(inst, 12), "free_180", None, min_checked=2, time_left_s=0.3)
    wall = time.perf_counter() - t0
    assert 2 <= res.n_checked < 12
    assert wall <= 0.3 + 0.05                                               # never overshoots the budget
    assert res.n_checked >= 4                                               # but it did use the spare time


def test_no_time_limit_checks_everything():
    inst = _inst()
    res = select_best(inst, _variants(inst, 8), "free_180", None, min_checked=2)
    assert res.n_checked == 8 and res.n_valid == 8 and res.best.label == "c0"


# --- classify_no_solution --------------------------------------------------------------------------------------

TALL = ((0.0, 0.0), (10.0, 0.0), (10.0, 120.0), (0.0, 120.0))     # 120 across the fabric, W = 100
EXACT = ((0.0, 0.0), (10.0, 0.0), (10.0, 100.0), (0.0, 100.0))    # exactly W
LONG = ((0.0, 0.0), (150.0, 0.0), (150.0, 10.0), (0.0, 10.0))     # 150 along the fabric


@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_piece_taller_than_W_is_infeasible(mode):
    status, reason = classify_no_solution(_inst(piece_vertices=TALL), None, mode)
    assert status == "INFEASIBLE" and "S:R1" in reason and "khổ vải" in reason


def test_piece_exactly_W_tall_is_feasible():
    for mode in ("one_way", "free_180"):
        assert classify_no_solution(_inst(piece_vertices=EXACT), None, mode)[0] == "UNKNOWN"
    assert classify_no_solution(_inst(piece_vertices=TALL, W_=120.0), None, "free_180")[0] == "UNKNOWN"


def test_custom_angles_do_not_hide_a_tall_piece():
    inst = _inst(piece_vertices=TALL)
    assert classify_no_solution(inst, None, "free_180", {"R1": 180})[0] == "INFEASIBLE"
    assert classify_no_solution(inst, None, "free_180", {"S:R1": 0})[0] == "INFEASIBLE"
    # a custom angle that contradicts one_way is ignored (superset of angles: no false INFEASIBLE)
    assert classify_no_solution(_inst(piece_vertices=EXACT), None, "one_way", {"R1": 180})[0] == "UNKNOWN"


def test_a_long_piece_is_fine_without_a_table_limit():
    assert classify_no_solution(_inst(piece_vertices=LONG), None, "free_180")[0] == "UNKNOWN"
    assert classify_no_solution(_inst(piece_vertices=LONG), Limits(max_table_len=None), "one_way")[0] == "UNKNOWN"


def test_piece_longer_than_table_is_infeasible():
    status, reason = classify_no_solution(_inst(piece_vertices=LONG), Limits(max_table_len=149.0), "free_180")
    assert status == "INFEASIBLE" and "S:R1" in reason and "bàn cắt" in reason
    assert classify_no_solution(_inst(piece_vertices=LONG), Limits(max_table_len=150.0), "free_180")[0] == "UNKNOWN"


def test_unordered_size_is_ignored():
    inst = Instance("t", W, {"S": 4, "M": 0}, (Piece("R1", "S", 1, RECT), Piece("R1", "M", 1, TALL)))
    assert classify_no_solution(inst, None, "free_180")[0] == "UNKNOWN"
    inst2 = Instance("t", W, {"S": 4, "M": 2}, inst.pieces)
    status, reason = classify_no_solution(inst2, None, "free_180")
    assert status == "INFEASIBLE" and "M:R1" in reason


@pytest.mark.parametrize("limits,word", [(Limits(max_sets=0), "bộ"), (Limits(max_plies=0), "lớp"),
                                          (Limits(max_sets=-1), "bộ"), (Limits(max_plies=-3), "lớp")])
def test_nonpositive_limits_are_infeasible(limits, word):
    status, reason = classify_no_solution(_inst(), limits, "free_180")
    assert status == "INFEASIBLE" and word in reason


def test_limits_of_one_are_not_infeasible():
    assert classify_no_solution(_inst(), Limits(max_sets=1, max_plies=1), "free_180")[0] == "UNKNOWN"


def test_ordered_size_without_pieces_is_infeasible():
    inst = Instance("t", W, {"S": 4, "XL": 3}, (Piece("R1", "S", 1, RECT),))
    status, reason = classify_no_solution(inst, None, "free_180")
    assert status == "INFEASIBLE" and "XL" in reason and "rập" in reason


@pytest.mark.parametrize("order", [{}, {"S": 0}, {"S": 0, "M": 0}])
def test_empty_order_is_infeasible(order):
    status, reason = classify_no_solution(_inst(order=order), None, "free_180")
    assert status == "INFEASIBLE" and "rỗng" in reason


def test_reasons_accumulate():
    inst = Instance("t", W, {"S": 4, "XL": 1}, (Piece("R1", "S", 1, TALL),))
    status, reason = classify_no_solution(inst, Limits(max_plies=0), "free_180")
    assert status == "INFEASIBLE" and "S:R1" in reason and "XL" in reason and "lớp" in reason


def test_unknown_when_nothing_is_provable():
    s1, r1 = classify_no_solution(_inst(), Limits(max_plies=10, max_sets=5, max_table_len=1000.0), "free_180")
    s2, r2 = classify_no_solution(_inst(), None, "one_way", timed_out=True)
    assert s1 == s2 == "UNKNOWN" and r1 and r2 and r1 != r2
    assert "thời gian" in r2


def test_timed_out_does_not_hide_infeasible():
    assert classify_no_solution(_inst(piece_vertices=TALL), None, "free_180", timed_out=True)[0] == "INFEASIBLE"


# --- real V1 outputs ----------------------------------------------------------------------------------------------

V1_DIR = Path(r"D:\.Code\ITHack-wt-finals\finals_core\results\work\bench_demo_fast")
DATA = Path(__file__).resolve().parents[2] / "finals_data"
V1_CASES = [("228", "free_180"), ("9968", "one_way"), ("IN51", "bundle_one_way")]


@pytest.mark.parametrize("case,mode", V1_CASES)
def test_real_v1_outputs_agree_with_v1_checker(case, mode):
    out, rep, src = V1_DIR / f"{case}__{mode}.out.json", V1_DIR / f"{case}__{mode}.report.json", DATA / f"{case}.json"
    if not (out.exists() and rep.exists() and src.exists()):
        pytest.skip("V1 artifacts not available on this machine")
    inst = load_instance(src)
    doc, report = read_json(out), read_json(rep)
    limits = Limits.from_dict(report["effective_limits"])
    v1 = Solution.from_output_json(inst, doc)
    broken = Solution.from_output_json(inst, doc)                           # the same plan with one piece moved
    m0 = broken.markers[0]
    p0 = m0.placements[0]
    m0.placements[0] = make_placement(inst.piece(p0.size, p0.piece_id), p0.angle, p0.tx, p0.ty + inst.W, marker_id=m0.marker_id,
                                      set_id=p0.set_id)                      # now above the fabric edge
    # the broken plan has the same signature as v1 (same markers, plies, lengths): v1 must still be found
    res = select_best(inst, [("broken", broken), ("v1", v1), ("v1_again", v1)], mode, limits, min_checked=3)
    assert res.n_distinct == 1 and res.n_checked == 1
    assert res.best is not None and res.best.label == "v1"
    assert res.best.valid == report["best_check"]["ok"] is True
    assert res.best.fabric_mm / 1000.0 == pytest.approx(report["metrics"]["total_fabric_m"], abs=1e-4)
    assert res.best.n_spreads == report["metrics"]["n_spreads"] and res.best.n_markers == report["metrics"]["n_markers"]
    # alone, the broken plan is never valid (a piece moved above the fabric edge)
    alone = select_best(inst, [("broken", broken)], mode, limits)
    assert alone.best is None and "bounds" in alone.ranked[0].report.codes()
    # same verdict as calling the strict checker directly
    assert check_solution(inst, v1.to_output_json(), mode, limits, strict=True).ok
