"""Tests of the independent validator finals_core/tools/xcheck.py (owner: r2j-xcheck).

xcheck imports neither checker.py nor shapely. Shapely is used here only as an oracle for the random fuzz tests.
"""
from __future__ import annotations

import json
import math
import random
import time
from decimal import Decimal
from pathlib import Path

import pytest

from finals_core.tools import xcheck as X


def D(v):
    return v if isinstance(v, Decimal) else Decimal(str(v))


def dec(o):
    """Floats -> exact Decimals of their shortest repr (what json.loads(parse_float=Decimal) gives for the text)."""
    if isinstance(o, float):
        return Decimal(repr(o))
    if isinstance(o, dict):
        return {k: dec(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [dec(v) for v in o]
    return o


def run(inp, out, mode="free_180", custom=None, **limits):
    return X.check(dec(inp), dec(out), mode, limits or None, custom)


def rect(w, h):
    return [[0, 0], [w, 0], [w, h], [0, h]]


def place(piece_vertices, angle, tx, ty):
    sg = 1 if angle == 0 else -1
    tx, ty = D(tx), D(ty)
    return [[tx + sg * x, ty + sg * y] for x, y in piece_vertices]


def pl(mid, sid, size, pid, verts):
    return {"marker_id": mid, "set_id": sid, "size": size, "piece_id": pid, "vertices": verts}


def kinds(v):
    return set(v["violation_kinds"])


# ---- statement examples ---------------------------------------------------------------------------------------

EX1_IN = {"W": 1500, "order": {"S": 60, "M": 30}, "pieces": [
    {"id": "R1", "size": "S", "quantity": 1, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"id": "R1", "size": "M", "quantity": 1, "vertices": [[0, 0], [64, 0], [64, 84], [0, 84]]}]}
EX1_OUT = {"markers": [{"marker_id": 1, "spreads": [30]}], "placements": [
    pl(1, 1, "S", "R1", [[0, 0], [60, 0], [60, 80], [0, 80]]),
    pl(1, 2, "S", "R1", [[120, 80], [60, 80], [60, 0], [120, 0]]),
    pl(1, 3, "M", "R1", [[120, 0], [184, 0], [184, 84], [120, 84]])]}


def test_statement_example_1():
    v = run(EX1_IN, EX1_OUT)
    assert v["strict_ok"] and v["official_ok"], v["violations"]
    assert v["metrics"]["marker_length_mm"] == {"1": 184.0}
    assert v["metrics"]["total_fabric_m"] == pytest.approx(30 * 184 / 1000)
    # the second S set is at 180 degrees: legal in free_180 and bundle_one_way (one piece per set), not in one_way
    assert run(EX1_IN, EX1_OUT, "bundle_one_way")["strict_ok"]
    bad = run(EX1_IN, EX1_OUT, "one_way")
    assert not bad["official_ok"] and kinds(bad) == {"orientation"}


def test_statement_example_2():
    def r(mid, sid, size, y0, w, h):
        return pl(mid, sid, size, "R1", [[0, y0], [w, y0], [w, y0 + h], [0, y0 + h]])

    inp = {"W": 1500, "order": {"S": 200, "M": 275, "L": 250, "XL": 200}, "pieces": [
        {"id": "R1", "size": s, "quantity": 1, "vertices": rect(w, h)}
        for s, w, h in (("S", 60, 80), ("M", 64, 84), ("L", 68, 88), ("XL", 72, 92))]}
    out = {"markers": [{"marker_id": 1, "spreads": [80]}, {"marker_id": 2, "spreads": [40]},
                       {"marker_id": 3, "spreads": [50]}, {"marker_id": 4, "spreads": [25]}],
           "placements": [
               r(1, 1, "S", 0, 60, 80), r(1, 2, "S", 80, 60, 80), r(1, 3, "M", 160, 64, 84), r(1, 4, "M", 244, 64, 84),
               r(1, 5, "L", 328, 68, 88), r(1, 6, "L", 416, 68, 88), r(1, 7, "XL", 504, 72, 92),
               r(1, 8, "XL", 596, 72, 92),
               r(2, 1, "S", 0, 60, 80), r(2, 2, "M", 80, 64, 84), r(2, 3, "L", 164, 68, 88), r(2, 4, "XL", 252, 72, 92),
               r(3, 1, "M", 0, 64, 84), r(3, 2, "L", 84, 68, 88), r(4, 1, "M", 0, 64, 84)]}
    v = run(inp, out, "one_way")
    assert v["strict_ok"], v["violations"]
    out["markers"][3]["spreads"] = [24]
    v = run(inp, out, "one_way")
    assert kinds(v) == {"order"} and "shortage" in v["violations"][0]["msg"]
    out["markers"][3]["spreads"] = [26]
    v = run(inp, out, "one_way")
    assert kinds(v) == {"order"} and "surplus" in v["violations"][0]["msg"]


# ---- crafted overlaps -----------------------------------------------------------------------------------------

def two_pieces(pa, pb, b_shift, b_angle=0, w=1500, quantity=(1, 1), a_shift=(0, 0)):
    """Piece A (id A, size S) at the origin and piece B (id B, same set) at b_shift = (tx, ty)."""
    inp = {"W": w, "order": {"S": 1}, "pieces": [
        {"id": "A", "size": "S", "quantity": quantity[0], "vertices": pa},
        {"id": "B", "size": "S", "quantity": quantity[1], "vertices": pb}]}
    out = {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": [
        pl(1, 1, "S", "A", place(pa, 0, *a_shift)), pl(1, 1, "S", "B", place(pb, b_angle, *b_shift))]}
    return inp, out


SQ = rect(100, 100)
TRI = [[0, 0], [10, 0], [5, 10]]


@pytest.mark.parametrize("dx, strict, official", [
    ("100", True, True),           # touching edges
    ("100.02", True, True),        # 0.02 mm gap
    ("99.995", False, True),       # 0.005 mm deep: only strict fails
    ("99.98", False, False),       # 0.02 mm deep
    ("99.9999999", False, True),   # 1e-7 mm deep (needs exact decimals: 7 digits)
])
def test_square_square_depth(dx, strict, official):
    inp, out = two_pieces(SQ, SQ, (dx, 0))
    v = run(inp, out)
    assert v["strict_ok"] is strict and v["official_ok"] is official, v["violations"]
    if not strict:
        assert kinds(v) == {"overlap"}
        assert v["stats"]["max_penetration_est_mm"] == pytest.approx(100 - float(dx), abs=1e-6)


def test_touching_edge_and_vertex_cases_are_valid():
    for tx, ty in ((100, 0), (100, 40), (100, 100), (100, -60), (20, 100), (-30, 100), (-50, 100), (-50, -60)):
        inp, out = two_pieces(SQ, rect(50, 60), (tx + 100, ty + 100), a_shift=(100, 100))
        v = run(inp, out)
        assert v["strict_ok"], (tx, ty, v["violations"])


def test_vertex_just_inside():
    # square 20x20 above the triangle: its bottom edge at y = Y; the triangle apex is (5, 10)
    def verdict(y):
        inp, out = two_pieces(TRI, rect(20, 20), (0, 0))
        out["placements"][0]["vertices"] = place(TRI, 0, 0, 0)
        out["placements"][1]["vertices"] = place(rect(20, 20), 0, 0, y)
        return run(inp, out)

    assert verdict("10")["strict_ok"]                  # apex touches the bottom edge
    assert verdict("10.02")["strict_ok"]               # 0.02 mm gap
    v = verdict("9.9999")                              # apex 0.1 micron inside: exact predicates still see it
    assert not v["strict_ok"] and v["official_ok"]
    v = verdict("9.995")                               # apex 0.005 inside
    assert not v["strict_ok"] and v["official_ok"]
    v = verdict("9.98")                                # apex 0.02 inside
    assert not v["strict_ok"] and not v["official_ok"]
    assert v["stats"]["max_penetration_est_mm"] == pytest.approx(0.02, abs=1e-6)


def test_crossing_edges_without_vertex_inside():
    # a plus sign: no vertex of either bar lies inside the other
    inp, out = two_pieces(rect(100, 4), rect(4, 100), (48, 0), a_shift=(0, 48))
    v = run(inp, out)
    assert kinds(v) == {"overlap"} and not v["official_ok"]


def test_coincident_pieces_and_containment():
    inp, out = two_pieces(SQ, SQ, (0, 0))
    v = run(inp, out)
    assert kinds(v) == {"overlap"} and not v["official_ok"]
    # a small piece strictly inside a big one, no boundary contact at all
    inp, out = two_pieces(SQ, rect(10, 10), (40, 40))
    v = run(inp, out)
    assert kinds(v) == {"overlap"} and v["violations"][0]["depth_mm"] == pytest.approx(50, abs=1)


def test_l_shape_notch():
    ell = [[0, 0], [100, 0], [100, 40], [40, 40], [40, 100], [0, 100]]
    inp, out = two_pieces(ell, rect(60, 60), (40, 40))       # in the notch, touching two edges and the corner vertex
    assert run(inp, out)["strict_ok"]
    inp, out = two_pieces(ell, rect(60, 60), ("39.99", "39.99"))   # pushed into the L by 0.01 mm on both axes
    v = run(inp, out)
    assert not v["strict_ok"] and kinds(v) == {"overlap"}


# ---- rigid motion ------------------------------------------------------------------------------------------------

TRAP = [[0, 0], [30, 0], [20, 10], [5, 10]]


def one_piece(verts):
    inp = {"W": 1500, "order": {"S": 1}, "pieces": [{"id": "A", "size": "S", "quantity": 1, "vertices": TRAP}]}
    out = {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": [pl(1, 1, "S", "A", verts)]}
    return inp, out


def test_rigid_ok_0_and_180():
    for ang in (0, 180):
        inp, out = one_piece(place(TRAP, ang, 100, 50))
        assert run(inp, out)["strict_ok"]


def test_rigid_mirror_90_order_and_count():
    inp, out = one_piece([[100 - x, 50 + y] for x, y in TRAP])
    v = run(inp, out)
    assert kinds(v) == {"rigid"} and "mirror" in v["violations"][0]["msg"]
    assert not v["official_ok"]
    inp, out = one_piece([[100 - y, 50 + x] for x, y in TRAP])            # rotated by 90 degrees
    v = run(inp, out)
    assert kinds(v) == {"rigid"} and "quarter-turn" in v["violations"][0]["msg"]
    q = place(TRAP, 0, 100, 50)
    inp, out = one_piece(q[1:] + q[:1])                                    # same shape, vertex order shifted
    v = run(inp, out)
    assert kinds(v) == {"rigid"} and "cyclically shifted" in v["violations"][0]["msg"]
    inp, out = one_piece(q[::-1])                                          # reversed order
    v = run(inp, out)
    assert kinds(v) == {"rigid"} and "reversed" in v["violations"][0]["msg"]
    inp, out = one_piece(q[:-1])                                           # vertex count
    assert kinds(run(inp, out)) == {"rigid"}
    inp, out = one_piece([[x + (Decimal("0.5") if i == 2 else 0), y] for i, (x, y) in enumerate(q)])
    assert not run(inp, out)["official_ok"]
    inp, out = one_piece([[x + (Decimal("0.005") if i == 2 else 0), y] for i, (x, y) in enumerate(q)])
    v = run(inp, out)                                                      # 0.005 mm distortion: within tolerance
    assert v["official_ok"] and not v["strict_ok"]


# ---- bounds, orientation modes, sets, limits --------------------------------------------------------------------

def test_bounds():
    inp, out = one_piece(place(TRAP, 0, 0, 0))
    assert run(inp, out)["strict_ok"]                       # touches x = 0 and y = 0
    inp, out = one_piece(place(TRAP, 0, 0, 1490))           # top edge exactly at y = W
    assert run(inp, out)["strict_ok"]
    inp, out = one_piece(place(TRAP, 0, 0, "1490.5"))
    v = run(inp, out)
    assert kinds(v) == {"bounds"} and not v["official_ok"]
    inp, out = one_piece(place(TRAP, 0, "-0.005", 0))
    v = run(inp, out)
    assert kinds(v) == {"bounds"} and v["official_ok"] and not v["strict_ok"]
    inp, out = one_piece(place(TRAP, 0, 0, "-0.5"))
    assert not run(inp, out)["official_ok"]


def test_modes_bundle_and_custom_angles():
    inp, out = two_pieces(SQ, rect(40, 60), (300, 200), b_angle=180)    # B at 180 degrees, A at 0
    assert run(inp, out, "free_180")["strict_ok"]
    assert kinds(run(inp, out, "bundle_one_way")) == {"orientation"}
    assert kinds(run(inp, out, "one_way")) == {"orientation"}
    assert kinds(run(inp, out, "free_180", {"S:A": 180})) == {"orientation"}
    assert run(inp, out, "free_180", {"S:B": 180})["strict_ok"]
    # same two pieces but in two different sets: bundle_one_way accepts it
    inp["order"] = {"S": 2}
    out["placements"][1]["set_id"] = 2
    out["markers"][0]["spreads"] = [1]
    v = run(inp, out, "bundle_one_way")
    assert "orientation" not in kinds(v)


def test_set_completeness_and_limits():
    inp, out = two_pieces(SQ, rect(40, 60), (100, 0), quantity=(1, 2))
    v = run(inp, out)
    assert kinds(v) == {"bundle"} and "missing" in v["violations"][0]["msg"]
    inp, out = two_pieces(SQ, rect(40, 60), (100, 0))
    out["placements"].append(pl(1, 1, "S", "B", place(rect(40, 60), 0, 140, 0)))   # one B too many
    assert kinds(run(inp, out)) == {"bundle"}
    inp, out = two_pieces(SQ, rect(40, 60), (100, 0))
    out["markers"][0]["spreads"] = [60, 40]
    inp["order"] = {"S": 100}
    assert run(inp, out)["strict_ok"]
    assert kinds(run(inp, out, max_plies=50)) == {"limit_plies"}
    assert kinds(run(inp, out, max_table_len=139.0)) == {"limit_length"}
    assert run(inp, out, max_table_len=140.0, max_plies=60, max_sets=1)["strict_ok"]
    assert kinds(run(inp, out, max_sets=0)) == {"limit_sets"}
    inp["pieces"].append({"id": "B", "size": "M", "quantity": 1, "vertices": rect(40, 60)})
    out["placements"][1]["size"] = "M"                                               # a set mixing sizes
    assert "bundle" in kinds(run(inp, out))


def test_format_errors():
    with pytest.raises(X.XFormat):
        run({"W": 1500, "order": {}}, {"markers": [], "placements": []})
    v = run(EX1_IN, dict(EX1_OUT, extra=1))
    assert "format" in kinds(v)
    bad = json.loads(json.dumps(EX1_OUT))
    bad["placements"][0]["marker_id"] = 9
    assert "format" in kinds(run(EX1_IN, bad))


def test_cli_json(tmp_path, capsys):
    (tmp_path / "in.json").write_text(json.dumps(EX1_IN))
    (tmp_path / "out.json").write_text(json.dumps(EX1_OUT))
    assert X.main([str(tmp_path / "in.json"), str(tmp_path / "out.json"), "--mode", "free_180"]) == 0
    assert json.loads(capsys.readouterr().out)["strict_ok"] is True
    assert X.main([str(tmp_path / "in.json"), str(tmp_path / "out.json"), "--mode", "one_way"]) == 1


# ---- fuzz against GEOS (oracle only) --------------------------------------------------------------------------------

def _random_star(rng, cx, cy, rmax):
    n = rng.randint(3, 8)
    angs = sorted(rng.sample(range(0, 360, 5), n))
    return [(cx + round(rng.randint(1, rmax) * math.cos(math.radians(a))),
             cy + round(rng.randint(1, rmax) * math.sin(math.radians(a)))) for a in angs]


def test_fuzz_polygons_against_geos():
    pytest.importorskip("shapely")
    from shapely.geometry import Polygon
    rng = random.Random(7)
    checked = overlaps = 0
    while checked < 1500:
        pa = _random_star(rng, rng.randint(0, 6), rng.randint(0, 6), 5)
        pb = _random_star(rng, rng.randint(0, 6), rng.randint(0, 6), 5)
        ga, gb = Polygon(pa), Polygon(pb)
        if not (ga.is_valid and gb.is_valid and ga.area > 0 and gb.area > 0):
            continue
        checked += 1
        truth = ga.relate_pattern(gb, "T********")      # interiors intersect
        for flip in (False, True):                      # CW and CCW inputs must agree
            va = list(reversed(pa)) if flip else pa
            A = X.Poly([p[0] for p in va], [p[1] for p in va], 1)
            B = X.Poly([p[0] for p in pb], [p[1] for p in pb], 1)
            assert X.pair_overlap(A, B)[0] == truth, (pa, pb, flip, truth)
        overlaps += truth
    assert 100 < overlaps < checked - 100               # both outcomes are well covered


def test_fuzz_rectangles_on_a_grid():
    pytest.importorskip("shapely")
    from shapely.geometry import box
    rng = random.Random(11)
    for _ in range(3000):
        ra = (rng.randint(0, 4), rng.randint(0, 4)); ra += (ra[0] + rng.randint(1, 3), ra[1] + rng.randint(1, 3))
        rb = (rng.randint(0, 4), rng.randint(0, 4)); rb += (rb[0] + rng.randint(1, 3), rb[1] + rng.randint(1, 3))
        P = X.Poly([ra[0], ra[2], ra[2], ra[0]], [ra[1], ra[1], ra[3], ra[3]], 1)
        Q = X.Poly([rb[0], rb[2], rb[2], rb[0]], [rb[1], rb[1], rb[3], rb[3]], 1)
        assert X.pair_overlap(P, Q)[0] == box(*ra).relate_pattern(box(*rb), "T********"), (ra, rb)


# ---- speed ------------------------------------------------------------------------------------------------------

def test_large_marker_is_fast():
    """800 pentagons on a 40 x 20 grid with 0.02 mm gaps: valid; then one pushed into a neighbour: caught."""
    pc = [[0, 0], [10, 0], [10, 7], [5, 9], [0, 7]]
    inp = {"W": 1500, "order": {"S": 1}, "pieces": [{"id": "A", "size": "S", "quantity": 800, "vertices": pc}]}
    pls = [pl(1, 1, "S", "A", place(pc, 0, Decimal("10.02") * (i % 40), Decimal("9.02") * (i // 40)))
           for i in range(800)]
    out = {"markers": [{"marker_id": 1, "spreads": [1]}], "placements": pls}
    t0 = time.perf_counter()
    v = run(inp, out)
    assert v["strict_ok"], v["violations"][:3]
    assert time.perf_counter() - t0 < 20
    pls[100]["vertices"] = place(pc, 0, "200.5", Decimal("9.02") * 2)               # 0.08 mm into the right neighbour
    v = run(inp, out)
    assert not v["strict_ok"] and kinds(v) == {"overlap"}


_V1 = Path(r"D:\.Code\ITHack-wt-finals\finals_core\results\work\bench_demo_fast")


@pytest.mark.slow
@pytest.mark.skipif(not _V1.exists(), reason="V1 artifacts not on this machine")
def test_v1_artifact_228():
    data = Path(__file__).resolve().parents[2] / "finals_data" / "228.json"
    v = X.check(X.load_json(data), X.load_json(_V1 / "228__free_180.out.json"), "free_180")
    assert v["strict_ok"] and v["metrics"]["order_efficiency_pct"] == pytest.approx(78.303, abs=0.01)


