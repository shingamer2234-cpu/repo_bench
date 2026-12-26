"""R5 finisher upgrades tests: tail_repair, lbfgs_finisher, and pipeline 3-stage parallel slp_pass."""
from __future__ import annotations

import threading
import time

import numpy as np
import pytest

from finals_core import checker, nesting
from finals_core.nesting import lbfgs_finisher
from finals_core.nesting.fallback import check_one_marker
from finals_core.nesting.lbfgs_finisher import compact_marker_lbfgs, has_v2_kernel
from finals_core.nesting.tail_repair import repair_marker_tail
from finals_core.pipeline import _Run, solve_order
from finals_core.schema import (
    Limits,
    Marker,
    Solution,
    load_instance,
    make_placement,
    marker_length,
)


# ------------------------------------------------------------------------------------------------ helpers
def _strict_ok(inst, marker: Marker, mode: str, custom: dict[str, int] | None = None) -> bool:
    return check_one_marker(
        inst,
        marker.ratio,
        marker.placements,
        mode,
        custom if mode == "free_180" else None,
        marker_id=marker.marker_id,
        spreads=marker.spreads,
        strict=True,
    ).ok


def _rect(w: float, h: float) -> list[list[float]]:
    return [[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]]


def _aabb_kernel(offsets, vertices, radii, state, length, width, wall):
    """Pure-NumPy exact overlap + wall energy & analytic gradient for axis-aligned rectangles."""
    n = len(radii)
    grad = np.zeros_like(state)
    # Extract half-extents of each centered buffered rectangle
    hx = np.zeros(n)
    hy = np.zeros(n)
    for i in range(n):
        v = vertices[offsets[i] : offsets[i + 1]]
        hx[i] = 0.5 * (v[:, 0].max() - v[:, 0].min())
        hy[i] = 0.5 * (v[:, 1].max() - v[:, 1].min())

    cx = state[:, 0]
    cy = state[:, 1]
    val = 0.0

    # Wall penalties on [0, length] x [0, width]
    for i in range(n):
        x0, x1 = cx[i] - hx[i], cx[i] + hx[i]
        y0, y1 = cy[i] - hy[i], cy[i] + hy[i]
        if x0 < 0.0:
            v = -x0
            val += wall * v * v
            grad[i, 0] -= 2.0 * wall * v
        if x1 > length:
            v = x1 - length
            val += wall * v * v
            grad[i, 0] += 2.0 * wall * v
        if y0 < 0.0:
            v = -y0
            val += wall * v * v
            grad[i, 1] -= 2.0 * wall * v
        if y1 > width:
            v = y1 - width
            val += wall * v * v
            grad[i, 1] += 2.0 * wall * v

    # Pairwise rectangle intersection area & gradient
    for i in range(n):
        for j in range(i + 1, n):
            ox = min(cx[i] + hx[i], cx[j] + hx[j]) - max(cx[i] - hx[i], cx[j] - hx[j])
            if ox <= 0.0:
                continue
            oy = min(cy[i] + hy[i], cy[j] + hy[j]) - max(cy[i] - hy[i], cy[j] - hy[j])
            if oy <= 0.0:
                continue
            val += ox * oy
            # Subgradient wrt cx[i], cx[j]
            if cx[i] + hx[i] < cx[j] + hx[j] and cx[i] - hx[i] > cx[j] - hx[j]:
                pass
            elif cx[j] + hx[j] < cx[i] + hx[i] and cx[j] - hx[j] > cx[i] - hx[i]:
                pass
            elif cx[i] < cx[j]:
                grad[i, 0] += oy
                grad[j, 0] -= oy
            else:
                grad[i, 0] -= oy
                grad[j, 0] += oy
            if cy[i] + hy[i] < cy[j] + hy[j] and cy[i] - hy[i] > cy[j] - hy[j]:
                pass
            elif cy[j] + hy[j] < cy[i] + hy[i] and cy[j] - hy[j] > cy[i] - hy[i]:
                pass
            elif cy[i] < cy[j]:
                grad[i, 1] += ox
                grad[j, 1] -= ox
            else:
                grad[i, 1] -= ox
                grad[j, 1] += ox

    return float(val), grad


# ------------------------------------------------------------------------------------------------ exports
def test_nesting_exports():
    assert hasattr(nesting, "compact_marker_lbfgs")
    assert hasattr(nesting, "repair_marker_tail")
    assert "compact_marker_lbfgs" in nesting.__all__
    assert "repair_marker_tail" in nesting.__all__


# ------------------------------------------------------------------------------------------------ tail_repair
@pytest.mark.parametrize("mode", ["one_way", "bundle_one_way", "free_180"])
def test_tail_repair_fills_interior_cavity_all_modes(mode):
    """A marker with an interior cavity at x=[0,120], y=[105,205] and a tail piece at x=[220,280]."""
    inst = load_instance(
        {
            "W": 220.0,
            "order": {"S": 1},
            "pieces": [
                {"id": "A", "size": "S", "quantity": 1, "vertices": _rect(120.0, 100.0)},
                {"id": "B", "size": "S", "quantity": 1, "vertices": _rect(90.0, 210.0)},
                {"id": "C", "size": "S", "quantity": 1, "vertices": _rect(60.0, 80.0)},
            ],
        },
        "cavity_basic",
    )
    pA, pB, pC = inst.piece("S", "A"), inst.piece("S", "B"), inst.piece("S", "C")
    pls = [
        make_placement(pA, 0, 0.0, 0.0, marker_id=1, set_id=1),
        make_placement(pB, 0, 125.0, 0.0, marker_id=1, set_id=1),
        # Tail piece C sits out at x=220..280, leaving a huge cavity above A at x=0..120, y=100..220
        make_placement(pC, 0, 220.0, 0.0, marker_id=1, set_id=1),
    ]
    m = Marker(1, {"S": 1}, [1], pls)
    assert _strict_ok(inst, m, mode)
    assert m.length == pytest.approx(280.0)

    out = repair_marker_tail(inst, m, mode, time_s=2.0, max_k=4)
    assert _strict_ok(inst, out, mode)
    assert out.length < m.length - 50.0  # C moves into cavity -> length drops to ~215 mm
    assert out.meta.get("tail_repair", {}).get("accepted") is True
    assert [(p.set_id, p.size, p.piece_id) for p in out.placements] == [
        (p.set_id, p.size, p.piece_id) for p in m.placements
    ]
    if mode == "one_way":
        assert all(p.angle == 0 for p in out.placements)


def test_tail_repair_nonconvex_pocket_rotations_and_custom_angles():
    """An asymmetric L-bracket fixed piece has a non-convex pocket that ONLY fits the tail L-piece at 180 deg."""
    # Fixed big L-shape occupying bottom [0,160]x[0,60] and left [0,60]x[0,160]; pocket at [60,160]x[60,160]
    # Actually make the fixed piece a notched block so its bbox is [0,160]x[0,160], with an upper-right pocket:
    # At angle 0, tail piece T is an inverted-L (top bar + right bar -> fits at 180? Let's make T fit ONLY at 180).
    # Fixed piece F: [0,0]->[160,0]->[160,60]->[60,60]->[60,160]->[0,160] (bbox 160x160).
    # Tail piece T (at 0 deg): identical shape [0,0]->[95,0]->[95,45]->[45,45]->[45,95]->[0,95] (95x95).
    # Wait: T fits in [60,160]x[60,160] at BOTH 0 and 180 because 95 < 100!
    # Make F's pocket an irregular step so T ONLY fits at 180 deg inside [0,160]x[0,160]!
    # F covers: bottom [0,160]x[0,50], left [0,50]x[0,160], plus step [50,110]x[50,110].
    # Remaining inside [0,160]x[0,160] is an L-shaped pocket: [110,160]x[50,160] union [50,160]x[110,160]!
    # That pocket has a 108x108 bounding box [50,160]x[50,160] with bottom-left corner [50,110]x[50,110] BLOCKED.
    # At angle 0: T has bottom-left filled ([0,0]->[105,0]->[105,45]->[45,45]->[45,105]->[0,105]) -> COLLIDES with step!
    # At angle 180: T has top-right filled -> FITS PERFECTLY into the pocket inside x <= 160!
    big_f = [[0, 0], [160, 0], [160, 50], [110, 50], [110, 110], [50, 110], [50, 160], [0, 160]]
    tail_t = [[0, 0], [105, 0], [105, 45], [45, 45], [45, 105], [0, 105]]
    inst = load_instance(
        {
            "W": 165.0,
            "order": {"S": 1},
            "pieces": [
                {"id": "F", "size": "S", "quantity": 1, "vertices": big_f},
                {"id": "T", "size": "S", "quantity": 1, "vertices": tail_t},
            ],
        },
        "nonconvex_pocket",
    )
    pF, pT = inst.piece("S", "F"), inst.piece("S", "T")
    m = Marker(
        1,
        {"S": 1},
        [1],
        [
            make_placement(pF, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pT, 0, 165.0, 0.0, marker_id=1, set_id=1),
        ],
    )
    assert _strict_ok(inst, m, "free_180")
    assert m.length == pytest.approx(270.0)

    # 1. free_180: rotates T to 180 and tucks it into the concave pocket -> L drops from 270 to ~160!
    out_free = repair_marker_tail(inst, m, "free_180", time_s=2.5, max_k=2)
    assert _strict_ok(inst, out_free, "free_180")
    assert out_free.length < 180.0
    t_pl = next(p for p in out_free.placements if p.piece_id == "T")
    assert t_pl.angle == 180

    # 2. one_way: T cannot rotate to 180, so all placements must remain 0 deg and strictly valid
    out_one = repair_marker_tail(inst, m, "one_way", time_s=1.5, max_k=2)
    assert _strict_ok(inst, out_one, "one_way")
    assert all(p.angle == 0 for p in out_one.placements)

    # 3. free_180 with custom_piece_angles forcing T=0: must respect custom angle and stay valid
    out_custom = repair_marker_tail(inst, m, "free_180", time_s=1.5, custom_piece_angles={"T": 0}, max_k=2)
    assert _strict_ok(inst, out_custom, "free_180", {"T": 0})
    t_custom = next(p for p in out_custom.placements if p.piece_id == "T")
    assert t_custom.angle == 0


def test_tail_repair_bundle_one_way_partial_and_full_set():
    """bundle_one_way: partial set keeps its set angle; fully removed set may flip together."""
    big_f = [[0, 0], [160, 0], [160, 50], [110, 50], [110, 110], [50, 110], [50, 160], [0, 160]]
    tail_t = [[0, 0], [105, 0], [105, 45], [45, 45], [45, 105], [0, 105]]
    # Two sets: S has piece F (set 1), M has piece T (set 2) -> removing k=1 removes ALL of set 2!
    inst_full = load_instance(
        {
            "W": 165.0,
            "order": {"S": 1, "M": 1},
            "pieces": [
                {"id": "F", "size": "S", "quantity": 1, "vertices": big_f},
                {"id": "T", "size": "M", "quantity": 1, "vertices": tail_t},
            ],
        },
        "bundle_full",
    )
    m_full = Marker(
        1,
        {"S": 1, "M": 1},
        [1],
        [
            make_placement(inst_full.piece("S", "F"), 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(inst_full.piece("M", "T"), 0, 165.0, 0.0, marker_id=1, set_id=2),
        ],
    )
    out_full = repair_marker_tail(inst_full, m_full, "bundle_one_way", time_s=2.0, max_k=2)
    assert _strict_ok(inst_full, out_full, "bundle_one_way")
    assert out_full.length < 180.0
    assert next(p for p in out_full.placements if p.set_id == 2).angle == 180

    # Partial set: set 1 has 2 pieces (A fixed at 180, C at tail at 180) plus set 2 blocking.
    inst_part = load_instance(
        {
            "W": 220.0,
            "order": {"S": 1, "M": 1},
            "pieces": [
                {"id": "A", "size": "S", "quantity": 1, "vertices": _rect(120.0, 100.0)},
                {"id": "C", "size": "S", "quantity": 1, "vertices": _rect(60.0, 80.0)},
                {"id": "B", "size": "M", "quantity": 1, "vertices": _rect(90.0, 210.0)},
            ],
        },
        "bundle_partial",
    )
    # Place A at angle 180 covering [0,120]x[0,100] -> tx=120, ty=100; C at angle 180 covering [220,280]x[0,80]
    m_part = Marker(
        1,
        {"S": 1, "M": 1},
        [1],
        [
            make_placement(inst_part.piece("S", "A"), 180, 120.0, 100.0, marker_id=1, set_id=1),
            make_placement(inst_part.piece("M", "B"), 0, 125.0, 0.0, marker_id=1, set_id=2),
            make_placement(inst_part.piece("S", "C"), 180, 280.0, 80.0, marker_id=1, set_id=1),
        ],
    )
    assert _strict_ok(inst_part, m_part, "bundle_one_way")
    out_part = repair_marker_tail(inst_part, m_part, "bundle_one_way", time_s=2.0, max_k=2)
    assert _strict_ok(inst_part, out_part, "bundle_one_way")
    assert out_part.length < m_part.length - 50.0
    assert {p.angle for p in out_part.placements if p.set_id == 1} == {180}


def test_tail_repair_tight_marker_unchanged():
    """An already 100%-dense marker cannot be shortened and is returned unchanged."""
    inst = load_instance(
        {
            "W": 100.0,
            "order": {"S": 2},
            "pieces": [{"id": "R", "size": "S", "quantity": 1, "vertices": _rect(50.0, 100.0)}],
        },
        "tight",
    )
    pR = inst.piece("S", "R")
    m = Marker(
        1,
        {"S": 2},
        [1],
        [
            make_placement(pR, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pR, 0, 50.0, 0.0, marker_id=1, set_id=2),
        ],
    )
    out = repair_marker_tail(inst, m, "free_180", time_s=1.0, max_k=2)
    assert out is m


# ------------------------------------------------------------------------------------------------ lbfgs_finisher
def test_lbfgs_graceful_fallback_when_so_absent(monkeypatch):
    inst = load_instance(
        {
            "W": 100.0,
            "order": {"S": 2},
            "pieces": [{"id": "R", "size": "S", "quantity": 1, "vertices": _rect(40.0, 80.0)}],
        },
        "fallback_lbfgs",
    )
    pR = inst.piece("S", "R")
    m = Marker(
        1,
        {"S": 2},
        [1],
        [
            make_placement(pR, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pR, 0, 50.0, 0.0, marker_id=1, set_id=2),
        ],
    )
    monkeypatch.setattr(lbfgs_finisher, "_load_v2_kernel", lambda: None)
    out = compact_marker_lbfgs(inst, m, "free_180", time_s=2.0)
    assert out is m


def test_lbfgs_progressive_homotopy_and_binary_backoff():
    """Using pure-NumPy AABB kernel: tests multi-stage homotopy squeeze AND binary backoff on small slack."""
    inst = load_instance(
        {
            "W": 100.0,
            "order": {"S": 3},
            "pieces": [{"id": "R", "size": "S", "quantity": 1, "vertices": _rect(100.0, 90.0)}],
        },
        "homotopy_rect",
    )
    pR = inst.piece("S", "R")

    # Case 1: 4% horizontal slack -> should progress through multiple stages (0.4% -> 0.8% -> 1.5% -> 2.5%)
    m_loose = Marker(
        1,
        {"S": 3},
        [1],
        [
            make_placement(pR, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pR, 180, 206.0, 90.0, marker_id=1, set_id=2),  # occupies [106, 206]
            make_placement(pR, 0, 212.0, 0.0, marker_id=1, set_id=3),     # occupies [212, 312]
        ],
    )
    assert _strict_ok(inst, m_loose, "free_180")
    out1 = compact_marker_lbfgs(inst, m_loose, "free_180", time_s=3.0, kernel_fn=_aabb_kernel)
    assert _strict_ok(inst, out1, "free_180")
    assert out1.length < m_loose.length - 8.0
    assert [p.angle for p in out1.placements] == [0, 180, 0]
    assert out1.meta["lbfgs_v2"]["accepted"] is True
    assert out1.meta["lbfgs_v2"]["stages_accepted"] >= 3

    # Case 2: only 0.25% slack (0.75 mm on 300.75 mm) < first stage 0.4% (1.2 mm) -> binary backoff captures it!
    m_tiny = Marker(
        1,
        {"S": 3},
        [1],
        [
            make_placement(pR, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pR, 0, 100.40, 0.0, marker_id=1, set_id=2),
            make_placement(pR, 0, 200.80, 0.0, marker_id=1, set_id=3),
        ],
    )
    assert _strict_ok(inst, m_tiny, "one_way")
    out2 = compact_marker_lbfgs(inst, m_tiny, "one_way", time_s=3.0, kernel_fn=_aabb_kernel)
    assert _strict_ok(inst, out2, "one_way")
    assert out2.length < m_tiny.length - 0.3
    assert [p.angle for p in out2.placements] == [0, 0, 0]


def test_lbfgs_real_rust_kernel_when_compiled():
    """Runs against compiled libfast_v2.so on Linux CI; skips cleanly on Windows when absent."""
    if not has_v2_kernel():
        pytest.skip("libfast_v2.so not compiled in this environment")
    tri = [[0.0, 0.0], [100.0, 0.0], [0.0, 80.0]]
    inst = load_instance(
        {
            "W": 90.0,
            "order": {"S": 2},
            "pieces": [{"id": "T", "size": "S", "quantity": 1, "vertices": tri}],
        },
        "rust_tri",
    )
    pT = inst.piece("S", "T")
    # Two complementary right triangles with a 15 mm gap between them
    m = Marker(
        1,
        {"S": 2},
        [1],
        [
            make_placement(pT, 0, 0.0, 0.0, marker_id=1, set_id=1),
            make_placement(pT, 180, 120.0, 80.0, marker_id=1, set_id=2),
        ],
    )
    assert _strict_ok(inst, m, "free_180")
    out = compact_marker_lbfgs(inst, m, "free_180", time_s=3.0, custom_piece_angles=None)
    assert _strict_ok(inst, out, "free_180")
    assert out.length < m.length - 1.0
    assert [p.angle for p in out.placements] == [0, 180]


# ------------------------------------------------------------------------------------------------ pipeline slp_pass & max
def test_pipeline_slp_pass_3stage_parallel_monotone_and_custom_forwarding(monkeypatch):
    """Tests parallel slp_pass (workers=4), 3-stage monotonicity, invalid stage rejection, and custom_piece_angles."""
    inst = load_instance(
        {
            "W": 200.0,
            "order": {"S": 20, "M": 20},
            "pieces": [
                {"id": "R", "size": "S", "quantity": 1, "vertices": _rect(50.0, 80.0)},
                {"id": "R", "size": "M", "quantity": 1, "vertices": _rect(60.0, 80.0)},
            ],
        },
        "pipe_slp",
    )
    pS, pM = inst.piece("S", "R"), inst.piece("M", "R")
    # Two distinct markers with loose horizontal spacing (x=0 and x=120)
    m1 = Marker(
        1,
        {"S": 2},
        [10],
        [
            make_placement(pS, 180, 50.0, 80.0, marker_id=1, set_id=1),
            make_placement(pS, 180, 170.0, 80.0, marker_id=1, set_id=2),
        ],
    )
    m2 = Marker(
        2,
        {"M": 2},
        [10],
        [
            make_placement(pM, 180, 60.0, 80.0, marker_id=2, set_id=1),
            make_placement(pM, 180, 180.0, 80.0, marker_id=2, set_id=2),
        ],
    )

    seen_calls: list[tuple[str, int, dict | None]] = []
    lock = threading.Lock()

    def fake_tail(inst1, marker, mode, *, time_s=3.0, custom_piece_angles=None, **kw):
        with lock:
            seen_calls.append(("tail", marker.marker_id, custom_piece_angles))
        # Valid gain: shift 2nd piece left by 20 mm
        pls = [
            marker.placements[0],
            make_placement(
                inst1.piece(marker.placements[1].size, marker.placements[1].piece_id),
                marker.placements[1].angle,
                marker.placements[1].tx - 20.0,
                marker.placements[1].ty,
                marker_id=marker.marker_id,
                set_id=marker.placements[1].set_id,
            ),
        ]
        return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), pls, dict(marker.meta))

    def fake_lbfgs(inst1, marker, mode, *, time_s=4.0, custom_piece_angles=None, **kw):
        with lock:
            seen_calls.append(("lbfgs", marker.marker_id, custom_piece_angles))
        # Deliberately return an INVALID overlapping placement: must be rejected while keeping tail's gain!
        bad_pls = [
            marker.placements[0],
            make_placement(
                inst1.piece(marker.placements[1].size, marker.placements[1].piece_id),
                marker.placements[1].angle,
                marker.placements[0].tx,
                marker.placements[0].ty,
                marker_id=marker.marker_id,
                set_id=marker.placements[1].set_id,
            ),
        ]
        return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), bad_pls, dict(marker.meta))

    def fake_slp_legacy_sig(inst1, marker, mode, *, time_s=5.0, target_gap=0.02, min_accept_gap=None):
        """Legacy signature without `custom_piece_angles` (matching test_pipeline_e2e fake)."""
        with lock:
            seen_calls.append(("slp", marker.marker_id, None))
        # Valid additional gain: shift 2nd piece left by another 10 mm
        pls = [
            marker.placements[0],
            make_placement(
                inst1.piece(marker.placements[1].size, marker.placements[1].piece_id),
                marker.placements[1].angle,
                marker.placements[1].tx - 10.0,
                marker.placements[1].ty,
                marker_id=marker.marker_id,
                set_id=marker.placements[1].set_id,
            ),
        ]
        return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), pls, dict(marker.meta))

    monkeypatch.setattr(nesting, "repair_marker_tail", fake_tail)
    monkeypatch.setattr(nesting, "compact_marker_lbfgs", fake_lbfgs)
    monkeypatch.setattr(nesting, "compact_marker_slp", fake_slp_legacy_sig)

    run = _Run(
        inst,
        "free_180",
        Limits(),
        profile="max",
        seed=0,
        custom_piece_angles={"R": 180},
        time_budget_s=20.0,
        progress=None,
        options={"workers": 4, "slp": True},
    )
    try:
        base_sol = Solution([m1, m2], meta={"strategy": "max_efficiency"})
        base_pr = run.grade(base_sol, "max_efficiency", composed=False)
        assert base_pr.valid
        better = run.slp_pass(base_pr)
        assert better is not None and better.valid
        assert better.strategy == "max_efficiency+slp"
        # Both markers gained 20 (tail) + 10 (slp) = 30 mm each; invalid lbfgs was safely skipped
        assert better.fabric_mm == pytest.approx(base_pr.fabric_mm - 10 * 30.0 - 10 * 30.0, abs=1e-3)
        assert better.notes["finisher_stages"] == {
            1: ["repair_marker_tail", "compact_marker_slp"],
            2: ["repair_marker_tail", "compact_marker_slp"],
        }
        # Verify custom_piece_angles was forwarded to tail and lbfgs, while legacy slp did not raise TypeError
        tail_customs = [c for st, _, c in seen_calls if st == "tail"]
        lbfgs_customs = [c for st, _, c in seen_calls if st == "lbfgs"]
        slp_seen = [st for st, _, _ in seen_calls if st == "slp"]
        assert tail_customs == [{"R": 180}, {"R": 180}]
        assert lbfgs_customs == [{"R": 180}, {"R": 180}]
        assert len(slp_seen) == 2
        assert run.timings["slp_s"] >= 0.0
    finally:
        run.close()


def test_pipeline_max_profile_backward_compatibility(monkeypatch):
    """Verify profile='max' with slp=True preserves incumbent events, limits_from, OUT.json schema, and >=3 plans."""
    inst = load_instance(
        {
            "W": 500.0,
            "order": {"S": 60, "M": 90, "L": 45},
            "pieces": [
                {"id": "A", "size": s, "quantity": 1, "vertices": _rect(100.0, 100.0)}
                for s in ("S", "M", "L")
            ],
        },
        "max_compat",
    )

    def fast_nest(instance, req):
        time.sleep(0.01)
        return nesting.shelf_nest(instance, req)

    monkeypatch.setattr(nesting, "nest_marker", fast_nest)
    incumbents = []
    res = solve_order(
        inst,
        "free_180",
        profile="max",
        time_budget_s=4.0,
        progress=lambda ev: incumbents.append(ev) if ev["event"] == "incumbent" else None,
        options={"workers": 4, "slp": True},
    )
    assert res.best.valid
    assert len(res.plans) >= 3
    assert incumbents and all("markers" in ev for ev in incumbents)
    doc = res.best.solution.to_output_json()
    assert list(doc.keys()) == ["markers", "placements"]
    rep = checker.check_solution(inst, doc, "free_180", res.effective_limits, strict=True)
    assert rep.ok, rep.violations[:3]
    assert res.proposed_limits.max_plies is not None
    assert res.proposed_limits.max_sets is not None
    assert res.proposed_limits.max_table_len is not None
