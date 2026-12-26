"""Render tool: statement examples 1 and 2 produce one PNG per marker (conftest fixtures ex1 / ex2)."""
from __future__ import annotations

import json

from finals_core.schema import Solution
from finals_core.tools import render

PNG_MAGIC = b"\x89PNG"


def test_render_ex2_all_markers(ex2, tmp_path):
    inst, out = ex2
    paths = render.render_solution(inst, out, tmp_path)
    assert [p.name for p in paths] == [f"ex2_m{i}.png" for i in (1, 2, 3, 4)]
    for p in paths:
        assert p.read_bytes()[:4] == PNG_MAGIC and p.stat().st_size < 200_000


def test_render_ex1_marker_filter_and_180(ex1, tmp_path):
    inst, out = ex1
    sol = Solution.from_output_json(inst, out)
    assert any(pl.angle == 180 for pl in sol.markers[0].placements)  # set 2 is rotated in the example
    paths = render.render_solution(inst, out, tmp_path, marker=1, set_ids=True)
    assert len(paths) == 1 and paths[0].exists()
    stats = render.marker_stats(inst, sol.markers[0])
    assert stats["n_180"] == 1 and stats["plies"] == 30 and abs(stats["length_m"] - 0.184) < 1e-9
    # S 60x80 x2 + M 64x84 = 4800*2 + 5376 = 14976 over W * L = 1500 * 184
    assert abs(stats["efficiency_pct"] - 100 * 14976 / (1500 * 184)) < 1e-9
    assert "ratio" in render.marker_title(inst, sol.markers[0]) and "30" in render.marker_title(inst, sol.markers[0])


def test_cli_and_unknown_marker(ex1, tmp_path):
    inst, out = ex1
    (tmp_path / "in.json").write_text(json.dumps({"W": inst.W, "order": inst.order, "pieces": [
        {"id": p.id, "size": p.size, "quantity": p.quantity, "vertices": [list(v) for v in p.vertices]}
        for p in inst.pieces]}))
    (tmp_path / "out.json").write_text(json.dumps(out))
    args = [str(tmp_path / "in.json"), str(tmp_path / "out.json"), "--png-dir", str(tmp_path / "png")]
    assert render.main(args) == 0
    assert len(list((tmp_path / "png").glob("*.png"))) == 1
    assert render.main(args + ["--marker", "9"]) == 2
