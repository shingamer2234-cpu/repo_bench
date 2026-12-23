"""Wave 2 Phase 2 engine (232s -> 286s, ALL 3 CPUs): 3 high-yield weapons.

Runs AFTER Phase 1 (232s full-strength V1-grade 2A + 2B) locks in the 83.6%+ floor
and hands off the shortest `(n_best + 1)` strips from BOTH 2B and 2A.

Three complementary weapons (strictly enforcing B / S / Z and >= 1.0001 mm margin):
  - Stage 2.1: 3-CPU Tight-Gap L-BFGS-B (`clearance=1.006, quad_segs=8`) + Basin Hopping
               (proven +54 kits in Wave 1 even from weak Phase 1!).
  - Stage 2.2: Native Rust Fixed-Box `L = 6,000 mm` (`SPARROW_TARGET_WIDTH = L + 2*sep`,
               `SPARROW_SHRINK_STEP = 1.0`, `ULT_WINDOWS = 1`) overlap minimization on 3 CPUs
               + quick L-BFGS-B finish.
  - Stage 2.3: Compensated Non-Homogeneous Tiles (`O_plus`, `O_minus`) + Pairwise Interlocking
               Meta-Polygons + Exact MILP (`scipy.optimize.milp`) + 0.25mm exact profile stitch
               + quick L-BFGS-B finish.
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

LBFGS_MAX_EXCESS = 0.055
FIXED_BOX_MAX_EXCESS = 0.085
BASIN_MAX_HOPS = 5


def select_top_n1_candidates(
    candidates: list[dict[str, Any]],
    target_n: int,
    data: dict[str, Any],
    max_cands: int = 2,
) -> list[dict[str, Any]]:
    """Pick up to `max_cands` shortest valid exact-count `target_n` candidates across distinct sources."""
    expected = Counter({i: int(target_n) * int(p["quantity"]) for i, p in enumerate(data["pieces"])})
    valid: list[dict[str, Any]] = []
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
        valid.append(cand)
    valid.sort(key=lambda c: float(c["length"]))
    chosen: list[dict[str, Any]] = []
    seen_sources: set[str] = set()
    for c in valid:
        src = str(c.get("source") or f"idx_{len(chosen)}")
        if src in seen_sources:
            continue
        seen_sources.add(src)
        chosen.append(c)
        if len(chosen) >= max_cands:
            break
    return chosen


def select_best_n1_candidate(
    candidates: list[dict[str, Any]],
    target_n: int,
    data: dict[str, Any],
) -> dict[str, Any] | None:
    """Pick the shortest valid exact-count `target_n` candidate across 2A/ortho and 2B."""
    top = select_top_n1_candidates(candidates, target_n, data, max_cands=1)
    return top[0] if top else None


def decide_phase2_plan(
    target_n: int,
    npk: int,
    warm_length: float | None,
    L: float,
    remaining_s: float,
    *,
    milp_eligible: bool = True,
) -> dict[str, Any]:
    """Pure, unit-testable Wave 2 strategy selector for Phase 2."""
    total_pieces = int(target_n) * int(npk)
    excess = (float(warm_length) / float(L) - 1.0) if (warm_length is not None and L > 0) else math.inf
    run_lbfgs = bool(warm_length is not None and math.isfinite(excess) and excess <= LBFGS_MAX_EXCESS and remaining_s >= 10.0)
    run_fixed_box = bool(warm_length is not None and math.isfinite(excess) and excess <= FIXED_BOX_MAX_EXCESS and remaining_s >= 14.0)
    run_comp_milp = bool(milp_eligible and remaining_s >= 18.0)
    return {
        "target_n": int(target_n),
        "total_pieces": total_pieces,
        "excess": round(excess, 6) if math.isfinite(excess) else None,
        "run_lbfgs_basin_hopping": run_lbfgs,
        "run_rust_fixed_box": run_fixed_box,
        "run_compensated_milp": run_comp_milp,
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
    """Normalize, check (with Z-only micro_jitter rescue), and verify BSZ + 1.0001mm margin."""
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


def _run_rust_fixed_box_pass(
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
    """Native Rust Fixed-Box `L = 6,000 mm` + `ULT_WINDOWS = 1` overlap minimization!

    Uses `SPARROW_TARGET_WIDTH = L + 2*sep` and `SPARROW_SHRINK_STEP = 1.0` so the
    compiled `sparrow_i1` binary jumps straight to the fixed box `L x W` and runs
    3-CPU windowed GLS overlap minimization, stopping immediately once feasible!
    """
    L = float(data["L"])
    warm_doc = st.warm_doc(data, copy.deepcopy(items), target_n)
    warm_doc["min_item_separation"] = float(sep)
    padded = pi1.pad_doc_warm(warm_doc, sep=sep)
    res, info = pi1.run_sparrow_deadline(
        padded,
        folder,
        seconds=seconds,
        seed=seed,
        workers=workers,
        target_width=L + 2.0 * float(sep),
        shrink_step=1.0,
        compress_only=False,
        exact_geom=False,
        tune_params=None,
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


def _run_warm_kick_pass(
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
    warm_doc = st.warm_doc(data, copy.deepcopy(items), target_n)
    warm_doc["min_item_separation"] = float(sep)
    padded = pi1.pad_doc_warm(warm_doc, sep=sep)
    res, info = pi1.run_sparrow_deadline(
        padded,
        folder,
        seconds=seconds,
        seed=seed,
        workers=workers,
        compress_only=True,
        exact_geom=False,
        tune_params=None,
        compress_io_reserve=1,
    )
    if res is None or "solution" not in res:
        return None, math.inf, info
    unpadded = pi1.unpad_placed_items(res["solution"]["layout"]["placed_items"], sep=sep)
    norm_items, end_len, _, _ = pi1._normalize_x_and_align_y(data, unpadded)
    y_ok, _, _ = pi1.check_items_within_y_bounds(data, norm_items, tol=1e-6)
    if not y_ok or not math.isfinite(end_len):
        return None, math.inf, info
    info["end_len"] = round(end_len, 3)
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
    """Run tight-gap 3-CPU L-BFGS-B (`1.006 mm, quad_segs=8`) + Basin Hopping kicks."""
    try:
        import multi  # type: ignore  # noqa: E402
    except ImportError:
        return None, items

    cur_items = copy.deepcopy(items)
    best_pen = math.inf
    stale_hops = 0

    for hop in range(max_hops):
        rem = deadline - time.perf_counter()
        if rem < 7.0:
            break
        lbfgs_s = min(14.0 if hop == 0 else 9.0, rem - 1.5)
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

        if min_pen is None or float(min_pen) > 350.0:
            break
        if float(min_pen) < best_pen * 0.96:
            best_pen = float(min_pen)
            stale_hops = 0
        else:
            stale_hops += 1
            if stale_hops >= 2:
                break

        rem_after = deadline - time.perf_counter()
        if hop + 1 >= max_hops or rem_after < 12.0:
            break

        kick_sep = 1.004 if mode == "Z" else 1.005
        kick_items, kick_len, kick_info = _run_warm_kick_pass(
            data,
            cur_items,
            target_n,
            sep=kick_sep,
            seconds=min(5.0, max(4.0, rem_after * 0.25)),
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
                accepted, _ = _try_accept_items(
                    data, kick_items, target_n, seed + 950 + hop, deadline, mode, pi1, bsz_checker
                )
                if accepted is not None:
                    return accepted, kick_items

    return None, cur_items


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
    """Execute Wave 2 Phase 2 cascade on all `workers` CPUs until `deadline_mono`."""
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
    import compensated_milp as cmilp  # noqa: E402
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
    milp_eligible = cmilp.select_compensation_spec(data) is not None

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
    while best_n < ub and (deadline - time.perf_counter()) >= 10.0:
        attempt_round += 1
        target = best_n + 1
        rem = deadline - time.perf_counter()
        top_cands = select_top_n1_candidates(raw_cands, target, data, max_cands=2)
        best_cand = top_cands[0] if top_cands else None
        warm_items = copy.deepcopy(best_cand["items"]) if best_cand is not None else None
        warm_len = float(best_cand["length"]) if best_cand is not None else None
        plan = decide_phase2_plan(target, npk, warm_len, L, rem, milp_eligible=milp_eligible)
        events.append(
            {
                "round": attempt_round,
                "plan": plan,
                "cand_sources": [c.get("source") for c in top_cands],
                "cand_lengths": [round(float(c["length"]), 2) for c in top_cands],
            }
        )

        # --- Stage 2.1: 3-CPU Homotopy L-BFGS-B (`1.005 mm, quad_segs=8`) + Basin Hopping ---
        # Tries top-2 distinct topologies (e.g. 2B_tile AND ortho_c2f/ortho_colgen)!
        won_round = False
        for c_idx, cand in enumerate(top_cands):
            c_len = float(cand["length"])
            if (c_len / L - 1.0) > LBFGS_MAX_EXCESS or (deadline - time.perf_counter()) < 10.0:
                continue
            lbfgs_budget = min(22.0 if c_idx == 0 else 16.0, max(10.0, (deadline - time.perf_counter()) * 0.40))
            accepted, refined_items = _run_lbfgs_basin_hopping(
                data,
                copy.deepcopy(cand["items"]),
                target,
                deadline=min(deadline - 1.0, time.perf_counter() + lbfgs_budget),
                seed=seed + 1400 + attempt_round * 37 + c_idx * 113,
                workers=workers,
                mode=mode,
                folder=workdir / f"r{attempt_round}_c{c_idx}_lbfgs",
                pi1=pi1,
                st=st,
                core=core,
                bsz_checker=bsz_checker,
                events=events,
                max_hops=BASIN_MAX_HOPS if c_idx == 0 else 2,
            )
            if c_idx == 0:
                warm_items = refined_items
            if accepted is not None:
                commit_solution(accepted, target, f"phase2_homotopy_lbfgs_c{c_idx}")
                raw_cands.clear()
                won_round = True
                break
        if won_round:
            continue

        # --- Stage 2.2: Native Rust Fixed-Box L = 6,000 mm + ULT_WINDOWS=1 Overlap Min ---
        for c_idx, cand in enumerate(top_cands):
            c_len = float(cand["length"])
            if (c_len / L - 1.0) > FIXED_BOX_MAX_EXCESS or (deadline - time.perf_counter()) < 12.0:
                continue
            seed_items = warm_items if (c_idx == 0 and warm_items is not None) else copy.deepcopy(cand["items"])
            fb_sep = 1.0045 if mode == "Z" else 1.0055
            fb_s = min(18.0 if c_idx == 0 else 14.0, max(8.0, (deadline - time.perf_counter()) * 0.42))
            fb_items, fb_len, fb_info = _run_rust_fixed_box_pass(
                data,
                seed_items,
                target,
                sep=fb_sep,
                seconds=fb_s,
                seed=seed + 2400 + attempt_round * 43 + c_idx * 131,
                workers=workers,
                folder=workdir / f"r{attempt_round}_c{c_idx}_fixedbox",
                pi1=pi1,
                st=st,
            )
            ev = {"stage": f"rust_fixed_box_c{c_idx}", "target": target, "sep": fb_sep, **fb_info}
            events.append(ev)
            if fb_items is not None:
                if fb_len <= L + 1e-6:
                    accepted, vinfo = _try_accept_items(
                        data, fb_items, target, seed + 2500 + c_idx, deadline, mode, pi1, bsz_checker
                    )
                    ev["verify"] = vinfo
                    if accepted is not None:
                        commit_solution(accepted, target, f"phase2_rust_fixed_box_c{c_idx}")
                        raw_cands.clear()
                        won_round = True
                        break
                elif (fb_len / L - 1.0) <= 0.035 and (deadline - time.perf_counter()) >= 10.0:
                    accepted, _ = _run_lbfgs_basin_hopping(
                        data,
                        fb_items,
                        target,
                        deadline=min(deadline - 1.0, time.perf_counter() + 12.0),
                        seed=seed + 2600 + c_idx,
                        workers=workers,
                        mode=mode,
                        folder=workdir / f"r{attempt_round}_c{c_idx}_fb_lbfgs",
                        pi1=pi1,
                        st=st,
                        core=core,
                        bsz_checker=bsz_checker,
                        events=events,
                        max_hops=1,
                    )
                    if accepted is not None:
                        commit_solution(accepted, target, f"phase2_fixedbox_lbfgs_c{c_idx}")
                        raw_cands.clear()
                        won_round = True
                        break
        if won_round:
            continue

        # --- Stage 2.3: Compensated Non-Homogeneous Tiles + Exact MILP ---
        if plan["run_compensated_milp"] and (deadline - time.perf_counter()) >= 18.0:
            milp_deadline = min(deadline - 8.0, time.perf_counter() + 26.0)
            m_items, m_len, m_info = cmilp.run_compensated_milp_stage(
                data,
                target,
                deadline=milp_deadline,
                seed=seed + 5000 + attempt_round * 61,
                workers=workers,
                folder=workdir / f"r{attempt_round}_milp",
                pi1=pi1,
                parity_mod=parity,
                core=core,
            )
            ev_m = {"stage": "compensated_milp", "target": target, **m_info}
            events.append(ev_m)
            if m_items is not None:
                if m_len <= L + 1e-6:
                    accepted, vinfo = _try_accept_items(
                        data, m_items, target, seed + 5500, deadline, mode, pi1, bsz_checker
                    )
                    ev_m["verify"] = vinfo
                    if accepted is not None:
                        commit_solution(accepted, target, "phase2_compensated_milp")
                        raw_cands.clear()
                        continue
                elif (m_len / L - 1.0) <= 0.035 and (deadline - time.perf_counter()) >= 9.0:
                    accepted, _ = _run_lbfgs_basin_hopping(
                        data,
                        m_items,
                        target,
                        deadline=deadline - 1.0,
                        seed=seed + 5600,
                        workers=workers,
                        mode=mode,
                        folder=workdir / f"r{attempt_round}_milp_lbfgs",
                        pi1=pi1,
                        st=st,
                        core=core,
                        bsz_checker=bsz_checker,
                        events=events,
                        max_hops=1,
                    )
                    if accepted is not None:
                        commit_solution(accepted, target, "phase2_milp_lbfgs")
                        raw_cands.clear()
                        continue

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
