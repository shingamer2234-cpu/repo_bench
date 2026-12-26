"""Round 4 unit tests: multi-core scaling, mode-dominance slots, L-BFGS-B finisher, and tournament polish."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from finals_core import pipeline, polish
from finals_core.nesting import lbfgs_finisher
from finals_core.schema import Instance, Marker, Piece, make_placement, marker_length, ratio_key


def test_r4_multicore_concurrency_scaling():
    assert pipeline.concurrency_plan(2) == (1, 2)
    assert pipeline.concurrency_plan(8) == (2, 4)
    assert pipeline.concurrency_plan(12) == (3, 4)
    assert pipeline.concurrency_plan(16, max_conc=16) == (4, 4)
    assert pipeline.concurrency_plan(32, max_conc=16) == (8, 4)
    assert pipeline.concurrency_plan(64, max_conc=16) == (16, 4)
    assert pipeline.concurrency_plan(128, max_conc=16) == (16, 8)


def test_r4_mode_dominance_slot_variants():
    ratio = {"S": 2, "M": 2}
    t = polish.PolishTarget(ratio_key(ratio), ratio, 50, None, 100000.0)

    v_bundle = polish._slot_variants(t, "bundle_one_way", 0, include_subset_modes=True)
    assert any(v["mode"] == "one_way" and v["label"] == "sub_one_way" for v in v_bundle)

    v_free = polish._slot_variants(t, "free_180", 0, include_subset_modes=True, has_custom_angles=False)
    modes_free = [v["mode"] for v in v_free]
    assert "bundle_one_way" in modes_free and "one_way" in modes_free

    # With custom_piece_angles in free_180, never inject conflicting subset modes
    v_free_custom = polish._slot_variants(t, "free_180", 0, include_subset_modes=True, has_custom_angles=True)
    assert all(v["mode"] == "free_180" for v in v_free_custom)


def test_r4_lbfgs_finisher_preserves_exact_0_180_and_shrinks():
    p_s = Piece("R1", "S", 1, ((0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)))
    inst = Instance("toy", 300.0, {"S": 2}, (p_s,))
    # Place 2 copies with 20 mm gap between them (total length = 220 mm, can easily shrink to ~215 mm!)
    pl1 = make_placement(p_s, 0, 0.0, 10.0, marker_id=1, set_id=1)
    pl2 = make_placement(p_s, 180, 220.0, 110.0, marker_id=1, set_id=2)
    m = Marker(1, {"S": 2}, [1], [pl1, pl2])
    assert abs(marker_length(m.placements) - 220.0) < 1e-6

    # Synthetic quadratic kernel that pulls both pieces inside [0, L_pad] without overlapping
    def mock_eval(offsets, vertices, radii, shifted, L_pad, W_pad, wall):
        # Target centers: piece 0 at (55, 60), piece 1 at (L_pad - 55, 60)
        targets = np.array([[55.0, 60.0], [max(165.0, L_pad - 55.0), 60.0]])
        diff = shifted[:, :2] - targets
        val = float(0.5 * np.sum(diff ** 2))
        grad = np.zeros_like(shifted)
        grad[:, :2] = diff
        return val, grad

    out = lbfgs_finisher.compact_marker_lbfgs(
        inst, m, "bundle_one_way", time_s=3.0, step_frac=0.01, max_steps=3, kernel_fn=mock_eval
    )
    assert out.length < m.length - 1.0
    assert [p.angle for p in out.placements] == [0, 180]
    assert out.meta.get("lbfgs_v2", {}).get("accepted") is True


def test_r4_profiles_and_defaults():
    assert "finals_180" in pipeline.PROFILES and "finals_300" in pipeline.PROFILES
    opts = pipeline._Opts()
    assert opts.sep_mm == 0.005
    assert opts.polish_top_plans == 2
    assert opts.subset_modes is True
    assert opts.lbfgs_finish is True
    assert (Path(lbfgs_finisher.__file__).parent / "kernel_v2.rs").is_file()
