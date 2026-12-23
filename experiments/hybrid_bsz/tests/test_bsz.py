"""Automated unit & integration test suite for Hybrid-BSZ (modes B, S, Z).

Covers all 5 upgraded layers without requiring Linux-only native binaries:
  1. Orientation spec, Procrustes angle extraction, relabel_bsz, Sparrow codec
  2. Independent bsz_checker & Branch 2B validate_layout parity
  3. Branch 2B: _strip_instance, export_sparrow, Tile 180 flip, Chain allow_flip, _Group
  4. Branch 2A assembled workspace: pipeline.baseline on real BTC JSON, C2 flip lock,
     piece_fits_sheet, 300s deadline scaling, frozen SHA-256 immutability
  5. Analytic L-BFGS-B (pace_kernel): angular noise + gradient[:, 2] zero lock
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

import numpy as np
import pytest

HYBRID_BSZ_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = HYBRID_BSZ_DIR / "src"
REPO_ROOT = HYBRID_BSZ_DIR.parent.parent
FROZEN_DIR = HYBRID_BSZ_DIR.parent / "hybrid_v1" / "frozen"
BTC_SAMPLE = REPO_ROOT / "bench" / "data" / "btc" / "set_000000.json"

for _p in (HYBRID_BSZ_DIR, SRC_DIR, SRC_DIR / "vinh", FROZEN_DIR / "checker", FROZEN_DIR / "solver" / "FIT_FIX"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import assemble as bsz_assemble  # noqa: E402
import bsz_checker  # noqa: E402
import compensated_milp as cmilp  # noqa: E402
import eval_btc  # noqa: E402
import lns_multiscale as lns_ms  # noqa: E402
import orientation as ori  # noqa: E402
import orthogonal_solver as ortho  # noqa: E402
import pace_kernel  # noqa: E402
import phase2_search  # noqa: E402
import pipeline as frozen_core  # noqa: E402
import run_bsz  # noqa: E402
import validate_layout as v2b_val  # noqa: E402


# ---------------------------------------------------------------------------
# Fixtures & geometric helpers
# ---------------------------------------------------------------------------

def _l_shape():
    # CCW asymmetric L-shape (width=200, height=300)
    return [[0.0, 0.0], [200.0, 0.0], [200.0, 80.0], [80.0, 80.0], [80.0, 300.0], [0.0, 300.0]]


def _tri_shape():
    # CCW asymmetric right triangle (width=120, height=180)
    return [[0.0, 0.0], [120.0, 0.0], [0.0, 180.0]]


def _sample_problem(*, mode: str | None = None, xoay_a: float | None = None, with_circle: bool = True) -> dict:
    piece_a = {"id": "L_main", "quantity": 1, "vertices": _l_shape()}
    if xoay_a is not None:
        piece_a["XOAY"] = xoay_a
    pieces = [
        piece_a,
        {"id": "Tri_side", "quantity": 2, "vertices": _tri_shape()},
    ]
    if with_circle:
        pieces.append({"id": "Disk_btn", "quantity": 1, "radius": 30})
    prob = {"L": 2000, "W": 1000, "pieces": pieces}
    if mode is not None:
        prob["mode"] = mode
    return prob


def _place_poly(piece_id: str, vertices, angle_deg: float, dx: float, dy: float, set_id: int) -> dict:
    pts = frozen_core.transform(vertices, angle_deg, (0.0, 0.0))
    lo = pts.min(axis=0)
    shifted = pts - lo + np.array([dx, dy], dtype=float)
    return {"set_id": set_id, "piece_id": piece_id, "vertices": shifted.tolist()}


def _build_two_kit_solution(prob: dict, kit1_angles: dict[str, float], kit2_angles: dict[str, float]) -> dict:
    """Place 2 widely separated kits with explicit per-piece angles."""
    pieces = {p["id"]: p for p in prob["pieces"]}
    placements = []
    for set_id, angs, base_x in ((1, kit1_angles, 10.0), (2, kit2_angles, 1000.0)):
        placements.append(_place_poly("L_main", pieces["L_main"]["vertices"], angs["L_main"], base_x, 10.0, set_id))
        placements.append(_place_poly("Tri_side", pieces["Tri_side"]["vertices"], angs["Tri_side_1"], base_x + 420.0, 10.0, set_id))
        placements.append(_place_poly("Tri_side", pieces["Tri_side"]["vertices"], angs["Tri_side_2"], base_x + 660.0, 10.0, set_id))
        if "Disk_btn" in pieces:
            placements.append({"set_id": set_id, "piece_id": "Disk_btn", "center": [base_x + 450.0, 600.0]})
    return {"placements": placements}


class _FakeSpyrrowItem:
    def __init__(self, item_id, contour, demand, allowed_orientations):
        self.id = item_id
        self.contour = contour
        self.demand = demand
        self.allowed_orientations = allowed_orientations


class _FakeSpyrrowInstance:
    def __init__(self, name, strip_height, items):
        self.name = name
        self.strip_height = strip_height
        self.items = items


class _FakePlacedItem:
    def __init__(self, item_id, translation, rotation, reflected=False):
        self.id = item_id
        self.translation = translation
        self.rotation = rotation
        self.reflected = reflected


# ---------------------------------------------------------------------------
# 1. Orientation core, Procrustes angle, relabel_bsz, Sparrow codec
# ---------------------------------------------------------------------------

def test_parse_orientation_spec_precedence(monkeypatch):
    monkeypatch.delenv("BOLT_MODE", raising=False)
    p_none = _sample_problem()
    assert ori.parse_orientation_spec(p_none).mode == "Z"

    monkeypatch.setenv("BOLT_MODE", "B")
    assert ori.parse_orientation_spec(p_none).mode == "B"

    p_json = _sample_problem(mode="S")
    assert ori.parse_orientation_spec(p_json).mode == "S"  # JSON beats env
    assert ori.parse_orientation_spec(p_json, cli_mode="B").mode == "B"  # explicit CLI beats JSON

    p_xoay = _sample_problem(mode="S", xoay_a=90.0)
    spec = ori.parse_orientation_spec(p_xoay)
    assert spec.base_angle("L_main") == 90.0
    assert spec.rev_angle("L_main") == 270.0
    assert spec.base_angle("Tri_side") == 0.0
    assert spec.rev_angle("Tri_side") == 180.0
    assert spec.allowed_angles("Disk_btn") == [0.0]


@pytest.mark.parametrize("angle", [0.0, 37.5, 90.0, 180.0, 270.0, 359.25])
def test_fit_proper_rotation_with_angle_exact(angle):
    for verts in (_l_shape(), [[0.0, 0.0], [100.0, 0.0], [100.0, 50.0], [0.0, 50.0]]):
        orig = np.asarray(verts, dtype=float)
        sub = frozen_core.transform(orig, angle, (123.4, 567.8))
        _, res, got = ori.fit_proper_rotation_with_angle(orig, sub)
        assert res < 1e-9
        assert ori.angular_diff_deg(got, angle) < 1e-6


def test_split_kit_counts():
    assert ori.split_kit_counts(1, "B") == (1, 0)
    assert ori.split_kit_counts(4, "B") == (4, 0)
    assert ori.split_kit_counts(1, "S") == (1, 0)
    assert ori.split_kit_counts(2, "S") == (1, 1)
    assert ori.split_kit_counts(3, "S") == (2, 1)
    assert ori.split_kit_counts(4, "S") == (2, 2)


def test_relabel_bsz_groups_fwd_and_rev_kits_cleanly():
    prob = _sample_problem(mode="S", xoay_a=90.0, with_circle=True)
    pieces = {p["id"]: p for p in prob["pieces"]}
    # Interleave 1 fwd kit (L=90, Tri=0) and 1 rev kit (L=270, Tri=180) in scrambled order
    raw = [
        _place_poly("L_main", pieces["L_main"]["vertices"], 270.0, 10.0, 10.0, 0),
        _place_poly("Tri_side", pieces["Tri_side"]["vertices"], 0.0, 350.0, 10.0, 0),
        _place_poly("Tri_side", pieces["Tri_side"]["vertices"], 180.0, 550.0, 10.0, 0),
        _place_poly("L_main", pieces["L_main"]["vertices"], 90.0, 900.0, 10.0, 0),
        _place_poly("Tri_side", pieces["Tri_side"]["vertices"], 0.0, 1250.0, 10.0, 0),
        _place_poly("Tri_side", pieces["Tri_side"]["vertices"], 180.0, 1450.0, 10.0, 0),
        {"piece_id": "Disk_btn", "center": [100.0, 600.0]},
        {"piece_id": "Disk_btn", "center": [500.0, 600.0]},
    ]
    out = ori.relabel_bsz(prob, raw)
    verdict = bsz_checker.check_bsz(prob, out, mode="S")
    assert verdict["valid"], verdict["errors"]
    assert verdict["n"] == 2
    assert set(verdict["kit_directions"].values()) == {0, 1}

    # Same raw placements under Mode B should keep only the 1 forward kit!
    out_b = ori.relabel_bsz(prob, raw, spec=ori.parse_orientation_spec(prob, cli_mode="B"))
    verdict_b = bsz_checker.check_bsz(prob, out_b, mode="B")
    assert verdict_b["valid"], verdict_b["errors"]
    assert verdict_b["n"] == 1


def test_sparrow_doc_codec_cold_and_warm_roundtrip():
    prob = _sample_problem(mode="S", xoay_a=90.0, with_circle=True)
    cold_doc = {
        "name": "kit",
        "min_item_separation": 1.021,
        "strip_height": 1000.0,
        "items": [
            {"id": 0, "orientation": {"rotation": {"mode": "continuous"}}, "shape": {"type": "simple_polygon", "data": _l_shape()}, "demand": 3},
            {"id": 1, "orientation": {"rotation": {"mode": "continuous"}}, "shape": {"type": "simple_polygon", "data": _tri_shape()}, "demand": 6},
            {"id": 2, "orientation": {"rotation": {"mode": "discrete", "angles": [0.0]}}, "shape": {"type": "simple_polygon", "data": _tri_shape()}, "demand": 3},
        ],
    }
    enc_s, split_s = ori.encode_sparrow_doc_bsz(cold_doc, prob)
    assert split_s is True
    by_id = {it["id"]: it for it in enc_s["items"]}
    # k=3 -> k_fwd=2, k_rev=1
    assert by_id[0]["demand"] == 2 and by_id[0]["orientation"]["rotation"]["angles"] == [90.0]
    assert by_id[1]["demand"] == 1 and by_id[1]["orientation"]["rotation"]["angles"] == [270.0]
    assert by_id[2]["demand"] == 4 and by_id[2]["orientation"]["rotation"]["angles"] == [0.0]
    assert by_id[3]["demand"] == 2 and by_id[3]["orientation"]["rotation"]["angles"] == [180.0]
    assert by_id[4]["demand"] == 3 and by_id[4]["orientation"]["rotation"]["angles"] == [0.0]

    # Mode B: no split, locked to base_angle
    enc_b, split_b = ori.encode_sparrow_doc_bsz(cold_doc, prob, spec=ori.parse_orientation_spec(prob, cli_mode="B"))
    assert split_b is False
    assert enc_b["items"][0]["orientation"]["rotation"]["angles"] == [90.0]
    assert enc_b["items"][1]["orientation"]["rotation"]["angles"] == [0.0]

    # Warm doc in S with 1 fwd + 2 rev kits (e.g. after C2 flipped 2 blocks by 180 deg)
    warm_doc = dict(cold_doc)
    warm_doc["solution"] = {
        "strip_width": 1800.0,
        "layout": {
            "placed_items": [
                {"item_id": 0, "transformation": {"rotation": 90.0, "translation": [10.0, 10.0]}},
                {"item_id": 0, "transformation": {"rotation": 270.0, "translation": [300.0, 10.0]}},
                {"item_id": 0, "transformation": {"rotation": 270.0, "translation": [600.0, 10.0]}},
                {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [10.0, 400.0]}},
                {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [200.0, 400.0]}},
                {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [400.0, 400.0]}},
                {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [600.0, 400.0]}},
                {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [800.0, 400.0]}},
                {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [1000.0, 400.0]}},
                {"item_id": 2, "transformation": {"rotation": 0.0, "translation": [100.0, 800.0]}},
                {"item_id": 2, "transformation": {"rotation": 0.0, "translation": [200.0, 800.0]}},
                {"item_id": 2, "transformation": {"rotation": 0.0, "translation": [300.0, 800.0]}},
            ]
        },
    }
    enc_w, split_w = ori.encode_sparrow_doc_bsz(warm_doc, prob)
    assert split_w is True
    w_by_id = {it["id"]: it["demand"] for it in enc_w["items"]}
    assert w_by_id == {0: 1, 1: 2, 2: 2, 3: 4, 4: 3}

    dec = ori.decode_sparrow_result_bsz(enc_w, prob, split_w)
    assert [it["id"] for it in dec["items"]] == [0, 1, 2]
    assert [it["demand"] for it in dec["items"]] == [3, 6, 3]
    assert sorted(pi["item_id"] for pi in dec["solution"]["layout"]["placed_items"]) == [0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2]


# ---------------------------------------------------------------------------
# 2. bsz_checker & Branch 2B validate_layout parity across B / S / Z
# ---------------------------------------------------------------------------

def test_checkers_bsz_matrix_parity():
    prob = _sample_problem()

    # Case 1: Both kits all 0 deg -> valid in B, S, Z
    sol_all0 = _build_two_kit_solution(
        prob,
        {"L_main": 0.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
        {"L_main": 0.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
    )
    for mode in ("B", "S", "Z"):
        assert bsz_checker.check_bsz(prob, sol_all0, mode=mode)["valid"] is True
        assert v2b_val.validate_layout(prob, sol_all0, mode=mode)["valid"] is True

    # Case 2: Kit 1 at 0 deg, Kit 2 at 180 deg -> FAIL B, PASS S, PASS Z
    sol_alt = _build_two_kit_solution(
        prob,
        {"L_main": 0.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
        {"L_main": 180.0, "Tri_side_1": 180.0, "Tri_side_2": 180.0},
    )
    v_b = bsz_checker.check_bsz(prob, sol_alt, mode="B")
    assert v_b["valid"] is False and any(e["code"] == "ORIENTATION_B" for e in v_b["errors"])
    assert v2b_val.validate_layout(prob, sol_alt, mode="B")["valid"] is False

    v_s = bsz_checker.check_bsz(prob, sol_alt, mode="S")
    assert v_s["valid"] is True and v_s["n"] == 2 and v_s["kit_directions"] == {"1": 0, "2": 1}
    assert v2b_val.validate_layout(prob, sol_alt, mode="S")["valid"] is True
    assert bsz_checker.check_bsz(prob, sol_alt, mode="Z")["valid"] is True

    # Case 3: Kit 1 mixes 0 deg and 180 deg inside same set_id -> FAIL B, FAIL S, PASS Z
    sol_mixed = _build_two_kit_solution(
        prob,
        {"L_main": 0.0, "Tri_side_1": 180.0, "Tri_side_2": 0.0},
        {"L_main": 180.0, "Tri_side_1": 180.0, "Tri_side_2": 180.0},
    )
    v_ms = bsz_checker.check_bsz(prob, sol_mixed, mode="S")
    assert v_ms["valid"] is False and any(e["code"] == "ORIENTATION_S_KIT_MIXED" for e in v_ms["errors"])
    assert v2b_val.validate_layout(prob, sol_mixed, mode="S")["valid"] is False
    assert bsz_checker.check_bsz(prob, sol_mixed, mode="Z")["valid"] is True
    assert v2b_val.validate_layout(prob, sol_mixed, mode="Z")["valid"] is True

    # Case 4: Arbitrary 45 deg angle -> FAIL B, FAIL S, PASS Z
    sol_45 = _build_two_kit_solution(
        prob,
        {"L_main": 45.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
        {"L_main": 0.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
    )
    assert bsz_checker.check_bsz(prob, sol_45, mode="B")["valid"] is False
    assert bsz_checker.check_bsz(prob, sol_45, mode="S")["valid"] is False
    assert v2b_val.validate_layout(prob, sol_45, mode="S")["valid"] is False
    assert bsz_checker.check_bsz(prob, sol_45, mode="Z")["valid"] is True


def test_checkers_per_piece_xoay():
    prob = _sample_problem(xoay_a=90.0)
    # Forward kit: L_main at 90, Tri_side at 0. Reversed kit: L_main at 270, Tri_side at 180.
    sol_ok_s = _build_two_kit_solution(
        prob,
        {"L_main": 90.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
        {"L_main": 270.0, "Tri_side_1": 180.0, "Tri_side_2": 180.0},
    )
    assert bsz_checker.check_bsz(prob, sol_ok_s, mode="S")["valid"] is True
    assert v2b_val.validate_layout(prob, sol_ok_s, mode="S")["valid"] is True
    assert bsz_checker.check_bsz(prob, sol_ok_s, mode="B")["valid"] is False

    # Wrong XOAY (L_main at 0 instead of 90) fails both B and S
    sol_bad = _build_two_kit_solution(
        prob,
        {"L_main": 0.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
        {"L_main": 90.0, "Tri_side_1": 0.0, "Tri_side_2": 0.0},
    )
    assert bsz_checker.check_bsz(prob, sol_bad, mode="B")["valid"] is False
    assert bsz_checker.check_bsz(prob, sol_bad, mode="S")["valid"] is False


# ---------------------------------------------------------------------------
# 3. Branch 2B: sparrow_layout & tile_layout (mocked spyrrow)
# ---------------------------------------------------------------------------

def test_branch_2b_strip_export_tile_chain_and_group(monkeypatch):
    with tempfile.TemporaryDirectory(prefix="bsz_2b_") as tmpdir:
        assembled = bsz_assemble.assemble(Path(tmpdir) / "tree", verify_frozen=True)
        _run_branch_2b_checks(assembled, monkeypatch)


def _run_branch_2b_checks(assembled: Path, monkeypatch):
    vinh_dir = str(assembled / "vinh")
    root_dir = str(assembled)
    monkeypatch.syspath_prepend(vinh_dir)
    monkeypatch.syspath_prepend(root_dir)

    # Clear cached algorithms modules if any
    for mod_name in list(sys.modules):
        if mod_name == "algorithms" or mod_name.startswith("algorithms."):
            del sys.modules[mod_name]

    import algorithms.sparrow_layout as sl  # type: ignore
    import algorithms.tile_layout as tl  # type: ignore

    fake_spyrrow = SimpleNamespace(Item=_FakeSpyrrowItem, StripPackingInstance=_FakeSpyrrowInstance)
    monkeypatch.setattr(sl, "spyrrow", fake_spyrrow)
    monkeypatch.setattr(tl, "spyrrow", fake_spyrrow)

    prob = _sample_problem(mode="S", xoay_a=90.0, with_circle=True)
    _, width, pieces = v2b_val.read_problem(prob)
    spec_s = ori.parse_orientation_spec(prob, cli_mode="S")
    spec_b = ori.parse_orientation_spec(prob, cli_mode="B")

    # 3a. _strip_instance for B & S
    inst_b = sl._strip_instance(pieces, 3, width, {}, spec=spec_b)
    b_map = {it.id: (it.demand, it.allowed_orientations) for it in inst_b.items}
    assert b_map == {"L_main": (3, [90.0]), "Tri_side": (6, [0.0]), "Disk_btn": (3, [0])}

    inst_s = sl._strip_instance(pieces, 3, width, {}, spec=spec_s)
    s_map = {it.id: (it.demand, it.allowed_orientations) for it in inst_s.items}
    assert s_map == {
        "L_main__fwd": (2, [90.0]),
        "L_main__rev": (1, [270.0]),
        "Tri_side__fwd": (4, [0.0]),
        "Tri_side__rev": (2, [180.0]),
        "Disk_btn": (3, [0]),
    }

    # 3b. export_sparrow + Tile 180 flip swaps __fwd <-> __rev
    placed_1kit_s = [
        _FakePlacedItem("L_main__fwd", (400.0, 50.0), 90.0),
        _FakePlacedItem("Tri_side__fwd", (500.0, 50.0), 0.0),
        _FakePlacedItem("Tri_side__fwd", (500.0, 300.0), 0.0),
        _FakePlacedItem("Disk_btn", (100.0, 600.0), 0.0),
    ]
    layout_1 = sl.export_sparrow(placed_1kit_s, pieces, spec=spec_s)
    assert layout_1 is not None
    assert all("__" not in pl["piece_id"] for pl in layout_1["placements"])
    assert v2b_val.validate_layout(prob, layout_1, mode="S")["valid"] is True

    extent = max(sl.right_edge(pl, pieces) for pl in layout_1["placements"])
    tile = tl.Tile(1, extent, layout_1, pieces, width, placed_1kit_s)
    assert [p[0] for p in tile.placed[0]] == ["L_main__fwd", "Tri_side__fwd", "Tri_side__fwd", "Disk_btn"]
    assert [p[0] for p in tile.placed[1]] == ["L_main__rev", "Tri_side__rev", "Tri_side__rev", "Disk_btn"]
    assert tile.placed[1][0][1] == 270.0  # 90 + 180
    assert tile.placed[1][1][1] == 180.0  # 0 + 180
    assert tile.placed[1][3][1] == 0.0    # circle stays 0

    # 3c. Chain(allow_flip=False) forbids 180 flip; allow_flip=True allows it for interlocking L-shape
    prob_l = {"L": 1000, "W": 400, "pieces": [{"id": "L", "quantity": 1, "vertices": _l_shape()}]}
    _, w_l, pcs_l = v2b_val.read_problem(prob_l)
    placed_l = [_FakePlacedItem("L", (0.0, 0.0), 0.0)]
    lay_l = sl.export_sparrow(placed_l, pcs_l)
    ext_l = max(sl.right_edge(pl, pcs_l) for pl in lay_l["placements"])
    tile_l = tl.Tile(1, ext_l, lay_l, pcs_l, w_l, placed_l)

    len_no_flip, _, vars_no_flip = tl.Chain(allow_flip=False).build([tile_l, tile_l])
    len_flip, _, vars_flip = tl.Chain(allow_flip=True).build([tile_l, tile_l])
    assert vars_no_flip == [0, 0]
    assert vars_flip == [0, 1]
    assert len_flip < len_no_flip - 50.0  # interlocking L-shapes saves > 100 mm!

    # 3d. _Group builds exact (k_fwd=1, k_rev=1) StripPackingInstance in S mode (never None!)
    grp = tl._Group(prob, pieces, [tile, tile], [0.0, extent + 2.0], [0, 1], spec=spec_s)
    sq_inst = grp._build_squeeze_instance(margin=1.02)
    sq_map = {it.id: (it.demand, it.allowed_orientations) for it in sq_inst.items}
    assert sq_map == {
        "L_main__fwd": (1, [90.0]),
        "L_main__rev": (1, [270.0]),
        "Tri_side__fwd": (2, [0.0]),
        "Tri_side__rev": (2, [180.0]),
        "Disk_btn": (2, [0]),
    }

    # Mode B _Group locks to [base_angle]
    grp_b = tl._Group(prob, pieces, [tile, tile], [0.0, extent + 2.0], [0, 0], spec=spec_b)
    sq_inst_b = grp_b._build_squeeze_instance(margin=1.02)
    sq_map_b = {it.id: (it.demand, it.allowed_orientations) for it in sq_inst_b.items}
    assert sq_map_b == {"L_main": (2, [90.0]), "Tri_side": (4, [0.0]), "Disk_btn": (2, [0])}


# ---------------------------------------------------------------------------
# 4. Branch 2A assembled workspace + real BTC JSON + frozen immutability
# ---------------------------------------------------------------------------

def test_frozen_integrity_and_run_bsz_verify_only():
    res = run_bsz.verify_all()
    assert res["status"] == "OK"
    assert res["frozen_verified"] is True
    assert res["frozen_files"] == 81
    assert res["assembled_compiled"] == 18
    assert run_bsz.resolve_profile("auto", 300.0) == "300s"
    assert run_bsz.resolve_profile("auto", 120.0) == "120s"


def test_branch_2a_assembled_hooks_and_real_btc_baseline():
    with tempfile.TemporaryDirectory(prefix="bsz_2a_") as tmpdir:
        assembled = bsz_assemble.assemble(Path(tmpdir) / "tree2a", verify_frozen=True)
        _run_branch_2a_checks(assembled)


def _run_branch_2a_checks(assembled: Path):

    def _load(name: str, file_path: Path):
        spec = importlib.util.spec_from_file_location(name, str(file_path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    # Isolate sys.path cleanly for assembled modules
    old_path = list(sys.path)
    try:
        sys.path[:0] = [
            str(assembled),
            str(assembled / "checker"),
            str(assembled / "solver"),
            str(assembled / "solver" / "FIT_FIX"),
            str(assembled / "solver" / "parity_i1"),
        ]
        # Remove any stale module entries so assembled ones bind together
        for key in ("pipeline", "sparrow_warm", "sparrow_tile", "sblocks", "parity", "parity_i1", "orientation", "bsz_checker"):
            sys.modules.pop(key, None)

        pipe = _load("pipeline", assembled / "solver" / "FIT_FIX" / "pipeline.py")
        sys.modules["pipeline"] = pipe
        parity_mod = _load("parity", assembled / "solver" / "parity_i1" / "parity.py")
        sys.modules["parity"] = parity_mod
        pi1_mod = _load("parity_i1", assembled / "solver" / "parity_i1" / "parity_i1.py")

        # 4a. Real BTC JSON safe_baseline passes independent bsz_checker + 1.0001mm margin in B, S, and Z
        btc_data = json.loads(BTC_SAMPLE.read_text(encoding="utf-8-sig"))
        for mode in ("B", "S", "Z"):
            inst_m = dict(btc_data, mode=mode)
            out, v_sb, aud_sb = parity_mod.safe_baseline(inst_m)
            assert v_sb["valid"] is True and aud_sb["margin_ok"] is True
            ok, verdict, audit = bsz_checker.check_bsz_with_margin(inst_m, out, mode=mode)
            assert ok is True, f"BTC safe_baseline failed in mode {mode}: {verdict.get('errors')} {audit}"
            assert verdict["n"] >= 1
            assert audit["margin_ok"] is True

        # 4b. C2 optimize_order_and_orient respects allow_flip=False in both DP (M<=12) and Greedy (M>12)
        prof_l0 = np.array([0.0, 0.0, 120.0, 120.0])
        prof_r0 = np.array([200.0, 200.0, 80.0, 80.0])
        prof_l1 = 200.0 - prof_r0[::-1]
        prof_r1 = 200.0 - prof_l0[::-1]
        variants = [{"k": 1, "length": 200.0, "blocks": (None, None), "left": (prof_l0, prof_l1), "right": (prof_r0, prof_r1)}]

        for total_m in (4, 15):
            seq_no_flip = parity_mod.optimize_order_and_orient([total_m], variants, allow_flip=False)
            assert all(o == 0 for _, o in seq_no_flip)
            seq_flip = parity_mod.optimize_order_and_orient([total_m], variants, allow_flip=True)
            assert any(o == 1 for _, o in seq_flip)

        # 4c. piece_fits_sheet / all_pieces_fit_sheet enforces B/S angle restriction
        tall_piece = {"id": "Tall", "quantity": 1, "vertices": [[0.0, 0.0], [100.0, 0.0], [100.0, 2000.0], [0.0, 2000.0]]}
        tall_inst = {"L": 6000, "W": 1500, "pieces": [tall_piece]}
        assert pi1_mod.all_pieces_fit_sheet(dict(tall_inst, mode="B")) == (False, ["Tall"])
        assert pi1_mod.all_pieces_fit_sheet(dict(tall_inst, mode="S")) == (False, ["Tall"])
        assert pi1_mod.all_pieces_fit_sheet(dict(tall_inst, mode="Z")) == (True, [])

        # 4d. compute_deadlines scales for 300s while keeping 120s identical
        ib120, hd120, wd120, _ = pi1_mod.compute_deadlines(0.0, 120.0, use_i1c=True)
        assert (ib120, hd120, wd120) == (107.0, 107.0, 103.0)
        ib300, hd300, wd300, c1_300 = pi1_mod.compute_deadlines(0.0, 300.0, use_i1c=True)
        assert ib300 == 287.0 and hd300 == 287.0 and wd300 == 283.0 and c1_300 > 120.0
    finally:
        sys.path[:] = old_path


# ---------------------------------------------------------------------------
# 5. Analytic L-BFGS-B (pace_kernel.py): zero angular drift under B & S
# ---------------------------------------------------------------------------

def test_pace_kernel_locks_rotation_in_b_and_s():
    prob = _sample_problem(mode="S", xoay_a=90.0, with_circle=False)
    placed = [
        {"item_id": 0, "transformation": {"rotation": 90.0, "translation": [50.0, 50.0]}},
        {"item_id": 0, "transformation": {"rotation": 270.0, "translation": [450.0, 50.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [900.0, 50.0]}},
        {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [1200.0, 50.0]}},
    ]

    # Synthetic convex kernel with huge artificial angular gradient (+50.0) that tries to rotate pieces!
    def mock_kernel(offsets, vertices, radii, shifted, L_pad, W_pad, weight):
        target_xy = np.array([[200.0, 300.0], [600.0, 300.0], [1000.0, 300.0], [1400.0, 300.0]])
        diff_xy = shifted[:, :2] - target_xy
        val = float(0.5 * np.sum(diff_xy**2) + 50.0 * np.sum((shifted[:, 2] - 10.0) ** 2))
        grad = np.zeros_like(shifted)
        grad[:, :2] = diff_xy
        grad[:, 2] = 100.0 * (shifted[:, 2] - 10.0)
        return val, grad

    deadline = 1e12
    # Mode S: lock_rotation=True -> angles must stay bit-for-bit identical, translations move!
    out_s, diag_s = pace_kernel.optimize(
        prob, placed, target=2, deadline=deadline, seed=42,
        shape_polygon=frozen_core.shape_polygon, kernel_eval_fn=mock_kernel,
    )
    assert out_s is not None
    assert diag_s["lock_rotation"] is True
    assert diag_s["rotations"] == 0
    for orig_item, new_item in zip(placed, out_s):
        assert new_item["transformation"]["rotation"] == orig_item["transformation"]["rotation"]
    # Verify translations actually moved
    assert not np.allclose(placed[0]["transformation"]["translation"], out_s[0]["transformation"]["translation"])

    # Mode B: lock_rotation=True as well
    out_b, diag_b = pace_kernel.optimize(
        dict(prob, mode="B"), placed, target=2, deadline=deadline, seed=42,
        shape_polygon=frozen_core.shape_polygon, kernel_eval_fn=mock_kernel,
    )
    assert out_b is not None and diag_b["lock_rotation"] is True and diag_b["rotations"] == 0

    # Mode Z: lock_rotation=False -> angles actively move toward optimum
    out_z, diag_z = pace_kernel.optimize(
        dict(prob, mode="Z"), placed, target=2, deadline=deadline, seed=42,
        shape_polygon=frozen_core.shape_polygon, kernel_eval_fn=mock_kernel,
    )
    assert out_z is not None and diag_z["lock_rotation"] is False and diag_z["rotations"] > 0

    # 300s profile tightens clearance and increases arc resolution + Homotopy schedule
    assert pace_kernel.resolve_padding_params(profile="120s") == (1.03, 4)
    assert pace_kernel.resolve_padding_params(profile="300s") == (1.005, 8)
    assert pace_kernel.build_homotopy_schedule(6020.0, 6000.0) == [6000.0]
    sched = pace_kernel.build_homotopy_schedule(6180.0, 6000.0)
    assert len(sched) >= 5 and sched[-1] == 6000.0 and all(a > b for a, b in zip(sched, sched[1:]))


# ---------------------------------------------------------------------------
# 6. 300s Phase 2 handoff, strategy selector & BTC-1000 stratified evaluator
# ---------------------------------------------------------------------------

def test_phase2_candidate_selection_and_strategy_plan():
    prob = _sample_problem(mode="Z", with_circle=True)
    # 1 kit has item_id 0 (x1), 1 (x2), 2 (x1) -> 2 kits have 0 (x2), 1 (x4), 2 (x2)
    valid_2kit = [
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [0.0, 0.0]}},
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [100.0, 0.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [200.0, 0.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [300.0, 0.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [400.0, 0.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [500.0, 0.0]}},
        {"item_id": 2, "transformation": {"rotation": 0.0, "translation": [600.0, 0.0]}},
        {"item_id": 2, "transformation": {"rotation": 0.0, "translation": [700.0, 0.0]}},
    ]
    cands = [
        {"target": 2, "length": 6120.0, "items": valid_2kit, "source": "2A_blocks"},
        {"target": 2, "length": 6040.0, "items": valid_2kit, "source": "2B_tile"},
        {"target": 2, "length": 5990.0, "items": valid_2kit[:-1], "source": "corrupt_count"},
    ]
    picked = phase2_search.select_best_n1_candidate(cands, target_n=2, data=prob)
    assert picked is not None and picked["source"] == "2B_tile" and picked["length"] == 6040.0

    # Wave 2 3-weapon plan: 2% excess -> L-BFGS-B + Rust Fixed-Box + Compensated MILP enabled
    plan_close = phase2_search.decide_phase2_plan(target_n=12, npk=25, warm_length=6120.0, L=6000.0, remaining_s=50.0, milp_eligible=True)
    assert plan_close["run_lbfgs_basin_hopping"] is True
    assert plan_close["run_rust_fixed_box"] is True
    assert plan_close["run_compensated_milp"] is True

    # 6% excess -> L-BFGS-B skipped (>4.5%), Rust Fixed-Box (<=7.5%) and MILP enabled
    plan_far = phase2_search.decide_phase2_plan(target_n=30, npk=22, warm_length=6360.0, L=6000.0, remaining_s=50.0, milp_eligible=True)
    assert plan_far["run_lbfgs_basin_hopping"] is False
    assert plan_far["run_rust_fixed_box"] is True
    assert plan_far["run_compensated_milp"] is True


def test_eval_btc_stratified_splits_and_paired_report():
    index = eval_btc.load_full_index()
    btc_only = [m for m in index.values() if m["domain"] == "BTC"]
    assert len(btc_only) == 1000
    full_mean = float(np.mean([m["base_util"] for m in btc_only]))

    # README Section 6: Dev-130 (50 n<=15 + 50 n>15 + 30 NestBench) & strictly disjoint Holdout-100
    dev130 = eval_btc.build_stratified_split(index, "dev130")
    holdout100 = eval_btc.build_stratified_split(index, "holdout100")
    assert len(dev130) == 130 and len(set(dev130)) == 130
    assert len(holdout100) == 100 and len(set(holdout100)) == 100
    assert set(dev130).isdisjoint(set(holdout100))

    from collections import Counter as _Counter

    dev_groups = _Counter(index[c]["group"] for c in dev130)
    assert dev_groups == {"BTC_n<=15": 50, "BTC_n>15": 50, "NestBench": 30}
    assert abs(float(np.mean([index[c]["base_util"] for c in holdout100])) - full_mean) < 0.20

    # Interleaved shards partition dev130 cleanly with no overlap
    sharded = [cid for s in range(1, 14) for cid in eval_btc.slice_shard(dev130, f"{s}/13")]
    assert sorted(sharded) == sorted(dev130)

    # Paired report + automated Section 6 Acceptance Gate on Dev-130
    with tempfile.TemporaryDirectory(prefix="bsz_eval_") as tmpdir:
        rows_file = Path(tmpdir) / "rows.jsonl"
        lines = []
        for idx_i, cid in enumerate(dev130):
            b = index[cid]
            gain = 1 if idx_i % 2 == 0 else 0
            lines.append(
                json.dumps(
                    {
                        "case_id": cid,
                        "valid": True,
                        "margin_ok": True,
                        "n": b["base_n"] + gain,
                        "utilization_pct": b["base_util"] + gain * b["dk"],
                        "winner": "phase2_cold_whole_0" if gain else "2B_tile",
                        "phase2_gain": gain,
                        "elapsed_s": 285.0,
                        "min_gap_lb_mm": 1.0042,
                    }
                )
            )
        rows_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        summary, md = eval_btc.generate_report([rows_file], index, budget_s=300.0)
        assert summary["cases"] == 130
        assert summary["valid"] == 130
        assert summary["acceptance_gate"]["pass"] is True
        assert summary["delta_n"] == 65
        assert len(summary["groups"]) == 3
        assert "Section 6 Acceptance Gate" in md


# ---------------------------------------------------------------------------
# 7. Mũi 3: Multi-Scale Large/Small Decomposition & Sliding-Window LNS
# ---------------------------------------------------------------------------

def test_multiscale_decomposition_and_distance_transform_insertion():
    # High area ratio (> 20x): big 400x400 bodice (160,000 mm^2) + tiny 30x30 tab (900 mm^2, qty=2)
    ms_prob = {
        "L": 1500,
        "W": 600,
        "mode": "S",
        "pieces": [
            {"id": "Big", "quantity": 1, "vertices": [[0.0, 0.0], [400.0, 0.0], [400.0, 400.0], [0.0, 400.0]]},
            {"id": "Tiny", "quantity": 2, "vertices": [[0.0, 0.0], [30.0, 0.0], [30.0, 30.0], [0.0, 30.0]]},
        ],
    }
    split = lns_ms.select_multiscale_split(ms_prob)
    assert split is not None
    assert split["large_indices"] == [0]
    assert split["small_indices"] == [1]
    assert split["area_ratio"] > 100.0

    # Place 2 large kits (1 fwd @ 0 deg, 1 rev @ 180 deg) with plenty of pockets around them
    large_items = [
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [10.0, 10.0]}},
        {"item_id": 0, "transformation": {"rotation": 180.0, "translation": [900.0, 410.0]}},
    ]
    combined, info = lns_ms.insert_small_pieces_distance_transform(
        ms_prob, large_items, split["small_indices"], target_n=2, core=frozen_core, grid_mm=5.0, min_gap=1.002
    )
    assert combined is not None
    assert info["inserted"] == 4 and info["required"] == 4
    # Relabel & verify full S-mode validity + >= 1.0001 mm margin via independent bsz_checker!
    raw_placed = []
    for it in combined:
        p = ms_prob["pieces"][it["item_id"]]
        tr = it["transformation"]
        raw_placed.append(
            {
                "piece_id": p["id"],
                "vertices": frozen_core.transform(p["vertices"], tr["rotation"], tr["translation"]).tolist(),
            }
        )
    out = ori.relabel_bsz(ms_prob, raw_placed)
    ok, verdict, audit = bsz_checker.check_bsz_with_margin(ms_prob, out, mode="S")
    assert ok is True, f"Multi-scale output failed BSZ checker: {verdict.get('errors')} {audit}"
    assert verdict["n"] == 2 and set(verdict["kit_directions"].values()) == {0, 1}


def test_sliding_window_lns_partition_and_window_doc():
    prob = _sample_problem(mode="S", xoay_a=90.0, with_circle=False)
    items = [
        {"item_id": 0, "transformation": {"rotation": 90.0, "translation": [200.0, 10.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [600.0, 10.0]}},
        {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [750.0, 10.0]}},
        {"item_id": 0, "transformation": {"rotation": 270.0, "translation": [1500.0, 400.0]}},
    ]
    left_f, win_f, right_f = lns_ms.partition_sliding_window(prob, items, 450.0, 1000.0, frozen_core)
    assert len(left_f) == 1 and len(win_f) == 2 and len(right_f) == 1

    win_doc, local_to_phys = lns_ms.build_window_sparrow_doc(prob, win_f, sep=1.005, core=frozen_core)
    # In S mode, 1 Tri at 0 deg and 1 Tri at 180 deg become 2 locked items preserving exact directions!
    assert len(win_doc["items"]) == 2
    angles = sorted(it["orientation"]["rotation"]["angles"][0] for it in win_doc["items"])
    assert angles == [0.0, 180.0]
    assert set(local_to_phys.values()) == {1}


def test_audit_fixes_time_guard_adaptive_phase1_and_v1_300s_baseline():
    # Wave 4: Strict 12s time-guard reserve on 300s + ~255s full-power 2B+ + ~33s fast Rust Phase 2
    use_p2_s, p1_s, res_s = run_bsz.choose_phase1_budget(300.0, est_pieces_n1=350, profile="300s", arm="H")
    assert use_p2_s is True and p1_s == 254.88 and res_s == 12.0

    use_p2_l, p1_l, res_l = run_bsz.choose_phase1_budget(300.0, est_pieces_n1=650, profile="300s", arm="H")
    assert use_p2_l is True and p1_l == 254.88 and res_l == 12.0

    use_p2_120, p1_120, res_120 = run_bsz.choose_phase1_budget(120.0, est_pieces_n1=350, profile="120s", arm="H")
    assert use_p2_120 is False and p1_120 == 110.0 and res_120 == 10.0

    # True V1 300s baseline (19,379 kits, 83.6138%) is loaded by default for 300s eval
    idx300 = eval_btc.load_guard1000_index(baseline_ref="v1_300s")
    assert sum(m["base_n"] for m in idx300.values()) == 19379
    assert abs(float(np.mean([m["base_util"] for m in idx300.values()])) - 83.6138) < 0.005

    idx120 = eval_btc.load_guard1000_index(baseline_ref="guard1000")
    assert sum(m["base_n"] for m in idx120.values()) == 19236
    assert abs(float(np.mean([m["base_util"] for m in idx120.values()])) - 83.0177) < 0.005

    # Rotational micro_jitter guard present in assembled parity_i1.py
    with tempfile.TemporaryDirectory(prefix="bsz_jit_") as tmpdir:
        assembled = bsz_assemble.assemble(Path(tmpdir) / "tree", verify_frozen=False)
        pi1_txt = (assembled / "solver" / "parity_i1" / "parity_i1.py").read_text(encoding="utf-8")
        assert '_bsz_parse_spec(data).mode == "Z"' in pi1_txt
        assert '_bsz_spec.mode == "Z" and src not in' in pi1_txt


def test_compensated_milp_and_pairwise_interlocking():
    # 1. Pairwise interlocking on concave L-shape saves ~29.75% bbox area (exact geometric optimum)!
    pair = cmilp.find_best_interlocking_pair(_l_shape(), frozen_core, sep=1.015, base_angles=[0.0])
    assert pair is not None
    assert pair["savings_ratio"] > 0.29
    items2 = cmilp.build_pair_tile_items(0, pair)
    assert len(items2) == 2 and items2[0]["transformation"]["rotation"] == 0.0 and items2[1]["transformation"]["rotation"] == 180.0

    # 2. Exact MILP selects compensated (O_plus + O_minus) when strictly shorter than 2 * O_base!
    # Kit = [1 A, 2 B]. Target = 6 kits -> [6 A, 12 B].
    # Tile 0 (base, 2 kits): [2, 4], len=1000
    # Tile 1 (plus):         [3, 4], len=1080  (3rd A interlocks tightly!)
    # Tile 2 (minus):        [1, 4], len=840   (total plus+minus = 1920 < 2000!)
    vecs = [[2, 4], [3, 4], [1, 4]]
    lens = [1000.0, 1080.0, 840.0]
    counts, obj = cmilp.solve_compensated_milp(vecs, lens, [6, 12], sep=1.0, min_compensated_tiles=2, compensated_indices=[1, 2])
    assert counts is not None
    assert counts[1] == counts[2] and counts[1] >= 1
    assert sum(counts[t] * vecs[t][0] for t in range(3)) == 6
    assert sum(counts[t] * vecs[t][1] for t in range(3)) == 12
    assert obj < 3 * (1000.0 + 1.0) - 50.0  # strictly shorter than 3 base tiles!

    # 3. Compensation spec respects S-mode even delta=2 vs Z/B delta=1
    prob_z = _sample_problem(mode="Z", with_circle=True)
    comp_z = cmilp.select_compensation_spec(prob_z)
    assert comp_z is not None and comp_z["delta"] == 1 and comp_z["big_id"] == "L_main"

    prob_s = _sample_problem(mode="S", with_circle=True)
    comp_s = cmilp.select_compensation_spec(prob_s)
    assert comp_s is not None and comp_s["delta"] == 2 and comp_s["minus_vec"][comp_s["big_idx"]] >= 1


def test_wave3_2b_edge_angles_exact_dp_and_top_k_pool(monkeypatch):
    with tempfile.TemporaryDirectory(prefix="bsz_w3_2b_") as tmpdir:
        assembled = bsz_assemble.assemble(Path(tmpdir) / "tree", verify_frozen=False)
        monkeypatch.syspath_prepend(str(assembled / "vinh"))
        monkeypatch.syspath_prepend(str(assembled))
        for mod_name in list(sys.modules):
            if mod_name == "algorithms" or mod_name.startswith("algorithms."):
                del sys.modules[mod_name]
        from algorithms import sparrow_layout as sl
        from algorithms import tile_layout as tl

        # 1. edge_aligned_orientations adds slanted edge angles for tapered garments
        tapered_prob = {
            "L": 6000,
            "W": 1500,
            "pieces": [
                {"id": "Taper", "quantity": 1, "vertices": [[0.0, 0.0], [500.0, 40.0], [480.0, 180.0], [0.0, 150.0]]}
            ],
        }
        _, _, pieces = v2b_val.read_problem(tapered_prob)
        base_ang = sl.aligned_orientations(pieces)["Taper"]
        edge_ang = sl.edge_aligned_orientations(pieces)["Taper"]
        assert len(edge_ang) > len(base_ang)

        # 2. Chain.build tries variant=1 on FIRST tile when allow_flip=True (fixes G3 hardcode!)
        class _FakeTile:
            def __init__(self, extent, tag):
                self.sets = 1
                self.extent = extent
                self.tag = tag

        tA = _FakeTile(100.0, "A")
        tB = _FakeTile(100.0, "B")
        ch_flip = tl.Chain(allow_flip=True)
        # Make (1 -> 0) much shorter than (0 -> 0) and (0 -> 1)!
        ch_flip.cache[(id(tA), 0, id(tB), 0)] = 95.0
        ch_flip.cache[(id(tA), 0, id(tB), 1)] = 92.0
        ch_flip.cache[(id(tA), 1, id(tB), 0)] = 70.0
        ch_flip.cache[(id(tA), 1, id(tB), 1)] = 88.0
        used_f, offs_f, vars_f = ch_flip.build([tA, tB])
        assert used_f == 170.0 and vars_f == [1, 0]

        # Mode B (allow_flip=False) must stay [0, 0]
        ch_no = tl.Chain(allow_flip=False)
        ch_no.cache.update(ch_flip.cache)
        used_n, _, vars_n = ch_no.build([tA, tB])
        assert used_n == 195.0 and vars_n == [0, 0]

        # 3. Chain.build_pool picks edge-complementary tile from top-K pool
        tA2 = _FakeTile(102.0, "A2")  # slightly wider alone, but nests 25 mm deeper!
        ch_flip.cache[(id(tA2), 0, id(tB), 0)] = 60.0
        ch_flip.cache[(id(tA2), 0, id(tB), 1)] = 90.0
        ch_flip.cache[(id(tA2), 1, id(tB), 0)] = 90.0
        ch_flip.cache[(id(tA2), 1, id(tB), 1)] = 90.0
        used_p, seq_p, _, vars_p = ch_flip.build_pool([1, 2], {1: [tA, tA2], 2: [tB]})
        assert used_p == 160.0 and seq_p[0] is tA2 and vars_p == [0, 0]


def test_wave3_orthogonal_compact_guests_edt_and_pure_bands():
    # Problem with 1 large bodice (450x350) + 1 long thin sliver (400x12) + 1 compact small guest (35x35, qty=2)
    prob = {
        "L": 2000,
        "W": 800,
        "mode": "S",
        "pieces": [
            {"id": "Bodice", "quantity": 1, "vertices": [[0.0, 0.0], [450.0, 0.0], [450.0, 350.0], [0.0, 350.0]]},
            {"id": "Sliver", "quantity": 1, "vertices": [[0.0, 0.0], [400.0, 0.0], [400.0, 12.0], [0.0, 12.0]]},
            {"id": "Tab", "quantity": 2, "vertices": [[0.0, 0.0], [35.0, 0.0], [35.0, 35.0], [0.0, 35.0]]},
        ],
    }
    large, guests = ortho.classify_compact_guests(prob)
    # Sliver has aspect ~33 > 3.5 -> MUST stay in large skeleton; only Tab is compact guest!
    assert large == [0, 1] and guests == [2]

    # Pure-type bands planned for large bodice with target_n=20 (even count under S mode!)
    bands = ortho.plan_pure_type_bands(prob, large, target_n=20)
    assert len(bands) >= 1
    tag, vec, is_sp = bands[0]
    assert is_sp is True and vec[0] >= 6 and vec[0] % 2 == 0 and vec[1] == 0 and vec[2] == 0

    # EDT cavity + tail overflow insertion for odd target_n=3 under S mode (k_fwd=2, k_rev=1 -> 4 fwd + 2 rev Tabs!)
    skel = [
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [10.0, 10.0]}},
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [500.0, 10.0]}},
        {"item_id": 0, "transformation": {"rotation": 180.0, "translation": [1450.0, 360.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [10.0, 420.0]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [500.0, 420.0]}},
        {"item_id": 1, "transformation": {"rotation": 180.0, "translation": [1450.0, 432.0]}},
    ]
    full_items, end_len, info = ortho.insert_guests_edt_and_overflow(
        prob, skel, {2: 6}, frozen_core, target_n=3, sep=1.010
    )
    assert len(full_items) == 12 and end_len <= 2000.0
    assert info["cavities"] >= 1
    raw_placed = [
        {
            "piece_id": prob["pieces"][it["item_id"]]["id"],
            "vertices": frozen_core.transform(
                prob["pieces"][it["item_id"]]["vertices"],
                it["transformation"]["rotation"],
                it["transformation"]["translation"],
            ).tolist(),
        }
        for it in full_items
    ]
    out = ori.relabel_bsz(prob, raw_placed)
    ok, verdict, audit = bsz_checker.check_bsz_with_margin(prob, out, mode="S")
    assert ok is True, f"Wave 3 EDT S-mode output failed checker: {verdict.get('errors')} {audit}"
    assert verdict["n"] == 3
    assert sorted(verdict["kit_directions"].values()) == [0, 0, 1]

    # Verify custom Sparrow doc under S mode keeps exact k_fwd*qty / k_rev*qty for odd target_n=3 & even qty=2!
    doc_s, l2p_s = cmilp.build_custom_demand_sparrow_doc(prob, [3, 3, 6], frozen_core, target_n=3)
    tab_demands = {
        it["orientation"]["rotation"]["angles"][0]: it["demand"]
        for it in doc_s["items"]
        if l2p_s[it["id"]] == 2
    }
    assert tab_demands == {0.0: 4, 180.0: 2}

    # Wave 4: verify multi._seeds produces 6 distinct seeds and kernel_v2.rs exists cleanly
    import multi as bsz_multi

    seeds6 = bsz_multi._seeds(42, count=6)
    assert len(seeds6) == 6 and seeds6[0] == 0 and len(set(seeds6)) == 6
    assert (SRC_DIR / "kernel_v2.rs").is_file()


