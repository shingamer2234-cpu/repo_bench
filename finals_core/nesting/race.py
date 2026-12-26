"""Multi-seed / multi-variant racing of one marker (round 2; owner: R2-C).

The heavyweight polish (finals_core/polish.py) re-nests the 1-2 markers that carry most of the fabric with a
large budget and races independent branches in parallel, keeping the shortest layout that is strictly valid in
the TARGET mode (a bundle_one_way layout is valid in free_180 when no custom angle forbids it).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import math
import threading
import time
from typing import Any, Mapping

from ..checker import check_solution
from ..schema import DEFAULT_SEP_MM, Instance, Limits, Marker, Solution, ratio_str
from . import bundle_split
from .spyrrow_engine import NestCache, NestRequest, NestResult, nest_marker

# Seconds kept free before the shared deadline for what a nest does outside spyrrow's own clock (item setup,
# strict self-check, the target-mode re-check). Measured overshoot of nest_marker over its budget (6 races, 2
# threads x 2 workers, 6-set ratios on 228 / 9968): 0.3-1.4 s per branch.
RACE_MARGIN_S = 1.5
# Seed offsets added to the base seed (the first three are the contract: seed, seed + 17, seed + 37).
SEED_OFFSETS = (0, 17, 37, 59, 83, 101, 127, 149)
# Which nest modes may produce a layout that is valid in a given target mode (the checker has the last word).
_COMPATIBLE = {"one_way": {"one_way"}, "bundle_one_way": {"one_way", "bundle_one_way"},
               "free_180": {"one_way", "bundle_one_way", "free_180"}}


@dataclass
class RaceBranch:
    label: str                                   # e.g. "seed+0", "seed+17", "bundle:floor", "bundle:alt0", "bundle:all0"
    mode: str                                    # nest mode used by this branch (one_way | bundle_one_way | free_180)
    seed: int
    bundle_k: dict[str, int] | None = None       # bundle_one_way: sets at 0 degrees per size
    spyrrow_kwargs: dict[str, Any] | None = None


@dataclass
class RaceOutcome:
    best: NestResult | None                      # shortest strict-valid layout in the target mode (incumbent included)
    improved: bool                               # True when best is a new layout shorter than the incumbent
    branches: list[dict[str, Any]] = field(default_factory=list)  # label, mode, seed, length, valid, time_s, error


def _alternating(ratio: Mapping[str, int], first_ceil: bool) -> dict[str, int]:
    """Odd sizes alternate ceil / floor (same rule as bundle_split.phase_variants), even sizes are halved."""
    sizes = bundle_split._sizes(ratio)
    out = {s: int(ratio[s]) // 2 for s in sizes}
    odd = [s for s in sizes if int(ratio[s]) % 2]
    for i, s in enumerate(odd):
        if (i % 2 == 0) == first_ceil:
            out[s] = (int(ratio[s]) + 1) // 2
    return out


def _bundle_branches(ratio: Mapping[str, int], seed: int, n: int, deep: bool) -> list[RaceBranch]:
    """floor / alt0 / alt1 (from bundle_split.phase_variants, so duplicates are dropped) + all-0 when deep or
    n_sets <= 6. Splits without a name of their own (phase_variants hands the next distinct one over when the
    ratio is all even) are labelled bundle:v<i>."""
    clean = {s: int(c) for s, c in ratio.items() if int(c) > 0}
    named: dict = {}
    for label, k in (("bundle:floor", bundle_split.default_k(clean)), ("bundle:alt0", _alternating(clean, True)),
                     ("bundle:alt1", _alternating(clean, False))):
        named.setdefault(bundle_split.k_key(k), label)
    if deep or sum(clean.values()) <= 6:
        named.setdefault(bundle_split.k_key(clean), "bundle:all0")
    out: list[RaceBranch] = []
    for k in bundle_split.phase_variants(clean, 8):             # distinct splits, floor first
        label = named.get(bundle_split.k_key(k))
        if label is not None:
            out.append(RaceBranch(label, "bundle_one_way", seed, dict(k)))
    # shortcut: when the ratio has too few distinct splits (all-even ratios collapse alt0 / alt1 into floor),
    # pad with the floor split at other seeds so the race still has `n` branches (n counts the named splits).
    for o in SEED_OFFSETS[1:]:
        if len(out) >= n:
            break
        out.append(RaceBranch(f"bundle:floor+{o}", "bundle_one_way", seed + o, bundle_split.default_k(clean)))
    return out


def race_variants(instance: Instance, ratio: Mapping[str, int], target_mode: str, *, seed: int = 0, n: int = 3,
                  deep: bool = False, custom_piece_angles: Mapping[str, int] | None = None) -> list[RaceBranch]:
    """Branches to race for one marker.
    one_way: seeds (seed, seed + 17, seed + 37).
    bundle_one_way: bundle_split phase variants (floor / default, alternating True, alternating False), plus all-0
      when deep or n_sets <= 6.
    free_180: 2 free_180 seeds + 1 bundle_one_way branch (alternating); the bundle branch is skipped when
      custom_piece_angles is given (a per-set angle could break a fixed piece angle)."""
    n = max(1, int(n))
    offs = SEED_OFFSETS[:n] if n <= len(SEED_OFFSETS) else SEED_OFFSETS + tuple(
        SEED_OFFSETS[-1] + 22 * (i + 1) for i in range(n - len(SEED_OFFSETS)))
    if target_mode == "one_way":
        return [RaceBranch(f"seed+{o}", "one_way", seed + o) for o in offs]
    if target_mode == "bundle_one_way":
        return _bundle_branches(ratio, seed, n, deep)
    if target_mode == "free_180":
        out = [RaceBranch(f"seed+{o}", "free_180", seed + o) for o in offs[:2]]
        if not custom_piece_angles:
            clean = {s: int(c) for s, c in ratio.items() if int(c) > 0}
            out.append(RaceBranch("bundle:alt0", "bundle_one_way", seed, _alternating(clean, True)))
        return out
    raise ValueError(f"unknown target mode {target_mode!r}")


# ---------------------------------------------------------------------------------------------------------- race

def _check_target(instance: Instance, res: NestResult, target_mode: str, custom: Mapping[str, int] | None,
                  max_len: float | None) -> tuple[bool, bool, list[str]]:
    """(valid, feasible, messages): strict checker in the target mode on a one-marker copy of the instance.
    A max_len overrun alone is not invalid: the layout stays a legal candidate that ranks behind every layout
    within max_len (feasible = False)."""
    ratio = {s: int(c) for s, c in res.ratio.items() if int(c) > 0}
    inst = replace(instance, order=dict(ratio))
    pls = [replace(p, marker_id=1) for p in res.placements]
    doc = Solution([Marker(1, dict(ratio), [1], pls)]).to_output_json()
    rep = check_solution(inst, doc, target_mode, Limits(max_table_len=max_len),
                         custom_piece_angles=custom if (target_mode == "free_180" and custom) else None, strict=True)
    geometry = [v for v in rep.violations if v.code != "limit_length"]
    feasible = len(geometry) == len(rep.violations)
    return not geometry, feasible, [f"{v.code}: {v.message}" for v in geometry[:3]]


def _better(cand_len: float, cand_feas: bool, ref_len: float, ref_feas: bool) -> bool:
    """Strictly better: within max_len beats beyond it, then shorter; a tie keeps the reference."""
    if cand_feas != ref_feas:
        return cand_feas
    return cand_len < ref_len


def race_nests(instance: Instance, ratio: Mapping[str, int], target_mode: str, branches: list[RaceBranch], *,
               time_s: float, deadline: float, total_workers: int, max_conc: int = 3,
               sep_mm: float = DEFAULT_SEP_MM, max_len: float | None = None,
               custom_piece_angles: Mapping[str, int] | None = None, incumbent: NestResult | None = None,
               cache: NestCache | None = None, min_workers: int = 4,
               margin_s: float = RACE_MARGIN_S) -> RaceOutcome:
    """Run the branches in parallel threads: conc = max(1, min(max_conc, total_workers // 4, len(branches))),
    spyrrow workers per branch = max(1, total_workers // conc), so threads never exceed total_workers.
    Each branch gets min(time_s, deadline - now - margin) whole seconds (skipped when < 1 s); `deadline` is an
    absolute time.monotonic() value shared by every branch. Each result is checked with the strict checker in
    `target_mode` (custom angles, max_len) before it can win. Never raises: branch errors are recorded. Returns the
    incumbent when nothing is shorter and valid. Results go to `cache` (NestCache keeps the shorter).

    Extra optional arguments: `min_workers` is the "4" in total_workers // 4 (spyrrow workers a branch needs
    before a second branch is worth a thread; lower it to race on a small machine) and `margin_s` is the time
    kept free before `deadline`. Branches beyond `conc` run in later waves, each started only while a whole
    second of budget is left."""
    rows: list[dict[str, Any]] = []
    try:
        return _race(instance, ratio, target_mode, list(branches), time_s, deadline, int(total_workers),
                     int(max_conc), float(sep_mm), max_len, custom_piece_angles, incumbent, cache,
                     max(1, int(min_workers)), float(margin_s), rows)
    except BaseException as exc:  # noqa: BLE001 - never raise (KeyboardInterrupt / SystemExit excepted)
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
        rows.append({"label": "race", "mode": target_mode, "seed": None, "length": None, "valid": False,
                     "time_s": 0.0, "error": f"{type(exc).__name__}: {exc}"})
        return RaceOutcome(incumbent, False, rows)


def _race(instance, ratio, target_mode, branches, time_s, deadline, total_workers, max_conc, sep_mm, max_len,
          custom, incumbent, cache, min_workers, margin_s, rows) -> RaceOutcome:
    ratio = {s: int(c) for s, c in ratio.items() if int(c) > 0}
    conc = max(1, min(max_conc, total_workers // min_workers, len(branches)))
    workers = max(1, total_workers // conc)
    lock = threading.Lock()
    queue = list(branches)
    state: dict[str, Any] = {"best": incumbent, "best_feas": None, "improved": False}
    if incumbent is not None:
        state["best_feas"] = bool(incumbent.feasible) if max_len is not None else True
    row_of: dict[int, dict[str, Any]] = {}
    order = {id(b): i for i, b in enumerate(branches)}

    def note(b: RaceBranch, **kw: Any) -> dict[str, Any]:
        row = {"label": b.label, "mode": b.mode, "seed": b.seed, "length": None, "valid": False, "time_s": 0.0,
               "error": None, "budget_s": 0, "workers": workers}
        row.update(kw)
        with lock:
            row_of[order[id(b)]] = row
        return row

    def run_branch(b: RaceBranch) -> None:
        if b.mode not in _COMPATIBLE[target_mode]:
            note(b, error=f"mode {b.mode} cannot serve target {target_mode}")
            return
        if b.mode == "bundle_one_way" and target_mode == "free_180" and custom:
            note(b, error="bundle branch skipped: custom_piece_angles")
            return
        budget = int(math.floor(min(time_s, deadline - time.monotonic() - margin_s) + 1e-9))
        if budget < 1:
            note(b, error="skipped: no whole second left before the deadline")
            return
        row = note(b, budget_s=budget)
        t0 = time.monotonic()
        try:
            req = NestRequest(dict(ratio), b.mode, float(budget), seed=int(b.seed), sep_mm=sep_mm, workers=workers,
                              max_len=max_len, custom_piece_angles=dict(custom) if custom else None,
                              bundle_k=dict(b.bundle_k) if b.bundle_k else None,
                              spyrrow_kwargs=dict(b.spyrrow_kwargs) if b.spyrrow_kwargs else None)
            res = nest_marker(instance, req)
            valid, feasible, msgs = _check_target(instance, res, target_mode, custom, max_len)
            row.update(length=float(res.length), valid=valid, error=None if valid else "; ".join(msgs))
            if valid and cache is not None:
                try:
                    cache.put(NestCache.key_for(req), res)
                except Exception as exc:  # noqa: BLE001 - a cache problem must not lose the layout
                    row["cache_error"] = f"{type(exc).__name__}: {exc}"
            if valid:
                with lock:
                    cur, cur_feas = state["best"], state["best_feas"]
                    if cur is None or _better(res.length, feasible, cur.length, bool(cur_feas)):
                        state.update(best=res, best_feas=feasible, improved=True, winner=b,
                                     winner_row=row)
        except Exception as exc:  # noqa: BLE001 - a branch failure is data, not an error
            row["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            row["time_s"] = round(time.monotonic() - t0, 3)

    def worker_loop() -> None:
        while True:
            with lock:
                if not queue:
                    return
                b = queue.pop(0)
            try:
                run_branch(b)
            except BaseException as exc:  # noqa: BLE001
                if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                    raise
                note(b, error=f"{type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=worker_loop, name=f"race-{i}", daemon=True) for i in range(conc)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    rows.extend(row_of[i] for i in sorted(row_of))
    best = state["best"]
    if state["improved"] and best is not None:
        b = state["winner"]
        best = replace(best, mode=target_mode, meta=dict(best.meta, race_label=b.label, race_seed=b.seed,
                                                          race_nest_mode=b.mode, race_conc=conc,
                                                          race_workers=workers))
    return RaceOutcome(best, bool(state["improved"]), rows)
