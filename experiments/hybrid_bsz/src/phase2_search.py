"""Phase 2 300s consolidation engine (90s -> 295s, all 3 CPUs): Mũi 1 + Mũi 2 + Mũi 3.

Runs after Phase 1 (0..90s parallel 2A + 2B), consolidating ALL 3 CPUs to hunt
`n_best + 1` (and `n_best + 2` whenever time remains), strictly honoring B / S / Z
orientation rules and >= 1.0001 mm margin via `bsz_checker`.

Six-stage cascade aligned with the Finals 300s R&D plan:
  - Stage 2.1 (Mũi 2): Whole-Sheet Warm Seam-Release + 3-step Gap Annealing
                       (1.012 -> 1.006 -> 1.002 mm) from shortest (n+1) strip.
  - Stage 2.2 (Mũi 3.1): Tight-Gap L-BFGS-B (clearance=1.006, quad_segs=8) +
                         Basin Hopping (up to 6 cycles: 4-5s Sparrow kick <-> L-BFGS-B).
  - Stage 2.3 (Mũi 1): Whole-Sheet Cold Continuous Sparrow (no block walls!) for
                       `(n+1) * npk <= 450` pieces (> 53% of BTC-1000, highest leverage!).
  - Stage 2.4 (Mũi 3.2): Sliding-Window LNS destroy-and-repack with exact profile stitch
                         when warm strip is deadlocked in (L, L * 1.045].
  - Stage 2.5 (Mũi 3.3): Multi-Scale Large -> Small Decomposition (area ratio >= 20x)
                         using distance-transform pocket insertion + final polish.
  - Stage 2.6: 3-CPU Deep Tile Search fallback for large-piece counts (> 450 pieces).
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import json
import math
import os
from pathlib import Path
import sys
import time
from typing import Any

WHOLE_SHEET_MAX_PIECES = 450
WARM_SEAM_MAX_EXCESS = 0.08
LBFGS_MAX_EXCESS = 0.035
LNS_MAX_EXCESS = 0.045
GAP_ANNEAL_SCHEDULE = (1.012, 1.006, 1.002)
GAP_ANNEAL_SCHEDULE_BS = (1.012, 1.006, 1.004)
BASIN_MAX_HOPS = 6


def select_best_n1_candidate(
    candidates: list[dict[str, Any]],
    target_n: int,
    data: dict[str, Any],
) -> dict[str, Any] | None:
    """Pick the shortest valid exact-count `target_n` candidate across 2A and 2B."""
    expected = Counter({i: int(target_n) * int(p["quantity"]) for i, p in enumerate(data["pieces"])})
    best: dict[str, Any] | None = None
    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        if int(cand.get("target", 0)) != int(target_n):
            continue
        items = cand.get("items")
        length = float(cand.get("length", math.inf))
        if not items or not math.isfinite(length) or length <= 0.0:
            continue
        if Counter(int(it["item_id"]) for it in items) != expected:
            continue
        if best is None or length < float(best["length"]):
            best = cand
    return best


def decide_phase2_plan(
    target_n: int,
    npk: int,
    warm_length: float | None,
    L: float,
    remaining_s: float,
    *,
    multiscale_eligible: bool = False,
) -> dict[str, Any]:
    """Pure, unit-testable Phase 2 strategy selector for a given target kit count."""
    total_pieces = int(target_n) * int(npk)
    excess = (float(warm_length) / float(L) - 1.0) if (warm_length is not None and L > 0) else math.inf
    run_warm = bool(warm_length is not None and math.isfinite(excess) and excess <= WARM_SEAM_MAX_EXCESS and remaining_s >= 18.0)
    run_lbfgs = bool(warm_length is not None and math.isfinite(excess) and excess <= LBFGS_MAX_EXCESS and remaining_s >= 14.0)
    run_cold_whole = bool(total_pieces <= WHOLE_SHEET_MAX_PIECES and remaining_s >= 22.0)
    run_lns = bool(warm_length is not None and math.isfinite(excess) and 0.0 < excess <= LNS_MAX_EXCESS and remaining_s >= 28.0)
    run_multiscale = bool(multiscale_eligible and remaining_s >= 32.0)
    run_deep_tile = bool(total_pieces > WHOLE_SHEET_MAX_PIECES and remaining_s >= 25.0)
    return {
        "target_n": int(target_n),
        "total_pieces": total_pieces,
        "excess": round(excess, 6) if math.isfinite(excess) else None,
        "run_warm_seam_release": run_warm,
        "run_lbfgs_basin_hopping": run_lbfgs,
        "run_cold_whole_sheet": run_cold_whole,
        "run_sliding_lns": run_lns,
        "run_multiscale": run_multiscale,
        "run_deep_tile_3cpu": run_deep_tile,
    }


def _try_accept_items(
    data: dict[str, Any],
    items: list[dict[str, Any]],
    target_n: int,
    seed: int,
    deadline: float,
    mode: str,
    pi1: Any,
    bsz_checker: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Normalize, check (with micro_jitter rescue), and verify BSZ + 1.0001mm margin."""
    out, vinfo = pi1._validate_and_jitter_candidate(
        data,
        items,
        target_n=target_n,
        seed=seed,
        deadline=deadline,
        required_margin=1.0001,
    )
    if out is None:
        return None, vinfo
    ok, verdict, audit = bsz_checker.check_bsz_with_margin(data, out, mode=mode, required_margin=1.0001)
    if ok and int(verdict.get("n", 0)) >= target_n:
        return out, {**vinfo, "valid": True, "n": int(verdict["n"]), "min_gap_lb": audit.get("minimum_gap_lower_bound_mm")}
    return None, {**vinfo, "valid": False, "bsz_errors": (verdict.get("errors") or [])[:2]}


def _run_warm_sparrow_pass(
    data: dict[str, Any],
    items: list[dict[str, Any]],
    target_n: int,
    sep: float,
    seconds: float,
    seed: int,
    workers: int,
    folder: Path,
    pi1: Any,
    st: Any,
) -> tuple[list[dict[str, Any]] | None, float, dict[str, Any]]:
    """Run one whole-sheet padded compress-only Sparrow pass on all `workers` CPUs."""
    warm_doc = st.warm_doc(data, copy.deepcopy(items), target_n)
    warm_doc["min_item_separation"] = float(sep)
    padded = pi1.pad_doc_warm(warm_doc, sep=sep)
    res, info = pi1.run_sparrow_deadline(
        padded,
        folder,
        seconds=seconds,
        seed=seed,
        workers=workers,
        target_width=None,
        shrink_step=None,
        compress_only=True,
        exact_geom=False,
        tune_params=None,
        compress_io_reserve=2,
    )
    if res is None or "solution" not in res:
        return None, math.inf, info
    unpadded = pi1.unpad_placed_items(res["solution"]["layout"]["placed_items"], sep=sep)
    norm_items, end_len, _, _ = pi1._normalize_x_and_align_y(data, unpadded)
    y_ok, _, _ = pi1.check_items_within_y_bounds(data, norm_items, tol=1e-6)
    info["end_len"] = round(end_len, 3) if math.isfinite(end_len) else None
    info["y_ok"] = bool(y_ok)
    if not y_ok or not math.isfinite(end_len):
        return None, math.inf, info
    return norm_items, float(end_len), info


def _run_cold_whole_sheet_pass(
    data: dict[str, Any],
    target_n: int,
    sep: float,
    seconds: float,
    seed: int,
    workers: int,
    folder: Path,
    pi1: Any,
    sw: Any,
) -> tuple[list[dict[str, Any]] | None, float, dict[str, Any]]:
    """Run whole-sheet cold continuous Sparrow (no block walls!) with padded strip height."""
    cold_doc = sw.instance_doc(data, target_n)
    cold_doc["min_item_separation"] = float(sep)
    padded = pi1.pad_doc_warm(cold_doc, sep=sep)
    res, info = pi1.run_sparrow_deadline(
        padded,
        folder,
        seconds=seconds,
        seed=seed,
        workers=workers,
        target_width=None,
        shrink_step=None,
        compress_only=False,
        exact_geom=False,
        tune_params=pi1.STEP3_TUNE_PARAMS,
        startup_reserve=2,
    )
    if res is None or "solution" not in res:
        return None, math.inf, info
    unpadded = pi1.unpad_placed_items(res["solution"]["layout"]["placed_items"], sep=sep)
    norm_items, end_len, _, _ = pi1._normalize_x_and_align_y(data, unpadded)
    y_ok, _, _ = pi1.check_items_within_y_bounds(data, norm_items, tol=1e-6)
    info["end_len"] = round(end_len, 3) if math.isfinite(end_len) else None
    info["y_ok"] = bool(y_ok)
    if not y_ok or not math.isfinite(end_len):
        return None, math.inf, info
    return norm_items, float(end_len), info


def _run_lbfgs_basin_hopping(
    data: dict[str, Any],
    items: list[dict[str, Any]],
    target_n: int,
    deadline: float,
    seed: int,
    workers: int,
    mode: str,
    folder: Path,
    pi1: Any,
    st: Any,
    core: Any,
    bsz_checker: Any,
    events: list[dict[str, Any]],
    max_hops: int = BASIN_MAX_HOPS,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Run tight-gap L-BFGS-B (clearance=1.006, quad_segs=8) + up to `max_hops` Basin Hopping kicks."""
    try:
        import multi  # type: ignore  # noqa: E402
    except ImportError:
        return None, items

    cur_items = copy.deepcopy(items)
    best_pen = math.inf
    stale_hops = 0

    for hop in range(max_hops):
        rem = deadline - time.perf_counter()
        if rem < 9.0:
            break
        lbfgs_s = min(18.0 if hop == 0 else 12.0, rem - 2.5)
        cand_items, diag = multi.optimize(
            data,
            copy.deepcopy(cur_items),
            target_n,
            time.perf_counter() + lbfgs_s,
            seed + 700 + hop * 31,
            core.shape_polygon,
        )
        min_pen = diag.get("minimum_penalty")
        ev = {
            "stage": f"lbfgs_hop{hop}",
            "target": target_n,
            "feasible": bool(diag.get("feasible")),
            "min_penalty": min_pen,
            "elapsed_s": round(float(diag.get("elapsed_s", 0.0)), 3),
        }
        events.append(ev)
        if cand_items is not None and diag.get("feasible"):
            accepted, vinfo = _try_accept_items(
                data, cand_items, target_n, seed + 800 + hop, deadline, mode, pi1, bsz_checker
            )
            ev["verify"] = vinfo
            if accepted is not None:
                return accepted, cand_items

        if min_pen is None or float(min_pen) > 300.0:
            break
        if float(min_pen) < best_pen * 0.95:
            best_pen = float(min_pen)
            stale_hops = 0
        else:
            stale_hops += 1
            if stale_hops >= 2:
                break

        rem_after = deadline - time.perf_counter()
        if hop + 1 >= max_hops or rem_after < 16.0:
            break

        # Short 4-5s Sparrow kick to escape the L-BFGS-B local minimum
        kick_items, kick_len, kick_info = _run_warm_sparrow_pass(
            data,
            cur_items,
            target_n,
            sep=1.003,
            seconds=min(5.0, max(4.0, rem_after * 0.2)),
            seed=seed + 900 + hop * 17,
            workers=workers,
            folder=folder / f"kick_{hop}",
            pi1=pi1,
            st=st,
        )
        events.append({"stage": f"basin_kick{hop}", "target": target_n, "end_len": kick_info.get("end_len")})
        if kick_items is not None:
            cur_items = kick_items
            if kick_len <= float(data["L"]) + 1e-6:
                accepted, vinfo = _try_accept_items(
                    data, kick_items, target_n, seed + 950 + hop, deadline, mode, pi1, bsz_checker
                )
                if accepted is not None:
                    return accepted, kick_items

    return None, cur_items


def _run_multiscale_stage(
    data: dict[str, Any],
    ms_split: dict[str, Any],
    target_n: int,
    deadline: float,
    seed: int,
    workers: int,
    mode: str,
    folder: Path,
    pi1: Any,
    st: Any,
    sw: Any,
    core: Any,
    bsz_checker: Any,
    lns_ms: Any,
    events: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Mũi 3.3: Pack large skeleton -> insert small pieces via distance transform -> polish."""
    rem = deadline - time.perf_counter()
    if rem < 24.0:
        return None

    large_indices = ms_split["large_indices"]
    small_indices = ms_split["small_indices"]
    large_data = lns_ms.build_large_subproblem(data, large_indices)
    L = float(data["L"])

    # Step A: Pack large pieces only with slightly tighter strip budget (reserve ~2% pockets)
    old_active = pi1._BSZ_ACTIVE_DATA
    try:
        pi1._BSZ_ACTIVE_DATA = large_data
        large_s = min(32.0, max(12.0, rem * 0.55))
        large_local_items, large_len, large_info = _run_cold_whole_sheet_pass(
            large_data,
            target_n,
            sep=1.006,
            seconds=large_s,
            seed=seed + 4100,
            workers=workers,
            folder=folder / "ms_large",
            pi1=pi1,
            sw=sw,
        )
    finally:
        pi1._BSZ_ACTIVE_DATA = old_active

    ev: dict[str, Any] = {
        "stage": "multiscale",
        "target": target_n,
        "split": ms_split,
        "large_len": large_info.get("end_len"),
    }
    events.append(ev)
    if large_local_items is None or large_len > L + 1e-6:
        ev["status"] = "large_did_not_fit"
        return None

    # Remap local large item_ids back to original full-problem indices
    large_full_items = [
        {
            "item_id": int(large_indices[int(it["item_id"])]),
            "transformation": copy.deepcopy(it["transformation"]),
        }
        for it in large_local_items
    ]

    # Step B: Insert all small pieces into pockets via distance transform
    combined_items, ins_info = lns_ms.insert_small_pieces_distance_transform(
        data,
        large_full_items,
        small_indices,
        target_n,
        core,
        grid_mm=4.0,
        min_gap=1.002,
        deadline=min(deadline - 4.0, time.perf_counter() + 12.0),
    )
    ev["insert"] = ins_info
    if combined_items is None:
        ev["status"] = "pocket_insert_incomplete"
        return None

    # Step C: Verify immediately (with micro-jitter if needed)
    accepted, vinfo = _try_accept_items(
        data, combined_items, target_n, seed + 4200, deadline, mode, pi1, bsz_checker
    )
    ev["verify"] = vinfo
    if accepted is not None:
        return accepted

    # Optional 10s tight polish if needed
    if (deadline - time.perf_counter()) >= 12.0:
        polished, _ = _run_lbfgs_basin_hopping(
            data,
            combined_items,
            target_n,
            deadline=min(deadline, time.perf_counter() + 14.0),
            seed=seed + 4300,
            workers=workers,
            mode=mode,
            folder=folder / "ms_polish",
            pi1=pi1,
            st=st,
            core=core,
            bsz_checker=bsz_checker,
            events=events,
            max_hops=1,
        )
        return polished
    return None


def run_phase2(
    root: Path,
    input_path: Path,
    incumbent_path: Path,
    cand_paths: list[Path],
    *,
    mode: str,
    deadline_mono: float,
    seed: int = 42,
    workers: int = 3,
    workdir: Path,
) -> dict[str, Any]:
    """Execute Phase 2 consolidation loop on all `workers` CPUs until `deadline_mono`."""
    for p in (
        root,
        root / "checker",
        root / "solver",
        root / "solver" / "FIT_FIX",
        root / "solver" / "parity_i1",
        root / "vinh",
    ):
        if p.is_dir() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

    import bsz_checker  # noqa: E402
    import lns_multiscale as lns_ms  # noqa: E402
    import parity  # noqa: E402
    import parity_i1 as pi1  # noqa: E402
    import sparrow_tile as st  # noqa: E402
    import sparrow_warm as sw  # noqa: E402

    core = sw.core
    data = json.loads(input_path.read_text(encoding="utf-8-sig"))
    pi1._BSZ_ACTIVE_DATA = data
    os.environ["BOLT_MODE"] = mode
    os.environ["BOLT_PROFILE"] = "300s"

    rem_total = max(0.0, deadline_mono - time.monotonic())
    deadline = time.perf_counter() + rem_total
    started = time.perf_counter()

    best_n = 0
    if incumbent_path.is_file():
        cur_out = json.loads(incumbent_path.read_text(encoding="utf-8-sig"))
        ok0, v0, _ = bsz_checker.check_bsz_with_margin(data, cur_out, mode=mode, required_margin=1.0001)
        if ok0:
            best_n = int(v0["n"])

    L = float(data["L"])
    W = float(data["W"])
    npk = sum(int(p["quantity"]) for p in data["pieces"])
    ub = math.floor(L * W / core.kit_area(data))
    ms_split = lns_ms.select_multiscale_split(data)

    raw_cands: list[dict[str, Any]] = []
    for cp in cand_paths:
        if cp.is_file():
            try:
                raw_cands.append(json.loads(cp.read_text(encoding="utf-8-sig")))
            except (OSError, ValueError):
                pass

    events: list[dict[str, Any]] = []
    improvements = 0
    winner_stage = None

    def commit_solution(out_doc: dict[str, Any], new_n: int, stage_name: str) -> None:
        nonlocal best_n, improvements, winner_stage
        parity.atomic_write_json(incumbent_path, out_doc)
        best_n = int(new_n)
        improvements += 1
        winner_stage = stage_name

    sparrow_ok, sparrow_msg = pi1.check_sparrow_binary()
    if not sparrow_ok:
        return {
            "ran": False,
            "reason": f"sparrow_unavailable:{sparrow_msg}",
            "best_n": best_n,
            "improvements": 0,
            "events": events,
        }

    attempt_round = 0
    while best_n < ub and (deadline - time.perf_counter()) >= 14.0:
        attempt_round += 1
        target = best_n + 1
        rem = deadline - time.perf_counter()
        best_cand = select_best_n1_candidate(raw_cands, target, data)
        warm_items = copy.deepcopy(best_cand["items"]) if best_cand is not None else None
        warm_len = float(best_cand["length"]) if best_cand is not None else None
        plan = decide_phase2_plan(
            target, npk, warm_len, L, rem, multiscale_eligible=(ms_split is not None)
        )
        events.append(
            {
                "round": attempt_round,
                "plan": plan,
                "cand_source": best_cand.get("source") if best_cand else None,
            }
        )

        cracked = False

        # --- Stage 2.1 (Mũi 2): Whole-Sheet Warm Seam-Release + 3-step Gap Annealing ---
        if plan["run_warm_seam_release"] and warm_items is not None:
            anneal_sched = GAP_ANNEAL_SCHEDULE if mode == "Z" else GAP_ANNEAL_SCHEDULE_BS
            for pass_idx, sep in enumerate(anneal_sched):
                rem_now = deadline - time.perf_counter()
                if rem_now < 12.0:
                    break
                share = 0.22 if plan["run_cold_whole_sheet"] else 0.30
                pass_s = min(38.0 if pass_idx == 0 else 28.0, max(10.0, rem_now * share))
                new_items, new_len, info = _run_warm_sparrow_pass(
                    data,
                    warm_items,
                    target,
                    sep=sep,
                    seconds=pass_s,
                    seed=seed + 1100 + attempt_round * 50 + pass_idx * 13,
                    workers=workers,
                    folder=workdir / f"r{attempt_round}_warm_p{pass_idx}",
                    pi1=pi1,
                    st=st,
                )
                ev = {"stage": f"warm_anneal_p{pass_idx}", "target": target, "sep": sep, **info}
                events.append(ev)
                if new_items is not None:
                    if warm_len is None or new_len < warm_len:
                        warm_items, warm_len = new_items, new_len
                    if new_len <= L + 1e-6:
                        accepted, vinfo = _try_accept_items(
                            data, new_items, target, seed + 1200 + pass_idx, deadline, mode, pi1, bsz_checker
                        )
                        ev["verify"] = vinfo
                        if accepted is not None:
                            commit_solution(accepted, target, f"phase2_warm_p{pass_idx}")
                            cracked = True
                            break
            if cracked:
                raw_cands.clear()
                continue

        # --- Stage 2.2 (Mũi 3.1): Tight-Gap L-BFGS-B + Basin Hopping (up to 6 hops) ---
        if warm_items is not None and warm_len is not None and (warm_len / L - 1.0) <= LBFGS_MAX_EXCESS:
            if (deadline - time.perf_counter()) >= 14.0:
                accepted, warm_items = _run_lbfgs_basin_hopping(
                    data,
                    warm_items,
                    target,
                    deadline=min(deadline, time.perf_counter() + 55.0),
                    seed=seed + 1400 + attempt_round * 37,
                    workers=workers,
                    mode=mode,
                    folder=workdir / f"r{attempt_round}_lbfgs",
                    pi1=pi1,
                    st=st,
                    core=core,
                    bsz_checker=bsz_checker,
                    events=events,
                )
                if accepted is not None:
                    commit_solution(accepted, target, "phase2_lbfgs_basin")
                    raw_cands.clear()
                    continue

        # --- Stage 2.3 (Mũi 1): Whole-Sheet Cold Continuous Sparrow (<= 450 pieces) ---
        if plan["run_cold_whole_sheet"]:
            for cold_idx in range(2):
                rem_now = deadline - time.perf_counter()
                if rem_now < 18.0:
                    break
                cold_s = min(55.0, max(16.0, rem_now * (0.45 if cold_idx == 0 else 0.55)))
                cold_items, cold_len, info = _run_cold_whole_sheet_pass(
                    data,
                    target,
                    sep=1.006 if cold_idx == 0 else 1.0025,
                    seconds=cold_s,
                    seed=seed + 2000 + attempt_round * 100 + cold_idx * 29,
                    workers=workers,
                    folder=workdir / f"r{attempt_round}_cold_{cold_idx}",
                    pi1=pi1,
                    sw=sw,
                )
                ev = {"stage": f"cold_whole_{cold_idx}", "target": target, "pieces": target * npk, **info}
                events.append(ev)
                if cold_items is None:
                    continue
                if warm_len is None or cold_len < warm_len:
                    warm_items, warm_len = cold_items, cold_len
                if cold_len <= L + 1e-6:
                    accepted, vinfo = _try_accept_items(
                        data, cold_items, target, seed + 2100 + cold_idx, deadline, mode, pi1, bsz_checker
                    )
                    ev["verify"] = vinfo
                    if accepted is not None:
                        commit_solution(accepted, target, f"phase2_cold_whole_{cold_idx}")
                        cracked = True
                        break
                elif (cold_len / L - 1.0) <= LBFGS_MAX_EXCESS and (deadline - time.perf_counter()) >= 14.0:
                    accepted, _ = _run_lbfgs_basin_hopping(
                        data,
                        cold_items,
                        target,
                        deadline=min(deadline, time.perf_counter() + 30.0),
                        seed=seed + 2200 + cold_idx * 19,
                        workers=workers,
                        mode=mode,
                        folder=workdir / f"r{attempt_round}_cold_lbfgs_{cold_idx}",
                        pi1=pi1,
                        st=st,
                        core=core,
                        bsz_checker=bsz_checker,
                        events=events,
                        max_hops=3,
                    )
                    if accepted is not None:
                        commit_solution(accepted, target, f"phase2_cold_lbfgs_{cold_idx}")
                        cracked = True
                        break
            if cracked:
                raw_cands.clear()
                continue

        # --- Stage 2.4 (Mũi 3.2): Sliding-Window LNS Destroy-and-Repack ---
        if (
            warm_items is not None
            and warm_len is not None
            and 0.0 < (warm_len / L - 1.0) <= LNS_MAX_EXCESS
            and (deadline - time.perf_counter()) >= 22.0
        ):
            lns_items, lns_len, lns_evs = lns_ms.run_sliding_window_lns(
                data,
                warm_items,
                warm_len,
                target,
                deadline=min(deadline - 8.0, time.perf_counter() + 42.0),
                seed=seed + 3000 + attempt_round * 41,
                workers=workers,
                folder=workdir / f"r{attempt_round}_lns",
                pi1=pi1,
                parity_mod=parity,
                core=core,
            )
            events.extend(lns_evs)
            if lns_len < warm_len:
                warm_items, warm_len = lns_items, lns_len
                if lns_len <= L + 1e-6:
                    accepted, _ = _try_accept_items(
                        data, lns_items, target, seed + 3200, deadline, mode, pi1, bsz_checker
                    )
                    if accepted is not None:
                        commit_solution(accepted, target, "phase2_sliding_lns")
                        raw_cands.clear()
                        continue
                elif (lns_len / L - 1.0) <= LBFGS_MAX_EXCESS and (deadline - time.perf_counter()) >= 12.0:
                    accepted, _ = _run_lbfgs_basin_hopping(
                        data,
                        lns_items,
                        target,
                        deadline=min(deadline, time.perf_counter() + 24.0),
                        seed=seed + 3300,
                        workers=workers,
                        mode=mode,
                        folder=workdir / f"r{attempt_round}_lns_lbfgs",
                        pi1=pi1,
                        st=st,
                        core=core,
                        bsz_checker=bsz_checker,
                        events=events,
                        max_hops=2,
                    )
                    if accepted is not None:
                        commit_solution(accepted, target, "phase2_lns_lbfgs")
                        raw_cands.clear()
                        continue

        # --- Stage 2.5 (Mũi 3.3): Multi-Scale Large -> Small Decomposition ---
        if ms_split is not None and (deadline - time.perf_counter()) >= 28.0:
            accepted = _run_multiscale_stage(
                data,
                ms_split,
                target,
                deadline=min(deadline - 4.0, time.perf_counter() + 48.0),
                seed=seed + 4000 + attempt_round * 53,
                workers=workers,
                mode=mode,
                folder=workdir / f"r{attempt_round}_ms",
                pi1=pi1,
                st=st,
                sw=sw,
                core=core,
                bsz_checker=bsz_checker,
                lns_ms=lns_ms,
                events=events,
            )
            if accepted is not None:
                commit_solution(accepted, target, "phase2_multiscale")
                raw_cands.clear()
                continue

        # --- Stage 2.6: 3-CPU Deep Tile Search fallback for > 450 pieces ---
        if plan["run_deep_tile_3cpu"] and (deadline - time.perf_counter()) >= 22.0:
            try:
                from algorithms.tile_layout import CAN_SQUEEZE, search_tiles  # type: ignore  # noqa: E402

                if CAN_SQUEEZE:
                    tile_improved = False

                    def _keep_tile(pair):
                        nonlocal tile_improved
                        doc_t, _ = pair
                        ok_t, v_t, _ = bsz_checker.check_bsz_with_margin(data, doc_t, mode=mode, required_margin=1.0001)
                        if ok_t and int(v_t["n"]) > best_n:
                            commit_solution(doc_t, int(v_t["n"]), "phase2_deep_tile_3cpu")
                            tile_improved = True

                    t_tile0 = time.perf_counter()
                    search_tiles(
                        data,
                        deadline - 2.0,
                        _keep_tile,
                        known_count=lambda: best_n,
                        workers=workers,
                        mode=mode,
                        profile="300s",
                    )
                    events.append(
                        {
                            "stage": "deep_tile_3cpu",
                            "target": target,
                            "improved": tile_improved,
                            "elapsed_s": round(time.perf_counter() - t_tile0, 3),
                        }
                    )
                    if tile_improved:
                        raw_cands.clear()
                        continue
            except Exception as exc:  # noqa: BLE001
                events.append({"stage": "deep_tile_3cpu", "error": f"{type(exc).__name__}: {exc}"[:200]})

        break

    return {
        "ran": True,
        "best_n": best_n,
        "improvements": improvements,
        "winner_stage": winner_stage,
        "elapsed_s": round(time.perf_counter() - started, 3),
        "events": events,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--incumbent", type=Path, required=True)
    parser.add_argument("--candidates", type=Path, nargs="*", default=[])
    parser.add_argument("--mode", choices=["B", "S", "Z"], required=True)
    parser.add_argument("--deadline", type=float, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--workdir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    res = run_phase2(
        root=args.root,
        input_path=args.input,
        incumbent_path=args.incumbent,
        cand_paths=list(args.candidates),
        mode=args.mode,
        deadline_mono=args.deadline,
        seed=args.seed,
        workers=args.workers,
        workdir=args.workdir,
    )
    args.report.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "events"}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
