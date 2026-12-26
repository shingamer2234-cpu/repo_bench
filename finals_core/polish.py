"""Heavyweight polish of the leading plan (round 2; owner: R2-E; round 3: warm-started slots).

Phase 3 of solve_order: the 1-2 markers that carry most of the fabric (plies * length) of the leading plan are
re-nested with a large share of the budget by racing branches (nesting.race), never losing the incumbent layout.

Round 3 (`polish_slots`, the pipeline default): EVERY marker of the leading plan is polished at once in `conc`
parallel slots for the whole polish window. A marker that carries a large share of the fabric gets one or more
slots of its own (one long nest per slot, different seeds); the light markers share the remaining slot(s), one
after the other, with time proportional to their fabric. Every nest is warm-started from the best layout of that
marker so far (spyrrow `initial_solution`), so the scout seconds are not thrown away: warm 1 s + 6 s ~ cold 7 s
(54304 / 228 / 9968, 3 modes), while the round-2 polish restarted 2-s races from scratch.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field, replace
from typing import Any, Mapping

from .nesting import bundle_split as _bundle_split
from .nesting import race as _race
from .nesting.spyrrow_engine import NestCache, NestRequest, NestResult, nest_marker
from .schema import DEFAULT_SEP_MM, Instance, ratio_key, ratio_str


@dataclass
class PolishTarget:
    key: tuple                  # schema.ratio_key(ratio)
    ratio: dict[str, int]
    plies: int                  # H_m of this marker in the leading plan
    incumbent: NestResult       # best valid layout so far (scout); polish never returns anything worse
    weight: float               # plies * incumbent.length (fabric share)


@dataclass
class PolishResult:
    best: dict[tuple, NestResult]                 # key -> best valid layout (incumbent when not improved)
    gains_mm: dict[tuple, float]                  # key -> incumbent.length - best.length (>= 0)
    log: list[dict[str, Any]] = field(default_factory=list)  # per target: time, branches (RaceOutcome.branches)


def select_polish_targets(plan_markers: list[tuple[dict[str, int], int, NestResult]], *, max_targets: int = 2,
                          second_min_share: float = 0.15) -> list[PolishTarget]:
    """plan_markers: (ratio, plies, incumbent layout) of the leading plan. Returns the heaviest marker by
    plies * length, plus the second one when its share of the plan's fabric is >= second_min_share.

    Targets come back heaviest first (ties keep the plan order). The share is weight / total weight of every
    marker of the plan. With max_targets > 2 each further marker needs the same minimum share. A ratio listed
    twice is merged (plies added, shorter incumbent kept). Markers without plies or length are ignored."""
    merged: dict[tuple, list] = {}
    for ratio, plies, inc in plan_markers:
        key = ratio_key(ratio)
        plies = int(plies)
        if plies <= 0 or inc is None or not math.isfinite(inc.length) or inc.length <= 0:
            continue
        if key in merged:
            slot = merged[key]
            slot[1] += plies
            if inc.length < slot[2].length:
                slot[2] = inc
        else:
            merged[key] = [dict(ratio), plies, inc]
    rows = [PolishTarget(key, r, p, inc, p * inc.length) for key, (r, p, inc) in merged.items()]
    total = sum(t.weight for t in rows)
    if total <= 0 or max_targets < 1:
        return []
    rows.sort(key=lambda t: -t.weight)  # sorted() is stable: ties keep plan order
    out = rows[:1]
    for t in rows[1:max_targets]:
        if t.weight / total >= second_min_share:
            out.append(t)
    return out


def polish_gain_estimate(targets: list[PolishTarget], gains: Mapping[tuple, float]) -> float:
    """Fabric mm saved by a polish = sum over targets of plies * gain (negative or missing gains count 0)."""
    return float(sum(t.plies * max(0.0, float(gains.get(t.key, 0.0))) for t in targets))


def _split_seconds(weights: list[float], total_s: int) -> list[int]:
    """Whole seconds proportional to weights (largest remainder, heaviest first on ties); sums to total_s."""
    s = sum(weights)
    if s <= 0 or total_s <= 0:
        return [0] * len(weights)
    exact = [total_s * w / s for w in weights]
    out = [int(math.floor(x)) for x in exact]
    left = total_s - sum(out)
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - out[i]), i))
    for i in order[:left]:
        out[i] += 1
    return out


def _winner(outcome: Any, improved: bool) -> str:
    """Label of the branch that produced the new best ("incumbent" when nothing improved)."""
    if not improved:
        return "incumbent"
    best_len = outcome.best.length
    cands = [b for b in (outcome.branches or []) if b.get("valid") and b.get("length") is not None]
    hit = [b for b in cands if abs(float(b["length"]) - best_len) <= 1e-6]
    if hit:
        return str(hit[0].get("label", "?"))
    return "unknown"


def polish_plan(instance: Instance, targets: list[PolishTarget], target_mode: str, *, deadline: float,
                time_budget_s: float, total_workers: int, seed: int = 0, deep: bool = False,
                sep_mm: float = DEFAULT_SEP_MM, max_len: float | None = None,
                custom_piece_angles: Mapping[str, int] | None = None, cache: NestCache | None = None) -> PolishResult:
    """Split time_budget_s between the targets proportionally to weight (one target gets all), race
    nesting.race.race_variants(...) branches with nesting.race.race_nests(...), all under the shared absolute
    `deadline` (time.monotonic()). Keeps the incumbent unless a strictly shorter strict-valid layout is found.
    Never raises.

    Whole seconds: floor(min(time_budget_s, deadline - now)) is split by largest remainder; targets run one after
    the other, heaviest first, each clamped again to the time left before `deadline`. A target with < 1 s is
    skipped (incumbent kept, logged). The strict validity check is race_nests' job; polish only adopts an
    outcome that is finite, feasible (<= max_len), has placements and is strictly shorter."""
    best: dict[tuple, NestResult] = {t.key: t.incumbent for t in targets}
    gains: dict[tuple, float] = {t.key: 0.0 for t in targets}
    log: list[dict[str, Any]] = []
    result = PolishResult(best=best, gains_mm=gains, log=log)
    try:
        if not targets:
            return result
        workers = max(1, int(total_workers))
        total_s = int(math.floor(max(0.0, min(float(time_budget_s), deadline - time.monotonic()))))
        alloc = _split_seconds([t.weight for t in targets], total_s)
        for t, given in zip(targets, alloc):
            entry: dict[str, Any] = {
                "key": t.key, "ratio": dict(t.ratio), "plies": t.plies, "weight": t.weight,
                "incumbent_mm": t.incumbent.length, "time_alloc_s": given, "time_s": 0.0,
                "branches": [], "winner": "incumbent", "gain_mm": 0.0, "improved": False, "error": None}
            log.append(entry)
            t0 = time.monotonic()
            run_s = min(float(given), math.floor(deadline - t0))
            if run_s < 1:
                entry["error"] = "skipped: less than 1 s left"
                continue
            entry["time_given_s"] = run_s
            try:
                branches = _race.race_variants(instance, t.ratio, target_mode, seed=seed, deep=deep,
                                               custom_piece_angles=custom_piece_angles)
                out = _race.race_nests(instance, t.ratio, target_mode, branches, time_s=run_s, deadline=deadline,
                                       total_workers=workers, sep_mm=sep_mm, max_len=max_len,
                                       custom_piece_angles=custom_piece_angles, incumbent=t.incumbent,
                                       cache=cache)
                entry["branches"] = list(out.branches or [])
                cand = out.best
                if (cand is not None and cand.placements and math.isfinite(cand.length) and cand.length > 0
                        and cand.feasible and cand.length < t.incumbent.length):
                    best[t.key] = cand
                    gains[t.key] = t.incumbent.length - cand.length
                    entry["improved"] = True
                    entry["gain_mm"] = gains[t.key]
                    entry["winner"] = _winner(out, True)
            except Exception as exc:  # a failing target keeps its incumbent
                entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["time_s"] = time.monotonic() - t0
    except Exception as exc:  # never raise: whatever is in `best` is still valid (incumbents or accepted wins)
        log.append({"error": f"{type(exc).__name__}: {exc}"})
    return result


# ------------------------------------------------------------------------------------------- round 3: slots

# Wall time of one nest outside spyrrow's own clock (items, strict self-check, target-mode check). Measured on the
# 6-set markers of 54304 / 228 / 9968 with 3 nests side by side: 0.2-0.6 s.
SLOT_OVERHEAD_S = 0.6


def plan_slots(weights: list[float], conc: int, window_s: float, *, floor_s: int = 1,
               overhead_s: float = SLOT_OVERHEAD_S, own_frac: float = 0.5,
               pool_min_share: float = 0.08) -> list[list[tuple[int, int]]]:
    """Pure schedule: `conc` parallel slots of `window_s` seconds; per slot a list of jobs (target index, seconds).

    share_i = w_i / sum(w), demand_i = share_i * conc slots. A target whose demand is >= own_frac gets slots of
    its own, each one job of the whole window (window - overhead, whole seconds); the conc slots are apportioned
    by largest remainder between those targets and the pool of the lighter ones (ties: heavier first; an own
    target left without a slot joins the pool). When the pool got no slot but holds >= pool_min_share of the
    weight (and conc >= 2), the own target with the most slots (>= 2; ties: the lighter) gives one to the pool.
    The pool's slots run its targets one after the other, heaviest first into the slot with the most time left,
    each for a time proportional to its weight (at least floor_s; the seconds a slot has left at the end go to
    its heaviest job). A job that does not fit is dropped: its incumbent stays. Every job costs overhead_s on top
    of its seconds."""
    n = len(weights)
    conc = max(0, int(conc))
    if n == 0 or conc == 0:
        return []
    out: list[list[tuple[int, int]]] = [[] for _ in range(conc)]
    full = int(math.floor(window_s - overhead_s + 1e-9))
    w = [max(0.0, float(x)) for x in weights]
    tot = sum(w)
    if full < floor_s or tot <= 0:
        return out
    order = sorted(range(n), key=lambda i: (-w[i], i))
    own = [i for i in order if w[i] / tot * conc >= own_frac - 1e-12]
    pool = [i for i in order if i not in own]
    groups: list[tuple[int | None, float]] = [(i, w[i] / tot * conc) for i in own]
    if pool:
        groups.append((None, sum(w[i] for i in pool) / tot * conc))
    alloc = [int(math.floor(d + 1e-12)) for _, d in groups]
    left = conc - sum(alloc)
    for g in sorted(range(len(groups)), key=lambda g: (-(groups[g][1] - alloc[g]), g))[:max(0, left)]:
        alloc[g] += 1
    own_alloc = {i: k for (i, _), k in zip(groups, alloc) if i is not None}
    pool_slots = alloc[-1] if pool else 0
    pool = pool + [i for i in own if own_alloc[i] == 0]
    if (pool and pool_slots == 0 and conc >= 2
            and sum(w[i] for i in pool) / tot >= pool_min_share - 1e-12):
        donors = [i for i in own if own_alloc[i] >= 2]
        if donors:
            d = max(donors, key=lambda i: (own_alloc[i], -w[i], -i))
            own_alloc[d] -= 1
            pool_slots = 1
    slot = 0
    for i in own:
        for _ in range(own_alloc[i]):
            out[slot].append((i, full))
            slot += 1
    if pool_slots and pool:
        pool.sort(key=lambda i: (-w[i], i))
        idx = list(range(slot, slot + pool_slots))
        cap = {s: float(window_s) for s in idx}
        pw = sum(w[i] for i in pool) or 1.0
        total = pool_slots * float(window_s)
        for i in pool:
            s = max(idx, key=lambda s: (cap[s], -s))
            fit = cap[s] - overhead_s
            if fit < floor_s - 1e-9:
                continue
            want = w[i] / pw * total - overhead_s
            t = max(int(floor_s), int(math.floor(min(want, fit) + 1e-9)))
            if t > fit + 1e-9:
                continue
            out[s].append((i, t))
            cap[s] -= t + overhead_s
        for s in idx:
            extra = int(math.floor(cap[s] + 1e-9))
            if extra > 0 and out[s]:
                i0, t0 = out[s][0]
                out[s][0] = (i0, t0 + extra)
    return out


def _slot_variants(t: PolishTarget, mode: str, seed: int, *, include_subset_modes: bool = False,
                   has_custom_angles: bool = False) -> list[dict[str, Any]]:
    """Nest settings of the successive jobs of one target (job k uses entry k mod len). Warm entries start from
    the best layout of the target at the time the job starts; one_way / free_180: warm starts, new seeds;
    bundle_one_way: warm on the incumbent's 0/180 split, every second job a cold start on the next distinct split
    (bundle_split.phase_variants order).

    Round 4 (`include_subset_modes=True`): since `one_way <= bundle_one_way <= free_180` strictly (when no custom
    angles conflict), mixes in tighter subset-mode cold starts + cold multi-seed exploration on extra slots so
    freer modes can NEVER fall behind tighter modes (fixes 44720 & dev3 regressions)."""
    offs = _race.SEED_OFFSETS
    if mode != "bundle_one_way":
        base = [{"label": f"warm+{o + 1}", "mode": mode, "seed": seed + 1 + o, "bundle_k": None, "warm": True}
                for o in offs]
        if not include_subset_modes:
            return base
        out = [base[0]]
        if mode == "free_180" and not has_custom_angles:
            bk0 = _bundle_split.phase_variants(t.ratio, 1)[0]
            out.append({"label": "sub_bundle", "mode": "bundle_one_way", "seed": seed + 101,
                        "bundle_k": dict(bk0), "warm": False})
            out.append(base[1])
            out.append({"label": "cold_div1", "mode": mode, "seed": seed + 211, "bundle_k": None, "warm": False})
            out.append({"label": "sub_one_way", "mode": "one_way", "seed": seed + 307, "bundle_k": None,
                        "warm": False})
            out.extend(base[2:])
            out.append({"label": "cold_div2", "mode": mode, "seed": seed + 409, "bundle_k": None, "warm": False})
        else:
            # one_way (or free_180 with custom angles): interleave warm starts with diverse cold seeds
            out.append(base[1])
            out.append({"label": "cold_div1", "mode": mode, "seed": seed + 211, "bundle_k": None, "warm": False})
            out.extend(base[2:])
            out.append({"label": "cold_div2", "mode": mode, "seed": seed + 409, "bundle_k": None, "warm": False})
        return out
    k_inc = (t.incumbent.meta or {}).get("bundle_k") if t.incumbent is not None else None
    if not k_inc:
        k_inc = _bundle_split.phase_variants(t.ratio, 1)[0]
    k_inc = _bundle_split.normalize_k(t.ratio, k_inc)
    others = [k for k in _bundle_split.phase_variants(t.ratio, 4)
              if _bundle_split.k_key(k) != _bundle_split.k_key(k_inc)]
    out: list[dict[str, Any]] = []
    for j, o in enumerate(offs):
        out.append({"label": f"warm+{o + 1}", "mode": mode, "seed": seed + 1 + o, "bundle_k": dict(k_inc),
                    "warm": True})
        if j < len(others):
            out.append({"label": f"split{j + 1}", "mode": mode, "seed": seed + o, "bundle_k": dict(others[j]),
                        "warm": False})
        if include_subset_modes and j == 0:
            out.append({"label": "sub_one_way", "mode": "one_way", "seed": seed + 307, "bundle_k": None,
                        "warm": False})
    return out


def polish_slots(instance: Instance, targets: list[PolishTarget], target_mode: str, *, deadline: float,
                 total_workers: int, conc: int = 3, seed: int = 0, sep_mm: float = DEFAULT_SEP_MM,
                 max_len: float | None = None, custom_piece_angles: Mapping[str, int] | None = None,
                 cache: NestCache | None = None, warm: bool = True, own_frac: float = 0.5,
                 overhead_s: float = SLOT_OVERHEAD_S, expl_frac: float | None = None,
                 pool_min_share: float = 0.08, join_grace_s: float = 2.0,
                 include_subset_modes: bool = False, variant_offset: int = 0) -> PolishResult:
    """Round-3 polish: all `targets` at once in `conc` parallel slots until the shared absolute `deadline`
    (time.monotonic()), scheduled by plan_slots on the target weights (plies * length). Spyrrow workers per nest =
    total_workers // active slots. Every nest is strictly checked in `target_mode` (custom angles, max_len) and
    replaces the best layout of its target only when it is valid, within max_len (when given) and strictly
    shorter. Never raises; returns the incumbents for whatever did not improve."""
    best: dict[tuple, NestResult] = {t.key: t.incumbent for t in targets}
    gains: dict[tuple, float] = {t.key: 0.0 for t in targets}
    log: list[dict[str, Any]] = []
    result = PolishResult(best=best, gains_mm=gains, log=log)
    try:
        if not targets:
            return result
        workers_total = max(1, int(total_workers))
        conc = max(1, min(int(conc), workers_total))
        window = deadline - time.monotonic()
        plan = [jobs for jobs in plan_slots([t.weight for t in targets], conc, window, overhead_s=overhead_s,
                                            own_frac=own_frac, pool_min_share=pool_min_share) if jobs]
        log.append({"plan": [[(ratio_str(targets[i].ratio), s) for i, s in jobs] for jobs in plan],
                    "window_s": round(window, 3), "conc": conc})
        if not plan:
            return result
        workers = max(1, workers_total // len(plan))
        lock = threading.Lock()
        started = {t.key: int(variant_offset) for t in targets}
        custom = dict(custom_piece_angles) if (custom_piece_angles and target_mode == "free_180") else None
        variants = {
            t.key: _slot_variants(
                t, target_mode, seed, include_subset_modes=include_subset_modes, has_custom_angles=bool(custom)
            )
            for t in targets
        }

        def run_job(slot: int, t: PolishTarget, secs: int) -> None:
            with lock:
                k = started[t.key]
                started[t.key] += 1
                cur = best[t.key]
            vs = variants[t.key]
            v = vs[k % len(vs)]
            row: dict[str, Any] = {"slot": slot, "ratio": dict(t.ratio), "plies": t.plies, "label": v["label"],
                                   "mode": v["mode"], "seed": v["seed"], "planned_s": secs, "budget_s": 0,
                                   "workers": workers, "length": None, "valid": False, "improved": False,
                                   "warm": None, "time_s": 0.0, "error": None}
            t0 = time.monotonic()
            try:
                budget = int(math.floor(min(float(secs), deadline - t0 - overhead_s) + 1e-9))
                if budget < 1:
                    row["error"] = "skipped: no whole second left before the deadline"
                    return
                row["budget_s"] = budget
                bk = v["bundle_k"]
                if v["warm"] and v["mode"] == "bundle_one_way" and cur is not None:
                    bk = (cur.meta or {}).get("bundle_k") or bk         # warm = the split of the CURRENT best
                req = NestRequest(dict(t.ratio), v["mode"], float(budget), seed=int(v["seed"]), sep_mm=sep_mm,
                                  workers=workers, max_len=max_len, custom_piece_angles=custom,
                                  bundle_k=bk, expl_frac=expl_frac if budget >= 3 else None,   # (1, 1) = 2 s
                                  warm_from=cur if (warm and v["warm"]) else None)
                res = nest_marker(instance, req)
                row["warm"] = (res.meta or {}).get("warm", "cold")
                valid, feasible, msgs = _race._check_target(instance, res, target_mode, custom, max_len)
                row.update(length=float(res.length), valid=valid, error=None if valid else "; ".join(msgs))
                if not valid:
                    return
                if cache is not None:
                    try:
                        cache.put(NestCache.key_for(req), res)
                    except Exception as exc:  # noqa: BLE001 - a cache problem must not lose the layout
                        row["cache_error"] = f"{type(exc).__name__}: {exc}"
                with lock:
                    ref = best[t.key]
                    ref_feas = True if (ref is None or max_len is None) else bool(ref.feasible)
                    feas = True if max_len is None else bool(feasible)
                    # within max_len beats beyond it, then strictly shorter (nesting.race._better)
                    if ref is None or _race._better(res.length, feas, ref.length - 1e-9, ref_feas):
                        best[t.key] = replace(res, mode=target_mode,
                                              meta=dict(res.meta or {}, polish_label=v["label"], polish_seed=v["seed"],
                                                        polish_slot=slot, polish_workers=workers))
                        if t.incumbent is not None:
                            gains[t.key] = max(0.0, t.incumbent.length - res.length)
                        row["improved"] = True
            except Exception as exc:  # noqa: BLE001 - a failing job keeps the best layout so far
                row["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                row["time_s"] = round(time.monotonic() - t0, 3)
                with lock:
                    log.append(row)

        def run_slot(slot: int, jobs: list[tuple[int, int]]) -> None:
            for i, secs in jobs:
                run_job(slot, targets[i], secs)

        threads = [threading.Thread(target=run_slot, args=(s, jobs), name=f"polish-slot-{s}", daemon=True)
                   for s, jobs in enumerate(plan)]
        for th in threads:
            th.start()
        for th in threads:       # a nest that overruns the deadline badly is abandoned (daemon thread)
            th.join(max(0.0, deadline - time.monotonic() + float(join_grace_s)))
        with lock:               # snapshot: an abandoned thread can only write into the dicts nobody reads
            late = [th.name for th in threads if th.is_alive()]
            result = PolishResult(best=dict(best), gains_mm=dict(gains), log=list(log))
        if late:
            result.log.append({"error": f"abandoned after the deadline: {late}"})
    except Exception as exc:  # noqa: BLE001 - never raise: `best` holds incumbents or accepted wins only
        log.append({"error": f"{type(exc).__name__}: {exc}"})
    return result
