"""SA-4 tests: shelf fallback, lock re-nest, SLP finisher. Fast by default (< 60 s); numbers print with `pytest -s`."""
from __future__ import annotations

import os
from pathlib import Path
import random
import subprocess
import sys
import time

import pytest

from finals_core.nesting.compact_finisher import compact_marker_slp
from finals_core.nesting.fallback import (_stage1_columns, check_one_marker, expand_sets, get_shape, shelf_nest)
from finals_core.nesting.lock_renest import _path_a, pin_supported, renest_with_locks
from finals_core.nesting.spyrrow_engine import NestError, NestRequest
from finals_core.schema import MODES, Marker, load_instance, make_placement, marker_length

DATASETS = ["228", "232161", "282626", "44720", "54304", "9968", "IN51", "PPJ-QJM-002-100CT", "V3207-BLUE",
            "Z80252", "dev3-105-pcs"]


def ratio_of(inst, n_sets: int) -> dict[str, int]:
    """n_sets sets spread over the sizes in S, M, L, XL order."""
    sizes = inst.sizes()
    r: dict[str, int] = {}
    for i in range(n_sets):
        s = sizes[i % len(sizes)]
        r[s] = r.get(s, 0) + 1
    return r


def columns_marker(inst, ratio, angles_by_set=None, marker_id=1) -> Marker:
    """A loose, valid-by-construction layout: bounding-box columns (optionally one angle per set)."""
    items = expand_sets(inst, ratio)
    shapes = [get_shape(p, (angles_by_set or {}).get(sid, 0)) for sid, _, p in items]
    pos, _ = _stage1_columns(shapes, inst.W, 0.02, lambda s: (-s.h, -s.w))
    pls = []
    for (sid, _, p), sh, (x, y) in zip(items, shapes, pos):
        tx, ty = sh.tx_ty(x, y)
        pls.append(make_placement(p, sh.angle, tx, ty, marker_id=marker_id, set_id=sid))
    return Marker(marker_id, dict(ratio), [1], pls)


def strict_ok(inst, marker, mode, custom=None) -> bool:
    return check_one_marker(inst, marker.ratio, marker.placements, mode, custom, marker_id=marker.marker_id,
                            spreads=marker.spreads).ok


# ------------------------------------------------------------------------------------------------ shelf_nest
@pytest.mark.parametrize("name", DATASETS)
@pytest.mark.parametrize("mode", MODES)
def test_shelf_valid_small_ratio(datasets, name, mode):
    inst = datasets[name]
    for n_sets in (1, 2):
        ratio = ratio_of(inst, n_sets)
        res = shelf_nest(inst, NestRequest(ratio, mode, 2.0))
        rep = check_one_marker(inst, ratio, res.placements, mode, marker_id=0)
        assert rep.ok, rep.violations[:3]
        assert res.length > 0 and 0 < res.efficiency < 1
        assert {p.set_id for p in res.placements} == set(range(1, n_sets + 1))
        assert res.engine == "shelf-fallback"


@pytest.mark.parametrize("name", DATASETS)
def test_shelf_six_sets_fast_and_valid(datasets, name, capsys):
    inst = datasets[name]
    ratio = ratio_of(inst, 6)
    t = time.perf_counter()
    res = shelf_nest(inst, NestRequest(ratio, "free_180", 3.0))
    dt = time.perf_counter() - t
    assert dt < 3.0, f"{name}: {dt:.2f} s"
    assert check_one_marker(inst, ratio, res.placements, "free_180", marker_id=0).ok
    with capsys.disabled():
        print(f"\n[shelf] {name:18s} {ratio} L={res.length:8.1f} eff={100 * res.efficiency:5.1f}% "
              f"(columns only: {res.meta['stage1_length']:8.1f}) {dt:.2f}s")


def test_shelf_custom_angles_and_modes(datasets):
    inst = datasets["228"]
    ratio = {"S": 1, "M": 1}
    pid = inst.pieces_of("S")[0].id
    res = shelf_nest(inst, NestRequest(ratio, "free_180", 2.0, custom_piece_angles={pid: 180}))
    assert check_one_marker(inst, ratio, res.placements, "free_180", {pid: 180}, marker_id=0).ok
    assert all(p.angle == 180 for p in res.placements if p.piece_id == pid)
    one = shelf_nest(inst, NestRequest(ratio, "one_way", 2.0))
    assert all(p.angle == 0 for p in one.placements)
    # max_len flag
    tight = shelf_nest(inst, NestRequest(ratio, "one_way", 2.0, max_len=10.0))
    assert tight.feasible is False and one.feasible is True


def test_shelf_wide_pieces(datasets):
    """dev3 pieces are 1435 mm wide (W 1500); 9968 has W = 1390."""
    dev3 = datasets["dev3-105-pcs"]
    assert max(p.bbox[3] - p.bbox[1] for p in dev3.pieces) > 1400 or max(p.bbox[2] - p.bbox[0] for p in dev3.pieces) > 1400
    for name in ("dev3-105-pcs", "9968"):
        inst = datasets[name]
        res = shelf_nest(inst, NestRequest(ratio_of(inst, 3), "free_180", 2.0))
        assert check_one_marker(inst, ratio_of(inst, 3), res.placements, "free_180", marker_id=0).ok
    assert datasets["9968"].W == 1390


# ----------------------------------------------------------------------------------------------- lock renest
@pytest.mark.parametrize("name,mode", [("228", "free_180"), ("Z80252", "one_way"), ("9968", "free_180"),
                                       ("dev3-105-pcs", "one_way"), ("V3207-BLUE", "bundle_one_way")])
def test_renest_locks_20_percent(datasets, name, mode, capsys):
    inst = datasets[name]
    ratio = ratio_of(inst, 3)
    m = columns_marker(inst, ratio)
    n = len(m.placements)
    locked = random.Random(7).sample(range(n), max(1, n // 5))
    if mode == "bundle_one_way":  # a lock must not split a set across angles: all angles are 0 here, fine
        pass
    t = time.perf_counter()
    out = renest_with_locks(inst, m, locked, mode, time_s=4.0)
    dt = time.perf_counter() - t
    for i in locked:
        assert out.placements[i].vertices == m.placements[i].vertices
        assert (out.placements[i].angle, out.placements[i].tx, out.placements[i].ty) == \
               (m.placements[i].angle, m.placements[i].tx, m.placements[i].ty)
        assert out.placements[i].locked
    assert [(p.set_id, p.size, p.piece_id) for p in out.placements] == \
           [(p.set_id, p.size, p.piece_id) for p in m.placements]
    assert strict_ok(inst, out, mode)
    assert out.length <= m.length + 1e-6
    assert (out.marker_id, out.ratio, out.spreads) == (m.marker_id, m.ratio, m.spreads)
    assert not any(p.locked for p in m.placements), "input marker must stay untouched"
    with capsys.disabled():
        print(f"\n[renest] {name:14s} {mode:15s} n={n} locked={len(locked)} L {m.length:8.1f} -> {out.length:8.1f} "
              f"({out.meta['renest']['engine']}, B only {out.meta['renest']['length_b']:.1f}) {dt:.2f}s")


def test_renest_bundle_whole_set_locked_and_angle_kept(datasets):
    inst = datasets["Z80252"]
    ratio = ratio_of(inst, 3)  # S, M, L
    m = columns_marker(inst, ratio, angles_by_set={1: 180, 2: 0, 3: 180})
    assert strict_ok(inst, m, "bundle_one_way")
    whole = [i for i, p in enumerate(m.placements) if p.set_id == 1]
    out = renest_with_locks(inst, m, whole, "bundle_one_way", time_s=3.0)
    assert all(out.placements[i].vertices == m.placements[i].vertices for i in whole)
    assert strict_ok(inst, out, "bundle_one_way")
    # one locked piece of set 3 (angle 180): every other piece of set 3 keeps 180
    one = [next(i for i, p in enumerate(m.placements) if p.set_id == 3)]
    out2 = renest_with_locks(inst, m, one, "bundle_one_way", time_s=3.0)
    assert {p.angle for p in out2.placements if p.set_id == 3} == {180}
    assert out2.placements[one[0]].vertices == m.placements[one[0]].vertices
    assert strict_ok(inst, out2, "bundle_one_way")


def test_renest_shortens_loose_layout_and_edge_cases(datasets):
    inst = datasets["228"]
    ratio = ratio_of(inst, 2)
    m = columns_marker(inst, ratio)
    out = renest_with_locks(inst, m, [0], "free_180", time_s=3.0)
    assert out.length < m.length - 100.0  # the columns layout is loose
    assert renest_with_locks(inst, m, range(len(m.placements)), "free_180").length == m.length
    none = renest_with_locks(inst, m, [], "one_way", time_s=2.0)
    assert strict_ok(inst, none, "one_way") and none.length < m.length
    with pytest.raises(ValueError):
        renest_with_locks(inst, m, [len(m.placements)], "one_way")


def test_renest_custom_angles_respected(datasets):
    inst = datasets["232161"]
    ratio = ratio_of(inst, 2)
    pid = inst.pieces_of("S")[0].id
    m = columns_marker(inst, ratio, marker_id=3)
    m = Marker(3, m.ratio, [2], [p for p in m.placements])
    out = renest_with_locks(inst, m, [1, 2], "free_180", time_s=2.0, custom_piece_angles={pid: 180})
    # a custom angle can only be checked on re-placed pieces; the locked ones keep their own angle
    free_custom = [p for i, p in enumerate(out.placements) if p.piece_id == pid and i not in (1, 2)]
    assert all(p.angle == 180 for p in free_custom)
    assert out.marker_id == 3 and out.spreads == [2]


def test_renest_path_a_pinned_spyrrow(datasets):  # needs a patched build that knows pin_first_n, else skipped
    if not pin_supported():
        pytest.skip("loaded spyrrow has no pin_first_n override")
    inst = datasets["dev3-105-pcs"]
    m = columns_marker(inst, {"M": 2})
    out = renest_with_locks(inst, m, [0], "free_180", time_s=4.0)
    assert out.placements[0].vertices == m.placements[0].vertices and strict_ok(inst, out, "free_180")


def test_path_a_plumbing_without_pin(datasets):
    """Path A id/angle bookkeeping with the patched spyrrow (PlacedItem constructor), pin disabled: runs in a
    subprocess so the session's spyrrow choice is not touched; skipped when the patched folder is absent."""
    inner = os.environ.get("FINALS_PLUMBING_INNER")
    if inner:
        inst = datasets["dev3-105-pcs"]
        m = columns_marker(inst, {"M": 2})
        out = _path_a(inst, m, {0}, "free_180", m.placements, 0.02, 2.0, 1, 1, {}, None, pin=False)
        mm = Marker(m.marker_id, m.ratio, m.spreads, out)
        assert strict_ok(inst, mm, "free_180")
        assert sorted((p.set_id, p.piece_id) for p in out) == sorted((p.set_id, p.piece_id) for p in m.placements)
        return
    d = os.environ.get("FINALS_SPYRROW_DIR") or r"D:\.Code\ITHackPackingSolver\bench\work\runtime\patched"
    if not Path(d).is_dir():
        pytest.skip("patched spyrrow folder not found")
    env = dict(os.environ, FINALS_SPYRROW_DIR=d, FINALS_PLUMBING_INNER="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", __file__, "-k", "test_path_a_plumbing"],
                       env=env, capture_output=True, text=True, timeout=120, cwd=str(Path(__file__).parents[2]))
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-500:]


# ------------------------------------------------------------------------------------------------ SLP compact
@pytest.mark.parametrize("name,mode", [("228", "free_180"), ("Z80252", "one_way"), ("9968", "bundle_one_way")])
def test_compact_shortens_loose_layout(datasets, name, mode, capsys):
    inst = datasets[name]
    ratio = ratio_of(inst, 2)
    m = columns_marker(inst, ratio)
    angles0 = [p.angle for p in m.placements]
    t = time.perf_counter()
    out = compact_marker_slp(inst, m, mode, time_s=3.0)
    dt = time.perf_counter() - t
    assert strict_ok(inst, out, mode)
    assert out.length < m.length - 1.0, compact_marker_slp.last
    assert [p.angle for p in out.placements] == angles0
    assert [(p.set_id, p.size, p.piece_id) for p in out.placements] == \
           [(p.set_id, p.size, p.piece_id) for p in m.placements]
    assert min(x for p in out.placements for x, _ in p.vertices) == 0.0
    with capsys.disabled():
        print(f"\n[slp] {name:14s} {mode:15s} L {m.length:8.1f} -> {out.length:8.1f}  gain {m.length - out.length:6.1f} mm "
              f"in {dt:.2f}s")


def test_compact_never_invalid_returns_input_when_unusable(datasets):
    inst = datasets["228"]
    ratio = {"S": 1}
    m = columns_marker(inst, ratio)
    # an overlapping input (two pieces on top of each other) is not touched
    bad = Marker(m.marker_id, m.ratio, m.spreads, list(m.placements))
    p0, p1 = bad.placements[0], bad.placements[1]
    bad.placements[1] = make_placement(inst.piece(p1.size, p1.piece_id), p0.angle, p0.tx, p0.ty,
                                       marker_id=p1.marker_id, set_id=p1.set_id)
    res_bad = compact_marker_slp(inst, bad, "free_180", time_s=1.5)
    assert res_bad.placements == bad.placements and res_bad.length == bad.length
    assert res_bad.meta["slp"]["accepted"] is False and "why" in res_bad.meta["slp"]
    assert "slp" not in bad.meta, "the input marker must not be mutated"
    # a single piece, a tiny budget: unchanged
    assert compact_marker_slp(inst, m, "free_180", time_s=0.1) is m
    # already-compact BL layout of the fallback: result valid, never longer
    res = shelf_nest(inst, NestRequest({"S": 2}, "one_way", 2.0))
    bl = Marker(1, {"S": 2}, [1], [p for p in res.placements])
    for p in bl.placements:
        p.marker_id = 1
    out = compact_marker_slp(inst, bl, "one_way", time_s=2.0)
    assert strict_ok(inst, out, "one_way") and out.length <= bl.length + 1e-9
    assert marker_length(m.placements) == m.length


# ==================================================================================== round 2 (R2-D) edge cases
def synth(W, pieces, sizes=("M",)):
    return load_instance({"W": W, "order": {s: 10 for s in sizes}, "pieces": pieces}, "synth")


def rect(pid, size, w, h, q=1):
    return {"id": pid, "size": size, "quantity": q, "vertices": [[0, 0], [w, 0], [w, h], [0, h]]}


def tri(pid, size, w, h, q=1):
    return {"id": pid, "size": size, "quantity": q, "vertices": [[0, 0], [w, 0], [w / 2, h]]}


@pytest.mark.parametrize("mode", MODES)
def test_shelf_single_size_and_single_set(mode, capsys):
    inst = synth(1500, [rect("A", "M", 100, 200), rect("B", "M", 50, 50, 2)])
    rows = []
    for n_sets in (1, 2, 5):
        t = time.perf_counter()
        res = shelf_nest(inst, NestRequest({"M": n_sets}, mode, 1.0))
        rows.append((n_sets, res.length, time.perf_counter() - t))
        assert check_one_marker(inst, {"M": n_sets}, res.placements, mode, marker_id=0).ok
        assert {p.set_id for p in res.placements} == set(range(1, n_sets + 1))
    one = shelf_nest(inst, NestRequest({"M": 1}, mode, 1.0))
    assert len(one.placements) == 3 and one.feasible is True
    with capsys.disabled():
        print(f"\n[shelf-single] {mode:15s} " + "  ".join(f"{n} sets L={l:.1f} {dt:.2f}s" for n, l, dt in rows))


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("h_tall", [1500.0, 1499.99, 1499.97, 1500.0 + 1e-10])
def test_shelf_piece_exactly_W_tall(mode, h_tall):
    """A piece as tall as the fabric touches both edges (allowed): clearance to the edges must be 0, not sep."""
    inst = synth(1500, [rect("A", "M", 100, h_tall), tri("T", "M", 80, h_tall), rect("B", "M", 50, 50)])
    ratio = {"M": 2}
    res = shelf_nest(inst, NestRequest(ratio, mode, 1.0))
    assert check_one_marker(inst, ratio, res.placements, mode, marker_id=0).ok
    for p in res.placements:
        ys = [y for _, y in p.vertices]
        assert min(ys) >= -1e-6 and max(ys) <= 1500 + 1e-6
        if p.piece_id in ("A", "T"):
            assert max(ys) - min(ys) == pytest.approx(h_tall, abs=1e-6)
    # an irregular W-tall piece with an offset origin and a non-integer W
    odd = synth(1234.567, [{"id": "Z", "size": "M", "quantity": 1,
                            "vertices": [[0.1, 0.3], [90.3, 0.3], [90.3, 1234.867], [0.1, 1234.867]]}])
    r2 = shelf_nest(odd, NestRequest({"M": 3}, mode, 1.0))
    assert check_one_marker(odd, {"M": 3}, r2.placements, mode, marker_id=0).ok


@pytest.mark.parametrize("mode", MODES)
def test_shelf_nearly_W_wide_dev3(datasets, mode):
    inst = datasets["dev3-105-pcs"]
    for n_sets in (1, 4):
        ratio = ratio_of(inst, n_sets)
        res = shelf_nest(inst, NestRequest(ratio, mode, 1.0))
        assert check_one_marker(inst, ratio, res.placements, mode, marker_id=0).ok
        assert len(res.placements) == sum(inst.kit_pieces(s) * c for s, c in ratio.items())


def test_shelf_max_len_feasible_flag(datasets):
    inst = datasets["228"]
    ratio = ratio_of(inst, 2)
    base = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0))
    ok = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0, max_len=base.length + 1.0))
    assert ok.feasible is True and ok.length <= base.length + 1e-6
    cap = base.length - 1.0
    tight = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0, max_len=cap))
    assert check_one_marker(inst, ratio, tight.placements, "one_way", marker_id=0).ok
    assert tight.length <= base.length + 1e-6           # the extra insertion orders never make it worse
    assert tight.feasible == (tight.length <= cap + 1e-6)
    assert tight.feasible is True and tight.meta["stage"].startswith("bl-")   # rescued by another order here
    hopeless = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0, max_len=0.3 * base.length))
    assert hopeless.feasible is False and check_one_marker(inst, ratio, hopeless.placements, "one_way",
                                                           marker_id=0).ok


def test_shelf_max_len_extra_orders_can_rescue(datasets, monkeypatch):
    """With max_len set and the area-first layout too long, the other insertion orders run and a shorter one wins."""
    import finals_core.nesting.fallback as fb
    inst = datasets["Z80252"]
    ratio = ratio_of(inst, 2)
    base = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0))
    seen = []
    real = fb.BLPacker.place

    def spy(self, shapes, slide=True, add=True):
        seen.append(1)
        return real(self, shapes, slide, add)
    monkeypatch.setattr(fb.BLPacker, "place", spy)
    res = shelf_nest(inst, NestRequest(ratio, "one_way", 4.0, max_len=base.length * 0.5))
    n_pieces = len(base.placements)
    assert len(seen) > n_pieces, "extra bottom-left orders were not tried"   # area order + at least one more
    assert res.feasible is False and res.length <= base.length + 1e-6
    seen.clear()
    shelf_nest(inst, NestRequest(ratio, "one_way", 4.0, max_len=base.length * 2))
    assert len(seen) == n_pieces, "no extra orders when the first layout already fits"


# --------------------------------------------------------------------------------------------- SLP finisher R2-D
def test_slp_diagnostics_in_returned_meta_and_thread_safe(datasets):
    import threading
    jobs = [("228", "free_180"), ("Z80252", "one_way")]
    markers = {n: columns_marker(datasets[n], ratio_of(datasets[n], 2)) for n, _ in jobs}
    res: dict[str, Marker] = {}

    def run(n, mode):
        res[n] = compact_marker_slp(datasets[n], markers[n], mode, time_s=2.5)
    th = [threading.Thread(target=run, args=j) for j in jobs]
    [t.start() for t in th]
    [t.join() for t in th]
    for n, mode in jobs:
        rec = res[n].meta["slp"]
        assert rec["accepted"] is True and strict_ok(datasets[n], res[n], mode)
        assert rec["input_length"] == pytest.approx(markers[n].length)       # its OWN input, not the other thread's
        assert rec["length"] == pytest.approx(res[n].length)
        assert rec["gain_mm"] == pytest.approx(markers[n].length - res[n].length) and rec["gain_mm"] > 1.0
        assert "slp" not in markers[n].meta, "the input marker must not be mutated"
    # no gain: the already-compacted result goes through again, the diagnostics say why
    again = compact_marker_slp(datasets["228"], res["228"], "free_180", time_s=1.0)
    assert again.length <= res["228"].length + 1e-9 and "accepted" in again.meta["slp"]


def test_slp_is_translation_only_and_rotation_is_rejected(datasets, monkeypatch):
    import finals_core.nesting.compact_finisher as cf
    inst = datasets["228"]
    m = columns_marker(inst, {"S": 1})
    calls = []

    class FakeSlp:
        @staticmethod
        def slp_compact_strip(tuples, pieces, width, target, **kw):
            calls.append(kw)
            return [(k, a + 0.5, tx - 10.0, ty) for k, a, tx, ty in tuples], 1.0, {"gain_mm": 99.0}
    monkeypatch.setattr(cf, "_slp_module", lambda: FakeSlp)
    out = compact_marker_slp(inst, m, "free_180", time_s=2.0)
    assert calls and all(kw["allow_rotation"] is False for kw in calls)
    assert out.placements == m.placements and out.length == m.length
    assert out.meta["slp"]["accepted"] is False and "rotated" in out.meta["slp"]["error"]


# ------------------------------------------------------------------------------------------- renest R2-D max_len
def test_renest_max_len_respected(datasets, capsys):
    inst = datasets["228"]
    m = columns_marker(inst, ratio_of(inst, 2))
    free = renest_with_locks(inst, m, [0], "free_180", time_s=2.0)
    cap = free.length + 0.5
    t = time.perf_counter()
    out = renest_with_locks(inst, m, [0], "free_180", time_s=2.0, max_len=cap)
    dt = time.perf_counter() - t
    assert out.length <= cap and strict_ok(inst, out, "free_180")
    assert out.placements[0].vertices == m.placements[0].vertices and out.placements[0].locked
    # a compacted (valid, tight) input: the descent from the input keeps the result within max_len = input length
    tight = compact_marker_slp(inst, m, "free_180", time_s=2.5)
    assert tight.length < m.length - 1.0
    again = renest_with_locks(inst, tight, [0], "free_180", time_s=2.0, max_len=tight.length)
    assert again.length <= tight.length and strict_ok(inst, again, "free_180")
    assert again.placements[0].vertices == tight.placements[0].vertices
    with capsys.disabled():
        print(f"\n[renest max_len] 228 free_180 cap {cap:.1f} -> {out.length:.1f} ({out.meta['renest']['engine']}) "
              f"{dt:.2f}s; tight input {tight.length:.1f} -> {again.length:.1f} ({again.meta['renest']['engine']})")


def test_renest_max_len_value_error_when_locked_alone_too_long(datasets):
    inst = datasets["228"]
    m = columns_marker(inst, ratio_of(inst, 2))
    lock_len = marker_length([m.placements[-1]])
    assert lock_len > 200
    with pytest.raises(ValueError) as e:
        renest_with_locks(inst, m, [len(m.placements) - 1], "one_way", time_s=1.0, max_len=lock_len - 1.0)
    assert "max_len" in str(e.value) and "khóa" in str(e.value)
    with pytest.raises(ValueError):  # all locked: the same rule
        renest_with_locks(inst, m, range(len(m.placements)), "one_way", max_len=m.length - 1.0)
    ok = renest_with_locks(inst, m, range(len(m.placements)), "one_way", max_len=m.length)
    assert ok.length == m.length
    # exactly equal to the locked length is allowed as long as the free pieces fit (nothing free here)
    assert renest_with_locks(inst, m, [], "one_way", time_s=1.0, max_len=m.length).length <= m.length


def test_renest_max_len_nest_error_when_free_pieces_do_not_fit(datasets):
    inst = datasets["228"]
    m = columns_marker(inst, ratio_of(inst, 2))
    lock_len = marker_length([m.placements[0]])
    t = time.perf_counter()
    with pytest.raises(NestError) as e:
        renest_with_locks(inst, m, [0], "one_way", time_s=1.0, max_len=lock_len + 1.0)
    assert time.perf_counter() - t < 1.5 * 1.0 + 3.0  # the retry phase is bounded by 1.5 x time_s (+ one slot)
    assert "max_len" in str(e.value)


def test_renest_max_len_retry_orders_reach_a_cap_the_first_pass_misses(datasets, monkeypatch):
    """Sabotage the first pass (worst insertion order, no descent from the input): the unconstrained answer is long,
    and a cap just below it can only be met by the retry orders."""
    import finals_core.nesting.lock_renest as lr
    inst = datasets["Z80252"]
    m = columns_marker(inst, ratio_of(inst, 2))
    real_b, real_c = lr._path_b, lr._path_c
    state = {"b": 0, "c": 0}

    def bad_b(*a, **k):
        state["b"] += 1
        if state["b"] == 1:  # smallest area first
            k = dict(k, free_key=lambda i: inst.piece(m.placements[i].size, m.placements[i].piece_id).area)
        return real_b(*a, **k)

    def bad_c(*a, **k):
        state["c"] += 1
        return list(a[1]) if state["c"] == 1 else real_c(*a, **k)   # first call = descent from the input: skipped
    monkeypatch.setattr(lr, "_path_b", bad_b)
    monkeypatch.setattr(lr, "_path_c", bad_c)
    base = renest_with_locks(inst, m, [0], "one_way", time_s=2.0)
    cap = base.length - 1.0
    state.update(b=0, c=0)
    out = renest_with_locks(inst, m, [0], "one_way", time_s=2.0, max_len=cap)
    assert out.length <= cap and strict_ok(inst, out, "one_way")
    assert out.meta["renest"]["engine"].startswith("retry") and out.meta["renest"]["retry_tries"] >= 1
    assert out.placements[0].vertices == m.placements[0].vertices



def test_renest_bundle_key_is_marker_and_set(datasets):
    from finals_core.nesting.lock_renest import _bundle_angles, _free_angles
    inst = datasets["Z80252"]
    m = columns_marker(inst, {"S": 1}, angles_by_set={1: 180})
    p = m.placements
    twin = [make_placement(inst.piece(q.size, q.piece_id), 0, q.tx, q.ty, marker_id=2, set_id=q.set_id) for q in p]
    both = Marker(1, m.ratio, [1], list(p) + twin)  # (1, 1) at 180 and (2, 1) at 0: same set_id, other marker
    ang = _bundle_angles(both, {0})
    assert ang[(1, 1)] == 180 and ang[(2, 1)] == 0
    assert _free_angles("bundle_one_way", twin[0], ang, None, inst) == (0,)
    assert _free_angles("bundle_one_way", p[1], ang, None, inst) == (180,)


def test_renest_bundle_with_max_len_keeps_set_angles(datasets):
    inst = datasets["Z80252"]
    m = columns_marker(inst, ratio_of(inst, 3), angles_by_set={1: 180, 2: 0, 3: 180})
    one = [next(i for i, p in enumerate(m.placements) if p.set_id == 3)]
    free = renest_with_locks(inst, m, one, "bundle_one_way", time_s=2.0)
    out = renest_with_locks(inst, m, one, "bundle_one_way", time_s=2.0, max_len=free.length + 1.0)
    for sid, a in ((1, 180), (2, 0), (3, 180)):  # free sets keep their input angle too
        assert {p.angle for p in out.placements if p.set_id == sid} == {a}
    assert out.length <= free.length + 1.0 and strict_ok(inst, out, "bundle_one_way")


def test_renest_custom_angles_strict_with_max_len(datasets):
    inst = datasets["232161"]
    m = columns_marker(inst, ratio_of(inst, 2), marker_id=3)
    pid = inst.pieces_of("S")[0].id
    locked = [1, 2]
    out = renest_with_locks(inst, m, locked, "free_180", time_s=2.0, custom_piece_angles={pid: 180},
                            max_len=m.length)
    assert out.length <= m.length
    assert strict_ok(inst, out, "free_180", {pid: 180}) or any(
        m.placements[i].piece_id == pid and m.placements[i].angle != 180 for i in locked)
    assert all(p.angle == 180 for i, p in enumerate(out.placements) if p.piece_id == pid and i not in locked)
    for i in locked:
        assert out.placements[i].vertices == m.placements[i].vertices
