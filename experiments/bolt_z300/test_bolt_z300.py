"""Fast local unit tests for BOLT-Z300 harness and pure geometry/DP components.

Does NOT run any solver or touch locked data.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

EXP_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXP_DIR.parent.parent
sys.path.insert(0, str(EXP_DIR))
sys.path.insert(0, str(REPO_ROOT / "experiments" / "hybrid_v1" / "frozen" / "vinh"))

import build_configs as bc
from orientation import OrientationPolicy
import report_pairs as rp
import slp_compact as slp
import super_piece as sp_mod
import tile_v2 as tv2
import v1_300
from validate_layout import Piece, read_problem


def _make_rect_tile(sets: int, width: float, height: float, notch: float = 0.0, tag: str = "t") -> tv2.Tile:
    # Build a synthetic notched rectangle tile to test 0/180 interlocking & Viterbi DP.
    if notch > 0:
        verts = [
            [0.0, 0.0],
            [width, 0.0],
            [width, height * 0.4],
            [width - notch, height * 0.4],
            [width - notch, height],
            [0.0, height],
        ]
    else:
        verts = [[0.0, 0.0], [width, 0.0], [width, height], [0.0, height]]
    pieces = {"p0": Piece(quantity=1, area=width * height, vertices=[tuple(v) for v in verts])}
    layout = {"placements": [{"piece_id": "p0", "set_id": 1, "vertices": verts}]}
    placed = [("p0", 0.0, 0.0, 0.0)]
    return tv2.Tile(
        sets=sets,
        extent=width,
        layout=layout,
        pieces=pieces,
        width=height + 1.0,
        placed_tuples=placed,
        allow_180_flip=True,
        counts={"p0": sets},
        tag=tag,
    )


class TestBoltZ300(unittest.TestCase):
    def test_orientation_modes(self):
        square = [[0.0, 0.0], [10.0, 0.0], [10.0, 5.0], [0.0, 5.0]]
        pz = OrientationPolicy("Z")
        self.assertTrue(pz.allow_180_flip)
        self.assertTrue(pz.continuous_allowed)
        self.assertIn(0.0, pz.discrete_angles_for_polygon(square))
        self.assertEqual(pz.sparrow_i1_rotation_spec({"vertices": square}), {"mode": "continuous"})

        pb = OrientationPolicy("B", tilt_deg=2.0)
        self.assertTrue(pb.allow_180_flip)
        self.assertFalse(pb.continuous_allowed)
        self.assertIn(180.0, pb.discrete_angles_for_polygon(square))

        ps = OrientationPolicy("S", tilt_deg=0.0)
        self.assertFalse(ps.allow_180_flip)
        self.assertEqual(ps.discrete_angles_for_polygon(square), [0.0])

    def test_viterbi_sequence_beats_greedy_and_matches_bruteforce(self):
        # Asymmetric notched tiles interlock tightly when flipped 180 deg!
        t1 = _make_rect_tile(1, 100.0, 100.0, notch=30.0, tag="t1")
        t2 = _make_rect_tile(2, 180.0, 100.0, notch=40.0, tag="t2")
        chain = tv2.ChainEngine(seam=1.014)
        seq = [t1, t2, t1, t2]
        dp_len, offs, vars_ = chain.build_sequence(seq)

        # Brute-force all 2^4 = 16 orientation assignments
        bf_best = math.inf
        for combo in itertools.product((0, 1), repeat=len(seq)):
            off = 0.0
            for a, va, b, vb in zip(seq, combo, seq[1:], combo[1:]):
                off += chain.advance(a, va, b, vb)
            bf_best = min(bf_best, off + seq[-1].extent)
        self.assertAlmostEqual(dp_len, bf_best, places=6)
        self.assertEqual(len(offs), len(seq))
        self.assertEqual(len(vars_), len(seq))
        # Notched interlocking must be strictly shorter than flat extent sum
        self.assertLess(dp_len, sum(t.extent for t in seq) - 20.0)

    def test_global_dp_finds_optimal_mix(self):
        t1 = _make_rect_tile(1, 110.0, 100.0, notch=10.0, tag="k1")
        t2 = _make_rect_tile(2, 190.0, 100.0, notch=35.0, tag="k2")
        t3 = _make_rect_tile(3, 275.0, 100.0, notch=30.0, tag="k3")
        chain = tv2.ChainEngine(seam=1.014)
        dp_map = chain.dp_global([t1, t2, t3], max_sets=5)
        self.assertIn(5, dp_map)
        best_len, seq_t, seq_o, seq_v = dp_map[5]
        self.assertEqual(sum(t.sets for t in seq_t), 5)
        # Verify exact match with sequence builder
        check_len, _, _ = chain.build_sequence(seq_t)
        self.assertAlmostEqual(best_len, check_len, places=6)

    def test_complementary_inventories_exact_sum(self):
        pieces = {
            "big1": Piece(quantity=2, area=50000.0),
            "big2": Piece(quantity=3, area=42000.0),
            "med1": Piece(quantity=2, area=18000.0),
            "sml1": Piece(quantity=4, area=5000.0),
        }
        res = tv2.build_complementary_inventories(pieces, pair_sets=4, skew=0.70)
        self.assertIsNotNone(res)
        inv_a, inv_b = res
        for pid, p in pieces.items():
            self.assertEqual(inv_a[pid] + inv_b[pid], 4 * p.quantity)
        # Largest type should be skewed (not 50/50)
        self.assertNotEqual(inv_a["big1"], inv_b["big1"])

    def test_v1_300_patching_and_hashes(self):
        frozen = REPO_ROOT / "experiments" / "hybrid_v1" / "frozen"
        dev_in = REPO_ROOT / "bench" / "data" / "dev" / "set_000153.json"
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            fake_patched = tdp / "patched"
            fake_patched.mkdir()
            work = tdp / "v1_work"
            v1_300.build_v1_300_workdir(frozen, fake_patched, work, dev_in, seed=42, budget=300)
            hashes = json.loads((work / "hashes.json").read_bytes())
            self.assertEqual(hashes["checker/checker.py"], v1_300.CHECKER_SHA256)
            self.assertIn("budget=300,", (work / "compare.py").read_text(encoding="utf-8"))
            self.assertIn("C3_HARD_END_S = 257.5", (work / "solver/parity_i1/parity_i1.py").read_text(encoding="utf-8"))

    def test_build_dev_plan_matches_smoke3_and_dev30(self):
        smoke = bc.build_dev_plan(REPO_ROOT, seeds=[42], budget=300, smoke=True)
        self.assertEqual(len(smoke["jobs"]), 3)
        self.assertEqual([j["case"] for j in smoke["jobs"]], ["set_000153", "set_000673", "set_000907"])
        dev30 = bc.build_dev_plan(REPO_ROOT, seeds=[42], budget=300, smoke=False)
        self.assertEqual(len(dev30["jobs"]), 30)
        self.assertEqual(len({j["family"] for j in dev30["jobs"]}), 30)

    def test_bootstrap_ci(self):
        rows = [
            {"spec": {"family": f"f{i}"}, "dn": 1 if i % 2 == 0 else 0, "dp": 2.0 if i % 2 == 0 else 0.0}
            for i in range(30)
        ]
        ci = rp.family_bootstrap_ci(rows, iters=2000, seed=1)
        self.assertGreater(ci["delta_coverage_pp_ci95"][0], 0.0)
        self.assertGreater(ci["p_positive"], 0.99)

    def test_super_piece_discovery_and_exact_dissolve(self):
        from dataclasses import dataclass
        from shapely.geometry import Polygon

        @dataclass
        class _FakeItem:
            id: str
            rotation: float
            translation: tuple[float, float]
            reflected: bool = False

        # Tapered trapezoid / L-shape trouser-like polygon that nests head-to-toe!
        verts = [(0.0, 0.0), (200.0, 0.0), (200.0, 35.0), (60.0, 55.0), (50.0, 120.0), (0.0, 120.0)]
        poly = Polygon(verts)
        piece = Piece(quantity=2, area=poly.area, vertices=verts)
        spec = sp_mod.find_best_super_pair("leg", piece, "leg", piece, strip_width=1500.0)
        self.assertIsNotNone(spec)
        assert spec is not None
        self.assertGreater(spec.gain_ratio, 1.05)
        sp_poly = Polygon(spec.vertices)
        self.assertTrue(sp_poly.is_valid and sp_poly.exterior.is_ccw)

        # Place super-piece at arbitrary angle + translation, dissolve, and verify exact containment & clearance!
        rot_s, tx_s, ty_s = 37.5, 412.3, 215.7
        placed = [_FakeItem(spec.super_id, rot_s, (tx_s, ty_s))]
        dissolved = sp_mod.dissolve_placed_items(placed, {spec.super_id: spec})
        self.assertIsNotNone(dissolved)
        assert dissolved is not None
        self.assertEqual(len(dissolved), 2)

        def _world_poly(vlist, deg, dx, dy):
            return Polygon(sp_mod._rot_pts(vlist, deg, dx, dy))

        sp_world = _world_poly(spec.vertices, rot_s, tx_s, ty_s)
        p0 = _world_poly(verts, dissolved[0][1], dissolved[0][2], dissolved[0][3])
        p1 = _world_poly(verts, dissolved[1][1], dissolved[1][2], dissolved[1][3])
        self.assertGreaterEqual(p0.distance(p1), sp_mod.PAIR_GAP - 1e-4)
        self.assertTrue(sp_world.buffer(1e-3).contains(p0))
        self.assertTrue(sp_world.buffer(1e-3).contains(p1))

        # Also test discovery on a real dev case (set_000153) — fast geometry check only!
        dev_data = json.loads((REPO_ROOT / "bench" / "data" / "dev" / "set_000153.json").read_text(encoding="utf-8"))
        _, w, dev_pieces = read_problem(dev_data)
        counts = {pid: p.quantity * 4 for pid, p in dev_pieces.items()}
        sel, rem = sp_mod.discover_super_pairs(dev_pieces, counts, w, max_pairs=2)
        # Verify exact piece conservation across super-pieces + remaining counts
        recon = dict(rem)
        for sp, cnt in sel:
            for mem in sp.members:
                recon[mem.piece_id] = recon.get(mem.piece_id, 0) + cnt
        self.assertEqual(recon, counts)

    def test_edge12_orientation(self):
        # Slanted triangle where longest edge differs from MBR axis
        tri = [(0.0, 0.0), (100.0, 0.0), (30.0, 50.0)]
        pz = OrientationPolicy("Z")
        a8 = pz.discrete_angles_for_polygon(tri, include_long_edge=False)
        a12 = pz.discrete_angles_for_polygon(tri, include_long_edge=True)
        self.assertGreaterEqual(len(a12), len(a8))

    def test_slp_compactor_shrinks_and_preserves_margin(self):
        from shapely.geometry import Polygon

        # 4 staggered rectangles with 5 mm horizontal gaps -> SLP must pack them tightly to ~1.0006 mm gap!
        verts = [(0.0, 0.0), (40.0, 0.0), (40.0, 30.0), (0.0, 30.0)]
        pieces = {"r": Piece(quantity=4, area=1200.0, vertices=verts)}
        placed = [
            ("r", 0.0, 0.0, 0.0),
            ("r", 0.0, 46.0, 5.0),
            ("r", 0.0, 92.0, 2.0),
            ("r", 0.0, 138.0, 8.0),
        ]
        out_t, out_ext, st = slp.slp_compact_strip(
            placed, pieces, width=50.0, target_length=160.0, allow_rotation=True, max_iters=10, time_budget_s=3.0
        )
        self.assertLess(out_ext, 178.0 - 10.0)
        self.assertGreater(st["gain_mm"], 10.0)
        # Verify exact pairwise clearance >= MIN_ACCEPT_GAP
        polys = [Polygon(slp._transform_poly(slp.np.asarray(verts), a, tx, ty)) for _, a, tx, ty in out_t]
        for i in range(len(polys)):
            for j in range(i + 1, len(polys)):
                self.assertGreaterEqual(polys[i].distance(polys[j]), slp.MIN_ACCEPT_GAP - 1e-6)

    def test_reverse_chain_180_exact_geometry(self):
        from shapely.geometry import Polygon

        # Verify reverse_chain_180 preserves total extent, piece counts, and >= SEAM clearance!
        verts = [(0.0, 0.0), (50.0, 0.0), (35.0, 40.0), (0.0, 40.0)]
        pieces = {"p": Piece(quantity=1, area=1700.0, vertices=verts)}
        lay1, pt1, ext1, _ = tv2._layout_from_placed_tuples([("p", 0.0, 0.0, 0.0)], pieces)
        t1 = tv2.Tile(1, ext1, lay1, pieces, 60.0, pt1, allow_180_flip=True, tag="t1")
        t2 = tv2.Tile(1, ext1, lay1, pieces, 60.0, pt1, allow_180_flip=True, tag="t2")
        ch = tv2.ChainEngine(seam=tv2.SEAM)
        tot_len, offs, vars_ = ch.build_sequence([t1, t2])
        rev_t, rev_o, rev_v = tv2.reverse_chain_180([t1, t2], offs, vars_)
        self.assertEqual(len(rev_t), 2)
        rev_flat, rev_ext = tv2.chain_to_placed_tuples(rev_t, rev_o, rev_v, pieces, add_circle_slack=False)
        self.assertAlmostEqual(rev_ext, tot_len, places=5)
        lay_rev, _, ext_rev, max_y_rev = tv2._layout_from_placed_tuples(rev_flat, pieces)
        self.assertAlmostEqual(ext_rev, tot_len, places=5)
        self.assertLessEqual(max_y_rev, 60.0 + 1e-6)
        polys = [Polygon(pl["vertices"]) for pl in lay_rev["placements"]]
        self.assertGreaterEqual(polys[0].distance(polys[1]), tv2.SEAM - 1e-4)

    def test_horizontal_band_rotate_roundtrip_checker_valid(self):
        import trial as tr_mod
        from checker import check as checker_check

        # Asymmetric non-convex L-polygon + circle placed in rotated [0, W] x [0, L] frame,
        # then unrotated back to [0, L] x [0, W] must pass exact checker with n=1!
        prob = {
            "L": 6000,
            "W": 1500,
            "pieces": [
                {"id": "L1", "quantity": 1, "vertices": [[0.0, 0.0], [120.0, 0.0], [120.0, 40.0], [40.0, 40.0], [40.0, 90.0], [0.0, 90.0]]},
                {"id": "C1", "quantity": 1, "radius": 30},
            ],
        }
        rot_prob = tr_mod.rotate_instance_w_gt_l(prob)
        self.assertEqual(rot_prob["L"], 1500.0)
        self.assertEqual(rot_prob["W"], 6000.0)
        _, _, rot_pieces = read_problem(rot_prob)
        lay_rot, _, ext_rot, max_y_rot = tv2._layout_from_placed_tuples(
            [("L1", 0.0, 10.0, 200.0), ("C1", 0.0, 250.0, 400.0)],
            rot_pieces,
        )
        self.assertLessEqual(ext_rot, 1500.0)
        self.assertLessEqual(max_y_rot, 6000.0)
        unrot = tr_mod.unrotate_output_w_gt_l(lay_rot, 6000.0)
        verdict = checker_check(prob, unrot)
        self.assertTrue(verdict["valid"], verdict)
        self.assertEqual(verdict["n"], 1)


if __name__ == "__main__":
    unittest.main()
