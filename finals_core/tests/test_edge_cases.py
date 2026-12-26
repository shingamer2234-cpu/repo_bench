"""Edge-case suite for the real pipeline (owner: R2-L). Real solver, tiny budgets (3-5 s, workers 2), strict checker.

Every FEASIBLE case must come back with `best.valid` and a clean `checker.check_solution(..., strict=True)` for the
user limits AND the effective (proposed + user) limits. Every INFEASIBLE case (a piece that cannot fit in any allowed
angle) must never produce a valid layout; the explicit `status == "INFEASIBLE"` assertion arrives with round 2
(R2-A / R2-F) and is marked xfail(strict=False) until then.

Inputs are the small synthetic JSONs in tests/data_edge/ (regenerate with data_edge/make_data.py).
Run: python -m pytest finals_core/tests/test_edge_cases.py -q   (measured 88.7 s: 49 passed, 8 xfailed; the whole
module is marked slow, deselect with -m "not slow").
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from finals_core import checker
from finals_core.pipeline import solve_order
from finals_core.schema import Instance, Limits, load_instance, polygon_area, rigid_fit

pytestmark = pytest.mark.slow          # whole module: ~40 real solver runs of 3-5 s

DATA = Path(__file__).resolve().parent / "data_edge"
MODES = ("one_way", "bundle_one_way", "free_180")
ALL_MODES = pytest.mark.parametrize("mode", MODES)
XFAIL_STATUS = pytest.mark.xfail(strict=False, reason="status / INFEASIBLE classification arrives with R2-A / R2-F "
                                                      "(SolveResult.status is always 'OK' before the integration)")

_CACHE: dict[str, Any] = {}


# ---------------------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------------------

def load(name: str, *, order: dict[str, int] | None = None, W: float | None = None, drop_ids: tuple[str, ...] = (),
         extra: list[dict[str, Any]] | None = None) -> Instance:
    """Instance from data_edge/<name>.json with optional edits (order, W, pieces dropped by id, pieces added)."""
    import json
    doc = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
    if order is not None:
        doc["order"] = dict(order)
    if W is not None:
        doc["W"] = W
    doc["pieces"] = [p for p in doc["pieces"] if p["id"] not in drop_ids] + list(extra or [])
    return load_instance(doc, name)


def rect_piece(pid: str, size: str, w: float, h: float, qty: int = 1) -> dict[str, Any]:
    return {"id": pid, "size": size, "quantity": qty, "vertices": [[0, 0], [w, 0], [w, h], [0, h]]}


def solve(key: str, inst: Instance, mode: str, limits: Limits | None = None, *, custom: dict[str, int] | None = None,
          budget: float = 4.0):
    """Real pipeline, cached per `key` so an xfail test and its plain twin share one solve."""
    if key not in _CACHE:
        _CACHE[key] = solve_order(inst, mode, limits, custom_piece_angles=custom, time_budget_s=budget,
                                  options={"workers": 2})
    return _CACHE[key]


def assert_valid(inst: Instance, res, mode: str, limits: Limits | None = None, custom: dict[str, int] | None = None,
                 *, effective: bool = True):
    """Strict check of the best plan against the user limits, then (effective=True) against the effective limits
    (user + proposed) that the pipeline itself promised."""
    assert res.status == "OK", (res.status, res.status_reason)
    doc = res.best.solution.to_output_json()
    assert set(doc) == {"markers", "placements"}
    if effective:
        assert res.best.valid, res.best.check.get("violations")
    for lim in (limits or Limits(), res.effective_limits)[: 2 if effective else 1]:
        rep = checker.check_solution(inst, doc, mode, lim, custom, strict=True)
        assert rep.ok, [str(v) for v in rep.violations[:3]]
    user = limits or Limits()
    for k in ("max_plies", "max_sets", "max_table_len"):         # user values always win over proposed ones
        if getattr(user, k) is not None:
            assert getattr(res.effective_limits, k) == getattr(user, k)
    return doc


def assert_not_valid(res):
    """Infeasible input: whatever comes back must not claim a valid layout (works for best=None too)."""
    best = getattr(res, "best", None)
    assert best is None or not best.valid


def sizes_placed(doc) -> set[str]:
    return {p["size"] for p in doc["placements"]}


# ---------------------------------------------------------------------------------------------------------------
# data sanity (the inputs themselves are what the edge cases claim)
# ---------------------------------------------------------------------------------------------------------------

def test_data_files_are_clean_polygons():
    shapely_geom = pytest.importorskip("shapely.geometry")
    for f in sorted(DATA.glob("*.json")):
        inst = load_instance(f)
        for p in inst.pieces:
            poly = shapely_geom.Polygon(p.vertices)
            assert poly.is_valid and poly.exterior.is_ccw, (f.name, p.key)
            assert polygon_area(p.vertices) > 0, (f.name, p.key)


def test_data_facts():
    cm = load("concave_many")
    assert sum(1 for p in cm.pieces if len(p.vertices) >= 100) >= 2
    assert min(x for p in cm.pieces if p.id == "GEAR" for x, _ in p.vertices) < 0       # negative coordinates
    th = load("tiny_huge")
    areas = [p.area for p in th.pieces]
    assert max(areas) / min(areas) > 400
    mx = load("mirror_dx")
    sl, dx = mx.piece("S", "SL"), mx.piece("S", "SL-DX")
    assert abs(sl.area - dx.area) < 1e-6 and min(e for _, _, e in rigid_fit(sl.vertices, dx.vertices).values()) > 1.0
    assert load("w1390").W == 1390


# ---------------------------------------------------------------------------------------------------------------
# order shapes
# ---------------------------------------------------------------------------------------------------------------

@ALL_MODES
def test_single_size_order(mode):
    inst = load("basic4", order={"M": 12})
    res = solve(f"single_size/{mode}", inst, mode, budget=3)
    doc = assert_valid(inst, res, mode)
    assert sizes_placed(doc) == {"M"}


@ALL_MODES
def test_max_sets_one(mode):
    inst = load("basic4", order={"S": 3, "M": 2, "L": 2, "XL": 1})
    lim = Limits(max_sets=1)
    res = solve(f"max_sets_1/{mode}", inst, mode, lim, budget=4)
    assert_valid(inst, res, mode, lim)
    assert all(m.n_sets == 1 for m in res.best.solution.markers)


@pytest.mark.parametrize("mode", ["free_180", "bundle_one_way"])
def test_gcd_one_odd_quantities(mode):
    inst = load("basic4", order={"S": 7, "M": 11, "L": 13, "XL": 17})
    res = solve(f"gcd1/{mode}", inst, mode, budget=5)
    assert_valid(inst, res, mode)


@pytest.mark.parametrize("mode", ["one_way", "free_180"])
def test_a_size_with_quantity_one(mode):
    inst = load("basic4", order={"S": 1, "M": 10, "L": 9, "XL": 6})
    res = solve(f"qty1/{mode}", inst, mode, budget=4)
    doc = assert_valid(inst, res, mode)
    assert sum(1 for p in doc["placements"] if p["size"] == "S" and p["piece_id"] == "R1") == 1


@ALL_MODES
def test_order_of_one_product(mode):
    inst = load("basic4", order={"L": 1})
    res = solve(f"one_product/{mode}", inst, mode, budget=3)
    doc = assert_valid(inst, res, mode)
    assert sizes_placed(doc) == {"L"} and len({(p["marker_id"], p["set_id"]) for p in doc["placements"]}) == 1


@pytest.mark.parametrize("mode", ["one_way", "free_180"])
def test_size_in_pieces_but_not_in_order_is_not_cut(mode):
    inst = load("basic4", order={"S": 6, "L": 4, "M": 0})          # M listed with 0, XL missing from the order
    res = solve(f"unordered/{mode}", inst, mode, budget=4)
    doc = assert_valid(inst, res, mode)
    assert sizes_placed(doc) == {"S", "L"}


def test_unordered_size_with_an_unplaceable_piece_is_ignored():
    inst = load("tall", order={"S": 3})                            # M carries TALL_1600 (> W) but M is not ordered
    res = solve("unordered_tall", inst, "free_180", budget=3)
    doc = assert_valid(inst, res, "free_180")
    assert sizes_placed(doc) == {"S"}


# ---------------------------------------------------------------------------------------------------------------
# limits
# ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["free_180", "bundle_one_way"])
def test_max_plies_one(mode):
    inst = load("basic4", order={"S": 4, "M": 3, "L": 2, "XL": 2})
    lim = Limits(max_plies=1)
    res = solve(f"max_plies_1/{mode}", inst, mode, lim, budget=4)
    assert_valid(inst, res, mode, lim)
    assert all(h == 1 for m in res.best.solution.markers for h in m.spreads)


@pytest.mark.parametrize("mode", ["one_way", "free_180", "bundle_one_way"])
def test_max_table_len_just_above_the_longest_piece(mode):
    inst = load("long_pieces")                                       # longest piece: M bar, 1100 mm
    lim = Limits(max_table_len=1102.0)
    res = solve(f"table_above/{mode}", inst, mode, lim, budget=4)
    assert_valid(inst, res, mode, lim)
    assert max(m.length for m in res.best.solution.markers) <= 1102.0 + 1e-6


@pytest.mark.parametrize("mode,table", [("free_180", 900.0), ("one_way", 1050.0), ("bundle_one_way", 900.0)])
def test_max_table_len_shorter_than_a_piece_never_valid(mode, table):
    """900 < every bar; 1050 fits the S bar (1000) but not the M bar (1100). 0/180 never shortens a piece."""
    inst = load("long_pieces")
    res = solve(f"table_short/{mode}/{table}", inst, mode, Limits(max_table_len=table), budget=3)
    assert_not_valid(res)


@pytest.mark.parametrize("mode,table", [("free_180", 900.0), ("one_way", 1050.0), ("bundle_one_way", 900.0)])
@XFAIL_STATUS
def test_max_table_len_shorter_than_a_piece_is_infeasible(mode, table):
    inst = load("long_pieces")
    res = solve(f"table_short/{mode}/{table}", inst, mode, Limits(max_table_len=table), budget=3)
    assert res.status == "INFEASIBLE", (res.status, res.status_reason)


@pytest.mark.parametrize("mode", ["free_180", "bundle_one_way"])
def test_bundle_with_odd_set_counts(mode):
    inst = load("basic4", order={"S": 5, "M": 3, "L": 7, "XL": 9})
    lim = Limits(max_sets=3)
    res = solve(f"odd_sets/{mode}", inst, mode, lim, budget=5)
    assert_valid(inst, res, mode, lim)


# ---------------------------------------------------------------------------------------------------------------
# fabric width
# ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["free_180", "one_way"])
def test_piece_taller_than_W_never_valid(mode):
    inst = load("tall", order={"M": 3})
    res = solve(f"taller_w/{mode}", inst, mode, budget=3)
    assert_not_valid(res)


@pytest.mark.parametrize("mode", ["free_180", "one_way"])
@XFAIL_STATUS
def test_piece_taller_than_W_is_infeasible(mode):
    inst = load("tall", order={"M": 3})
    res = solve(f"taller_w/{mode}", inst, mode, budget=3)
    assert res.status == "INFEASIBLE", (res.status, res.status_reason)


def test_piece_taller_than_a_narrow_W_is_infeasible():
    """W = 1390 is read from the file: a 1450 mm tall piece fits 1500 but not 1390."""
    inst = load("w1390", order={"M": 2}, extra=[rect_piece("TALL_1450", "M", 40, 1450)])
    res = solve("taller_w1390", inst, "free_180", budget=3)
    assert_not_valid(res)


@XFAIL_STATUS
def test_piece_taller_than_a_narrow_W_status():
    inst = load("w1390", order={"M": 2}, extra=[rect_piece("TALL_1450", "M", 40, 1450)])
    res = solve("taller_w1390", inst, "free_180", budget=3)
    assert res.status == "INFEASIBLE", (res.status, res.status_reason)


@ALL_MODES
def test_piece_exactly_W_tall_is_feasible(mode):
    inst = load("tall", order={"S": 3, "M": 3}, drop_ids=("TALL_1499", "WIDE_1499", "TALL_1600"))
    res = solve(f"exact_w/{mode}", inst, mode, budget=4)
    doc = assert_valid(inst, res, mode)
    ys = [y for p in doc["placements"] if p["piece_id"] == "TALL_1500" for _, y in p["vertices"]]
    assert ys and min(ys) >= -1e-6 and max(ys) <= inst.W + 1e-6 and max(ys) - min(ys) > inst.W - 1e-3


@pytest.mark.parametrize("mode", ["free_180", "one_way"])
def test_pieces_nearly_W_wide(mode):
    inst = load("tall", order={"S": 3, "M": 3}, drop_ids=("TALL_1500", "TALL_1600"))
    res = solve(f"nearly_w/{mode}", inst, mode, budget=4)
    assert_valid(inst, res, mode, effective=False)       # the layout itself is valid with no limits


@pytest.mark.parametrize("mode", ["free_180", "one_way"])
@pytest.mark.xfail(strict=False, reason="BUG (cop.strategies.propose_limits): proposed max_table_len (500 mm) is "
                                        "shorter than the longest piece (1499 mm), so the best plan violates the "
                                        "pipeline's own effective limits and best.valid is False")
def test_proposed_max_table_len_covers_the_longest_piece(mode):
    """Repro: W 1500, order {M: 3}, pieces WIDE 1499x40 (x1) + SQ 150x100 (x2), solve_order(time_budget_s=4,
    options={'workers': 2}) -> proposed Limits(3, 3, 500.0), best length 1499 > 500, valid False."""
    inst = load("tall", order={"S": 3, "M": 3}, drop_ids=("TALL_1500", "TALL_1600"))
    res = solve(f"nearly_w/{mode}", inst, mode, budget=4)
    longest = max(max(x for x, _ in p.vertices) - min(x for x, _ in p.vertices) for p in inst.pieces)
    assert res.effective_limits.max_table_len >= longest
    assert res.best.valid, res.best.check.get("violations")


@pytest.mark.parametrize("mode", ["free_180", "one_way", "bundle_one_way"])
def test_fabric_width_1390(mode):
    inst = load("w1390")
    res = solve(f"w1390/{mode}", inst, mode, budget=4)
    doc = assert_valid(inst, res, mode)
    assert max(y for p in doc["placements"] for _, y in p["vertices"]) <= 1390.0 + 1e-6


# ---------------------------------------------------------------------------------------------------------------
# orientation
# ---------------------------------------------------------------------------------------------------------------

def test_custom_piece_angles_in_free_180_keep_fixed_pieces_fixed():
    inst = load("basic4", order={"S": 4, "M": 3, "L": 3, "XL": 2})
    custom = {"R2": 0, "R3": 180, "XL:R4": 0}                       # bare piece id, and "size:piece_id"
    res = solve("custom_angles", inst, "free_180", custom=custom, budget=5)
    doc = assert_valid(inst, res, "free_180", custom=custom)
    seen = Counter()
    for pl in doc["placements"]:
        piece = inst.piece(pl["size"], pl["piece_id"])
        fit = rigid_fit(piece.vertices, pl["vertices"])
        ang = min(fit, key=lambda a: fit[a][2])
        if pl["piece_id"] == "R2":
            assert ang == 0
        if pl["piece_id"] == "R3":
            assert ang == 180
        if pl["size"] == "XL" and pl["piece_id"] == "R4":
            assert ang == 0
        seen[pl["piece_id"]] += 1
    assert seen["R2"] and seen["R3"]


@ALL_MODES
def test_mirrored_dx_pieces_stay_distinct(mode):
    inst = load("mirror_dx")
    res = solve(f"dx/{mode}", inst, mode, budget=4)
    doc = assert_valid(inst, res, mode)
    per_set: dict[tuple[int, int], Counter] = {}
    for pl in doc["placements"]:
        per_set.setdefault((pl["marker_id"], pl["set_id"]), Counter())[pl["piece_id"]] += 1
    for cnt in per_set.values():
        assert cnt["SL"] == cnt["SL-DX"] == 1 and cnt["CF"] == cnt["CF-DX"] == 2 and cnt["R1"] == 1


# ---------------------------------------------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------------------------------------------

@ALL_MODES
def test_concave_and_many_vertex_pieces(mode):
    inst = load("concave_many")
    res = solve(f"concave/{mode}", inst, mode, budget=5)
    doc = assert_valid(inst, res, mode)
    assert max(len(p["vertices"]) for p in doc["placements"]) >= 100


@ALL_MODES
def test_tiny_pieces_next_to_huge_ones(mode):
    inst = load("tiny_huge")
    res = solve(f"tiny_huge/{mode}", inst, mode, budget=5)
    assert_valid(inst, res, mode)
