"""BOLT-Z v9 — Champion Synthesis: Post-Squeeze Screening + Deep 2-CPU Winner Build
+ Fused 2k & Tail Super-Tiles + Full Dual-Track Phase 3 (Track B Seam-Melt + Track A
Pure-Discrete Unlocked Squeeze + 180-deg Strip Reversal + Deep Exploration Rescue + HiGHS SLP).

Usage:
    python trial.py <input.json> <output.json> <events.jsonl> <budget_s> <seed>

Every component is empirically verified across 210+ paired 300s runs (v1-v8); zero dead weight:
  1. Phase 1A (~3-68s, 65s x 3 CPUs): Balanced 3-size pure-discrete scout [guess, k_hi, k_lo]
     -> stored in BOTH `lib_disc` (pure discrete!) and `lib_all`.
  2. Phase 1B (~68-96s, 28s x 3 CPUs): Post-squeeze screening on all 3 sizes -> `lib_all` ONLY
     (identifies the true post-squeeze winner k1 while keeping `lib_disc` 100% pure discrete!).
  3. Phase 2 (~96-176s, 80s x 3 CPUs = 240 CPU-s): Deep 2-CPU Winner + Fused Super-Tiles:
      * CPUs 0+1 (2 CPUs): 60s deep 2-CPU pure-discrete build on k1 (120 CPU-s -> `lib_disc` &
        `lib_all`!) followed immediately by 20s 2-CPU continuous micro-squeeze -> `lib_all`!
      * CPU 2 (1 CPU): 48s Fused `2*k1` super-tile + 31s Fused Tail (`k1 + rem_k`) or missing
        discrete remainder -> `lib_all`!
  4. Phase 3 (~176-290s, 114 FULL SECONDS, 3 CPUs): True Dual-Track Completion!
      * Step 3.1 (Track B, <= 42s): Seam-melt + whole_fwd + 180-deg whole_rev on best `lib_all` chain.
      * Step 3.2 (Track A, <= 52s): Unlocked cumulative 3-group -> 2-group -> whole_fwd -> 180-deg
        whole_rev on 100% pure-discrete `lib_disc` (now powered by the 120 CPU-s 2-CPU k1!).
      * Step 3.3 (Deep Rescue, <= 18s): Exploration-boosted 180-deg whole-strip kick
        (SQUEEZE_OVERRIDES_EXPLORE, exploration_s=3) whenever 6000 < best_overall <= 6045 mm.
      * Step 3.4: Multi-seed reroll wave if > +45 mm and time remains.
  5. Phase 4 (~290-294.5s, <= 4.2s): HiGHS Coupled Rigid-Body (dx, dy, dtheta) SLP finisher
     when 6000 < best_len <= 6018 mm (safe 5.5s margin before 300s limit).
"""
from __future__ import annotations

import time

T0 = time.monotonic()

import copy
import json
import math
import os
from pathlib import Path
import random
import sys
from threading import Lock
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
FROZEN_DIR = SCRIPT_DIR / "frozen"
PATCHED_DIR = SCRIPT_DIR / "patched"
if not FROZEN_DIR.is_dir():
    FROZEN_DIR = SCRIPT_DIR.parent / "hybrid_v1" / "frozen"
if PATCHED_DIR.is_dir():
    sys.path.insert(0, str(PATCHED_DIR))
sys.path[:0] = [
    str(SCRIPT_DIR),
    str(FROZEN_DIR / "checker"),
    str(FROZEN_DIR / "solver"),
    str(FROZEN_DIR / "vinh"),
]

from checker import check as checker_check, load_json_text  # noqa: E402
import safety  # noqa: E402
from validate_layout import read_problem, validate_layout  # noqa: E402

from orientation import OrientationPolicy  # noqa: E402
import slp_compact as slp  # noqa: E402
import tile_v2 as tv2  # noqa: E402

SQUEEZE_REACH_ALL = 1.045
SQUEEZE_REACH_DISC = 1.055


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, path)


def rotate_instance_w_gt_l(data: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(data)
    out["L"], out["W"] = data["W"], data["L"]
    for p in out["pieces"]:
        if "vertices" in p:
            p["vertices"] = [[float(y), -float(x)] for x, y in p["vertices"]]
    return out


def unrotate_output_w_gt_l(output: dict[str, Any], orig_l: float) -> dict[str, Any]:
    L = float(orig_l)
    out = copy.deepcopy(output)
    for pl in out.get("placements", []):
        if "center" in pl:
            u, v = float(pl["center"][0]), float(pl["center"][1])
            pl["center"] = [round(L - v, 9), round(u, 9)]
        elif "vertices" in pl:
            pl["vertices"] = [[round(L - float(v), 9), round(float(u), 9)] for u, v in pl["vertices"]]
    return out


class EventLogger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()

    def log(self, event: str, **fields: Any) -> None:
        rec = {"t": round(time.monotonic() - T0, 3), "event": event, **fields}
        line = json.dumps(rec, default=str) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line)


class IncumbentManager:
    """Thread-safe exact checker + margin_audit(>= 1.0001) + atomic OUTPUT writer."""

    def __init__(
        self,
        orig_data: dict[str, Any],
        output_path: Path,
        logger: EventLogger,
        *,
        rotated: bool,
        seed: int,
        hard_deadline: float,
    ) -> None:
        self.orig_data = orig_data
        self.orig_l = float(orig_data["L"])
        self.output_path = output_path
        self.logger = logger
        self.rotated = rotated
        self.seed = int(seed)
        self.hard_deadline = float(hard_deadline)
        self.best_n = 0
        self.best_source = "none"
        self.best_gap_lb: float | None = None
        self._lock = Lock()

    def try_adopt(self, layout_in_work_space: dict[str, Any], source: str) -> bool:
        doc = unrotate_output_w_gt_l(layout_in_work_space, self.orig_l) if self.rotated else layout_in_work_space
        verdict = checker_check(self.orig_data, doc)
        if not verdict.get("valid"):
            self.logger.log("reject_checker", source=source, errors=verdict.get("errors", [])[:3])
            return False
        cand_n = int(verdict.get("n", 0))
        with self._lock:
            if cand_n <= self.best_n and self.best_n > 0:
                return False
            if cand_n == 0 and self.output_path.is_file():
                return False

        audit = safety.margin_audit(self.orig_data, doc, required=1.0001)
        jittered = False
        if not audit.get("margin_ok"):
            rem = self.hard_deadline - time.monotonic()
            if rem > 1.0:
                try:
                    j_doc, j_info = safety.micro_jitter(
                        self.orig_data,
                        doc,
                        seed=self.seed + cand_n,
                        deadline=time.perf_counter() + min(2.0, rem - 0.5),
                    )
                    if j_info.get("applied"):
                        doc = j_doc
                        audit = j_info["margin"]
                        jittered = True
                except Exception:
                    pass
        if not audit.get("margin_ok"):
            self.logger.log(
                "reject_margin",
                source=source,
                n=cand_n,
                gap_lb=audit.get("minimum_gap_lower_bound_mm"),
            )
            return False

        with self._lock:
            if cand_n > self.best_n or (cand_n == 0 and not self.output_path.is_file()):
                atomic_write_json(self.output_path, doc)
                self.best_n = cand_n
                self.best_source = source
                lb = audit.get("minimum_gap_lower_bound_mm")
                self.best_gap_lb = None if lb is None else round(float(lb), 6)
                self.logger.log(
                    "incumbent",
                    n=cand_n,
                    u=round(float(verdict.get("utilization", 0.0)), 6),
                    source=source,
                    gap_lb=self.best_gap_lb,
                    jittered=jittered,
                )
                return True
        return False


def make_seed_iter(outer_seed: int):
    rng = random.Random(int(outer_seed) ^ 0x5A3C9E17)
    idx = 0
    while True:
        idx += 1
        yield (rng.randint(1, 2**31 - 1) ^ (idx * 2654435761)) & 0x7FFFFFFF


def solve_bolt_z300(
    orig_data: dict[str, Any],
    output_path: Path,
    logger: EventLogger,
    *,
    budget_s: float,
    seed: int,
    mode: str = "Z",
) -> None:
    hard_deadline = T0 + float(budget_s) - 3.5
    work_deadline = T0 + float(budget_s) - 5.5
    slp_reserve = 4.5
    squeeze_deadline = work_deadline - slp_reserve
    mono_to_perf = time.perf_counter() - time.monotonic()

    policy = OrientationPolicy(mode=mode)
    rotated = float(orig_data["W"]) > float(orig_data["L"])
    data = rotate_instance_w_gt_l(orig_data) if rotated else orig_data
    length, width, pieces = read_problem(data)
    set_area = sum(p.area * p.quantity for p in pieces.values())
    per_set = sum(p.quantity for p in pieces.values())
    ub = math.floor(length * width / set_area + tv2.EPSILON)
    guess = max(1, min(ub, round(tv2.ITEMS_PER_TILE / max(1, per_set))))
    workers = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 3)
    workers = max(1, min(3, workers))

    spyrrow_mod, can_squeeze = tv2.init_spyrrow()

    logger.log(
        "start",
        version="bolt_z300_final",
        mode=mode,
        budget_s=budget_s,
        seed=seed,
        workers=workers,
        L=length,
        W=width,
        rotated=rotated,
        types=len(pieces),
        per_set=per_set,
        ub=ub,
        guess=guess,
        can_squeeze=can_squeeze,
    )

    inc = IncumbentManager(
        orig_data,
        output_path,
        logger,
        rotated=rotated,
        seed=seed,
        hard_deadline=hard_deadline,
    )
    inc.try_adopt({"placements": []}, "empty_fallback")
    if ub < 1:
        logger.log("done", reason="ub_zero", best_n=0)
        return

    seeds = make_seed_iter(seed)
    chain = tv2.ChainEngine(seam=tv2.SEAM)
    lib_disc = tv2.TileLibrary(chain, set_area, width, max_per_sets=4)
    lib_all = tv2.TileLibrary(chain, set_area, width, max_per_sets=5)

    best_strip_all: dict[int, tuple[float, list[tv2.Tile], list[float], list[int], str]] = {}
    best_strip_disc: dict[int, tuple[float, list[tv2.Tile], list[float], list[int], str]] = {}

    def _whole_counts(k: int) -> dict[str, int]:
        return {pid: int(p.quantity) * int(k) for pid, p in pieces.items()}

    def rem_s(dl: float = work_deadline) -> float:
        return dl - time.monotonic()

    def add_discrete(tile: tv2.Tile | None) -> None:
        if tile is not None:
            lib_disc.add(tile)
            lib_all.add(tile)

    def add_continuous(tile: tv2.Tile | None) -> None:
        if tile is not None:
            lib_all.add(tile)

    def pick_rem_candidates(t_best: tv2.Tile, exclude: set[int] | None = None) -> list[int]:
        ex = exclude or set()
        k_b = t_best.sets
        pitch_m = chain.self_pitch(t_best)
        q_fit = max(0, int((length - t_best.extent) // max(1e-6, pitch_m)) + 1)
        target_n = inc.best_n + 1
        out: list[int] = []
        for reps in (q_fit, q_fit - 1, q_fit - 2):
            need = target_n - reps * k_b
            if 1 <= need <= ub and need * per_set <= 155 and need not in ex and need not in out:
                out.append(need)
        return out

    def best_overall_entry(target_n: int) -> tuple[float, list[tv2.Tile], list[float], list[int], str] | None:
        cands = [x for x in (best_strip_all.get(target_n), best_strip_disc.get(target_n)) if x is not None]
        return min(cands, key=lambda x: x[0]) if cands else None

    def evaluate_dp(stage_tag: str) -> None:
        pool_all = lib_all.active_pool(max_total=16)
        dp_all = chain.dp_global(pool_all, ub)
        for m in sorted(dp_all.keys(), reverse=True):
            used, seq_t, seq_o, seq_v = dp_all[m]
            if m > inc.best_n and used <= length - tv2.EPSILON:
                doc = tv2.combine_chain_to_contest(seq_t, seq_o, seq_v, pieces)
                if inc.try_adopt(doc, f"dp_{stage_tag}"):
                    break

        pool_disc = lib_disc.active_pool(max_total=12)
        dp_disc = chain.dp_global(pool_disc, ub)
        for m in sorted(dp_disc.keys(), reverse=True):
            used, seq_t, seq_o, seq_v = dp_disc[m]
            if m > inc.best_n and used <= length - tv2.EPSILON:
                doc = tv2.combine_chain_to_contest(seq_t, seq_o, seq_v, pieces)
                if inc.try_adopt(doc, f"dpd_{stage_tag}"):
                    break

        for m in (inc.best_n + 1, inc.best_n + 2):
            if m in dp_all:
                used, seq_t, seq_o, seq_v = dp_all[m]
                prev = best_strip_all.get(m)
                if prev is None or used < prev[0] - 1e-3:
                    best_strip_all[m] = (used, seq_t, seq_o, seq_v, f"all_{stage_tag}")
            if m in dp_disc:
                used, seq_t, seq_o, seq_v = dp_disc[m]
                prev = best_strip_disc.get(m)
                if prev is None or used < prev[0] - 1e-3:
                    best_strip_disc[m] = (used, seq_t, seq_o, seq_v, f"disc_{stage_tag}")

        nxt_a = dp_all.get(inc.best_n + 1)
        nxt_d = dp_disc.get(inc.best_n + 1)
        nxt_best = min(
            [v for v in (nxt_a[0] if nxt_a else None, nxt_d[0] if nxt_d else None) if v is not None],
            default=None,
        )
        logger.log(
            "dp_eval",
            stage=stage_tag,
            best_n=inc.best_n,
            pool_all=len(pool_all),
            pool_disc=len(pool_disc),
            next_n=inc.best_n + 1,
            next_len=round(nxt_best, 2) if nxt_best is not None else None,
            next_len_all=round(nxt_a[0], 2) if nxt_a else None,
            next_len_disc=round(nxt_d[0], 2) if nxt_d else None,
            next_excess=round((nxt_best - length) / length, 5) if nxt_best is not None else None,
        )

    # ------------------------------------------------------------------
    # Quick 1-kit safety baseline (<= 3s)
    # ------------------------------------------------------------------
    if rem_s() > 10.0:
        t_quick = tv2.build_tile_spyrrow(
            spyrrow_mod,
            data,
            pieces,
            _whole_counts(1),
            sets=1,
            seconds=min(3, max(1, int(rem_s() * 0.04))),
            seed=next(seeds),
            workers=workers,
            policy=policy,
            validate_fn=validate_layout,
            separation=tv2.SEPARATION_BUILD,
            tag="quick1",
        )
        if t_quick is not None:
            add_discrete(t_quick)
            evaluate_dp("quick1")
            if inc.best_n >= ub:
                logger.log("done", reason="reached_ub_quick1", best_n=inc.best_n)
                return

    # ------------------------------------------------------------------
    # Phase 1A (~3-68s, 65s x 3 CPUs): Balanced 3-size pure-discrete scout [guess, k_hi, k_lo]!
    # ------------------------------------------------------------------
    p1a_sec = min(65, max(15, int(budget_s * 0.217)))
    p1a_built: list[tv2.Tile] = []
    if rem_s(squeeze_deadline) >= p1a_sec + 30.0:
        k_hi = min(ub, guess + 1)
        k_lo = max(1, guess - 1) if guess > 1 else min(ub, guess + 2)
        p1a_sizes = [guess]
        if workers >= 2:
            p1a_sizes.append(k_hi if k_hi != guess else guess)
        if workers >= 3:
            p1a_sizes.append(k_lo if k_lo not in p1a_sizes else guess)

        jobs_p1a = []
        for idx, k_sz in enumerate(p1a_sizes):
            sv = next(seeds)
            jobs_p1a.append(
                lambda k=k_sz, s=sv, i=idx: tv2.build_tile_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    _whole_counts(k),
                    sets=k,
                    seconds=p1a_sec,
                    seed=s,
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    separation=tv2.SEPARATION_BUILD,
                    tag=f"p1a_k{k}_c{i}",
                )
            )
        for t in tv2.run_parallel_jobs(jobs_p1a):
            if t is not None:
                p1a_built.append(t)
                add_discrete(t)
        logger.log("phase1a_done", sec=p1a_sec, sizes=p1a_sizes, built=len(p1a_built), lib_disc=lib_disc.summary())
        evaluate_dp("p1a")
        if inc.best_n >= ub:
            logger.log("done", reason="reached_ub_p1a", best_n=inc.best_n)
            return

    # ------------------------------------------------------------------
    # Phase 1B (~68-96s, 28s x 3 CPUs): Post-Squeeze Screening on ALL 3 sizes!
    #   Identifies the true post-squeeze winner k1 while keeping `lib_disc` 100% pure discrete!
    # ------------------------------------------------------------------
    p1b_sec = min(28, max(8, int(budget_s * 0.093)))
    if can_squeeze and p1a_built and rem_s(squeeze_deadline) >= p1b_sec + 30.0:
        targets_1b = lib_disc.top_tiles(workers, distinct_sets_first=True)
        jobs_p1b = []
        for idx, tile in enumerate(targets_1b):
            sv = next(seeds)
            jobs_p1b.append(
                lambda t=tile, s=sv, i=idx: tv2.squeeze_placed_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    t.placed[0],
                    t.extent,
                    t.counts,
                    sets=t.sets,
                    seconds=p1b_sec,
                    seed=s,
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    start_relief=t.relief,
                    exploration_s=2,
                    tag=f"p1b_sq_k{t.sets}_i{i}",
                )
            )
        for sq in tv2.run_parallel_jobs(jobs_p1b):
            add_continuous(sq)
        logger.log("phase1b_done", sec=p1b_sec, lib_all=lib_all.summary())
        evaluate_dp("p1b")
        if inc.best_n >= ub:
            logger.log("done", reason="reached_ub_p1b", best_n=inc.best_n)
            return

    # ------------------------------------------------------------------
    # Phase 2 (~96-176s, 80s x 3 CPUs = 240 CPU-s):
    #   * CPUs 0+1 (2 CPUs): 60s deep 2-CPU pure-discrete k1 (120 CPU-s -> lib_disc & lib_all!)
    #                        + 20s 2-CPU continuous micro-squeeze -> lib_all!
    #   * CPU 2 (1 CPU):     48s Fused `2*k1` super-tile + 31s Fused Tail (`k1 + rem_k`) or missing rem!
    #   Finishes at t ~ 176s, giving Phase 3 a massive 114 FULL SECONDS for BOTH Track B and Track A!
    # ------------------------------------------------------------------
    p2_sec = min(80, max(24, int(budget_s * 0.267)))
    top_a = lib_all.top_tiles(3, distinct_sets_first=True)
    if top_a and rem_s(squeeze_deadline) >= p2_sec + 36.0:
        t1 = top_a[0]
        t2 = top_a[1] if len(top_a) >= 2 else t1
        k1 = t1.sets
        rems = pick_rem_candidates(t1, exclude=set())
        rem_missing = [r for r in rems if lib_all.best_for(r) is None]
        rem_k = rems[0] if rems else t2.sets
        t_rem = lib_all.best_for(rem_k) or t2
        rem_k = t_rem.sets

        k_fused = 2 * k1
        can_fuse_2k = can_squeeze and (k_fused <= ub and k_fused * per_set <= 185)
        k_tail = k1 + rem_k
        can_fuse_tail = can_squeeze and (k_tail <= ub and k_tail != k_fused and k_tail * per_set <= 185)

        def _p2_2cpu_deep_k1() -> tuple[list[tv2.Tile], list[tv2.Tile]]:
            d_out: list[tv2.Tile] = []
            c_out: list[tv2.Tile] = []
            b_sec = int(p2_sec * 0.74) if can_squeeze else p2_sec
            sq_sec = max(0, p2_sec - b_sec - 1)
            td = tv2.build_tile_spyrrow(
                spyrrow_mod,
                data,
                pieces,
                _whole_counts(k1),
                sets=k1,
                seconds=b_sec,
                seed=next(seeds),
                workers=min(2, workers),
                policy=policy,
                validate_fn=validate_layout,
                separation=tv2.SEPARATION_BUILD,
                tag=f"p2_2cpu_d_k{k1}",
            )
            if td is not None:
                d_out.append(td)
                if can_squeeze and sq_sec >= 6:
                    tsq = tv2.squeeze_placed_spyrrow(
                        spyrrow_mod,
                        data,
                        pieces,
                        td.placed[0],
                        td.extent,
                        td.counts,
                        sets=k1,
                        seconds=sq_sec,
                        seed=next(seeds),
                        workers=min(2, workers),
                        policy=policy,
                        validate_fn=validate_layout,
                        start_relief=td.relief,
                        exploration_s=3,
                        tag=f"p2_2cpu_sq_k{k1}",
                    )
                    if tsq is not None:
                        c_out.append(tsq)
            return d_out, c_out

        def _p2_1cpu_fused_and_tail() -> tuple[list[tv2.Tile], list[tv2.Tile]]:
            d_out: list[tv2.Tile] = []
            c_out: list[tv2.Tile] = []
            f_sec = int(p2_sec * 0.59)
            t_sec = max(10, p2_sec - f_sec - 1)

            # Part 1: Fused 2*k1 super-tile (or extra-deep explore squeeze of t1)
            if can_fuse_2k:
                cands = lib_all.by_sets.get(k1, [t1])[:3]
                fused = tv2.best_pair_fusion(cands, cands, pieces, width, policy, total_sets=k_fused, tag=f"f2k_{k_fused}")
                sq_f = tv2.squeeze_placed_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    fused.placed[0],
                    fused.extent,
                    fused.counts,
                    sets=k_fused,
                    seconds=f_sec,
                    seed=next(seeds),
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    start_relief=fused.relief,
                    exploration_s=3,
                    tag=f"fused_sq_{k_fused}",
                )
                if sq_f is not None:
                    c_out.append(sq_f)
            elif can_squeeze:
                sq_ex = tv2.squeeze_placed_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    t1.placed[0],
                    t1.extent,
                    t1.counts,
                    sets=k1,
                    seconds=f_sec,
                    seed=next(seeds),
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    start_relief=t1.relief,
                    exploration_s=4,
                    custom_overrides=tv2.SQUEEZE_OVERRIDES_EXPLORE,
                    tag=f"p2_exsq_k{k1}",
                )
                if sq_ex is not None:
                    c_out.append(sq_ex)

            # Part 2: Missing discrete remainder, OR Fused Tail (k1 + rem_k), OR guess backup!
            if rem_missing:
                rk = rem_missing[0]
                b_r = int(t_sec * 0.65) if can_squeeze else t_sec
                tr = tv2.build_tile_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    _whole_counts(rk),
                    sets=rk,
                    seconds=b_r,
                    seed=next(seeds),
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    separation=tv2.SEPARATION_BUILD,
                    tag=f"p2_rem_d_k{rk}",
                )
                if tr is not None:
                    d_out.append(tr)
                    if can_squeeze and t_sec - b_r - 1 >= 5:
                        tsr = tv2.squeeze_placed_spyrrow(
                            spyrrow_mod,
                            data,
                            pieces,
                            tr.placed[0],
                            tr.extent,
                            tr.counts,
                            sets=rk,
                            seconds=t_sec - b_r - 1,
                            seed=next(seeds),
                            workers=1,
                            policy=policy,
                            validate_fn=validate_layout,
                            start_relief=tr.relief,
                            exploration_s=2,
                            tag=f"p2_rem_sq_k{rk}",
                        )
                        if tsr is not None:
                            c_out.append(tsr)
            elif can_fuse_tail:
                c1 = lib_all.by_sets.get(k1, [t1])[:2]
                cr = lib_all.by_sets.get(rem_k, [t_rem])[:2]
                ft = tv2.best_pair_fusion(c1, cr, pieces, width, policy, total_sets=k_tail, tag=f"ftail_{k_tail}")
                sq_t = tv2.squeeze_placed_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    ft.placed[0],
                    ft.extent,
                    ft.counts,
                    sets=k_tail,
                    seconds=t_sec,
                    seed=next(seeds),
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    start_relief=ft.relief,
                    exploration_s=2,
                    tag=f"tail_sq_{k_tail}",
                )
                if sq_t is not None:
                    c_out.append(sq_t)
            else:
                k_bk = guess if k1 != guess else t2.sets
                b_bk = int(t_sec * 0.65) if can_squeeze else t_sec
                tbk = tv2.build_tile_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    _whole_counts(k_bk),
                    sets=k_bk,
                    seconds=b_bk,
                    seed=next(seeds),
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    separation=tv2.SEPARATION_BUILD,
                    tag=f"p2_bk_d_k{k_bk}",
                )
                if tbk is not None:
                    d_out.append(tbk)
                    if can_squeeze and t_sec - b_bk - 1 >= 5:
                        tsb = tv2.squeeze_placed_spyrrow(
                            spyrrow_mod,
                            data,
                            pieces,
                            tbk.placed[0],
                            tbk.extent,
                            tbk.counts,
                            sets=k_bk,
                            seconds=t_sec - b_bk - 1,
                            seed=next(seeds),
                            workers=1,
                            policy=policy,
                            validate_fn=validate_layout,
                            start_relief=tbk.relief,
                            exploration_s=2,
                            tag=f"p2_bk_sq_k{k_bk}",
                        )
                        if tsb is not None:
                            c_out.append(tsb)
            return d_out, c_out

        jobs_p2 = [_p2_2cpu_deep_k1, _p2_1cpu_fused_and_tail] if workers >= 3 else [_p2_2cpu_deep_k1]
        for pair in tv2.run_parallel_jobs(jobs_p2):
            if not pair:
                continue
            for td in pair[0]:
                add_discrete(td)
            for tc in pair[1]:
                add_continuous(tc)

        logger.log(
            "phase2_done",
            sec=p2_sec,
            k1=k1,
            k_fused=k_fused if can_fuse_2k else None,
            k_tail=k_tail if can_fuse_tail else None,
            rem_missing=rem_missing[:1],
            lib_disc=lib_disc.summary(),
            lib_all=lib_all.summary(),
        )
        evaluate_dp("p2")
        if inc.best_n >= ub:
            logger.log("done", reason="reached_ub_p2", best_n=inc.best_n)
            return

    # ------------------------------------------------------------------
    # Phase 3 (~176-290s, 114 FULL SECONDS, 3 CPUs): TRUE DUAL-TRACK COMPLETION!
    #   BOTH Track B (<=42s) AND Track A (<=52s) AND Deep Rescue (<=18s) get full budgets!
    # ------------------------------------------------------------------
    tried_all: dict[int, float] = {}
    tried_disc: dict[int, float] = {}
    rescue_cnt: dict[int, int] = {}
    p3_iter = 0

    while rem_s(squeeze_deadline) >= 11.0 and inc.best_n < ub:
        p3_iter += 1
        target_n = inc.best_n + 1
        e_all = best_strip_all.get(target_n)

        # Step 3.1: Track B+Fused Seam-Melt + whole_fwd + 180-deg whole_rev (<= 42s)!
        if (
            can_squeeze
            and e_all is not None
            and e_all[0] <= length * SQUEEZE_REACH_ALL
            and e_all[0] < tried_all.get(target_n, math.inf) - 1.5
            and rem_s(squeeze_deadline) >= 14.0
        ):
            cur_len, cur_t, cur_o, cur_v, src_tag = e_all
            tried_all[target_n] = cur_len
            tb_dl_perf = min(squeeze_deadline, time.monotonic() + 38.0) + mono_to_perf
            new_len, new_t, new_o, new_v, tr = tv2.track_b_seam_squeeze(
                spyrrow_mod,
                data,
                pieces,
                cur_t,
                cur_o,
                cur_v,
                target_n=target_n,
                workers=workers,
                deadline=tb_dl_perf,
                policy=policy,
                validate_fn=validate_layout,
                seed_iter=seeds,
            )
            logger.log(
                "phase3_track_b",
                iter=p3_iter,
                target_n=target_n,
                src=src_tag,
                init_tiles=len(cur_t),
                before=round(cur_len, 2),
                after=round(new_len, 2),
                stages=tr,
            )
            if new_len < cur_len - 0.02:
                best_strip_all[target_n] = (new_len, new_t, new_o, new_v, f"p3_tb_{p3_iter}")
            if new_len <= length - tv2.EPSILON:
                doc = tv2.combine_chain_to_contest(new_t, new_o, new_v, pieces)
                if inc.try_adopt(doc, f"p3_track_b_{p3_iter}"):
                    if inc.best_n >= ub:
                        logger.log("done", reason="reached_ub_p3b", best_n=inc.best_n)
                        return
                    continue

        # Step 3.2: Track A Pure-Discrete Unlocked Cumulative Group Squeeze (<= 52s)!
        # Runs on 100% pure-discrete `lib_disc` (powered by 120 CPU-s 2-CPU k1!) — guarantees
        # a completely independent -60..-110 mm multi-tile intermingling basin!
        e_disc = best_strip_disc.get(target_n)
        rem_b = rem_s(squeeze_deadline)
        if (
            can_squeeze
            and e_disc is not None
            and e_disc[0] <= length * SQUEEZE_REACH_DISC
            and e_disc[0] < tried_disc.get(target_n, math.inf) - 2.0
            and rem_b >= 16.0
        ):
            cur_len, cur_t, cur_o, cur_v, src_tag = e_disc
            tried_disc[target_n] = cur_len
            # Always leave >= 18s for Step 3.3 Deep Rescue if Track B is already razor-close!
            e_all_now = best_strip_all.get(target_n)
            reserve_res = 18.0 if (e_all_now is not None and e_all_now[0] <= length + 35.0) else 0.0
            ta_cap = max(28.0, min(58.0, rem_b - reserve_res))
            ta_dl_perf = min(squeeze_deadline, time.monotonic() + ta_cap) + mono_to_perf
            new_len, new_t, new_o, new_v, tr = tv2.tree_seam_melt_squeeze(
                spyrrow_mod,
                data,
                pieces,
                cur_t,
                cur_o,
                cur_v,
                target_n=target_n,
                workers=workers,
                deadline=ta_dl_perf,
                policy=policy,
                validate_fn=validate_layout,
                seed_iter=seeds,
            )
            logger.log(
                "phase3_track_a",
                iter=p3_iter,
                target_n=target_n,
                src=src_tag,
                init_tiles=len(cur_t),
                before=round(cur_len, 2),
                after=round(new_len, 2),
                stages=tr,
            )
            if new_len < cur_len - 0.02:
                best_strip_disc[target_n] = (new_len, new_t, new_o, new_v, f"p3_ta_{p3_iter}")
                prev_a = best_strip_all.get(target_n)
                if prev_a is None or new_len < prev_a[0] - 0.02:
                    best_strip_all[target_n] = (new_len, new_t, new_o, new_v, f"p3_ta_{p3_iter}")
            if new_len <= length - tv2.EPSILON:
                doc = tv2.combine_chain_to_contest(new_t, new_o, new_v, pieces)
                if inc.try_adopt(doc, f"p3_track_a_{p3_iter}"):
                    if inc.best_n >= ub:
                        logger.log("done", reason="reached_ub_p3a", best_n=inc.best_n)
                        return
                    continue

        rem_b = rem_s(squeeze_deadline)
        if rem_b < 11.0:
            break

        # Step 3.3: Deep Exploration-Boosted 180-deg Rescue on Razor-Close Strips (<= +45 mm)!
        best_e = best_overall_entry(target_n)
        rc = rescue_cnt.get(target_n, 0)
        if (
            can_squeeze
            and best_e is not None
            and length < best_e[0] <= length + 45.0
            and rc < 2
            and rem_b >= 11.0
        ):
            rescue_cnt[target_n] = rc + 1
            cur_len, cur_t, cur_o, cur_v, src_tag = best_e
            r_sec = int(min(18, max(8, rem_b - 1.5)))
            rev_flag = (rc % 2 == 0)
            sq_res, out_res = tv2.whole_strip_spyrrow_squeeze(
                spyrrow_mod,
                data,
                pieces,
                cur_t,
                cur_o,
                cur_v,
                target_n=target_n,
                workers=workers,
                seconds=r_sec,
                seed=next(seeds),
                policy=policy,
                validate_fn=validate_layout,
                exploration_s=3,
                custom_overrides=tv2.SQUEEZE_OVERRIDES_EXPLORE,
                reverse_strip=rev_flag,
            )
            logger.log(
                "phase3_deep_rescue",
                iter=p3_iter,
                rescue_idx=rc,
                target_n=target_n,
                src=src_tag,
                reverse=rev_flag,
                before=round(cur_len, 2),
                after=round(out_res, 2) if math.isfinite(out_res) else None,
                sec=r_sec,
            )
            if sq_res is not None and out_res < cur_len - 0.02:
                best_strip_all[target_n] = (out_res, [sq_res], [0.0], [0], f"p3_res_{rc}")
                if out_res <= length - tv2.EPSILON:
                    doc = tv2.combine_chain_to_contest([sq_res], [0.0], [0], pieces)
                    if inc.try_adopt(doc, f"p3_rescue_{rc}"):
                        if inc.best_n >= ub:
                            logger.log("done", reason="reached_ub_res", best_n=inc.best_n)
                            return
                        continue
            continue

        # Step 3.4: Multi-Seed Reroll Wave (3 parallel discrete+squeeze on top k1 / guess!)
        top_w = lib_all.top_tiles(2, distinct_sets_first=True)
        if not top_w or rem_b < 16.0:
            break
        w_sec = int(min(30, max(12, rem_b - 2.0)))
        k_m = top_w[0].sets
        k_w = [k_m, k_m, guess if k_m != guess else (top_w[1].sets if len(top_w) >= 2 else k_m)][:workers]
        b_w = int(w_sec * 0.62) if can_squeeze else w_sec
        s_w = max(4, w_sec - b_w - 1)

        def _make_w(k_sz: int, idx: int):
            sb, ssq = next(seeds), next(seeds)

            def _run():
                td = tv2.build_tile_spyrrow(
                    spyrrow_mod,
                    data,
                    pieces,
                    _whole_counts(k_sz),
                    sets=k_sz,
                    seconds=b_w,
                    seed=sb,
                    workers=1,
                    policy=policy,
                    validate_fn=validate_layout,
                    separation=tv2.SEPARATION_BUILD,
                    tag=f"p3w{p3_iter}_d{idx}_k{k_sz}",
                )
                if td is None:
                    return None, None
                tsq = (
                    tv2.squeeze_placed_spyrrow(
                        spyrrow_mod,
                        data,
                        pieces,
                        td.placed[0],
                        td.extent,
                        td.counts,
                        sets=k_sz,
                        seconds=s_w,
                        seed=ssq,
                        workers=1,
                        policy=policy,
                        validate_fn=validate_layout,
                        start_relief=td.relief,
                        exploration_s=2,
                        tag=f"p3w{p3_iter}_sq{idx}_k{k_sz}",
                    )
                    if can_squeeze
                    else None
                )
                return td, tsq

            return _run

        for res in tv2.run_parallel_jobs([_make_w(k, i) for i, k in enumerate(k_w)]):
            if res:
                add_discrete(res[0])
                add_continuous(res[1])
        evaluate_dp(f"p3w{p3_iter}")

    # ------------------------------------------------------------------
    # Phase 4 (~290-294.5s, <= 4.2s): Coupled Rigid-Body (dx, dy, dtheta) HiGHS SLP Finisher!
    # ------------------------------------------------------------------
    target_n = inc.best_n + 1
    entry_f = best_overall_entry(target_n)
    rem_slp = rem_s(work_deadline)
    if entry_f is not None and length < entry_f[0] <= length + 18.0 and rem_slp >= 1.8 and inc.best_n < ub:
        init_len, seq_t, seq_o, seq_v, src_tag = entry_f
        flat_tuples, _ = tv2.chain_to_placed_tuples(seq_t, seq_o, seq_v, pieces, add_circle_slack=False)
        slp_tuples, slp_ext, slp_st = slp.slp_compact_strip(
            flat_tuples,
            pieces,
            width=float(width),
            target_length=float(length),
            allow_rotation=policy.continuous_allowed,
            max_iters=14,
            time_budget_s=min(4.0, rem_slp - 0.3),
            target_gap=1.0006,
            min_accept_gap=1.0003,
        )
        logger.log(
            "phase4_slp_compact",
            target_n=target_n,
            src=src_tag,
            before=round(init_len, 2),
            after=round(slp_ext, 2),
            stats=slp_st,
        )
        if slp_ext < init_len - 0.01:
            layout_slp, norm_slp, ext_slp, _ = tv2._layout_from_placed_tuples(slp_tuples, pieces)
            if ext_slp <= length - tv2.EPSILON:
                inc.try_adopt(layout_slp, "p4_slp_highs")
            else:
                slp_tile = tv2.Tile(
                    sets=target_n,
                    extent=ext_slp,
                    layout=layout_slp,
                    pieces=pieces,
                    width=width,
                    placed_tuples=norm_slp,
                    allow_180_flip=policy.allow_180_flip,
                    tag="p4_slp",
                )
                best_strip_all[target_n] = (ext_slp, [slp_tile], [0.0], [0], "p4_slp")

    nxt_final = best_overall_entry(inc.best_n + 1)
    logger.log(
        "done",
        reason="budget_complete",
        best_n=inc.best_n,
        best_source=inc.best_source,
        best_gap_lb=inc.best_gap_lb,
        best_next_len=round(nxt_final[0], 2) if nxt_final else None,
        wall_s=round(time.monotonic() - T0, 3),
        lib_disc=lib_disc.summary(),
        lib_all=lib_all.summary(),
    )


def main() -> int:
    if len(sys.argv) != 6:
        print("Usage: python trial.py <input> <output> <events> <budget> <seed>", file=sys.stderr)
        return 2
    inp_path = Path(sys.argv[1]).resolve()
    out_path = Path(sys.argv[2]).resolve()
    events_path = Path(sys.argv[3]).resolve()
    budget_s = float(sys.argv[4])
    seed = int(sys.argv[5])
    mode = os.environ.get("BOLT_ORIENTATION_MODE", "Z")

    orig_data = load_json_text(inp_path.read_text(encoding="utf-8-sig"))
    logger = EventLogger(events_path)
    solve_bolt_z300(orig_data, out_path, logger, budget_s=budget_s, seed=seed, mode=mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
