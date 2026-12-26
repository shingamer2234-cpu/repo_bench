"""Native sparrow_i1 whole-strip endgame squeezer & direct full-sheet 2-phase solver."""
from __future__ import annotations

from collections import Counter
import copy
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import time
from typing import Any

import numpy as np
from shapely.geometry import Polygon

from orientation import OrientationPolicy

# Exact STEP3 tuned parameters from frozen parity_i1.py (shrink_step tuned for warm/direct).
STEP3_TUNE_PARAMS: dict[str, int | float] = {
    "expl_patience": 200,
    "expl_strikes": 3,
    "expl_samples": 50,
    "expl_focused": 45,
    "expl_descents": 3,
    "cmpr_patience": 45,
    "cmpr_strikes": 5,
    "cmpr_samples": 50,
    "cmpr_focused": 25,
    "cmpr_descents": 3,
    "shrink_step": 0.003,
    "cmpr_shrink_max": 0.0022,
    "cmpr_shrink_min": 1e-05,
    "pool_stddev": 0.25,
    "large_cutoff": 0.75,
    "poles0": 64,
    "poles1": 16,
    "poles2": 8,
    "pole_area": 0.5,
    "proxy_epsilon": 0.005,
    "gls_max_inc": 1.60227785,
    "gls_min_inc": 1.1149717,
    "gls_decay": 0.95,
}


def shape_polygon_64(piece: dict[str, Any]) -> list[list[float]]:
    if "vertices" in piece:
        return [[float(x), float(y)] for x, y in piece["vertices"]]
    sides = 64
    r = float(piece["radius"]) / math.cos(math.pi / sides)
    return [
        [
            r * math.cos(2.0 * math.pi * k / sides + math.pi / sides),
            r * math.sin(2.0 * math.pi * k / sides + math.pi / sides),
        ]
        for k in range(sides)
    ]


def rigid_transform(vertices: Any, degrees: float, translation: Any) -> np.ndarray:
    a = np.asarray(vertices, dtype=float)
    angle = degrees % 360.0
    if angle == 0.0:
        rot = np.array([[1.0, 0.0], [0.0, 1.0]])
    elif angle == 90.0:
        rot = np.array([[0.0, -1.0], [1.0, 0.0]])
    elif angle == 180.0:
        rot = np.array([[-1.0, 0.0], [0.0, -1.0]])
    elif angle == 270.0:
        rot = np.array([[0.0, 1.0], [-1.0, 0.0]])
    else:
        t = math.radians(degrees)
        c, s = math.cos(t), math.sin(t)
        rot = np.array([[c, -s], [s, c]])
    return a @ rot.T + np.asarray(translation, dtype=float)


def placed_extents(
    data: dict[str, Any], placed_items: list[dict[str, Any]]
) -> tuple[float, float, float, float]:
    min_x = min_y = math.inf
    max_x = max_y = -math.inf
    pieces = data["pieces"]
    for it in placed_items:
        p = pieces[int(it["item_id"])]
        tr = it["transformation"]
        if "radius" in p:
            cx, cy = float(tr["translation"][0]), float(tr["translation"][1])
            r = float(p["radius"])
            min_x, max_x = min(min_x, cx - r), max(max_x, cx + r)
            min_y, max_y = min(min_y, cy - r), max(max_y, cy + r)
        else:
            pts = rigid_transform(p["vertices"], float(tr["rotation"]), tr["translation"])
            min_x = min(min_x, float(np.min(pts[:, 0])))
            max_x = max(max_x, float(np.max(pts[:, 0])))
            min_y = min(min_y, float(np.min(pts[:, 1])))
            max_y = max(max_y, float(np.max(pts[:, 1])))
    return min_x, min_y, max_x, max_y


def normalize_placed_items(
    data: dict[str, Any], placed_items: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], float, float, float]:
    items = copy.deepcopy(placed_items)
    if not items:
        return items, math.inf, math.inf, -math.inf
    min_x, min_y, max_x, max_y = placed_extents(data, items)
    dx = -min_x
    W = float(data["W"])
    dy = 0.0
    if (max_y - min_y) <= W + 1e-6:
        if min_y < 0.0:
            dy = -min_y
        elif max_y > W:
            dy = W - max_y
    if dx != 0.0 or dy != 0.0:
        for it in items:
            tr = it["transformation"]["translation"]
            tr[0] = float(tr[0]) + dx
            tr[1] = float(tr[1]) + dy
        min_x += dx
        max_x += dx
        min_y += dy
        max_y += dy
    return items, float(max_x - min_x), float(min_y), float(max_y)


def pad_doc(doc: dict[str, Any], sep: float) -> dict[str, Any]:
    out = copy.deepcopy(doc)
    s = float(sep)
    out["strip_height"] = float(out["strip_height"]) + 2.0 * s
    sol = out.get("solution")
    if isinstance(sol, dict):
        if "strip_width" in sol:
            sol["strip_width"] = float(sol["strip_width"]) + 2.0 * s
        layout = sol.get("layout")
        if isinstance(layout, dict) and isinstance(layout.get("placed_items"), list):
            for it in layout["placed_items"]:
                tr = it["transformation"]["translation"]
                tr[0] = float(tr[0]) + s
                tr[1] = float(tr[1]) + s
    return out


def unpad_items(placed_items: list[dict[str, Any]], sep: float) -> list[dict[str, Any]]:
    s = float(sep)
    out = copy.deepcopy(placed_items)
    for it in out:
        tr = it["transformation"]["translation"]
        tr[0] = float(tr[0]) - s
        tr[1] = float(tr[1]) - s
    return out


def tuples_to_sparrow_items(
    data: dict[str, Any], placed_tuples: list[tuple[str, float, float, float]]
) -> list[dict[str, Any]]:
    idx_by_pid = {p["id"]: i for i, p in enumerate(data["pieces"])}
    return [
        {
            "item_id": idx_by_pid[pid],
            "transformation": {"rotation": float(angle), "translation": [float(x), float(y)]},
        }
        for pid, angle, x, y in placed_tuples
    ]


def placed_to_contest_output(
    data: dict[str, Any], placed_items: list[dict[str, Any]]
) -> dict[str, Any]:
    pieces = data["pieces"]
    counts: Counter[str] = Counter()
    placements = []
    for it in placed_items:
        p = pieces[int(it["item_id"])]
        pid = p["id"]
        set_id = counts[pid] // int(p["quantity"]) + 1
        counts[pid] += 1
        tr = it["transformation"]
        if "radius" in p:
            placements.append(
                {
                    "piece_id": pid,
                    "set_id": set_id,
                    "center": [round(float(tr["translation"][0]), 9), round(float(tr["translation"][1]), 9)],
                }
            )
        else:
            pts = rigid_transform(p["vertices"], float(tr["rotation"]), tr["translation"])
            placements.append(
                {
                    "piece_id": pid,
                    "set_id": set_id,
                    "vertices": [[round(float(x), 9), round(float(y), 9)] for x, y in pts],
                }
            )
    return {"placements": placements}


def build_sparrow_doc(
    data: dict[str, Any],
    target_n: int,
    *,
    sep: float,
    policy: OrientationPolicy,
    phase: str = "continuous",
) -> dict[str, Any]:
    items = []
    for idx, p in enumerate(data["pieces"]):
        items.append(
            {
                "id": idx,
                "orientation": {"rotation": policy.sparrow_i1_rotation_spec(p, phase=phase)},
                "shape": {"type": "simple_polygon", "data": shape_polygon_64(p)},
                "min_quality": None,
                "demand": int(p["quantity"]) * int(target_n),
            }
        )
    return {
        "name": "kit",
        "min_item_separation": float(sep),
        "items": items,
        "strip_height": float(data["W"]),
    }


def run_sparrow_i1(
    exe: Path,
    doc: dict[str, Any],
    workdir: Path,
    *,
    explore_s: int,
    compress_s: int,
    seed: int,
    workers: int,
    hard_deadline: float,
    target_width: float | None = None,
    shrink_step: float | None = None,
    tune_params: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "input.json").write_text(json.dumps(doc), encoding="utf-8")

    env = {k: v for k, v in os.environ.items() if not k.startswith("SPARROW_")}
    if workers >= 2:
        env["ULT_WINDOWS"] = "1"
    if target_width is not None:
        env["SPARROW_TARGET_WIDTH"] = repr(float(target_width))
    if shrink_step is not None:
        env["SPARROW_SHRINK_STEP"] = repr(float(shrink_step))

    cmd = [
        str(exe),
        "-i",
        "input.json",
        "-e",
        str(max(0, int(explore_s))),
        "-c",
        str(max(0, int(compress_s))),
        "-s",
        str(int(seed)),
        "--workers",
        str(max(1, int(workers))),
    ]
    if tune_params is not None:
        tp = workdir / "tune.json"
        tp.write_text(json.dumps(tune_params, sort_keys=True), encoding="utf-8")
        cmd.extend(["--tune-file", str(tp.resolve())])

    t0 = time.perf_counter()
    max_wait = max(1.0, min(float(explore_s + compress_s + 5.0), hard_deadline - t0 - 2.0))
    sent_sig = False
    hard_killed = False
    rc: int | str = -1
    with (workdir / "sparrow.log").open("w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, cwd=workdir, env=env, stdout=logf, stderr=subprocess.STDOUT)
        try:
            proc.wait(timeout=max_wait)
            rc = int(proc.returncode)
        except subprocess.TimeoutExpired:
            sent_sig = True
            try:
                proc.send_signal(signal.SIGINT)
            except (OSError, ValueError):
                proc.terminate()
            rem = max(0.3, min(2.0, hard_deadline - time.perf_counter() - 0.5))
            try:
                proc.wait(timeout=rem)
                rc = int(proc.returncode)
            except subprocess.TimeoutExpired:
                hard_killed = True
                try:
                    proc.kill()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    pass
                rc = "timeout"

    out_file = workdir / "output" / "final_kit.json"
    placed = None
    if out_file.is_file() and not hard_killed:
        try:
            raw = json.loads(out_file.read_text(encoding="utf-8"))
            if "solution" in raw and "layout" in raw["solution"]:
                placed = raw["solution"]["layout"].get("placed_items")
        except (OSError, ValueError, KeyError):
            placed = None

    return placed, {
        "cli_s": round(time.perf_counter() - t0, 3),
        "rc": rc,
        "sigint": sent_sig,
        "killed": hard_killed,
        "ok": placed is not None,
    }


def whole_strip_warm_squeeze(
    exe: Path,
    data: dict[str, Any],
    target_n: int,
    init_placed: list[dict[str, Any]],
    *,
    policy: OrientationPolicy,
    workers: int,
    seed: int,
    workdir: Path,
    hard_deadline: float,
) -> tuple[list[dict[str, Any]] | None, float, list[dict[str, Any]]]:
    """Global 3-CPU warm-start continuous squeeze across the entire n+1 strip."""
    L = float(data["L"])
    W = float(data["W"])
    cur_items, cur_w, y0, y1 = normalize_placed_items(data, init_placed)
    if not cur_items or y0 < -1e-4 or y1 > W + 1e-4:
        return None, math.inf, [{"stage": "warm_skip", "reason": "bad_y_bounds", "y0": y0, "y1": y1}]

    excess = (cur_w - L) / L
    stages: list[dict[str, Any]] = []
    best_items = cur_items
    best_w = cur_w

    # Try sep = 1.005 first; if sparrow rejects initial clearance, retry at 1.003.
    def _run_stage(
        tag: str, items_in: list[dict[str, Any]], expl_s: int, cmpr_s: int, s_val: int, tw: float | None, sh: float | None
    ) -> tuple[list[dict[str, Any]] | None, float, dict[str, Any]]:
        norm_in, w_in, _, _ = normalize_placed_items(data, items_in)
        for sep_try in (1.005, 1.003):
            if hard_deadline - time.perf_counter() < 4.0:
                break
            doc = build_sparrow_doc(data, target_n, sep=sep_try, policy=policy, phase="continuous")
            doc["solution"] = {
                "strip_width": float(w_in) + 0.02,
                "layout": {"container_id": 0, "placed_items": norm_in, "density": 0.0},
                "density": 0.0,
                "run_time_sec": 0,
            }
            padded = pad_doc(doc, sep_try)
            tw_pad = (tw + 2.0 * sep_try) if tw is not None else None
            p_pad, info = run_sparrow_i1(
                exe,
                padded,
                workdir / f"{tag}_s{int(round(sep_try * 1000))}",
                explore_s=expl_s,
                compress_s=cmpr_s,
                seed=s_val,
                workers=workers,
                hard_deadline=hard_deadline,
                target_width=tw_pad,
                shrink_step=sh,
                tune_params=STEP3_TUNE_PARAMS,
            )
            info["sep"] = sep_try
            if p_pad:
                unp = unpad_items(p_pad, sep_try)
                norm_out, w_out, ny0, ny1 = normalize_placed_items(data, unp)
                info["width_out"] = round(w_out, 3)
                info["y_ok"] = bool(ny0 >= -1e-5 and ny1 <= W + 1e-5)
                if info["y_ok"]:
                    return norm_out, w_out, info
        return None, math.inf, {"stage": tag, "ok": False}

    rem = hard_deadline - time.perf_counter() - 4.0
    if rem < 6.0:
        return best_items, best_w, stages

    if excess > 0.018 and rem >= 18.0:
        # Stage 1: warm explore (38%) to absorb larger excess globally.
        e1 = max(6, int(rem * 0.38))
        out1, w1, st1 = _run_stage(
            "warm_expl", best_items, expl_s=e1, cmpr_s=0, s_val=seed + 11, tw=L - 0.15, sh=0.0025
        )
        st1["stage"] = "whole_warm_explore"
        stages.append(st1)
        if out1 is not None and w1 < best_w:
            best_items, best_w = out1, w1
            if best_w <= L - 1e-6:
                return best_items, best_w, stages

    rem2 = hard_deadline - time.perf_counter() - 4.0
    if rem2 >= 6.0:
        # Stage 2: pure continuous compress-only (I1d style, all remaining time).
        c2 = max(4, int(rem2 - 2.0))
        out2, w2, st2 = _run_stage(
            "warm_cmpr", best_items, expl_s=0, cmpr_s=c2, s_val=seed + 29, tw=None, sh=None
        )
        st2["stage"] = "whole_warm_compress"
        stages.append(st2)
        if out2 is not None and w2 < best_w:
            best_items, best_w = out2, w2

    return best_items, best_w, stages


def direct_full_sheet_attack(
    exe: Path,
    data: dict[str, Any],
    target_n: int,
    *,
    policy: OrientationPolicy,
    workers: int,
    seed: int,
    workdir: Path,
    hard_deadline: float,
) -> tuple[list[dict[str, Any]] | None, float, list[dict[str, Any]]]:
    """2-phase full-sheet sparrow_i1: discrete 4-angle explore -> continuous warm compress."""
    L = float(data["L"])
    W = float(data["W"])
    rem = hard_deadline - time.perf_counter() - 5.0
    if rem < 14.0:
        return None, math.inf, []

    stages: list[dict[str, Any]] = []
    sep_expl = 1.007
    e1 = max(8, int(rem * 0.56))
    doc1 = build_sparrow_doc(data, target_n, sep=sep_expl, policy=policy, phase="aligned")
    pad1 = pad_doc(doc1, sep_expl)
    p1_pad, info1 = run_sparrow_i1(
        exe,
        pad1,
        workdir / f"direct_aligned_n{target_n}",
        explore_s=e1,
        compress_s=0,
        seed=seed + 71,
        workers=workers,
        hard_deadline=hard_deadline,
        target_width=L + 2.0 * sep_expl - 0.15,
        shrink_step=0.003,
        tune_params=STEP3_TUNE_PARAMS,
    )
    info1["stage"] = "direct_aligned_explore"
    if not p1_pad:
        stages.append(info1)
        return None, math.inf, stages

    p1 = unpad_items(p1_pad, sep_expl)
    norm1, w1, y0, y1 = normalize_placed_items(data, p1)
    info1["width_out"] = round(w1, 3)
    stages.append(info1)
    if y0 < -1e-5 or y1 > W + 1e-5:
        return None, math.inf, stages
    if w1 <= L - 1e-6:
        return norm1, w1, stages

    best_items, best_w, st2 = whole_strip_warm_squeeze(
        exe,
        data,
        target_n,
        norm1,
        policy=policy,
        workers=workers,
        seed=seed + 97,
        workdir=workdir / f"direct_cont_n{target_n}",
        hard_deadline=hard_deadline,
    )
    stages.extend(st2)
    return best_items, best_w, stages
