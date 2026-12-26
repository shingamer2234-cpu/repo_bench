"""Adversarial & Compliance Stress-Test Suite for BOLT-5.

Remember the Finals rule: ONE invalid dataset puts the team below every team with 0 invalid
datasets regardless of efficiency.

Structure:
- Pure-Python tests (no `shapely` required) run everywhere, including minimal Windows Python 3.12.
- Shapely-dependent tests (pipeline E2E, optimizer Search, strict checker, tail_repair,
  lbfgs_finisher) lazily guard with `pytest.importorskip("shapely")` so they run completely in
  CI / full environments and skip cleanly when `shapely` is absent.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
import json
import math
from pathlib import Path
import threading
import time
from typing import Any, Mapping

import numpy as np
import pytest

from finals_core import cop
from finals_core.cop.column_gen import generate_columns
from finals_core.cop.milp_planner import plan_signature, solve_cop_milp
from finals_core.cop.strategies import build_plans, propose_limits
from finals_core.cop.surrogate import Surrogate
from finals_core.schema import (
    DEFAULT_SEP_MM,
    MODES,
    Instance,
    Limits,
    Marker,
    Placement,
    Solution,
    load_instance,
    make_placement,
    marker_length,
    ratio_key,
    rigid_fit,
    size_sort_key,
)
from finals_core.transparency import build_transparency


# ------------------------------------------------------------------------------------------------
# Asymmetric & non-convex test geometries (0 deg != 180 deg even under vertex-order matching)
# ------------------------------------------------------------------------------------------------
ASYM_POLY_A = [[0.0, 0.0], [120.0, 0.0], [120.0, 45.0], [40.0, 95.0], [0.0, 80.0]]
ASYM_POLY_B = [[0.0, 0.0], [180.0, 0.0], [150.0, 60.0], [30.0, 70.0], [0.0, 35.0]]
ASYM_POLY_C = [[0.0, 0.0], [90.0, 0.0], [90.0, 30.0], [50.0, 30.0], [50.0, 65.0], [0.0, 65.0]]

# Non-convex L-shape and U-shape polygons for cavity / tail_repair stress tests
L_BIG_POCKET = [
    [0.0, 0.0], [180.0, 0.0], [180.0, 50.0], [120.0, 50.0],
    [120.0, 120.0], [50.0, 120.0], [50.0, 180.0], [0.0, 180.0],
]
L_TAIL = [
    [0.0, 0.0], [110.0, 0.0], [110.0, 45.0], [45.0, 45.0], [45.0, 110.0], [0.0, 110.0],
]
U_BIG_CAVITY = [
    [0.0, 0.0], [200.0, 0.0], [200.0, 45.0], [55.0, 45.0],
    [55.0, 155.0], [200.0, 155.0], [200.0, 200.0], [0.0, 200.0],
]
U_PLUG = [
    [0.0, 0.0], [120.0, 0.0], [120.0, 90.0], [35.0, 90.0], [35.0, 60.0], [0.0, 60.0],
]
RECT_SMALL = [[0.0, 0.0], [50.0, 0.0], [50.0, 40.0], [0.0, 40.0]]


def _scaled_verts(verts: list[list[float]], scale: float) -> list[list[float]]:
    return [[round(x * scale, 4), round(y * scale, 4)] for x, y in verts]


def _make_instance(
    order: dict[str, int],
    *,
    W: float = 1500.0,
    name: str = "stress",
    pieces_per_size: list[tuple[str, int, list[list[float]]]] | None = None,
) -> Instance:
    """Build a synthetic multi-size Instance with asymmetric pieces and size grading."""
    scales = {"S": 0.94, "M": 1.00, "L": 1.06, "XL": 1.12}
    if pieces_per_size is None:
        pieces_per_size = [
            ("P1", 1, ASYM_POLY_A),
            ("P2", 1, ASYM_POLY_B),
            ("P3", 2, ASYM_POLY_C),
        ]
    raw_pieces = []
    for s in sorted(order, key=size_sort_key):
        sc = scales.get(s, 1.0)
        for pid, qty, verts in pieces_per_size:
            raw_pieces.append({
                "id": pid,
                "size": s,
                "quantity": qty,
                "vertices": _scaled_verts(verts, sc),
            })
    return load_instance({"W": W, "order": order, "pieces": raw_pieces}, name)


def _require_shapely():
    """Import shapely-backed modules lazily so pure-Python tests still collect without shapely."""
    pytest.importorskip("shapely")
    from finals_core import checker, nesting, optimizer, pipeline
    from finals_core.nesting import lbfgs_finisher, tail_repair
    from finals_core.nesting.fallback import check_one_marker
    from finals_core.nesting.spyrrow_engine import NestError, NestResult

    return {
        "checker": checker,
        "nesting": nesting,
        "optimizer": optimizer,
        "pipeline": pipeline,
        "lbfgs_finisher": lbfgs_finisher,
        "tail_repair": tail_repair,
        "check_one_marker": check_one_marker,
        "NestError": NestError,
        "NestResult": NestResult,
    }


def _resolve_custom_angle(custom: Mapping[str, int] | None, size: str, piece_id: str) -> int | None:
    if not custom:
        return None
    for k in (f"{size}:{piece_id}", piece_id):
        if k in custom:
            return int(custom[k])
    return None


def _fast_deterministic_nest(
    instance: Instance,
    req: Any,
    *,
    NestResult: Any,
    NestError: Any,
    mode_slack: Mapping[str, float] | None = None,
    sleep_s: float = 0.0,
    continuable_flag: bool = False,
) -> Any:
    """Instant, strictly valid, deterministic fake nester honoring ALL mode & custom-angle laws.

    Places piece bounding boxes in columns across `[0, W]` with clearance `max(req.sep_mm, 0.02)`
    and deterministic seed/mode-dependent horizontal spacing so `optimizer.Search` sees realistic
    length improvements without invoking `spyrrow` or slow Shapely loops.
    """
    if sleep_s > 0.0:
        time.sleep(sleep_s)

    W = float(instance.W)
    sep = max(float(getattr(req, "sep_mm", DEFAULT_SEP_MM)), DEFAULT_SEP_MM)
    mode = str(req.mode)
    custom = req.custom_piece_angles if mode == "free_180" else None
    bundle_k = getattr(req, "bundle_k", None) or {}
    seed = int(getattr(req, "seed", 0))

    # Build deterministic per-set angle assignment for bundle_one_way (respecting bundle_k)
    set_entries: list[tuple[int, str, list[Any]]] = []
    sid = 0
    for size in sorted((s for s, c in req.ratio.items() if int(c) > 0), key=size_sort_key):
        pieces = instance.pieces_of(size)
        if not pieces:
            raise NestError(f"size {size!r} has no pieces")
        cnt = int(req.ratio[size])
        k180 = int(bundle_k.get(size, cnt // 2)) if mode == "bundle_one_way" else 0
        k180 = max(0, min(cnt, k180))
        for idx_in_size in range(cnt):
            sid += 1
            if mode == "one_way":
                s_ang = 0
            elif mode == "bundle_one_way":
                if bundle_k:
                    s_ang = 180 if idx_in_size < k180 else 0
                else:
                    s_ang = 180 if ((sid + seed) % 2 == 1) else 0
            else:
                s_ang = -1  # free_180 decides per piece
            set_entries.append((sid, size, [(p, s_ang) for p in pieces for _ in range(p.quantity)]))

    if not set_entries:
        raise NestError("empty ratio")

    # Small deterministic extra column gap controlled by mode_slack and seed
    base_extra = float((mode_slack or {}).get(mode, 1.0))
    seed_extra = 0.05 * ((seed * 7 + 3) % 11)
    if getattr(req, "continue_from", None) is not None:
        base_extra = max(0.0, base_extra * 0.5)
        seed_extra *= 0.25
    col_sep = sep + base_extra + seed_extra

    # Column-pack bounding boxes across [0, W]
    placements: list[Placement] = []
    x0 = 0.0
    y = 0.0
    col_w = 0.0
    piece_counter = 0

    for cur_sid, size, items in set_entries:
        for piece, set_ang in items:
            piece_counter += 1
            if mode == "one_way":
                ang = 0
            elif mode == "bundle_one_way":
                ang = int(set_ang)
            else:
                req_ang = _resolve_custom_angle(custom, size, piece.id)
                if req_ang in (0, 180):
                    ang = req_ang
                else:
                    ang = 180 if ((piece_counter + seed) % 2 == 1) else 0

            sg = 1.0 if ang == 0 else -1.0
            rot_pts = [(sg * vx, sg * vy) for vx, vy in piece.vertices]
            minx = min(p[0] for p in rot_pts)
            miny = min(p[1] for p in rot_pts)
            w = max(p[0] for p in rot_pts) - minx
            h = max(p[1] for p in rot_pts) - miny
            if h > W + 1e-9:
                raise NestError(f"piece {piece.key} taller than W={W}")

            if y > 0.0 and y + h > W + 1e-9:
                x0 += col_w + col_sep
                y = 0.0
                col_w = 0.0

            tx = x0 - minx
            ty = y - miny
            placements.append(make_placement(piece, ang, tx, ty, marker_id=0, set_id=cur_sid))
            y += h + sep
            col_w = max(col_w, w)

    length = marker_length(placements)
    area = instance.ratio_area(req.ratio)
    eff = area / (length * W) if length > 0 else 0.0
    max_len = getattr(req, "max_len", None)
    feasible = max_len is None or length <= max_len + 1e-6
    meta: dict[str, Any] = {
        "bundle_k": dict(bundle_k) if bundle_k else None,
        "sep_used": sep,
    }
    if continuable_flag:
        meta["solution"] = object()
    return NestResult(
        ratio=dict(req.ratio),
        mode=mode,
        length=length,
        efficiency=eff,
        placements=placements,
        feasible=feasible,
        time_s=max(0.001, sleep_s),
        engine="fake-fast-stress",
        meta=meta,
    )


def _assert_official_out_json_contract(
    inst: Instance,
    doc: Mapping[str, Any],
    *,
    mode: str | None = None,
    limits: Limits | None = None,
    custom_piece_angles: Mapping[str, int] | None = None,
) -> None:
    """Exhaustive contract assertions on the official 2-key OUT.json document."""
    # Must serialize strictly as valid JSON with zero NaN/Inf
    dumped = json.dumps(doc, allow_nan=False)
    parsed = json.loads(dumped)

    assert set(parsed.keys()) == {"markers", "placements"}, f"unexpected root keys: {sorted(parsed.keys())}"
    markers = parsed["markers"]
    placements = parsed["placements"]
    assert isinstance(markers, list) and len(markers) >= 1
    assert isinstance(placements, list) and len(placements) >= 1

    spreads_by_mid: dict[int, list[int]] = {}
    for m in markers:
        assert set(m.keys()) == {"marker_id", "spreads"}
        mid = m["marker_id"]
        assert isinstance(mid, int) and not isinstance(mid, bool) and mid > 0
        assert mid not in spreads_by_mid
        sp = m["spreads"]
        assert isinstance(sp, list) and len(sp) >= 1
        assert all(isinstance(h, int) and not isinstance(h, bool) and h > 0 for h in sp)
        if limits and limits.max_plies is not None:
            assert all(h <= limits.max_plies for h in sp)
        spreads_by_mid[mid] = sp

    sets_by_mid: dict[int, dict[int, str]] = defaultdict(dict)
    kit_counts: dict[tuple[int, int], Counter[str]] = defaultdict(Counter)
    set_angles: dict[tuple[int, int], set[int]] = defaultdict(set)

    for pl in placements:
        assert set(pl.keys()) == {"marker_id", "set_id", "size", "piece_id", "vertices"}
        mid, sid = pl["marker_id"], pl["set_id"]
        size, pid = pl["size"], pl["piece_id"]
        verts = pl["vertices"]
        assert isinstance(mid, int) and not isinstance(mid, bool) and mid in spreads_by_mid
        assert isinstance(sid, int) and not isinstance(sid, bool) and sid >= 1
        assert isinstance(size, str) and isinstance(pid, str)

        piece = inst.piece(size, pid)
        assert isinstance(verts, list) and len(verts) == len(piece.vertices)
        for pt in verts:
            assert isinstance(pt, list) and len(pt) == 2
            assert all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in pt)

        # Exact vertex order & rigid 0/180 check
        fit = rigid_fit(piece.vertices, verts)
        ok_angles = {a for a, (_, _, err) in fit.items() if err <= 1e-3}
        assert ok_angles, f"placement {size}:{pid} failed rigid 0/180 fit: {fit}"

        if mode == "one_way":
            assert 0 in ok_angles, f"one_way violation on {size}:{pid}: {fit}"
        elif mode == "bundle_one_way":
            if (mid, sid) not in set_angles:
                set_angles[(mid, sid)] = set(ok_angles)
            else:
                set_angles[(mid, sid)] &= ok_angles
        elif mode == "free_180":
            req_ang = _resolve_custom_angle(custom_piece_angles, size, pid)
            if req_ang is not None:
                assert req_ang in ok_angles, f"custom angle {req_ang} violated on {size}:{pid}: {fit}"

        if sid in sets_by_mid[mid]:
            assert sets_by_mid[mid][sid] == size, f"set {sid} mixes sizes"
        sets_by_mid[mid][sid] = size
        kit_counts[(mid, sid)][pid] += 1

    if mode == "bundle_one_way":
        for (mid, sid), common in set_angles.items():
            assert common, f"bundle_one_way mixed 0/180 in marker {mid} set {sid}"

    # Verify every set is a complete kit and limits.max_sets holds
    produced: Counter[str] = Counter()
    for mid, sp in spreads_by_mid.items():
        assert sets_by_mid[mid], f"marker {mid} has no placements"
        if limits and limits.max_sets is not None:
            assert len(sets_by_mid[mid]) <= limits.max_sets
        H = sum(sp)
        for sid, size in sets_by_mid[mid].items():
            expected_kit = {p.id: p.quantity for p in inst.pieces_of(size)}
            assert dict(kit_counts[(mid, sid)]) == expected_kit
            produced[size] += H

    # Zero excess, zero shortage
    expected_order = {s: int(q) for s, q in inst.order.items() if int(q) > 0}
    assert dict(produced) == expected_order, f"cut {dict(produced)} != order {expected_order}"


def _assert_report_json_contract(
    report: Mapping[str, Any],
    *,
    expect_valid: bool = True,
    min_plans: int = 1,
) -> None:
    """Verify REPORT.json (from build_report) has all 8 KPIs, plans, limits, and transparency."""
    # Strict JSON serializability (no NaN/Inf)
    parsed = json.loads(json.dumps(report, allow_nan=False))

    assert parsed["valid"] is expect_valid
    assert "metrics" in parsed and isinstance(parsed["metrics"], dict)
    m = parsed["metrics"]
    required_kpis = (
        "n_markers",
        "n_spreads",
        "marker_length_m",
        "marker_efficiency_pct",
        "total_fabric_m",
        "consumption_avg_m_per_product",
        "consumption_per_size_m",
        "waste_m",
        "processing_time_min",
        "order_efficiency_pct",
        "markers",
    )
    for k in required_kpis:
        assert k in m, f"REPORT.json missing KPI {k!r}"

    assert m["n_markers"] >= 1
    assert m["n_spreads"] >= m["n_markers"]
    assert m["total_fabric_m"] > 0.0
    assert m["consumption_avg_m_per_product"] > 0.0
    assert m["processing_time_min"] is not None and m["processing_time_min"] >= 0.0
    assert 0.0 < m["order_efficiency_pct"] <= 100.0 + 1e-6

    # Plans list
    plans = parsed["plans"]
    assert isinstance(plans, list) and len(plans) >= min_plans
    if expect_valid:
        assert all(p["valid"] for p in plans)
        # Distinctness of plans by (ratios, spreads/plies)
        sigs = [
            tuple(sorted((tuple(sorted(mk["ratio"].items())), sum(mk["spreads"])) for mk in p["markers"]))
            for p in plans
        ]
        assert len(set(sigs)) == len(sigs), f"duplicate plans in REPORT.json: {sigs}"

    # Proposed & effective limits + detailed limits metadata
    for lk in ("proposed_limits", "effective_limits"):
        assert set(parsed[lk].keys()) == {"max_plies", "max_sets", "max_table_len"}
    assert "limits" in parsed and set(parsed["limits"].keys()) == {"max_plies", "max_sets", "max_table_len"}
    for lk, entry in parsed["limits"].items():
        assert set(entry.keys()) >= {"user", "proposed", "effective", "source", "reason"}

    # Transparency metadata
    tr = parsed["transparency"]
    assert isinstance(tr, dict)
    for tk in ("version", "automation", "data_use", "determinism", "human_control", "third_party"):
        assert tk in tr, f"transparency missing {tk!r}"
    assert tr["data_use"]["personal_data_stored"] is False
    assert tr["data_use"]["external_training_data"] is False
    assert tr["data_use"]["precomputed_per_dataset"] is False


# ================================================================================================
# 1. PURE-PYTHON COMPLIANCE & ADVERSARIAL COP TESTS (RUN EVEN WITHOUT SHAPELY)
# ================================================================================================

def test_pure_python_official_output_contract_and_roundtrip():
    """Verify exact 2-key OUT.json schema, vertex order preservation, and Solution roundtrip."""
    inst = _make_instance({"S": 14, "M": 21}, W=1500.0, name="schema_contract")

    def _pack_marker(mid: int, ratio: dict[str, int], spreads: list[int], ang_fn) -> Marker:
        pls: list[Placement] = []
        x0, y, col_w = 0.0, 0.0, 0.0
        sid = 0
        for s in sorted(ratio, key=size_sort_key):
            for _ in range(ratio[s]):
                sid += 1
                for piece in inst.pieces_of(s):
                    for q_idx in range(piece.quantity):
                        ang = ang_fn(sid, s, piece.id, q_idx)
                        sg = 1.0 if ang == 0 else -1.0
                        pts = [(sg * x, sg * y_) for x, y_ in piece.vertices]
                        minx, miny = min(p[0] for p in pts), min(p[1] for p in pts)
                        w = max(p[0] for p in pts) - minx
                        h = max(p[1] for p in pts) - miny
                        if y > 0.0 and y + h > inst.W:
                            x0 += col_w + 0.05
                            y, col_w = 0.0, 0.0
                        pls.append(make_placement(piece, ang, x0 - minx, y - miny, marker_id=mid, set_id=sid))
                        y += h + 0.05
                        col_w = max(col_w, w)
        return Marker(mid, dict(ratio), list(spreads), pls)

    m1 = _pack_marker(1, {"S": 2, "M": 3}, [4, 3], lambda sid, s, pid, q: 180 if (sid + q) % 2 else 0)
    sol = Solution([m1])
    doc = sol.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=Limits(max_plies=4, max_sets=5))

    rebuilt = Solution.from_output_json(inst, doc)
    assert len(rebuilt.markers) == 1
    assert rebuilt.markers[0].ratio == {"S": 2, "M": 3}
    assert rebuilt.markers[0].spreads == [4, 3]
    assert len(rebuilt.markers[0].placements) == len(m1.placements)
    assert [p.angle for p in rebuilt.markers[0].placements] == [p.angle for p in m1.placements]


@pytest.mark.parametrize(
    "label,order,W,limits,expect_feasible,min_plans",
    [
        ("tight_max_sets_1", {"S": 11, "M": 13, "L": 7}, 1500.0, Limits(max_sets=1), True, 1),
        ("tight_max_sets_2", {"S": 11, "M": 13, "L": 7}, 1500.0, Limits(max_sets=2), True, 3),
        ("tight_max_sets_3", {"S": 11, "M": 13, "L": 7}, 1500.0, Limits(max_sets=3), True, 3),
        ("tight_max_plies_1", {"S": 5, "M": 7}, 1500.0, Limits(max_plies=1, max_sets=4), True, 3),
        ("tight_max_plies_7", {"S": 17, "M": 23, "L": 19}, 1500.0, Limits(max_plies=7, max_sets=5), True, 3),
        ("tight_max_plies_15", {"S": 45, "M": 38, "L": 29}, 1500.0, Limits(max_plies=15, max_sets=6), True, 3),
        ("prime_coprime", {"S": 17, "M": 23, "L": 19, "XL": 13}, 1500.0, Limits(max_sets=6), True, 3),
        ("single_size_37", {"M": 37}, 1500.0, Limits(max_sets=6), True, 3),
        ("unbalanced_200_3", {"S": 200, "XL": 3}, 1500.0, Limits(max_sets=6), True, 3),
        ("narrow_W_1390", {"S": 190, "M": 240, "L": 240, "XL": 190}, 1390.0, Limits(max_sets=6), True, 3),
        ("infeasible_table_10mm", {"S": 10, "M": 10}, 1500.0, Limits(max_table_len=10.0), False, 0),
    ],
)
def test_pure_python_adversarial_cop_milp_and_strategies(
    label, order, W, limits, expect_feasible, min_plans
):
    """Pure-Python stress test of COP column_gen + MILP + strategies across adversarial orders."""
    inst = _make_instance(order, W=W, name=label)
    proposed, reasons = propose_limits(inst, limits, "free_180")
    eff = limits.merged(proposed)
    assert set(reasons.keys()) == {"max_plies", "max_sets", "max_table_len"}

    sur = Surrogate(inst, "free_180")
    plans = build_plans(inst, eff, sur)

    if not expect_feasible:
        assert plans == []
        return

    assert len(plans) >= min_plans, f"{label}: got {len(plans)} plans < {min_plans}"
    sigs = set()
    for p in plans:
        sigs.add(plan_signature(p))
        produced: Counter[str] = Counter()
        for pm in p.markers:
            assert pm.spreads and all(isinstance(h, int) and h > 0 for h in pm.spreads)
            if eff.max_plies is not None:
                assert all(h <= eff.max_plies for h in pm.spreads)
            assert sum(pm.spreads) == pm.plies
            n_sets = sum(pm.ratio.values())
            assert n_sets >= 1
            if eff.max_sets is not None:
                assert n_sets <= eff.max_sets
            for s, c in pm.ratio.items():
                produced[s] += c * pm.plies
        assert dict(produced) == order, f"{label}: {dict(produced)} != {order}"
    assert len(sigs) >= min_plans


def test_pure_python_transparency_contract():
    """Verify transparency metadata is complete, truthful, and JSON-serializable."""
    tr = build_transparency(engine={"name": "mock"}, profile="max", strategies=["max_efficiency"])
    parsed = json.loads(json.dumps(tr, allow_nan=False))
    assert parsed["version"] >= 1
    assert parsed["data_use"]["personal_data_stored"] is False
    assert parsed["data_use"]["network_calls"] is False
    assert parsed["data_use"]["external_training_data"] is False
    assert parsed["data_use"]["precomputed_per_dataset"] is False
    assert parsed["human_control"]["can_override_limits"] is True
    assert parsed["human_control"]["can_set_piece_angles"] is True
    assert len(parsed["automation"]) >= 5
    assert len(parsed["third_party"]) >= 4


def test_pure_python_9968_narrow_fabric_cop_if_present():
    """If official finals_data/9968.json (W=1390) is present, verify COP handles it cleanly."""
    p = Path(__file__).resolve().parents[2] / "finals_data" / "9968.json"
    if not p.is_file():
        pytest.skip("finals_data/9968.json not present")
    inst = load_instance(p)
    assert inst.W == pytest.approx(1390.0)
    proposed, _ = propose_limits(inst, Limits(), "free_180")
    sur = Surrogate(inst, "free_180")
    plans = build_plans(inst, proposed, sur)
    assert len(plans) >= 3
    for pl in plans:
        got: Counter[str] = Counter()
        for pm in pl.markers:
            for s, c in pm.ratio.items():
                got[s] += c * pm.plies
        assert dict(got) == {s: q for s, q in inst.order.items() if q > 0}


# ================================================================================================
# 2. FULL E2E OFFICIAL OUTPUT & REPORT CONTRACT (GUARDED WITH importorskip("shapely"))
# ================================================================================================

@pytest.mark.parametrize("profile", ["max", "demo_fast"])
def test_official_out_json_and_report_json_contract(monkeypatch, profile):
    """Exact OUT.json (2 root keys) and REPORT.json (8 KPIs, >=3 plans, limits, transparency)."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 60, "M": 90, "L": 45}, W=1500.0, name="contract_e2e")
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    res = pipeline.solve_order(
        inst,
        "free_180",
        Limits(),
        profile=profile,
        seed=7,
        time_budget_s=2.5,
        options={"workers": 4, "slp": False},
    )
    assert res.best.valid
    assert len(res.plans) >= 3

    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=res.effective_limits)

    # Both strict and official 0.01mm checks MUST pass with zero violations on res.best
    rep_strict = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True)
    rep_official = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=False)
    assert rep_strict.ok, rep_strict.violations[:5]
    assert rep_official.ok, rep_official.violations[:5]

    # Every alternative plan in res.plans must also be strictly valid under binding limits
    plan_limits = res.effective_limits if profile != "max" else Limits(max_plies=100)
    for pr in res.plans:
        pdoc = pr.solution.to_output_json()
        _assert_official_out_json_contract(inst, pdoc, mode="free_180", limits=plan_limits)
        assert checker.check_solution(inst, pdoc, "free_180", plan_limits, strict=True).ok

    report = pipeline.build_report(inst, "free_180", res, profile=profile, seed=7)
    _assert_report_json_contract(report, expect_valid=True, min_plans=3)


# ================================================================================================
# 3. ADVERSARIAL EDGE-CASE ORDERS (FAST DETERMINISTIC FAKE NESTER)
# ================================================================================================

@pytest.mark.parametrize("max_sets", [1, 2, 3])
def test_adversarial_tight_max_sets(monkeypatch, max_sets):
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 17, "M": 23, "L": 11}, W=1500.0, name=f"max_sets_{max_sets}")
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    user = Limits(max_sets=max_sets)
    res = pipeline.solve_order(
        inst, "free_180", user, profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    assert res.effective_limits.max_sets == max_sets
    assert all(m.n_sets <= max_sets for m in res.best.solution.markers)
    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=res.effective_limits)
    assert checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True).ok


@pytest.mark.parametrize("max_plies", [1, 7, 15])
def test_adversarial_tight_max_plies(monkeypatch, max_plies):
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 19, "M": 25, "L": 13}, W=1500.0, name=f"max_plies_{max_plies}")
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    user = Limits(max_plies=max_plies, max_sets=5)
    res = pipeline.solve_order(
        inst, "free_180", user, profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    assert res.effective_limits.max_plies == max_plies
    assert all(1 <= h <= max_plies for m in res.best.solution.markers for h in m.spreads)
    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=res.effective_limits)
    assert checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True).ok


@pytest.mark.parametrize("mode", MODES)
def test_adversarial_prime_coprime_order_all_modes(monkeypatch, mode):
    """Prime/coprime order {S:17, M:23, L:19, XL:13}: naive proportional ratios fail; GCD residuals crucial."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 17, "M": 23, "L": 19, "XL": 13}, W=1500.0, name="prime_coprime")
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    user = Limits(max_sets=6)
    res = pipeline.solve_order(
        inst, mode, user, profile="max", time_budget_s=2.5, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    assert len(res.plans) >= 3
    best_doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, best_doc, mode=mode, limits=res.effective_limits)
    assert checker.check_solution(inst, best_doc, mode, res.effective_limits, strict=True).ok
    plan_limits = Limits(max_plies=100, max_sets=6)
    for pr in res.plans:
        doc = pr.solution.to_output_json()
        _assert_official_out_json_contract(inst, doc, mode=mode, limits=plan_limits)
        rep = checker.check_solution(inst, doc, mode, plan_limits, strict=True)
        assert rep.ok, f"{mode} plan {pr.strategy} failed: {rep.violations[:3]}"


@pytest.mark.parametrize(
    "label,order",
    [
        ("single_size_37", {"M": 37}),
        ("unbalanced_200_3", {"S": 200, "XL": 3}),
    ],
)
def test_adversarial_single_size_and_unbalanced_orders(monkeypatch, label, order):
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance(order, W=1500.0, name=label)
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    res = pipeline.solve_order(
        inst, "free_180", Limits(max_sets=6), profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=res.effective_limits)
    rep = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True)
    assert rep.ok, rep.violations[:5]
    assert not rep.stats.get("nan", False)


def test_adversarial_narrow_fabric_1390_like_9968(monkeypatch):
    """Narrow fabric W=1390.0 with large garment-scale pieces (mirroring 9968.json)."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    tall_pieces = [
        ("BACK", 1, [[0.0, 0.0], [820.0, 0.0], [800.0, 480.0], [120.0, 510.0], [0.0, 460.0]]),
        ("FRONT", 2, [[0.0, 0.0], [760.0, 0.0], [740.0, 320.0], [80.0, 350.0], [0.0, 290.0]]),
        ("SLEEVE", 2, [[0.0, 0.0], [600.0, 0.0], [540.0, 260.0], [40.0, 230.0], [0.0, 180.0]]),
    ]
    inst = _make_instance(
        {"S": 190, "M": 240, "L": 240, "XL": 190},
        W=1390.0,
        name="narrow_1390",
        pieces_per_size=tall_pieces,
    )
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    res = pipeline.solve_order(
        inst, "bundle_one_way", Limits(max_sets=5), profile="max", time_budget_s=2.5, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    assert len(res.plans) >= 3
    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="bundle_one_way", limits=res.effective_limits)
    # Explicitly check every vertex y is within [0, 1390.0]
    for pl in doc["placements"]:
        for x, y in pl["vertices"]:
            assert x >= -1e-6 and -1e-6 <= y <= 1390.0 + 1e-6
    rep = checker.check_solution(inst, doc, "bundle_one_way", res.effective_limits, strict=True)
    assert rep.ok, rep.violations[:5]


def test_adversarial_9968_real_narrow_fabric_e2e_if_present(monkeypatch):
    """Run real 76-piece finals_data/9968.json (W=1390.0) end-to-end with fast fake nester & strict checker."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    p = Path(__file__).resolve().parents[2] / "finals_data" / "9968.json"
    if not p.is_file():
        pytest.skip("finals_data/9968.json not present")
    inst = load_instance(p)
    assert inst.W == pytest.approx(1390.0)

    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    res = pipeline.solve_order(
        inst, "free_180", Limits(max_sets=4), profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert res.best.valid
    doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc, mode="free_180", limits=res.effective_limits)
    rep_strict = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True)
    rep_official = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=False)
    assert rep_strict.ok, rep_strict.violations[:5]
    assert rep_official.ok, rep_official.violations[:5]


def test_adversarial_tight_feasible_and_infeasible_max_table_len(monkeypatch):
    """Tight feasible max_table_len restricts to small sets; infeasible max_table_len fails gracefully."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    # Each set has 2 pieces: 400x300 and 350x300 on W=650 -> 1 set fits in ~400 mm; 2 sets need >= 750 mm
    wide_pieces = [
        ("BIG1", 1, [[0.0, 0.0], [400.0, 0.0], [400.0, 300.0], [0.0, 280.0]]),
        ("BIG2", 1, [[0.0, 0.0], [350.0, 0.0], [350.0, 300.0], [0.0, 290.0]]),
    ]
    inst = _make_instance({"S": 12, "M": 15}, W=650.0, name="tight_table", pieces_per_size=wide_pieces)
    monkeypatch.setattr(
        nesting,
        "nest_marker",
        lambda i, r: _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError),
    )

    # 1. Tight FEASIBLE max_table_len = 500 mm: only 1-set markers fit (1 set <= 450 mm, 2 sets >= 750 mm)
    tight_limits = Limits(max_table_len=500.0)
    res_ok = pipeline.solve_order(
        inst, "free_180", tight_limits, profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert res_ok.best.valid, res_ok.best.check
    assert all(m.length <= 500.0 + 1e-6 for m in res_ok.best.solution.markers)
    doc_ok = res_ok.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, doc_ok, mode="free_180", limits=tight_limits)
    assert checker.check_solution(inst, doc_ok, "free_180", tight_limits, strict=True).ok

    # 2. INFEASIBLE max_table_len = 100 mm (shorter than 1 piece of length 400 mm): graceful valid=False
    bad_limits = Limits(max_table_len=100.0)
    res_bad = pipeline.solve_order(
        inst, "free_180", bad_limits, profile="max", time_budget_s=2.0, options={"workers": 4, "slp": False}
    )
    assert not res_bad.best.valid
    viols = res_bad.best.check.get("violations", [])
    assert any("limit_length" in str(v) for v in viols), f"expected limit_length violation, got {viols}"
    report_bad = pipeline.build_report(inst, "free_180", res_bad, profile="max", seed=0)
    _assert_report_json_contract(report_bad, expect_valid=False, min_plans=1)


# ================================================================================================
# 4. ORIENTATION & MODE LAW STRESS TESTS
# ================================================================================================

def _aabb_kernel_for_rects(offsets, vertices, radii, state, length, width, wall):
    """Pure-NumPy exact overlap + wall energy & gradient for axis-aligned rectangles."""
    n = len(radii)
    grad = np.zeros_like(state)
    hx = np.array([0.5 * (vertices[offsets[i]:offsets[i + 1], 0].max() - vertices[offsets[i]:offsets[i + 1], 0].min())
                   for i in range(n)])
    hy = np.array([0.5 * (vertices[offsets[i]:offsets[i + 1], 1].max() - vertices[offsets[i]:offsets[i + 1], 1].min())
                   for i in range(n)])
    cx, cy = state[:, 0], state[:, 1]
    val = 0.0
    for i in range(n):
        for coord, h_ext, lo, hi, ax in ((cx[i], hx[i], 0.0, length, 0), (cy[i], hy[i], 0.0, width, 1)):
            if coord - h_ext < lo:
                v = lo - (coord - h_ext)
                val += wall * v * v
                grad[i, ax] -= 2.0 * wall * v
            if coord + h_ext > hi:
                v = (coord + h_ext) - hi
                val += wall * v * v
                grad[i, ax] += 2.0 * wall * v
    for i in range(n):
        for j in range(i + 1, n):
            ox = min(cx[i] + hx[i], cx[j] + hx[j]) - max(cx[i] - hx[i], cx[j] - hx[j])
            if ox <= 0.0:
                continue
            oy = min(cy[i] + hy[i], cy[j] + hy[j]) - max(cy[i] - hy[i], cy[j] - hy[j])
            if oy <= 0.0:
                continue
            val += ox * oy
            if not (cx[i] + hx[i] < cx[j] + hx[j] and cx[i] - hx[i] > cx[j] - hx[j]) and not (
                cx[j] + hx[j] < cx[i] + hx[i] and cx[j] - hx[j] > cx[i] - hx[i]
            ):
                s = 1.0 if cx[i] < cx[j] else -1.0
                grad[i, 0] += s * oy
                grad[j, 0] -= s * oy
            if not (cy[i] + hy[i] < cy[j] + hy[j] and cy[i] - hy[i] > cy[j] - hy[j]) and not (
                cy[j] + hy[j] < cy[i] + hy[i] and cy[j] - hy[j] > cy[i] - hy[i]
            ):
                s = 1.0 if cy[i] < cy[j] else -1.0
                grad[i, 1] += s * ox
                grad[j, 1] -= s * ox
    return float(val), grad


def test_orientation_one_way_strict_zero_through_optimizer_tail_and_lbfgs(monkeypatch):
    """one_way: every placement strictly 0 deg after optimizer + tail_repair + lbfgs_finisher."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    tail_repair, lbfgs_finisher = mods["tail_repair"], mods["lbfgs_finisher"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 24, "M": 30}, W=500.0, name="one_way_stress")
    seen_modes: list[str] = []

    def fake_nest(i, r):
        seen_modes.append(r.mode)
        return _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError)

    monkeypatch.setattr(nesting, "nest_marker", fake_nest)

    res = pipeline.solve_order(
        inst, "one_way", Limits(max_sets=4), profile="max", time_budget_s=2.5, options={"workers": 4, "slp": True}
    )
    assert res.best.valid
    assert set(seen_modes) == {"one_way"}

    best_doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, best_doc, mode="one_way", limits=res.effective_limits)
    assert checker.check_solution(inst, best_doc, "one_way", res.effective_limits, strict=True).ok

    plan_limits = Limits(max_plies=100, max_sets=4)
    for pr in res.plans:
        doc = pr.solution.to_output_json()
        _assert_official_out_json_contract(inst, doc, mode="one_way", limits=plan_limits)
        assert checker.check_solution(inst, doc, "one_way", plan_limits, strict=True).ok

    # Explicitly run tail_repair + lbfgs_finisher directly on winning markers in one_way
    for m in res.best.solution.markers:
        inst1 = replace(inst, order={s: c * m.plies for s, c in m.ratio.items()})
        m_tail = tail_repair.repair_marker_tail(inst1, m, "one_way", time_s=1.0, max_k=4)
        assert m_tail.length <= m.length + 1e-6
        assert all(p.angle == 0 for p in m_tail.placements)
        assert mods["check_one_marker"](inst1, m_tail.ratio, m_tail.placements, "one_way",
                                        marker_id=m_tail.marker_id, spreads=m_tail.spreads, strict=True).ok

        m_lb = lbfgs_finisher.compact_marker_lbfgs(inst1, m_tail, "one_way", time_s=1.0)
        assert m_lb.length <= m_tail.length + 1e-6
        assert all(p.angle == 0 for p in m_lb.placements)
        assert mods["check_one_marker"](inst1, m_lb.ratio, m_lb.placements, "one_way",
                                        marker_id=m_lb.marker_id, spreads=m_lb.spreads, strict=True).ok

    # Also test lbfgs_finisher WITH an active kernel (AABB) to confirm 0 deg is strictly preserved during moves
    rect_inst = load_instance(
        {"W": 100.0, "order": {"S": 3},
         "pieces": [{"id": "R", "size": "S", "quantity": 1, "vertices": [[0, 0], [80, 0], [80, 90], [0, 90]]}]},
        "one_way_lbfgs_kernel",
    )
    pR = rect_inst.piece("S", "R")
    m_loose = Marker(
        1, {"S": 3}, [1],
        [
            make_placement(pR, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pR, 0, 86.0, 0.0, marker_id=1, set_id=2),
            make_placement(pR, 0, 172.0, 0.0, marker_id=1, set_id=3),
        ],
    )
    m_comp = lbfgs_finisher.compact_marker_lbfgs(
        rect_inst, m_loose, "one_way", time_s=2.0, kernel_fn=_aabb_kernel_for_rects
    )
    assert m_comp.length < m_loose.length - 5.0
    assert all(p.angle == 0 for p in m_comp.placements)
    assert mods["check_one_marker"](rect_inst, m_comp.ratio, m_comp.placements, "one_way", strict=True).ok


@pytest.mark.parametrize("one_way_wins", [True, False])
def test_orientation_bundle_one_way_uniform_sets_including_one_way_subset_wins(monkeypatch, one_way_wins):
    """bundle_one_way: every (marker_id, set_id) has uniform angle (0 or 180), including when one_way wins."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 30, "M": 36, "L": 18}, W=600.0, name=f"bundle_sub_{one_way_wins}")
    # Force either one_way subset layouts OR bundle_one_way layouts to be clearly shorter
    slack = {"one_way": 0.1, "bundle_one_way": 35.0} if one_way_wins else {"one_way": 35.0, "bundle_one_way": 0.1}
    seen_modes: list[str] = []

    def fake_nest(i, r):
        seen_modes.append(r.mode)
        return _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError, mode_slack=slack)

    monkeypatch.setattr(nesting, "nest_marker", fake_nest)

    res = pipeline.solve_order(
        inst, "bundle_one_way", Limits(max_sets=5), profile="max", time_budget_s=2.5, options={"workers": 4, "slp": True}
    )
    assert res.best.valid
    assert set(seen_modes) <= {"bundle_one_way", "one_way"}
    assert "one_way" in seen_modes and "bundle_one_way" in seen_modes

    best_doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, best_doc, mode="bundle_one_way", limits=res.effective_limits)
    assert checker.check_solution(inst, best_doc, "bundle_one_way", res.effective_limits, strict=True).ok

    plan_limits = Limits(max_plies=100, max_sets=5)
    for pr in res.plans:
        doc = pr.solution.to_output_json()
        _assert_official_out_json_contract(inst, doc, mode="bundle_one_way", limits=plan_limits)
        rep = checker.check_solution(inst, doc, "bundle_one_way", plan_limits, strict=True)
        assert rep.ok, rep.violations[:5]

    # Verify every (marker_id, set_id) across every plan has a single uniform angle (0 or 180)
    for pr in res.plans:
        for m in pr.solution.markers:
            by_set: dict[int, set[int]] = defaultdict(set)
            for p in m.placements:
                by_set[p.set_id].add(p.angle)
            assert all(len(angs) == 1 and angs <= {0, 180} for angs in by_set.values()), (
                f"non-uniform set angles in marker {m.marker_id}: {dict(by_set)}"
            )

    if one_way_wins:
        # LCB bandit favors the shorter one_way subset mode, and at least one winning marker is pure 0 deg
        assert seen_modes.count("one_way") >= seen_modes.count("bundle_one_way")
        assert any(all(p.angle == 0 for p in m.placements) for m in res.best.solution.markers)
    else:
        assert seen_modes.count("bundle_one_way") >= seen_modes.count("one_way")


def test_orientation_free_180_custom_piece_angles_global_and_size_specific(monkeypatch):
    """free_180 + custom_piece_angles ('piece_id' and 'size:piece_id'): disables subset modes & honors overrides."""
    mods = _require_shapely()
    nesting, checker, optimizer, pipeline = mods["nesting"], mods["checker"], mods["optimizer"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 24, "M": 30, "L": 18}, W=600.0, name="custom_angles_stress")
    # Global P1=180 overridden specifically for S:P1=0; M:P2=180 size-only; global P3=0
    custom = {"P1": 180, "S:P1": 0, "M:P2": 180, "P3": 0}

    # Verify Search.variants() disables incompatible subset modes ("bundle", "one")
    run_probe = pipeline._Run(
        inst, "free_180", Limits(max_sets=5), profile="max", seed=0, custom_piece_angles=custom,
        time_budget_s=10.0, progress=None, options={"workers": 4, "slp": False},
    )
    try:
        search_probe = optimizer.Search(run_probe, 10.0)
        assert search_probe.variants() == ("free",)
    finally:
        run_probe.close()

    seen_reqs: list[Any] = []

    def fake_nest(i, r):
        seen_reqs.append(r)
        return _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError)

    monkeypatch.setattr(nesting, "nest_marker", fake_nest)

    res = pipeline.solve_order(
        inst,
        "free_180",
        Limits(max_sets=5),
        profile="max",
        custom_piece_angles=custom,
        time_budget_s=2.5,
        options={"workers": 4, "slp": True},
    )
    assert res.best.valid
    assert seen_reqs and {r.mode for r in seen_reqs} == {"free_180"}
    assert all(r.custom_piece_angles == custom for r in seen_reqs)

    best_doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(
        inst, best_doc, mode="free_180", limits=res.effective_limits, custom_piece_angles=custom
    )
    assert checker.check_solution(inst, best_doc, "free_180", res.effective_limits, custom, strict=True).ok

    plan_limits = Limits(max_plies=100, max_sets=5)
    for pr in res.plans:
        doc = pr.solution.to_output_json()
        _assert_official_out_json_contract(
            inst, doc, mode="free_180", limits=plan_limits, custom_piece_angles=custom
        )
        rep = checker.check_solution(inst, doc, "free_180", plan_limits, custom, strict=True)
        assert rep.ok, rep.violations[:5]
        for m in pr.solution.markers:
            for p in m.placements:
                if p.size == "S" and p.piece_id == "P1":
                    assert p.angle == 0
                elif p.piece_id == "P1":
                    assert p.angle == 180
                elif p.size == "M" and p.piece_id == "P2":
                    assert p.angle == 180
                elif p.piece_id == "P3":
                    assert p.angle == 0


# ================================================================================================
# 5. CONCURRENCY & EARLY-STOP (stop EVENT) STRESS TESTS
# ================================================================================================

@pytest.mark.parametrize("slow_tail", [True, False])
def test_early_stop_event_mid_search_terminates_under_2s_and_returns_valid_plans(monkeypatch, slow_tail):
    """Setting stop event 0.3s into a 30s budget terminates cleanly in < 2s with valid plans."""
    mods = _require_shapely()
    nesting, checker, pipeline = mods["nesting"], mods["checker"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 60, "M": 90, "L": 45}, W=1500.0, name=f"early_stop_{slow_tail}")
    stop = threading.Event()
    call_lock = threading.Lock()
    call_count = [0]

    def fake_nest(i, r):
        with call_lock:
            call_count[0] += 1
            n = call_count[0]
        if slow_tail and n > 6:
            # Simulates long-running Rust nests when stop fires; Search must NOT wait for them!
            # Use wait() on a short sleep loop or sleep(1.5) so daemon/executor threads exit quickly too
            time.sleep(1.5)
        else:
            time.sleep(0.005)
        return _fast_deterministic_nest(i, r, NestResult=NestResult, NestError=NestError)

    monkeypatch.setattr(nesting, "nest_marker", fake_nest)

    timer = threading.Timer(0.3, stop.set)
    timer.start()
    t0 = time.perf_counter()
    try:
        res = pipeline.solve_order(
            inst,
            "free_180",
            Limits(max_sets=6),
            profile="max",
            time_budget_s=30.0,
            stop=stop,
            options={"workers": 8, "slp": True},
        )
    finally:
        timer.cancel()
    elapsed = time.perf_counter() - t0

    assert elapsed < 2.0, f"stop event took too long to terminate: {elapsed:.3f}s"
    assert res.best.valid
    if not slow_tail:
        assert len(res.plans) >= 3
    best_doc = res.best.solution.to_output_json()
    _assert_official_out_json_contract(inst, best_doc, mode="free_180", limits=res.effective_limits)
    assert checker.check_solution(inst, best_doc, "free_180", res.effective_limits, strict=True).ok

    plan_limits = Limits(max_plies=100, max_sets=6)
    for pr in res.plans:
        doc = pr.solution.to_output_json()
        _assert_official_out_json_contract(inst, doc, mode="free_180", limits=plan_limits)
        assert checker.check_solution(inst, doc, "free_180", plan_limits, strict=True).ok


@pytest.mark.parametrize("workers", [16, 32])
def test_high_worker_count_b200_concurrency_stress(monkeypatch, workers):
    """High worker counts (16 and 32, simulating B200) run Search with zero races or negative counts."""
    mods = _require_shapely()
    nesting, checker, optimizer, pipeline = mods["nesting"], mods["checker"], mods["optimizer"], mods["pipeline"]
    NestResult, NestError = mods["NestResult"], mods["NestError"]

    inst = _make_instance({"S": 60, "M": 90, "L": 45, "XL": 30}, W=1500.0, name=f"b200_w{workers}")
    in_flight = [0]
    max_concurrent = [0]
    lock = threading.Lock()
    thread_errors: list[BaseException] = []

    def fake_nest(i, r):
        with lock:
            in_flight[0] += 1
            max_concurrent[0] = max(max_concurrent[0], in_flight[0])
        try:
            # Jittered tiny sleep to trigger overlapping completions across all slots
            time.sleep(0.002 + 0.001 * ((int(r.seed) * 13) % 7))
            return _fast_deterministic_nest(
                i, r, NestResult=NestResult, NestError=NestError, continuable_flag=True
            )
        except BaseException as exc:  # noqa: BLE001
            with lock:
                thread_errors.append(exc)
            raise
        finally:
            with lock:
                in_flight[0] -= 1

    monkeypatch.setattr(nesting, "nest_marker", fake_nest)

    run = pipeline._Run(
        inst,
        "free_180",
        Limits(max_sets=6),
        profile="max",
        seed=3,
        custom_piece_angles=None,
        time_budget_s=2.0,
        progress=None,
        options={"workers": workers, "slp": False},
    )
    try:
        search = optimizer.Search(run, 1.5)
        assert search.slots == workers // 2
        assert search.threads == 2

        # Wrap finished() to check invariants after EVERY task completion under concurrency
        orig_finished = search.finished

        def checked_finished(task, future):
            res_flag = orig_finished(task, future)
            for e in search.pool.values():
                assert e.running >= 0, f"negative entry.running={e.running} on {e.key}"
                for lay in e.alive:
                    assert lay.running >= 0, f"negative layout.running={lay.running}"
            for v, pend in search._variant_pending.items():
                assert pend >= 0, f"negative _variant_pending[{v}]={pend}"
            return res_flag

        search.finished = checked_finished  # type: ignore[method-assign]
        search.optimise()

        assert not thread_errors, f"uncaught thread errors: {thread_errors}"
        assert run.errors == [], f"unexpected run.errors: {run.errors}"
        assert max_concurrent[0] >= min(4, search.slots)
        assert all(e.running == 0 for e in search.pool.values())
        assert all(v == 0 for v in search._variant_pending.values())
        assert search.incumbent is not None

        plans = search.plans()
        assert len(plans) >= 3
        for plan, name in plans:
            markers = [
                Marker(
                    i,
                    dict(pm.ratio),
                    list(pm.spreads),
                    [replace(p, marker_id=i) for p in search.pool[ratio_key(pm.ratio)].best.placements],
                )
                for i, pm in enumerate(plan.markers, start=1)
            ]
            doc = Solution(markers).to_output_json()
            _assert_official_out_json_contract(inst, doc, mode="free_180", limits=Limits(max_sets=6))
            rep = checker.check_solution(inst, doc, "free_180", Limits(max_sets=6), strict=True)
            assert rep.ok, f"workers={workers} plan {name} invalid: {rep.violations[:3]}"
    finally:
        run.close()


# ================================================================================================
# 6. SHAPELY-DEPENDENT NON-CONVEX tail_repair STRESS TESTS (L-SHAPED & U-SHAPED POLYGONS)
# ================================================================================================

@pytest.mark.parametrize(
    "mode,custom",
    [
        ("one_way", None),
        ("bundle_one_way", None),
        ("free_180", None),
        ("free_180", {"TAIL": 0}),
        ("free_180", {"M:TAIL": 180, "S:BIG": 0}),
    ],
)
def test_tail_repair_nonconvex_L_and_U_polygons_all_modes_and_custom(mode, custom):
    """Stress test tail_repair on non-convex L-shaped & U-shaped polygons across all modes + custom angles."""
    mods = _require_shapely()
    tail_repair = mods["tail_repair"]
    check_one_marker = mods["check_one_marker"]

    # --- Case 1: Non-convex L-shaped pocket (2 sets: S has L_BIG_POCKET, M has L_TAIL) ---
    inst_L = load_instance(
        {
            "W": 185.0,
            "order": {"S": 1, "M": 1},
            "pieces": [
                {"id": "BIG", "size": "S", "quantity": 1, "vertices": L_BIG_POCKET},
                {"id": "TAIL", "size": "M", "quantity": 1, "vertices": L_TAIL},
            ],
        },
        "nonconvex_L_stress",
    )
    pBig_L = inst_L.piece("S", "BIG")
    pTail_L = inst_L.piece("M", "TAIL")
    tail_init_ang = 180 if (mode == "free_180" and custom and custom.get("M:TAIL") == 180) else 0
    # At 180 deg, L_TAIL bbox is [-110, 0] x [-110, 0], so tx=305, ty=110 puts it at [195, 305] x [0, 110]
    tail_tx, tail_ty = (305.0, 110.0) if tail_init_ang == 180 else (195.0, 0.0)
    m_L = Marker(
        1,
        {"S": 1, "M": 1},
        [1],
        [
            make_placement(pBig_L, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pTail_L, tail_init_ang, tail_tx, tail_ty, marker_id=1, set_id=2),
        ],
    )
    assert check_one_marker(inst_L, m_L.ratio, m_L.placements, mode, custom, strict=True).ok

    out_L = tail_repair.repair_marker_tail(inst_L, m_L, mode, time_s=2.0, custom_piece_angles=custom, max_k=4)
    assert out_L.length <= m_L.length + 1e-9
    rep_L = check_one_marker(inst_L, out_L.ratio, out_L.placements, mode, custom, strict=True)
    assert rep_L.ok, f"L-shape tail_repair failed strict check ({mode}, {custom}): {rep_L.violations[:3]}"
    # When M:TAIL is permitted to use 180 deg, it tucks into the L-pocket and slashes length by > 100 mm!
    if mode in ("bundle_one_way", "free_180") and not (custom and custom.get("TAIL") == 0):
        assert out_L.length < 195.0, f"expected L-pocket tuck for {mode}/{custom}, got L={out_L.length}"
        assert next(p for p in out_L.placements if p.piece_id == "TAIL").angle == 180
    if mode == "one_way":
        assert all(p.angle == 0 for p in out_L.placements)

    # --- Case 2: Non-convex U-shaped cavity with multi-piece kit (2 pieces in set 1, 2 pieces in set 2) ---
    inst_U = load_instance(
        {
            "W": 210.0,
            "order": {"S": 1, "M": 1},
            "pieces": [
                {"id": "BIG", "size": "S", "quantity": 1, "vertices": U_BIG_CAVITY},
                {"id": "TAB", "size": "S", "quantity": 1, "vertices": RECT_SMALL},
                {"id": "TAIL", "size": "M", "quantity": 1, "vertices": U_PLUG},
                {"id": "TAB", "size": "M", "quantity": 1, "vertices": RECT_SMALL},
            ],
        },
        "nonconvex_U_stress",
    )
    pU = inst_U.piece("S", "BIG")
    pTabS = inst_U.piece("S", "TAB")
    pPlug = inst_U.piece("M", "TAIL")
    pTabM = inst_U.piece("M", "TAB")
    plug_init_ang = 180 if (mode == "free_180" and custom and custom.get("M:TAIL") == 180) else 0
    plug_tx, plug_ty = (385.0, 90.0) if plug_init_ang == 180 else (265.0, 0.0)
    m_U = Marker(
        1,
        {"S": 1, "M": 1},
        [1],
        [
            make_placement(pU, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pTabS, 0, 205.0, 0.0, marker_id=1, set_id=1),
            make_placement(pPlug, plug_init_ang, plug_tx, plug_ty, marker_id=1, set_id=2),
            make_placement(pTabM, 0, 205.0, 60.0, marker_id=1, set_id=2),
        ],
    )
    assert check_one_marker(inst_U, m_U.ratio, m_U.placements, mode, custom, strict=True).ok

    out_U = tail_repair.repair_marker_tail(inst_U, m_U, mode, time_s=2.5, custom_piece_angles=custom, max_k=4)
    assert out_U.length <= m_U.length + 1e-9
    rep_U = check_one_marker(inst_U, out_U.ratio, out_U.placements, mode, custom, strict=True)
    assert rep_U.ok, f"U-shape tail_repair failed strict check ({mode}, {custom}): {rep_U.violations[:3]}"
    # The U-cavity [55, 200] x [45, 155] (145 x 110) easily swallows U_PLUG (120 x 90) in EVERY mode!
    assert out_U.length < m_U.length - 80.0, f"expected U-cavity tuck for {mode}/{custom}, got {out_U.length} vs {m_U.length}"

    # Verify exact piece inventory and mode angle laws
    assert Counter((p.set_id, p.size, p.piece_id) for p in out_U.placements) == Counter(
        (p.set_id, p.size, p.piece_id) for p in m_U.placements
    )
    if mode == "one_way":
        assert all(p.angle == 0 for p in out_U.placements)
    elif mode == "bundle_one_way":
        for sid in (1, 2):
            angs = {p.angle for p in out_U.placements if p.set_id == sid}
            assert len(angs) == 1, f"bundle_one_way mixed angles {angs} in set {sid}"
    elif mode == "free_180" and custom:
        for p in out_U.placements:
            req_ang = _resolve_custom_angle(custom, p.size, p.piece_id)
            if req_ang is not None:
                assert p.angle == req_ang


def test_tail_repair_respects_locked_pieces_on_nonconvex_U():
    """Locked placements must remain untouched while unlocked tail pieces repair into the U cavity."""
    mods = _require_shapely()
    tail_repair = mods["tail_repair"]
    check_one_marker = mods["check_one_marker"]

    inst = load_instance(
        {
            "W": 210.0,
            "order": {"S": 1},
            "pieces": [
                {"id": "U", "size": "S", "quantity": 1, "vertices": U_BIG_CAVITY},
                {"id": "PLUG", "size": "S", "quantity": 1, "vertices": U_PLUG},
            ],
        },
        "u_locked",
    )
    pU, pPlug = inst.piece("S", "U"), inst.piece("S", "PLUG")
    locked_u = make_placement(pU, 0, 15.0, 5.0, marker_id=1, set_id=1, locked=True)
    free_plug = make_placement(pPlug, 0, 225.0, 0.0, marker_id=1, set_id=1, locked=False)
    m = Marker(1, {"S": 1}, [1], [locked_u, free_plug])
    assert check_one_marker(inst, m.ratio, m.placements, "free_180", strict=True).ok

    out = tail_repair.repair_marker_tail(inst, m, "free_180", time_s=2.0, max_k=2)
    assert out.length < m.length - 80.0
    assert check_one_marker(inst, out.ratio, out.placements, "free_180", strict=True).ok
    out_u = next(p for p in out.placements if p.piece_id == "U")
    assert out_u.locked is True
    assert out_u.tx == pytest.approx(15.0) and out_u.ty == pytest.approx(5.0)
