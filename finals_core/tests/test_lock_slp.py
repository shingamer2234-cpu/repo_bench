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
from finals_core.nesting.spyrrow_engine import NestRequest
from finals_core.schema import MODES, Marker, make_placement, marker_length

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
    try:
        has_patched = Path(d).is_dir()
    except OSError:
        has_patched = False
    if not has_patched:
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
    assert compact_marker_slp(inst, bad, "free_180", time_s=1.5) is bad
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
