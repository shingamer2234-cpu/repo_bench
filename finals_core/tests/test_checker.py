"""SA-1: strict checker, KPIs, bundle completeness and Solution.from_output_json (statement section 6)."""
from __future__ import annotations

import copy
import math
import time

import pytest

from finals_core.checker import (check_bundle_completeness, check_solution, compute_metrics, rigid_match)
from finals_core.schema import (InputError, Limits, Marker, Placement, Solution, load_instance, make_placement,
                                transform)

# ---------------------------------------------------------------------------------------------------------------
# helpers

PENT = [[0, 0], [100, 0], [100, 30], [40, 50], [0, 50]]      # asymmetric: a mirror / reorder / 90 deg is detectable
TRI = [[0, 0], [60, 0], [0, 40]]


def mk_inst(order=None, W=1500, sizes=("S",)):
    pieces = []
    for s in sizes:
        pieces.append({"id": "A", "size": s, "quantity": 1, "vertices": PENT})
        pieces.append({"id": "B", "size": s, "quantity": 1, "vertices": TRI})
    return load_instance({"W": W, "order": order if order is not None else {"S": 2}, "pieces": pieces}, "t")


def pl(mid, sid, size, pid, verts):
    return {"marker_id": mid, "set_id": sid, "size": size, "piece_id": pid,
            "vertices": [[float(x), float(y)] for x, y in verts]}


def two_sets(dx2=300.0, angle2=0):
    """Marker 1, spreads [1], size S. Set 1: A at (0,0), B at (0,100). Set 2 shifted by dx2 (0 or 180 degrees)."""
    if angle2 == 0:
        a2, b2 = transform(PENT, 0, dx2, 0), transform(TRI, 0, dx2, 100)
    else:
        a2, b2 = transform(PENT, 180, dx2 + 100, 50), transform(TRI, 180, dx2 + 60, 140)
    return {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": [
        pl(1, 1, "S", "A", PENT), pl(1, 1, "S", "B", transform(TRI, 0, 0, 100)),
        pl(1, 2, "S", "A", a2), pl(1, 2, "S", "B", b2)]}


def codes(inst, doc, mode="free_180", **kw):
    return {v.code for v in check_solution(inst, doc, mode, **kw).violations}


@pytest.fixture
def inst():
    return mk_inst()


@pytest.fixture
def base():
    return two_sets()


# ---------------------------------------------------------------------------------------------------------------
# positives

def test_base_layout_passes_all_modes(inst, base):
    for mode in ("one_way", "bundle_one_way", "free_180"):
        for strict in (True, False):
            rep = check_solution(inst, base, mode, strict=strict)
            assert rep.ok, rep.violations[:3]


def test_examples_all_modes(ex1, ex2):
    i1, o1 = ex1
    assert check_solution(i1, o1, "free_180").ok and check_solution(i1, o1, "bundle_one_way").ok
    assert "orientation" in codes(i1, o1, "one_way")                   # set 2 at 180 degrees
    i2, o2 = ex2
    for mode in ("one_way", "bundle_one_way", "free_180"):
        assert check_solution(i2, o2, mode).ok
        assert check_solution(i2, o2, mode, strict=False).ok


def test_180_copy_is_valid_in_free_and_bundle(inst):
    doc = two_sets(angle2=180)
    assert check_solution(inst, doc, "free_180").ok
    assert check_solution(inst, doc, "bundle_one_way").ok
    assert "orientation" in codes(inst, doc, "one_way")


def test_touching_edges_pass_strict_and_official(inst):
    for doc in (two_sets(dx2=100.0), two_sets(dx2=100.0, angle2=180)):
        assert check_solution(inst, doc, "free_180", strict=True).ok
        assert check_solution(inst, doc, "free_180", strict=False).ok


def test_touching_fabric_edges_pass():
    inst = mk_inst({"S": 1}, W=50)
    doc = {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": [
        pl(1, 1, "S", "A", PENT), pl(1, 1, "S", "B", transform(TRI, 0, 100, 0))]}
    assert check_solution(inst, doc, "one_way").ok          # y in [0, 50] = [0, W] exactly


# ---------------------------------------------------------------------------------------------------------------
# overlap

@pytest.mark.parametrize("depth,strict_ok,official_ok", [(0.0, True, True), (0.005, False, True),
                                                        (0.009, False, True), (0.02, False, False),
                                                        (5.0, False, False)])
def test_overlap_depth(inst, depth, strict_ok, official_ok):
    doc = two_sets(dx2=1000.0)
    # set 2's triangle B: its left vertical edge x = 100 - depth penetrates the right edge x = 100 of set 1's A
    doc["placements"][3] = pl(1, 2, "S", "B", transform(TRI, 0, 100.0 - depth, 0))
    assert check_solution(inst, doc, "free_180", strict=True).ok is strict_ok
    assert check_solution(inst, doc, "free_180", strict=False).ok is official_ok
    if not strict_ok:
        assert "overlap" in codes(inst, doc, strict=True)


def test_overlap_is_per_marker_only():
    inst = mk_inst({"S": 2})
    doc = {"markers": [{"marker_id": 1, "spreads": [1]}, {"marker_id": 2, "spreads": [1]}], "placements": [
        pl(1, 1, "S", "A", PENT), pl(1, 1, "S", "B", transform(TRI, 0, 0, 100)),
        pl(2, 1, "S", "A", PENT), pl(2, 1, "S", "B", transform(TRI, 0, 0, 100))]}
    assert check_solution(inst, doc, "one_way").ok          # identical geometry on two different markers


def test_overlap_reports_are_capped():
    inst = mk_inst({"S": 1})
    doc = {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": [pl(1, 1, "S", "A", PENT),
                                                                         pl(1, 1, "S", "B", TRI)]}
    assert "overlap" in codes(inst, doc, "one_way")


# ---------------------------------------------------------------------------------------------------------------
# bounds, transform, nan, shape

@pytest.mark.parametrize("dx,dy", [(-0.5, 0.0), (0.0, -0.5), (0.0, 1500 - 50 + 0.5)])
def test_out_of_bounds(inst, dx, dy):
    doc = two_sets()
    doc["placements"][0] = pl(1, 1, "S", "A", transform(PENT, 0, dx, dy))
    assert "bounds" in codes(inst, doc)
    assert "bounds" in codes(inst, doc, strict=False)


def test_out_of_bounds_tiny_is_strict_only(inst):
    doc = two_sets()
    doc["placements"][0] = pl(1, 1, "S", "A", transform(PENT, 0, -0.005, 0))
    assert "bounds" in codes(inst, doc, strict=True)
    assert "bounds" not in codes(inst, doc, strict=False)


def test_rotation_90(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"] = [[500 - y, x] for x, y in PENT]
    assert "transform" in codes(inst, doc)
    assert "transform" in codes(inst, doc, strict=False)


def test_mirror(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"] = [[100 - x, y] for x, y in PENT]
    assert "transform" in codes(inst, doc)
    doc["placements"][0]["vertices"] = [[x, 50 - y] for x, y in PENT]
    assert "transform" in codes(inst, doc)


def test_scaled(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"] = [[x * 1.001, y * 1.001] for x, y in PENT]
    assert "transform" in codes(inst, doc)


def test_vertex_reorder(inst, base):
    doc = copy.deepcopy(base)
    v = doc["placements"][0]["vertices"]
    doc["placements"][0]["vertices"] = v[1:] + v[:1]
    assert "transform" in codes(inst, doc)
    doc["placements"][0]["vertices"] = v[::-1]
    assert "transform" in codes(inst, doc)


def test_missing_and_extra_vertex(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"] = doc["placements"][0]["vertices"][:-1]
    assert "shape" in codes(inst, doc)
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"].append(doc["placements"][0]["vertices"][0])      # closed ring
    assert "shape" in codes(inst, doc)


def test_vertex_noise_strict_vs_official(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"][2][0] += 0.005          # within 0.01 mm, beyond the strict 1e-3
    assert "transform" in codes(inst, doc, strict=True)
    assert "transform" not in codes(inst, doc, strict=False)
    doc["placements"][0]["vertices"][2][0] += 0.02           # beyond 0.01 mm: fails both
    assert "transform" in codes(inst, doc, strict=False)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_nan_and_inf_coordinates(inst, base, bad):
    doc = copy.deepcopy(base)
    doc["placements"][1]["vertices"][0][1] = bad
    assert "nan" in codes(inst, doc)
    assert "nan" in codes(inst, doc, strict=False)


# ---------------------------------------------------------------------------------------------------------------
# orientation modes

def test_one_way_rejects_180(inst):
    doc = two_sets(angle2=180)
    assert "orientation" in codes(inst, doc, "one_way")


def test_bundle_one_way_rejects_mixed_set(inst):
    doc = two_sets()
    # piece B of set 2 rotated by 180 while piece A of set 2 stays at 0
    doc["placements"][3] = pl(1, 2, "S", "B", transform(TRI, 180, 360, 140))
    assert "orientation" in codes(inst, doc, "bundle_one_way")
    assert check_solution(inst, doc, "free_180").ok
    # two whole sets at different angles is fine in bundle mode
    assert check_solution(inst, two_sets(angle2=180), "bundle_one_way").ok


def test_custom_piece_angles(inst):
    doc = two_sets()
    assert check_solution(inst, doc, "free_180", custom_piece_angles={"A": 0, "S:B": 0}).ok
    assert "orientation" in codes(inst, doc, custom_piece_angles={"S:A": 180})
    assert "orientation" in codes(inst, doc, custom_piece_angles={"B": 180})
    # 'size:piece_id' beats 'piece_id'
    assert check_solution(inst, doc, "free_180", custom_piece_angles={"A": 180, "S:A": 0}).ok
    both180 = two_sets(angle2=180)
    assert "orientation" in codes(inst, both180, custom_piece_angles={"A": 0})
    with pytest.raises(ValueError):
        check_solution(inst, doc, "free_180", custom_piece_angles={"A": 90})
    with pytest.raises(ValueError):
        check_solution(inst, doc, "nope")


# ---------------------------------------------------------------------------------------------------------------
# sets and the exact order

def test_incomplete_set(inst, base):
    doc = copy.deepcopy(base)
    del doc["placements"][3]
    c = codes(inst, doc)
    assert "bundle" in c
    rep = check_solution(inst, doc, "free_180")
    assert any(v.code == "bundle" and v.set_id == 2 for v in rep.violations)


def test_extra_piece_in_a_set(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"].append(pl(1, 2, "S", "B", transform(TRI, 0, 600, 100)))
    assert "bundle" in codes(inst, doc)


def test_wrong_size_inside_a_set(base):
    inst = mk_inst({"S": 1, "M": 1}, sizes=("S", "M"))
    doc = copy.deepcopy(base)
    doc["placements"][3]["size"] = "M"                           # set 2 now mixes S and M
    assert "bundle" in codes(inst, doc)


def test_unknown_size_and_piece(inst, base):
    doc = copy.deepcopy(base)
    doc["placements"][3]["size"] = "XL"
    assert "piece" in codes(inst, doc)
    doc = copy.deepcopy(base)
    doc["placements"][3]["piece_id"] = "ZZ"
    assert "piece" in codes(inst, doc)


def test_size_not_in_the_order():
    inst = mk_inst({"S": 1}, sizes=("S", "L"))
    doc = two_sets()
    for p in doc["placements"][2:]:
        p["size"] = "L"
    rep = check_solution(inst, doc, "free_180")
    assert [v.code for v in rep.violations] == ["order"] and "not ordered" in rep.violations[0].message


def test_order_surplus_and_shortage(inst, base):
    doc = copy.deepcopy(base)
    doc["markers"][0]["spreads"] = [2]                  # 2 sets x 2 plies = 4 > 2
    rep = check_solution(inst, doc, "free_180")
    assert [v.code for v in rep.violations] == ["order"] and "surplus" in rep.violations[0].message
    short = check_solution(mk_inst({"S": 3}), base, "free_180")
    assert [v.code for v in short.violations] == ["order"] and "shortage" in short.violations[0].message
    assert "order" in codes(mk_inst({"S": 2, "M": 4}, sizes=("S", "M")), base)          # M never cut


def test_spreads_split_the_plies():
    inst = mk_inst({"S": 6})
    doc = two_sets()
    doc["markers"][0]["spreads"] = [1, 2]               # 2 sets x 3 plies
    assert check_solution(inst, doc, "free_180").ok


@pytest.mark.parametrize("spreads", [[0], [-1], [], [1.5], [True], "3", None, [1, 0]])
def test_bad_spreads(inst, base, spreads):
    doc = copy.deepcopy(base)
    doc["markers"][0]["spreads"] = spreads
    assert "spreads" in codes(inst, doc)


def test_marker_without_placements_and_unknown_marker(inst, base):
    doc = copy.deepcopy(base)
    doc["markers"].append({"marker_id": 2, "spreads": [1]})
    assert "format" in codes(inst, doc)
    doc = copy.deepcopy(base)
    doc["placements"].append(pl(7, 1, "S", "A", PENT))
    assert "format" in codes(inst, doc)


@pytest.mark.parametrize("mid", [0, -1, 1.5, "1", True, None])
def test_marker_ids_must_be_positive_ints(inst, base, mid):
    doc = copy.deepcopy(base)
    doc["markers"][0]["marker_id"] = mid
    assert "format" in codes(inst, doc)


def test_duplicate_marker_id(inst, base):
    doc = copy.deepcopy(base)
    doc["markers"].append({"marker_id": 1, "spreads": [1]})
    assert "format" in codes(inst, doc)


# ---------------------------------------------------------------------------------------------------------------
# limits and format

def test_each_limit(ex2):
    inst, out = ex2
    assert "limit_plies" in codes(inst, out, limits=Limits(max_plies=79))
    assert "limit_sets" in codes(inst, out, limits=Limits(max_sets=7))
    assert "limit_length" in codes(inst, out, limits=Limits(max_table_len=71.9))
    assert check_solution(inst, out, "free_180", Limits(max_plies=80, max_sets=8, max_table_len=72)).ok
    assert check_solution(inst, out, "free_180", Limits()).ok


def test_extra_keys(inst, base):
    for where in ("root", "marker", "placement"):
        doc = copy.deepcopy(base)
        {"root": doc, "marker": doc["markers"][0], "placement": doc["placements"][0]}[where]["extra"] = 1
        assert "format" in codes(inst, doc), where
        assert "format" in codes(inst, doc, strict=False), where
    for key in ("markers", "placements"):
        doc = copy.deepcopy(base)
        del doc[key]
        assert "format" in codes(inst, doc)
    doc = copy.deepcopy(base)
    del doc["placements"][0]["set_id"]
    assert "format" in codes(inst, doc)


@pytest.mark.parametrize("doc", [None, [], "x", 3, {}, {"markers": 1, "placements": 2}, {"markers": [], "placements": []},
                                 {"markers": [None], "placements": [None]},
                                 {"markers": [{"marker_id": 1, "spreads": [1]}],
                                  "placements": [{"marker_id": 1, "set_id": 1, "size": "S", "piece_id": "A",
                                                  "vertices": [[1, "a"], [2, 3]]}]},
                                 {"markers": [{"marker_id": 1, "spreads": [1]}],
                                  "placements": [{"marker_id": 1, "set_id": 1, "size": 5, "piece_id": None,
                                                  "vertices": 7}]}])
def test_malformed_docs_never_crash(inst, doc):
    rep = check_solution(inst, doc, "free_180")
    assert not rep.ok and rep.violations
    assert not check_solution(inst, doc, "free_180", strict=False).ok


# ---------------------------------------------------------------------------------------------------------------
# KPIs (hand-computed)

def test_kpis_example1(ex1):
    inst, out = ex1
    rep = check_solution(inst, out, "free_180", processing_time_s=90)
    m = rep.metrics
    A_S, A_M = 60 * 80, 64 * 84
    fabric = 30 * 0.184                                  # H = 30, L = 184 mm
    order_area = 60 * A_S + 30 * A_M
    assert m["n_markers"] == 1 and m["n_spreads"] == 1
    assert m["marker_length_m"] == {1: 0.184}
    assert m["marker_efficiency_pct"][1] == pytest.approx(100 * (2 * A_S + A_M) / (184 * 1500), abs=1e-4)
    assert m["total_fabric_m"] == pytest.approx(fabric, abs=1e-9)
    assert m["consumption_avg_m_per_product"] == pytest.approx(fabric / 90, abs=1e-6)
    tot = 2 * A_S + A_M
    assert m["consumption_per_size_m"]["S"] == pytest.approx(fabric * 2 * A_S / tot / 60, abs=1e-6)
    assert m["consumption_per_size_m"]["M"] == pytest.approx(fabric * A_M / tot / 30, abs=1e-6)
    assert m["waste_m"] == pytest.approx(fabric - order_area / (1000 * 1500), abs=1e-6)
    assert m["processing_time_min"] == 1.5
    assert m["order_efficiency_pct"] == pytest.approx(100 * order_area / (1500 * 30 * 184), abs=1e-3)
    # the per-size shares add back up to the whole fabric
    assert (m["consumption_per_size_m"]["S"] * 60 + m["consumption_per_size_m"]["M"] * 30) == pytest.approx(fabric, abs=1e-3)


def test_kpis_example2(ex2):
    inst, out = ex2
    m = check_solution(inst, out, "one_way").metrics
    area = {"S": 4800, "M": 5376, "L": 5984, "XL": 6624}
    L = {1: 72, 2: 72, 3: 68, 4: 64}
    H = {1: 80, 2: 40, 3: 50, 4: 25}
    fabric_mm = sum(H[k] * L[k] for k in H)                                   # 13640 mm
    order_area = 200 * 4800 + 275 * 5376 + 250 * 5984 + 200 * 6624
    assert m["n_markers"] == 4 and m["n_spreads"] == 4
    assert m["marker_length_m"] == {k: L[k] / 1000 for k in L}
    assert m["marker_efficiency_pct"][4] == pytest.approx(100 * 5376 / (64 * 1500), abs=1e-4)
    assert m["marker_efficiency_pct"][2] == pytest.approx(100 * (4800 + 5376 + 5984 + 6624) / (72 * 1500), abs=1e-4)
    assert m["total_fabric_m"] == pytest.approx(fabric_mm / 1000, abs=1e-9)
    assert m["consumption_avg_m_per_product"] == pytest.approx(fabric_mm / 1000 / 925, abs=1e-6)
    assert m["waste_m"] == pytest.approx(fabric_mm / 1000 - order_area / 1.5e6, abs=1e-6)
    # DM_S by the statement formula: S sits on markers 1 (2 sets, H 80) and 2 (1 set, H 40)
    dm_s = (80 * 0.072 * 2 * 4800 / (2 * 4800 + 2 * 5376 + 2 * 5984 + 2 * 6624)
            + 40 * 0.072 * 4800 / (4800 + 5376 + 5984 + 6624)) / 200
    assert m["consumption_per_size_m"]["S"] == pytest.approx(dm_s, abs=1e-6)
    assert sum(m["consumption_per_size_m"][s] * inst.order[s] for s in inst.order) == pytest.approx(fabric_mm / 1000, abs=1e-4)
    assert m["order_efficiency_pct"] == pytest.approx(100 * order_area / (1500 * fabric_mm), abs=1e-3)
    assert m["processing_time_min"] is None


def test_compute_metrics_direct(ex1):
    inst, out = ex1
    assert compute_metrics(inst, out, 60.0)["processing_time_min"] == 1.0


# ---------------------------------------------------------------------------------------------------------------
# check_bundle_completeness (real-time UI check)

def test_bundle_completeness_dicts_and_objects(inst):
    A, B = inst.piece("S", "A"), inst.piece("S", "B")
    full = [make_placement(A, 0, 0, 0, marker_id=1, set_id=1), make_placement(B, 0, 0, 100, marker_id=1, set_id=1)]
    assert check_bundle_completeness(inst, full) == []
    assert check_bundle_completeness(inst, [p.to_output() for p in full]) == []
    assert check_bundle_completeness(inst, []) == []
    part = full + [make_placement(A, 0, 500, 0, marker_id=1, set_id=2),
                   make_placement(A, 0, 700, 0, marker_id=1, set_id=2)]
    probs = check_bundle_completeness(inst, part)
    assert probs == [{"marker_id": 1, "set_id": 2, "size": "S", "missing": {"B": 1}, "extra": {"A": 1}}]


def test_bundle_completeness_mixed_sizes_and_markers():
    inst = mk_inst({"S": 1, "M": 1}, sizes=("S", "M"))
    rows = [pl(1, 1, "S", "A", PENT), pl(1, 1, "M", "B", TRI), pl(2, 1, "S", "A", PENT), pl(2, 1, "S", "B", TRI)]
    probs = check_bundle_completeness(inst, rows)
    assert probs == [{"marker_id": 1, "set_id": 1, "sizes": ["M", "S"], "problem": "mixed_sizes"}]


def test_bundle_completeness_unknown_size_is_extra(inst):
    probs = check_bundle_completeness(inst, [pl(1, 1, "XL", "A", PENT)])
    assert probs and probs[0]["extra"] == {"A": 1}


def test_bundle_completeness_is_fast(datasets):
    inst = datasets["228"]
    rows = [{"marker_id": 1, "set_id": k, "size": "M", "piece_id": p.id} for k in range(1, 61)
            for p in inst.pieces_of("M") for _ in range(p.quantity)]
    t = time.perf_counter()
    assert check_bundle_completeness(inst, rows) == []
    assert time.perf_counter() - t < 0.2


# ---------------------------------------------------------------------------------------------------------------
# schema: rigid match, Solution.from_output_json

def test_rigid_match_recovers_translation():
    local = [tuple(v) for v in PENT]
    ang, tx, ty, err = rigid_match(local, transform(local, 180, 250.5, 90.25))
    assert (ang, tx, ty) == (180, 250.5, 90.25) and err < 1e-9
    assert rigid_match(local, [[0, 0]]) is None


def test_from_output_json_examples(ex1, ex2):
    for inst, out in (ex1, ex2):
        sol = Solution.from_output_json(inst, out)
        assert sol.to_output_json() == out
        assert check_solution(inst, sol.to_output_json(), "free_180").ok
    inst, out = ex1
    sol = Solution.from_output_json(inst, out)
    m = sol.markers[0]
    assert m.ratio == {"S": 2, "M": 1} and m.spreads == [30] and m.plies == 30 and m.n_sets == 3
    assert [p.angle for p in m.placements] == [0, 180, 0]
    assert (m.placements[1].tx, m.placements[1].ty) == (120.0, 80.0)
    assert m.length == 184 and sol.total_fabric_mm == 30 * 184
    assert sol.marker(1) is m


def test_from_output_json_rejects_garbage(inst, base):
    for bad in (None, {}, {"markers": [], "placements": [{}]}):
        with pytest.raises(InputError):
            Solution.from_output_json(inst, bad)
    doc = copy.deepcopy(base)
    doc["placements"][0]["vertices"] = [[100 - x, y] for x, y in PENT]          # mirror
    with pytest.raises(InputError):
        Solution.from_output_json(inst, doc)
    doc = copy.deepcopy(base)
    doc["placements"][0]["piece_id"] = "ZZ"
    with pytest.raises(InputError):
        Solution.from_output_json(inst, doc)


def test_instance_with_order(inst):
    other = inst.with_order({"S": 5})
    assert other.order == {"S": 5} and inst.order == {"S": 2} and other.pieces is inst.pieces


# ---------------------------------------------------------------------------------------------------------------
# real datasets: shelf layouts built with schema.make_placement

def shelf_solution(inst, ratio, plies, *, alternate_sets=False, gap=0.5):
    """One marker, pieces on column shelves by bounding box (valid by construction). With `alternate_sets`
    every second set is rotated by 180 degrees as a whole (bundle_one_way); returns (Solution, instance copy)."""
    W = inst.W
    placements, x, y, colw, sid = [], 0.0, 0.0, 0.0, 0
    for size, n in ratio.items():
        for _ in range(n):
            sid += 1
            angle = 180 if (alternate_sets and sid % 2 == 0) else 0
            for pc in inst.pieces_of(size):
                for _q in range(pc.quantity):
                    x0, y0, x1, y1 = (min(v[0] for v in transform(pc.vertices, angle, 0, 0)),
                                      min(v[1] for v in transform(pc.vertices, angle, 0, 0)),
                                      max(v[0] for v in transform(pc.vertices, angle, 0, 0)),
                                      max(v[1] for v in transform(pc.vertices, angle, 0, 0)))
                    w, h = x1 - x0, y1 - y0
                    assert h <= W, "piece taller than the fabric"
                    if y + h > W:
                        x, y, colw = x + colw + gap, 0.0, 0.0
                    placements.append(make_placement(pc, angle, x - x0, y - y0, marker_id=1, set_id=sid))
                    y += h + gap
                    colw = max(colw, w)
    sol = Solution([Marker(1, dict(ratio), [plies], placements)])
    return sol, inst.with_order({s: n * plies for s, n in ratio.items()})


@pytest.mark.parametrize("name", ["dev3-105-pcs", "9968", "228", "V3207-BLUE"])
def test_real_dataset_shelf_layout(datasets, name):
    inst = datasets[name]
    sizes = inst.sizes()
    sol, one = shelf_solution(inst, {s: 1 for s in sizes}, 3, alternate_sets=True)
    doc = sol.to_output_json()
    for strict in (True, False):
        rep = check_solution(one, doc, "free_180", strict=strict)
        assert rep.ok, rep.violations[:3]
    assert check_solution(one, doc, "bundle_one_way").ok
    assert check_solution(one, doc, "bundle_one_way").stats["n_pieces"] == len(doc["placements"])
    if len(sizes) > 1:
        assert "orientation" in codes(one, doc, "one_way")
    # round trip through from_output_json
    back = Solution.from_output_json(one, doc)
    assert back.to_output_json() == doc
    assert [m.ratio for m in back.markers] == [m.ratio for m in sol.markers]
    assert [(p.angle, round(p.tx, 6), round(p.ty, 6)) for p in back.markers[0].placements] == \
           [(p.angle, round(p.tx, 6), round(p.ty, 6)) for p in sol.markers[0].placements]
    # the full order of the dataset is not met by a single ply: the exact-order check must say so
    assert "order" in codes(inst, doc, "free_180")
    # a piece carrying another piece's vertices is not a rigid copy of its own pattern
    bad = copy.deepcopy(doc)
    bad["placements"][1]["vertices"] = copy.deepcopy(bad["placements"][0]["vertices"])
    assert codes(one, bad) & {"transform", "shape"}


def test_real_dataset_overlap_detected(datasets):
    inst = datasets["228"]
    sol, one = shelf_solution(inst, {"S": 1}, 2)
    pls = sol.markers[0].placements
    pls[1] = make_placement(inst.piece(pls[1].size, pls[1].piece_id), 0, pls[0].tx, pls[0].ty, marker_id=1, set_id=1)
    assert "overlap" in codes(one, sol.to_output_json(), "free_180")
    assert "overlap" in codes(one, sol.to_output_json(), "free_180", strict=False)


def test_speed_1000_piece_marker(datasets):
    inst = datasets["228"]                                   # 22 pieces per set
    sol, one = shelf_solution(inst, {"S": 12, "M": 12, "L": 11, "XL": 11}, 1, alternate_sets=True)
    doc = sol.to_output_json()
    assert len(doc["placements"]) >= 1000
    t = time.perf_counter()
    rep = check_solution(one, doc, "bundle_one_way")
    dt = time.perf_counter() - t
    print(f"\n[timing] {len(doc['placements'])} pieces: check_solution strict {dt:.3f}s ({rep.stats})")
    assert rep.ok, rep.violations[:3]
    assert dt < 2.0
    t = time.perf_counter()
    assert check_solution(one, doc, "bundle_one_way", strict=False).ok
    assert time.perf_counter() - t < 2.0




def test_cli(tmp_path, capsys):
    from finals_core.checker import main
    from finals_core.schema import write_json
    from finals_core.tests.conftest import EX2_INPUT, EX2_OUTPUT
    write_json(tmp_path / "in.json", EX2_INPUT)
    write_json(tmp_path / "out.json", EX2_OUTPUT)
    assert main([str(tmp_path / "in.json"), str(tmp_path / "out.json"), "--mode", "one_way"]) == 0
    assert main([str(tmp_path / "in.json"), str(tmp_path / "out.json"), "--mode", "one_way", "--max-sets", "3",
                 "--official"]) == 1
    assert "limit_sets" in capsys.readouterr().out


def test_dense_overlap_marker_is_bounded(datasets):
    inst = datasets["dev3-105-pcs"]
    pls = [make_placement(pc, 0, 0, 0, marker_id=1, set_id=k)
           for k in range(1, 41) for pc in inst.pieces_of("M") for _ in range(pc.quantity)]
    doc = Solution([Marker(1, {"M": 40}, [1], pls)]).to_output_json()
    t = time.perf_counter()
    rep = check_solution(inst.with_order({"M": 40}), doc, "free_180")
    assert not rep.ok and len(rep.violations) <= 60 and time.perf_counter() - t < 5
