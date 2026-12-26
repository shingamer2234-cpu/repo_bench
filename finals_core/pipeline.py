"""End-to-end solver (owner: SA-5 / round 2: R2-A).

    python -m finals_core.pipeline INPUT.json --mode free_180 --profile demo_fast --out OUT.json --report REPORT.json
        [--max-plies N] [--max-sets N] [--max-table-len MM] [--seed S] [--time-budget S]

OUT.json is exactly the statement's output (2 root keys) and is written only for a strictly valid plan (first as an
early checkpoint, atomically, then overwritten only by better valid plans). REPORT.json has the 8 KPIs, every plan
(>= 3), the proposed / effective limits, timings (init_s ... total_s), phases (polish log, gains), status and the
transparency metadata. Exit code: 0 OK, 2 INFEASIBLE, 3 UNKNOWN.

Round-2 flow of `solve_order` (one shared absolute deadline; every phase behind an option, see `solve_order`):
init -> scout (~30 %: unique columns of cop.DEFAULT_STRATEGIES) -> feedback (one round: replan_with_real with
pessimism + plan_measured_only) -> polish (~55 %: polish.polish_plan on the leading plan) -> post-polish
measured-only re-MILP -> SLP (~8 %) -> selection.select_best (real fabric). Marker-level and plan-level incumbents are
never lost. Nothing in here depends on a particular dataset.

Round 3 (time concentration): the V2 sweep gave every scout column 1 s and the polish 2-s races from scratch, so the
marker carrying ~2/3 of the fabric ended ~4 pp below what an 8 s nest reaches (54304 free_180: 82.4 % vs 86.3 %).
Now scout 25 %, feedback nests >= 1.2 s window, and the polish (polish.polish_slots, option polish_impl) runs every
marker of the leading plan side by side until the end of the nest window, each nest warm-started from the best
layout of its marker (spyrrow initial_solution); SLP 5 % on the heavy markers only; reserve 6 %.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
import inspect
import json
import math
import os
from pathlib import Path
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Mapping

from . import checker, cop, nesting
from . import polish as _polish
from . import selection as _selection
from .schema import (DEFAULT_SEP_MM, MODES, Instance, Limits, Marker, Placement, Solution, load_instance,
                     make_placement, marker_length, ratio_key, ratio_str, size_sort_key, write_json)
from .transparency import build_transparency

PROFILES: dict[str, dict[str, Any]] = {
    "demo_fast": {"time_budget_s": 20.0},
    "deep": {"time_budget_s": 90.0},
    "finals_180": {"time_budget_s": 180.0},
    "finals_300": {"time_budget_s": 300.0},
}

TIE_MM = 10.0   # statement: |dF| <= 10 mm counts as a tie


@dataclass
class PlanResult:
    strategy: str
    solution: Solution
    metrics: dict[str, Any]          # finals_core.checker.compute_metrics
    efficiency_pct: float
    valid: bool                      # strict checker
    check: dict[str, Any] = field(default_factory=dict)
    notes: dict[str, Any] = field(default_factory=dict)

    @property
    def fabric_mm(self) -> float:
        return float(self.metrics.get("total_fabric_m", 0.0)) * 1000.0

    def summary(self) -> dict[str, Any]:
        m = self.metrics
        return {"strategy": self.strategy, "valid": self.valid, "efficiency_pct": self.efficiency_pct,
                "total_fabric_m": m.get("total_fabric_m"), "n_markers": m.get("n_markers"),
                "n_spreads": m.get("n_spreads"), "waste_m": m.get("waste_m"),
                "check_method": self.check.get("method"), "violations": self.check.get("violations", [])[:5],
                "markers": [{"marker_id": k["marker_id"], "ratio": k["ratio"], "spreads": k["spreads"],
                             "length_m": k["length_m"], "efficiency_pct": k["efficiency_pct"]}
                            for k in m.get("markers", [])],
                "notes": self.notes}


@dataclass
class SolveResult:
    best: PlanResult
    plans: list[PlanResult]          # every feasible plan found (>= 3 when the data allows), best first
    proposed_limits: Limits
    effective_limits: Limits
    timings: dict[str, float]
    transparency: dict[str, Any]
    engine: dict[str, Any]
    status: str = "OK"               # round 2: "OK" | "INFEASIBLE" | "UNKNOWN" (selection.classify_no_solution)
    status_reason: str = ""
    phases: dict[str, Any] = field(default_factory=dict)   # round 2: per-phase windows, polish log, gains, checkpoints


# ---------------------------------------------------------------------------------------------------------------
# pure helpers
# ---------------------------------------------------------------------------------------------------------------

def allocate_times(weights: list[float], total_s: float, *, floor_s: int = 1, concurrency: int = 1,
                   cap_s: float | None = None) -> list[int]:
    """Whole seconds of nesting time per column: proportional to `weights`, at least `floor_s`, at most `cap_s`
    (default `total_s`), the sum never above total_s * concurrency. When the floors do not fit, the lightest
    columns get 0 (the caller then uses the fast fallback nester for them). Pure and deterministic."""
    n = len(weights)
    if n == 0:
        return []
    cap_each = int(math.floor(cap_s if cap_s is not None else total_s))
    pool = int(math.floor(max(0.0, total_s) * max(1, int(concurrency))))
    if cap_each < 1 or pool < 1:
        return [0] * n
    floor = max(1, min(int(floor_s), cap_each))
    keep = sorted(range(n), key=lambda i: (-weights[i], i))
    while keep and len(keep) * floor > pool:
        keep.pop()
    out = [0] * n
    for i in keep:
        out[i] = floor
    left = pool - floor * len(keep)
    active = [i for i in keep if out[i] < cap_each]
    while left > 0 and active:
        sw = sum(max(weights[i], 0.0) for i in active)
        given = 0
        for i in active:
            share = max(weights[i], 0.0) / sw if sw > 0 else 1.0 / len(active)
            add = min(int(left * share), cap_each - out[i])
            out[i] += add
            given += add
        if given == 0:                       # remainders below one second: heaviest columns first
            for i in active:
                if given >= left:
                    break
                out[i] += 1
                given += 1
        left -= given
        active = [i for i in active if out[i] < cap_each]
    return out


def split_plies(H: int, max_plies: int | None) -> list[int]:
    """Fewest spreads <= max_plies, balanced (own copy: the fallback must not depend on the planner)."""
    if H <= 0:
        return []
    if not max_plies or max_plies >= H:
        return [int(H)]
    n = -(-H // max_plies)
    base, rem = divmod(H, n)
    return [base + 1] * rem + [base] * (n - rem)


def bbox_layout(instance: Instance, ratio: Mapping[str, int], sep_mm: float = DEFAULT_SEP_MM) -> list[Placement]:
    """Last-resort layout: bounding boxes stacked in columns across the fabric width, angle 0. Always valid when
    every piece fits the fabric width. marker_id = 0, set_id 1..n."""
    out: list[Placement] = []
    x0 = y = colw = 0.0
    sid = 0
    for size in sorted((s for s, c in ratio.items() if int(c) > 0), key=size_sort_key):
        for _ in range(int(ratio[size])):
            sid += 1
            for piece in instance.pieces_of(size):
                bx0, by0, bx1, by1 = piece.bbox
                w, h = bx1 - bx0, by1 - by0
                for _q in range(piece.quantity):
                    if y > 0 and y + h > instance.W:
                        x0 += colw + sep_mm
                        y = colw = 0.0
                    out.append(make_placement(piece, 0, x0 - bx0, y - by0, set_id=sid))
                    y += h + sep_mm
                    colw = max(colw, w)
    return out


@dataclass
class _PM:
    ratio: dict[str, int]
    spreads: list[int]

    @property
    def plies(self) -> int:
        return int(sum(self.spreads))


@dataclass
class _Plan:
    strategy: str
    markers: list[Any]


class _NoTime(Exception):
    """Internal: the always-valid bounding-box layout replaces the slower shelf nester when the clock ran out."""



TIMING_KEYS = ("init_s", "plan_s", "scout_s", "feedback_s", "polish_s", "post_milp_s", "slp_s", "check_s", "write_s",
               "total_s")


def concurrency_plan(workers: int, parallel: int = 0, *, max_conc: int = 3) -> tuple[int, int]:
    """(nests side by side, spyrrow threads per nest): conc = max(1, min(max_conc, workers // 4)) unless forced,
    threads per nest = workers // conc, so conc * threads never exceeds `workers`. Pure."""
    workers = max(1, int(workers))
    conc = int(parallel) if parallel else max(1, min(int(max_conc), workers // 4))
    conc = max(1, min(conc, workers))
    return conc, max(1, workers // conc)


def _call_flex(fn: Callable[..., Any], *args: Any, **kw: Any) -> Any:
    """Call `fn`, dropping keyword arguments its signature does not know (a module that has not added an optional
    parameter yet must not break the pipeline)."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return fn(*args, **kw)
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return fn(*args, **kw)
    return fn(*args, **{k: v for k, v in kw.items() if k in params})


@dataclass
class _Opts:
    """Every knob is an ablation switch (solve_order(options=...), CLI --options / FINALS_OPTIONS)."""
    sep_mm: float = 0.01                   # round 4.5: half of 0.02 (zero retry overhead, safe inside 0.01mm spec)
    workers: int = 0
    parallel: int = 0                      # 0 = max(1, min(16, workers // 4))
    strategies: list[str] | None = None    # default cop.DEFAULT_STRATEGIES
    feedback: bool = True                  # phase 2 (replan with real lengths); False = only to drop over-long columns
    bundle_split: str = "phase"
    slp: bool = True                       # phase 4
    single_size_only: bool = False
    max_sets_cap: int | None = None
    log_path: str | None = None
    floor_s: int | None = None
    full_check_all: bool = True            # local selection fallback only
    # ---- round 2 ----
    scout_frac: float = 0.25               # phase 1 share of the budget (round 3: 0.30 -> 0.25)
    polish_frac: float = 0.55              # phase 3 share
    slp_frac: float = 0.05                 # phase 4 share (round 3: 0.08 -> 0.05)
    polish: bool = True                    # phase 3 on / off
    polish_targets: int = 2                # markers polished by the "race" polish (select_polish_targets max_targets)
    race_n: int = 3                        # race branches per target (forwarded when polish_plan accepts it)
    polish_cap_frac: bool = False          # True = polish ends at start + polish_frac * budget (R2-A default)
    pessimism_pp: float = 2.5              # replan_with_real: unmeasured columns lose this many points of eff
    feedback_marker_cost: float = 0.002    # x ideal length, high_eff_ratio replan only; 0 = strategy default
    k_caps: list[int] | None = None        # None = cop.k_scales(...); [] = no K scaling
    expl_frac: float | None = None         # NestRequest.expl_frac of every scout nest (None = engine default)
    fb_nest_frac: float = 0.05             # nest window for columns found by the feedback (round 3: 0.15 -> 0.05)
    reserve_frac: float = 0.06             # kept free at the end for the final strict checks (round 3: 0.10 -> 0.06;
    #                                        the select + checks + write took 0.5-1.3 s in the 33 V2 runs)
    feedback_max_s: float | None = None    # wall cap of the feedback MILPs (default max(1 s, 6 % of the budget))
    # ---- round 3 ----
    polish_impl: str = "slots"             # "slots" = polish.polish_slots (every marker, warm starts); "race" = R2
    polish_min_share: float = 0.01         # slots: markers below this share of the plan's fabric are not polished
    polish_own_frac: float = 0.5           # slots: a marker needing >= this many slots gets slots of its own
    polish_pool_min_share: float = 0.08    # slots: light markers holding >= this share get one slot (R3 review)
    warm: bool = True                      # slots: warm-start every polish nest from the best layout so far
    polish_allow_s: float = 0.8            # kept after the polish for the re-MILP + incumbent refresh (cap 6 % B)
    slp_min_share: float = 0.10            # SLP only on markers with at least this share of the plan's fabric
    # ---- round 4 ----
    polish_top_plans: int = 2              # two-stage tournament: Stage A polishes top-2 plans' markers, re-MILP, Stage B focuses winner
    subset_modes: bool = True              # allow strictly valid tighter subset modes (one_way <= bundle <= free_180) in polish slots
    lbfgs_finish: bool = True              # zero-gap translation-only Homotopy L-BFGS-B finisher (`libfast_v2.so`) in Phase 4

    @staticmethod
    def parse(options: Mapping[str, Any] | None) -> "_Opts":
        o = _Opts()
        for k, v in (options or {}).items():
            if hasattr(o, k) and v is not None:
                setattr(o, k, v)
        o.workers = int(o.workers) if o.workers else max(1, os.cpu_count() or 2)
        # nests run side by side when there are many threads: spyrrow scales poorly past ~4 workers per nest
        o.parallel = concurrency_plan(o.workers, o.parallel, max_conc=16)[0]
        o.sep_mm = float(o.sep_mm)
        return o


# ---------------------------------------------------------------------------------------------------------------
# one solve
# ---------------------------------------------------------------------------------------------------------------

class _Run:
    def __init__(self, instance: Instance, mode: str, limits: Limits | None, *, profile: str, seed: int,
                 custom_piece_angles: dict[str, int] | None, time_budget_s: float | None,
                 progress: Callable[[dict[str, Any]], None] | None, options: Mapping[str, Any] | None,
                 t_start: float | None = None, checkpoint: Callable[[PlanResult], None] | None = None):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
        if time_budget_s is None:
            if profile not in PROFILES:
                raise ValueError(f"profile must be one of {sorted(PROFILES)}, got {profile!r}")
            time_budget_s = float(PROFILES[profile]["time_budget_s"])
        self.t0 = float(t_start) if t_start is not None else time.perf_counter()   # ONE clock: perf_counter
        self.inst = instance
        self.mode = mode
        self.user = limits or Limits()
        self.profile = profile
        self.seed = int(seed)
        self.custom = dict(custom_piece_angles) if custom_piece_angles else None
        self.custom_check = self.custom if mode == "free_180" else None
        self.budget = float(time_budget_s)
        self.progress = progress
        self.checkpoint = checkpoint
        self.opts = _Opts.parse(options)
        self.reserve = max(1.0, self.opts.reserve_frac * self.budget)
        self.hard_end = self.budget - self.reserve                    # end of all optimisation (SLP included)
        self.slp_s = self.opts.slp_frac * self.budget if self.opts.slp else 0.0
        self.nest_end = self.hard_end - self.slp_s                    # end of scout / polish
        self.conc, self.per_nest = concurrency_plan(self.opts.workers, self.opts.parallel, max_conc=16)
        self.floor = self.opts.floor_s or (2 if self.budget >= 60 else 1)
        self.lock = threading.RLock()
        self.log_fh = None
        if self.opts.log_path:
            Path(self.opts.log_path).parent.mkdir(parents=True, exist_ok=True)
            self.log_fh = open(self.opts.log_path, "a", encoding="utf-8")
        self.proposed = Limits()
        self.reasons: dict[str, str] = {}
        self.eff = self.user
        self.surrogate: Any = None
        self.cache: Any = None
        self.strategies: list[str] = []
        self.k_caps: list[int] | None = None
        self.cands: list[tuple[Any, str]] = []        # (plan, label)
        self.raw_plans: list[Any] = []
        self.rejected: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.layouts: dict[tuple, Any] = {}           # ratio_key -> best valid NestResult (marker-level incumbent)
        self.length: dict[tuple, float] = {}
        self.colchk: dict[tuple, tuple[bool, list[str], set[str]]] = {}
        self.source: dict[tuple, str] = {}
        self.measured: set[tuple] = set()             # keys whose layout comes from an engine (not the shelf)
        self.incumbent: PlanResult | None = None      # plan-level incumbent: best strictly valid plan so far
        self.extras: list[tuple[str, Solution]] = []  # plans made outside the candidate list (SLP)
        self.extra_notes: dict[str, dict[str, Any]] = {}
        self.timings: dict[str, float] = {k: 0.0 for k in TIMING_KEYS}
        self.phases: dict[str, Any] = {
            "budget": {"budget_s": self.budget, "scout_frac": self.opts.scout_frac,
                       "polish_frac": self.opts.polish_frac, "slp_frac": self.opts.slp_frac,
                       "reserve_s": round(self.reserve, 3), "nest_end_s": round(self.nest_end, 3),
                       "hard_end_s": round(self.hard_end, 3)},
            "threads": {"workers": self.opts.workers, "conc": self.conc, "threads_per_nest": self.per_nest},
            "checkpoints": []}
        self.scout_end = 0.0
        self.fallback_used = False
        self.n_nests = 0
        self._ver = 0
        self._eval_cache: tuple[int, int, list[PlanResult]] | None = None

    # ----- plumbing -----
    def elapsed(self) -> float:
        return time.perf_counter() - self.t0

    def left(self) -> float:
        return self.budget - self.elapsed()

    def abs_deadline(self, rel_s: float) -> float:
        """Absolute time.monotonic() value (the clock of the race / polish contract) of the point `rel_s` seconds
        after the pipeline started; the pipeline's own clock is perf_counter (finer on Windows)."""
        return time.monotonic() + (rel_s - self.elapsed())

    @contextmanager
    def timed(self, key: str):
        t = time.perf_counter()
        try:
            yield
        finally:
            self.timings[key] = self.timings.get(key, 0.0) + time.perf_counter() - t

    def emit(self, event: str, **kw: Any) -> None:
        ev = {"event": event, "t": round(self.elapsed(), 3), **kw}
        with self.lock:
            if self.log_fh:
                try:
                    self.log_fh.write(json.dumps(ev, ensure_ascii=False, default=str) + "\n")
                    self.log_fh.flush()
                except Exception:  # noqa: BLE001 - logging must never break a solve
                    pass
            if self.progress:
                try:
                    self.progress(ev)
                except Exception:  # noqa: BLE001
                    pass

    def err(self, where: str, exc: BaseException) -> None:
        msg = f"{where}: {type(exc).__name__}: {exc}"
        self.errors.append(msg)
        self.emit("error", where=where, message=str(exc))

    def guard(self, name: str, fn: Callable[[], Any]) -> None:
        """One phase must never stop the next ones: whatever breaks is logged and the incumbent stays."""
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            self.err(name, exc)

    def close(self) -> None:
        if self.log_fh:
            try:
                self.log_fh.close()
            except Exception:  # noqa: BLE001
                pass

    # ----- limits -----
    def propose(self) -> None:
        try:
            proposed, reasons = cop.propose_limits(self.inst, self.user, self.mode, time_budget_s=self.budget)
            self.proposed, self.reasons = proposed, dict(reasons or {})
        except Exception as exc:  # noqa: BLE001
            self.err("propose_limits", exc)
            self.proposed, self.reasons = Limits(), {}
        eff = self.user.merged(self.proposed)
        cap = self.opts.max_sets_cap
        if cap:
            eff = Limits(eff.max_plies, min(eff.max_sets, int(cap)) if eff.max_sets else int(cap), eff.max_table_len)
            self.reasons["max_sets"] = (self.reasons.get("max_sets", "") + f" [capped at {int(cap)} by option]").strip()
        self.eff = eff

    def limit_report(self) -> dict[str, Any]:
        rep = {}
        for k in ("max_plies", "max_sets", "max_table_len"):
            u, p, e = getattr(self.user, k), getattr(self.proposed, k), getattr(self.eff, k)
            rep[k] = {"user": u, "proposed": p, "effective": e,
                      "source": "user" if u is not None else ("proposed" if e is not None else "none"),
                      "reason": self.reasons.get(k, "")}
        return rep

    # ----- nesting -----
    def _request(self, ratio: Mapping[str, int], t_s: float, workers: int) -> Any:
        bundle_k = None
        if self.mode == "bundle_one_way":
            try:
                from .nesting import bundle_split
                if self.opts.bundle_split == "balanced":
                    bundle_k = bundle_split.default_k(ratio)                 # floor split
                else:
                    # R2-G (52 runs): the first phase variant (alt_true) beats floor by ~1.5 % length on average
                    bundle_k = bundle_split.phase_variants(ratio, 1)[0]
            except Exception as exc:  # noqa: BLE001
                self.err("bundle_k", exc)
        return nesting.NestRequest(ratio=dict(ratio), mode=self.mode, time_s=float(t_s), seed=self.seed,
                                   sep_mm=self.opts.sep_mm, workers=int(workers), max_len=self.eff.max_table_len,
                                   custom_piece_angles=self.custom_check, bundle_k=bundle_k,
                                   expl_frac=self.opts.expl_frac)

    def _shelf(self, ratio: Mapping[str, int], why: str) -> Any:
        """Always-valid layout: nesting.shelf_nest, else the pipeline's own bounding-box columns."""
        t = time.perf_counter()
        try:
            if self.left() < self.reserve and self.eff.max_table_len is None:     # shelf_nest costs ~1 s per column
                raise _NoTime()
            res = nesting.shelf_nest(self.inst, self._request(ratio, 1.0, 1))
            if not res.placements:
                raise RuntimeError("shelf_nest returned no placements")
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, _NoTime):
                self.err("shelf_nest", exc)
            pls = bbox_layout(self.inst, ratio, self.opts.sep_mm)
            length = marker_length(pls)
            area = self.inst.ratio_area(ratio)
            res = nesting.NestResult(ratio=dict(ratio), mode=self.mode, length=length,
                                     efficiency=area / (length * self.inst.W) if length > 0 else 0.0,
                                     placements=pls, feasible=(self.eff.max_table_len is None
                                                               or length <= self.eff.max_table_len),
                                     time_s=time.perf_counter() - t, engine="bbox-shelf-pipeline")
        res.meta = dict(res.meta or {})
        res.meta["pipeline_source"] = f"shelf ({why})"
        return res

    def check_marker(self, ratio: Mapping[str, int], placements: list[Placement], spreads: list[int] | None = None,
                     marker_id: int = 1) -> tuple[bool, list[str], set[str]]:
        """Strict check of one marker alone in the TARGET mode (instance.order = ratio x plies; custom angles and
        limits of this run)."""
        spreads = spreads or [1]
        try:
            H = sum(spreads)
            sol = Solution([Marker(marker_id, dict(ratio), list(spreads),
                                   [replace(p, marker_id=marker_id) for p in placements])])
            inst1 = replace(self.inst, order={s: int(c) * H for s, c in ratio.items() if int(c) > 0})
            rep = checker.check_solution(inst1, sol.to_output_json(), self.mode, self.eff, self.custom_check,
                                         strict=True)
            return rep.ok, [f"{v.code}: {v.message}" for v in rep.violations[:3]], {v.code for v in rep.violations}
        except Exception as exc:  # noqa: BLE001
            self.err("check_marker", exc)
            return False, [f"checker error: {exc!r}"], {"checker_error"}

    def adopt(self, key: tuple, ratio: Mapping[str, int], res: Any, source: str) -> bool:
        """Marker-level incumbent: `res` (from the engine, polish, another mode, ...) replaces the stored layout
        only when it passes the strict check in the target mode (custom angles, limits) AND is better: valid beats
        invalid, then shorter. Returns True when it was stored."""
        if res is None or not getattr(res, "placements", None):
            return False
        length = marker_length(res.placements)
        with self.lock:
            cur_len, cur = self.length.get(key), self.colchk.get(key)
        if cur is not None and cur[0] and cur_len is not None and length >= cur_len - 1e-9:
            return False                                   # cannot beat a valid incumbent: skip the checker
        ok, why, codes = self.check_marker(ratio, res.placements)
        with self.lock:
            cur_len, cur = self.length.get(key), self.colchk.get(key)
            better = (cur is None or cur_len is None or (ok and not cur[0])
                      or (ok == cur[0] and length < cur_len - 1e-9))
            if not better:
                return False
            self.layouts[key] = res
            self.length[key] = length
            self.colchk[key] = (ok, why, codes)
            self.source[key] = source
            if source != "shelf" and (ok or codes <= {"limit_length"}):
                self.measured.add(key)
            self._ver += 1
        try:
            self.surrogate.observe(dict(ratio), length)
        except Exception as exc:  # noqa: BLE001
            self.err("surrogate.observe", exc)
        return True

    def nest_one(self, key: tuple, ratio: dict[str, int], t_planned: int, end_t: float, workers: int) -> None:
        """Nest one column (engine -> shelf fallback on any failure), validate it strictly, remember the best."""
        rem = end_t - self.elapsed()
        t_s = min(int(t_planned), int(rem)) if t_planned > 0 else 0
        res, why = None, ""
        if t_s >= 1:
            ck = (key, self.mode, self.opts.sep_mm, int(t_s), tuple(sorted((self.custom_check or {}).items())),
                  self.opts.bundle_split, self.opts.expl_frac)
            try:
                hit = self.cache.get_best(ratio, self.mode)
                if hit is not None and hit.placements and hit.time_s >= t_s:
                    res = hit
            except Exception:  # noqa: BLE001 - the cache is an optimisation only
                pass
            if res is None:
                self.emit("nest_start", ratio=ratio_str(ratio), time_s=t_s)
                try:
                    res = nesting.nest_marker(self.inst, self._request(ratio, t_s, workers))
                    with self.lock:
                        self.n_nests += 1
                    if not res.placements:
                        raise nesting.NestError("engine returned no placements")
                    try:
                        self.cache.put(ck, res)
                    except Exception:  # noqa: BLE001
                        pass
                except Exception as exc:  # noqa: BLE001 - NestError and anything else
                    self.err(f"nest_marker {ratio_str(ratio)}", exc)
                    res, why = None, f"engine failed: {type(exc).__name__}"
        else:
            why = "no time left"
        is_shelf = False
        if res is None:
            res = self._shelf(ratio, why)
            is_shelf = True
        self.adopt(key, ratio, res, "shelf" if is_shelf else "engine")
        ok, reasons, codes = self.colchk[key]
        # a layout that is only too long stays (the planner drops / replans that column); any other failure of an
        # engine layout is replaced by the always-valid shelf layout
        if not ok and not is_shelf and codes != {"limit_length"}:
            self.emit("column_invalid", ratio=ratio_str(ratio), reasons=reasons)
            self.adopt(key, ratio, self._shelf(ratio, "engine layout failed the strict check"), "shelf")
        res = self.layouts[key]
        self.emit("nest_done", ratio=ratio_str(ratio), length_mm=round(self.length[key], 3),
                  efficiency=round(self.inst.ratio_area(ratio) / (self.length[key] * self.inst.W), 4)
                  if self.length[key] > 0 else 0.0, engine=res.engine, valid=self.colchk[key][0])

    def nest_batch(self, items: list[tuple[tuple, dict[str, int], float]], end_t: float, label: str, *,
                   ordered: bool = False) -> dict[str, Any]:
        """items: (key, ratio, weight). Columns without a layout get whole seconds proportional to the weight
        (heaviest first, 1-2 s floors; the lightest get the shelf layout when the floors do not fit)."""
        todo = [it for it in items if it[0] not in self.layouts]
        if not ordered:
            todo.sort(key=lambda it: -it[2])
        if not todo:
            return {"columns": 0}
        avail = max(0.0, end_t - self.elapsed())
        dropped: list[tuple[tuple, dict[str, int], float]] = []
        if ordered:                         # scarce time: keep the prefix (columns of the best plans) whose floors fit
            n_fit = int(math.floor(avail)) * max(1, min(self.conc, len(todo))) // max(1, self.floor)
            todo, dropped = todo[:max(0, n_fit)], todo[max(0, n_fit):]
            if not todo:
                return {"columns": 0, "skipped": [ratio_str(it[1]) for it in dropped], "avail_s": round(avail, 2)}
        conc = max(1, min(self.conc, len(todo)))
        times = allocate_times([it[2] for it in todo], avail, floor_s=self.floor, concurrency=conc, cap_s=avail)
        wpn = max(1, self.opts.workers // conc)
        info = {"columns": len(todo), "avail_s": round(avail, 2), "concurrency": conc, "threads_per_nest": wpn,
                "times": times, "ratios": [ratio_str(it[1]) for it in todo]}
        self.emit("nest_batch", phase=label, columns=len(todo), avail_s=round(avail, 2), concurrency=conc,
                  times=times)
        # columns whose floor does not fit get no layout now: a shelf stand-in costs ~1 s each and is only built
        # (assemble / fallback) when a plan that needs it must be graded
        run = [(it, t) for it, t in zip(todo, times) if t > 0]
        info["skipped"] = [ratio_str(it[1]) for it, t in zip(todo, times) if t <= 0] + [ratio_str(it[1])
                                                                                       for it in dropped]
        if conc == 1:
            for it, t in run:
                self.nest_one(it[0], it[1], t, end_t, wpn)
        else:
            with ThreadPoolExecutor(max_workers=conc) as ex:
                futs = [ex.submit(self.nest_one, it[0], it[1], t, end_t, wpn) for it, t in run]
                for f in futs:
                    try:
                        f.result()
                    except Exception as exc:  # noqa: BLE001 - nest_one never raises on purpose; belt and braces
                        self.err("nest_batch", exc)
        return info

    def layout_of(self, ratio: Mapping[str, int]) -> Any:
        key = ratio_key(ratio)
        if key not in self.layouts:
            self.adopt(key, dict(ratio), self._shelf(ratio, "layout needed without a nest"), "shelf")
        return self.layouts[key]

    # ----- plans -----
    def plan_problems(self, plan: Any) -> list[str]:
        """Arithmetic validity of a plan: exact order and the limits that do not depend on the layout."""
        got: dict[str, int] = {}
        out = []
        for pm in plan.markers:
            if not pm.spreads or any(int(h) <= 0 for h in pm.spreads):
                out.append("empty or non-positive spread")
            if self.eff.max_plies is not None and any(int(h) > self.eff.max_plies for h in pm.spreads):
                out.append(f"spread above max_plies={self.eff.max_plies}")
            if self.eff.max_sets is not None and sum(int(c) for c in pm.ratio.values()) > self.eff.max_sets:
                out.append(f"more than max_sets={self.eff.max_sets} sets in {ratio_str(pm.ratio)}")
            for s, c in pm.ratio.items():
                got[s] = got.get(s, 0) + int(c) * int(sum(pm.spreads))
        for s in set(got) | {s for s, q in self.inst.order.items() if q > 0}:
            if got.get(s, 0) != self.inst.order.get(s, 0):
                out.append(f"size {s}: plan cuts {got.get(s, 0)} != order {self.inst.order.get(s, 0)}")
        return out

    @staticmethod
    def _sig(plan: Any) -> tuple:
        return tuple(sorted((ratio_key(pm.ratio), tuple(pm.spreads)) for pm in plan.markers))

    def add_cand(self, plan: Any, label: str) -> bool:
        if plan is None or not getattr(plan, "markers", None) or getattr(plan, "feasible", True) is False:
            self.rejected.append({"strategy": label, "why": "planner returned no feasible plan"})
            return False
        problems = self.plan_problems(plan)
        if problems:
            self.rejected.append({"strategy": label, "why": problems[:3]})
            return False
        sig = self._sig(plan)
        for other, lab in self.cands:
            if self._sig(other) == sig:
                self.rejected.append({"strategy": label, "why": f"identical to {lab}"})
                return False
        self.cands.append((plan, label))
        self._ver += 1
        return True

    def weights(self, plans: list[Any]) -> list[tuple[tuple, dict[str, int], float]]:
        """w = max over plans of H_m * area_m / order_area, per unique column."""
        order_area = self.inst.order_area or 1.0
        w: dict[tuple, float] = {}
        ratios: dict[tuple, dict[str, int]] = {}
        for plan in plans:
            for pm in plan.markers:
                k = ratio_key(pm.ratio)
                ratios[k] = {s: int(c) for s, c in k}
                w[k] = max(w.get(k, 0.0), int(sum(pm.spreads)) * self.inst.ratio_area(pm.ratio) / order_area)
        return [(k, ratios[k], w[k]) for k in w]

    def columns(self) -> list[Any]:
        cols = []
        try:
            cols = list(cop.generate_columns(self.inst, self.eff, self.surrogate,
                                             max_sets_cap=self.opts.max_sets_cap,
                                             single_size_only=self.opts.single_size_only))
        except Exception as exc:  # noqa: BLE001
            self.err("generate_columns", exc)
        seen = {ratio_key(c.ratio) for c in cols}
        for plan, _ in self.cands:                     # columns of the existing plans always stay available
            for pm in plan.markers:
                c = getattr(pm, "column", None)
                if c is not None and ratio_key(c.ratio) not in seen:
                    cols.append(c)
                    seen.add(ratio_key(c.ratio))
        for c in cols:
            k = ratio_key(c.ratio)
            if k in self.measured and k in self.length:     # shelf stand-ins are not measurements
                c.real_len = self.length[k]
        return cols

    def real_lengths(self) -> dict[tuple, float]:
        """Lengths of the columns an engine nested (never the shelf stand-ins): what the planner may trust."""
        with self.lock:
            return {k: self.length[k] for k in self.measured if k in self.length}

    def plan_real_fabric(self, plan: Any) -> float | None:
        """sum H_m * real length of its (valid) layouts; None when a marker has no valid layout yet."""
        tot = 0.0
        for pm in plan.markers:
            k = ratio_key(pm.ratio)
            if k not in self.length or not self.colchk[k][0]:
                return None
            tot += int(sum(pm.spreads)) * self.length[k]
        return tot

    def top_plans(self, k: int = 2) -> list[tuple[Any, str]]:
        """Top-k distinct candidate plans by real fabric (measured plans preferred)."""
        scored = []
        for plan, lab in self.cands:
            f = self.plan_real_fabric(plan)
            if f is None:
                continue
            all_meas = all(ratio_key(pm.ratio) in self.measured for pm in plan.markers)
            scored.append(((not all_meas, f), plan, lab))
        scored.sort(key=lambda x: x[0])
        out: list[tuple[Any, str]] = []
        seen_marker_sets: set[frozenset] = set()
        for _, plan, lab in scored:
            mset = frozenset(ratio_key(pm.ratio) for pm in plan.markers)
            if mset in seen_marker_sets:
                continue
            seen_marker_sets.add(mset)
            out.append((plan, lab))
            if len(out) >= k:
                break
        return out

    def leading_plan(self) -> tuple[Any, str] | None:
        """The plan phase 3 polishes: least real fabric among the plans whose columns were all measured by an
        engine; any plan with valid layouts when there is none."""
        top = self.top_plans(1)
        return top[0] if top else None

    def assemble(self, plan: Any, label: str) -> Solution:
        markers = []
        for i, pm in enumerate(plan.markers, start=1):
            res = self.layout_of(pm.ratio)
            ratio = {s: int(c) for s, c in ratio_key(pm.ratio)}
            markers.append(Marker(i, ratio, [int(h) for h in pm.spreads],
                                  [replace(p, marker_id=i) for p in res.placements],
                                  meta={"engine": res.engine, "nest_time_s": res.time_s,
                                        "source": (res.meta or {}).get("pipeline_source",
                                                                       self.source.get(ratio_key(pm.ratio), "engine"))}))
        return Solution(markers, meta={"strategy": label})

    def grade(self, sol: Solution, label: str, *, composed: bool, notes: dict[str, Any] | None = None) -> PlanResult:
        doc = sol.to_output_json()
        problems: list[str] = []
        if composed:
            plan = _Plan(label, [_PM(m.ratio, m.spreads) for m in sol.markers])
            problems += self.plan_problems(plan)
            for m in sol.markers:
                ok, why, _ = self.colchk.get(ratio_key(m.ratio), (False, ["marker not validated"], set()))
                if not ok:
                    problems += [f"marker {m.marker_id} ({ratio_str(m.ratio)}): {w}" for w in why]
            check = {"method": "composed", "ok": not problems, "violations": problems[:20]}
            metrics = checker.compute_metrics(self.inst, doc, self.elapsed())
            return PlanResult(label, sol, metrics, float(metrics.get("order_efficiency_pct", 0.0)), not problems,
                              check, dict(notes or {}))
        pr = PlanResult(label, sol, {}, 0.0, False, {}, dict(notes or {}))
        self.full_check(pr)
        return pr

    def full_check(self, pr: PlanResult) -> bool:
        """Authoritative strict check of the whole plan (all markers, order, limits)."""
        try:
            rep = checker.check_solution(self.inst, pr.solution.to_output_json(), self.mode, self.eff,
                                         self.custom_check, strict=True, processing_time_s=self.elapsed())
            pr.valid = bool(rep.ok)
            pr.check = {"method": "full", "ok": bool(rep.ok), "n_violations": len(rep.violations),
                        "violations": [f"{v.code}: {v.message}" for v in rep.violations[:20]],
                        "stats": {k: v for k, v in rep.stats.items() if k != "marker_lengths_mm"}}
            if rep.metrics:
                pr.metrics = rep.metrics
                pr.efficiency_pct = float(rep.metrics.get("order_efficiency_pct", 0.0))
        except Exception as exc:  # noqa: BLE001
            self.err("check_solution", exc)
            pr.valid = False
            pr.check = {"method": "full", "ok": False, "violations": [f"checker error: {exc!r}"]}
        return pr.valid

    @staticmethod
    def pick(results: list[PlanResult]) -> list[PlanResult]:
        """Valid plans, best first: least fabric; plans within 10 mm of the least count as a tie and the one with
        fewer spreads (less handling time) goes first."""
        valid = [p for p in results if p.valid]
        if not valid:
            return []
        fmin = min(p.fabric_mm for p in valid)
        tie = sorted((p for p in valid if p.fabric_mm <= fmin + TIE_MM),
                     key=lambda p: (p.metrics.get("n_spreads", 0), p.metrics.get("n_markers", 0), p.fabric_mm))
        rest = sorted((p for p in valid if p.fabric_mm > fmin + TIE_MM), key=lambda p: p.fabric_mm)
        return tie + rest

    # ----- incumbent (plan level) -----
    def offer(self, pr: PlanResult, tag: str) -> bool:
        """A strictly valid plan becomes the incumbent only when it uses less real fabric; every improvement goes to
        the checkpoint callback (CLI: atomic OUT.json write), so an early valid result exists on disk."""
        if not pr.valid:
            return False
        with self.lock:
            better = self.incumbent is None or pr.fabric_mm < self.incumbent.fabric_mm - 1e-6
            if better:
                self.incumbent = pr
        if not better:
            return False
        self.phases["checkpoints"].append({"t": round(self.elapsed(), 3), "tag": tag, "strategy": pr.strategy,
                                           "fabric_m": round(pr.fabric_mm / 1000.0, 4)})
        self.emit("checkpoint", tag=tag, strategy=pr.strategy, fabric_mm=round(pr.fabric_mm, 3))
        if self.checkpoint is not None:
            with self.timed("write_s"):
                try:
                    self.checkpoint(pr)
                except Exception as exc:  # noqa: BLE001 - a failing writer must not stop the solve
                    self.err("checkpoint", exc)
        return True

    def evaluate_all(self) -> list[PlanResult]:
        """Every candidate assembled with the CURRENT best layouts and graded from the per-marker checks."""
        if self._eval_cache is not None and self._eval_cache[0] == self._ver and self._eval_cache[1] == len(self.cands):
            return list(self._eval_cache[2])
        res = []
        for plan, lab in self.cands:
            if self.deferred(plan):                      # no layout yet: stand-in layouts only when really needed
                continue
            r = self.eval_plan(plan, lab)
            if r is not None:
                res.append(r)
        self._eval_cache = (self._ver, len(self.cands), res)
        return list(res)

    def deferred(self, plan: Any) -> bool:
        return any(ratio_key(pm.ratio) not in self.layouts for pm in plan.markers)

    def eval_plan(self, plan: Any, lab: str) -> PlanResult | None:
        try:
            return self.grade(self.assemble(plan, lab), lab, composed=True)
        except Exception as exc:  # noqa: BLE001
            self.err(f"assemble {lab}", exc)
            self.rejected.append({"strategy": lab, "why": f"assemble failed: {exc}"})
            return None

    def evaluate_deferred(self, need: int) -> list[PlanResult]:
        """Plans whose columns got no scout time are assembled with shelf stand-ins, cheapest estimate first, only
        while fewer than `need` plans exist and time remains (the shelf nester costs ~1 s per column)."""
        out: list[PlanResult] = []
        todo = sorted(((getattr(p, "est_fabric_mm", 0.0), i, p, lab) for i, (p, lab) in enumerate(self.cands)
                       if self.deferred(p)), key=lambda x: (x[0], x[1]))
        for _, _, plan, lab in todo:
            if len(out) >= need or self.left() < 0.5 * self.reserve:
                break
            r = self.eval_plan(plan, lab)
            if r is not None:
                out.append(r)
        return out

    def refresh_incumbent(self, tag: str = "refresh") -> None:
        """Full strict check of the best candidates (best first) until one passes; it becomes the incumbent when it
        beats the current one."""
        if not self.cands:
            return
        with self.timed("check_s"):
            ranked = self.pick(self.evaluate_all())
            if not ranked and self.incumbent is None:           # every plan waits for a layout: build one early
                ranked = self.pick(self.evaluate_deferred(1))
            for pr in ranked[:3]:
                if self.full_check(pr):
                    self.offer(pr, tag)
                    break
                self.rejected.append({"strategy": pr.strategy, "why": pr.check.get("violations", [])[:3]})

    # ----- phase 0/1: init + plans -----
    def build(self) -> None:
        self.emit("start", instance=self.inst.name, mode=self.mode, budget_s=self.budget, profile=self.profile)
        self.surrogate = cop.Surrogate(self.inst, self.mode)
        self.cache = nesting.NestCache()
        self.propose()
        self.emit("limits", proposed=self.proposed.to_dict(), effective=self.eff.to_dict())
        self.timings["init_s"] = self.elapsed()                 # includes everything before (instance loading)
        t = time.perf_counter()
        names = list(self.opts.strategies or [])
        if not names:
            names = ["single_size_baseline"] if self.opts.single_size_only else list(cop.DEFAULT_STRATEGIES)
        self.strategies = names
        if self.opts.k_caps is not None:
            self.k_caps = [int(k) for k in self.opts.k_caps] or None
        else:
            try:
                self.k_caps = [int(k) for k in cop.k_scales(self.inst, self.eff, time_budget_s=self.budget)] or None
            except Exception as exc:  # noqa: BLE001
                self.err("k_scales", exc)
                self.k_caps = None
        try:
            kw = {"k_caps": self.k_caps} if self.k_caps else {}
            self.raw_plans = list(cop.build_plans(self.inst, self.eff, self.surrogate, tuple(names), **kw))
        except Exception as exc:  # noqa: BLE001
            self.err("build_plans", exc)
            self.raw_plans = []
        for p in self.raw_plans:
            self.add_cand(p, getattr(p, "strategy", "plan"))
        if len(self.cands) < 3:                                  # single-size plans: the always-available fallback
            try:
                ss = cop.single_size_plan(self.inst, self.eff, self.surrogate)
                if ss is not None:
                    self.add_cand(ss, getattr(ss, "strategy", "single_size_plan"))
            except Exception as exc:  # noqa: BLE001
                self.err("single_size_plan", exc)
        self.timings["plan_s"] = time.perf_counter() - t
        self.phases["plan"] = {"k_caps": self.k_caps, "strategies": names, "n_plans": len(self.cands)}
        self.emit("plans", count=len(self.cands), strategies=[lab for _, lab in self.cands],
                  rejected=len(self.rejected))

    # ----- phase 1: scout -----
    def scout_items(self) -> list[tuple[tuple, dict[str, int], float]]:
        """Unique columns of all plans, grouped plan by plan (cheapest estimated plan first, heavy columns first inside
        a plan): when the time only covers some columns, whole plans get measured, not scattered heavy columns."""
        by_key = {it[0]: it for it in self.weights([p for p, _ in self.cands])}
        out, seen = [], set()
        for plan, _ in sorted(self.cands, key=lambda c: float(getattr(c[0], "est_fabric_mm", 0.0) or 0.0)):
            for pm in sorted(plan.markers, key=lambda pm: -by_key[ratio_key(pm.ratio)][2]):
                k = ratio_key(pm.ratio)
                if k not in seen:
                    seen.add(k)
                    out.append(by_key[k])
        return out

    def scout(self) -> None:
        if not self.cands:
            return
        start = self.elapsed()
        # Round 4.5: cap scout at ~15s on long budgets (deep/finals_180) so 75%+ of time goes to focused polish!
        scout_cap = min(self.opts.scout_frac * self.budget, max(6.0, 14.0 + 0.03 * self.budget))
        full = min(start + scout_cap, self.nest_end)
        first = start + max(0.0, full - start) * (1.0 - self.opts.fb_nest_frac if self.opts.feedback else 1.0)
        self.scout_end = full
        self.emit("phase", name="scout", start_s=round(start, 3), end_s=round(full, 3))
        with self.timed("scout_s"):
            info = self.nest_batch(self.scout_items(), first, "scout", ordered=True)
        self.phases["scout"] = dict(info, start_s=round(start, 3), end_s=round(full, 3))

    def early_checkpoint(self) -> None:
        self.refresh_incumbent("scout")

    # ----- phase 2: feedback -----
    def too_long(self) -> bool:
        mt = self.eff.max_table_len
        return mt is not None and any(v > mt for v in self.length.values())

    def feedback(self) -> None:
        if not self.cands:
            return
        over = self.too_long()
        if not (self.opts.feedback or over):
            return
        start = self.elapsed()
        self.emit("phase", name="feedback", start_s=round(start, 3))
        cap = self.opts.feedback_max_s if self.opts.feedback_max_s else max(1.0, 0.06 * self.budget)
        mt = self.eff.max_table_len
        info: dict[str, Any] = {"pessimism_pp": self.opts.pessimism_pp, "replans": [], "over_long": over}
        new_plans: list[Any] = []
        with self.timed("feedback_s"):
            cols = self.columns()
            real = self.real_lengths()
            ideal = float(self.inst.ideal_length_mm())
            try:
                mo = cop.plan_measured_only(self.inst, cols, self.eff, real)
                ok = self.add_cand(mo, "measured_only")
                if ok:
                    new_plans.append(mo)
                info["measured_only"] = {"added": ok, "n_real_columns": len(real)}
            except Exception as exc:  # noqa: BLE001
                self.err("plan_measured_only", exc)
            seen: set[str] = set()
            for plan, lab in list(self.cands):
                strat = getattr(plan, "strategy", lab)
                if strat in seen or strat in ("measured_only",) or "+fb" in lab:
                    continue
                seen.add(strat)
                if time.perf_counter() - self.t0 - start > cap:
                    info["cut_by_cap"] = True
                    break
                if not self.opts.feedback and not any(
                        mt is not None and real.get(ratio_key(pm.ratio), 0.0) > mt for pm in plan.markers):
                    continue
                mc = (self.opts.feedback_marker_cost * ideal
                      if strat == "high_eff_ratio" and self.opts.feedback_marker_cost else None)
                try:
                    np_ = cop.replan_with_real(self.inst, strat, cols, self.eff, real,
                                               pessimism_pp=self.opts.pessimism_pp, marker_cost_mm=mc)
                except Exception as exc:  # noqa: BLE001
                    self.err(f"replan_with_real {strat}", exc)
                    continue
                ok = self.add_cand(np_, f"{strat}+fb")
                if ok:
                    new_plans.append(np_)
                info["replans"].append({"strategy": strat, "marker_cost_mm": mc, "added": ok})
        self.emit("feedback", new_plans=len(new_plans))
        # columns the re-plan found that no engine has measured yet: nest them in the window kept for that
        fresh = [it for it in self.weights(new_plans) if it[0] not in self.layouts]
        if fresh:
            # round 3: at least 1.2 s, else the whole-second floors round a 1.0 s window down to no nest at all
            win = max(self.opts.fb_nest_frac * self.budget, 1.2)
            end = min(self.nest_end, max(self.scout_end, self.elapsed() + win))
            with self.timed("scout_s"):
                info["nest"] = self.nest_batch(fresh, end, "feedback")
        self.phases["feedback"] = info

    # ----- phase 3: polish -----
    def polish_phase(self) -> None:
        if not self.opts.polish or not self.cands:
            return
        lead = self.leading_plan()
        if lead is None:
            self.phases["polish"] = {"skipped": "no plan with valid layouts"}
            return
        plan, lab = lead
        start = self.elapsed()
        allow = min(float(self.opts.polish_allow_s), 0.06 * self.budget)   # post-polish MILP + incumbent refresh
        # integration (round 2): plan building, scout overrun and feedback leave less than polish_frac of the budget
        # (228 free_180 at 20 s: polish window 4.1 s instead of 11 s), so polish takes ALL the nest time that is left;
        # polish_frac only sizes the other phases. Old behaviour: option polish_cap_frac = True.
        end = self.nest_end - allow
        if getattr(self.opts, "polish_cap_frac", False):
            end = min(start + self.opts.polish_frac * self.budget, end)
        if end - start < 1.0:
            self.phases["polish"] = {"skipped": "no time", "start_s": round(start, 3), "end_s": round(end, 3)}
            return
        self.emit("phase", name="polish", start_s=round(start, 3), end_s=round(end, 3), plan=lab)
        def _collect_rows(plans_list: list[Any]) -> list[tuple[dict[str, int], int, Any]]:
            agg: dict[tuple, list[Any]] = {}
            for p_idx, pl in enumerate(plans_list):
                # Give top-1 plan full weight and runner-up 0.65x weight so Stage A sharpens both cleanly
                scale = 1.0 if p_idx == 0 else 0.65
                for pm in pl.markers:
                    k = ratio_key(pm.ratio)
                    w_plies = max(1, int(round(int(sum(pm.spreads)) * scale)))
                    if k in agg:
                        agg[k][1] = max(agg[k][1], w_plies)
                    else:
                        agg[k] = [{s: int(c) for s, c in k}, w_plies, self.layouts[k]]
            return [(r, h, lay) for r, h, lay in agg.values()]

        def _run_polish_stage(rows: list[tuple[dict[str, int], int, Any]], stage_end: float, stage_seed: int,
                              stage_tag: str, *, variant_offset: int = 0) -> None:
            if stage_end - self.elapsed() < 1.2 or not rows:
                return
            if slots:
                targets = _polish.select_polish_targets(rows, max_targets=max(1, len(rows)),
                                                        second_min_share=float(self.opts.polish_min_share))
            else:
                targets = _polish.select_polish_targets(rows, max_targets=int(self.opts.polish_targets))
            if not targets:
                return
            info["targets"] = [{"ratio": ratio_str(t.ratio), "plies": t.plies, "incumbent_mm": round(
                marker_length(t.incumbent.placements), 3)} for t in targets]
            out = None
            try:
                common = dict(deadline=self.abs_deadline(stage_end), time_budget_s=stage_end - self.elapsed(),
                              total_workers=self.opts.workers, seed=stage_seed, deep=self.profile != "demo_fast",
                              sep_mm=self.opts.sep_mm, max_len=self.eff.max_table_len,
                              custom_piece_angles=self.custom_check, cache=self.cache,
                              expl_frac=self.opts.expl_frac)
                if slots:
                    out = _call_flex(_polish.polish_slots, self.inst, targets, self.mode, conc=self.conc,
                                     warm=bool(self.opts.warm), own_frac=float(self.opts.polish_own_frac),
                                     pool_min_share=float(self.opts.polish_pool_min_share),
                                     include_subset_modes=bool(self.opts.subset_modes),
                                     variant_offset=int(variant_offset), **common)
                else:
                    out = _call_flex(_polish.polish_plan, self.inst, targets, self.mode,
                                     race_n=int(self.opts.race_n), **common)
            except Exception as exc:  # noqa: BLE001
                self.err(f"polish_plan({stage_tag})", exc)
                info["error"] = f"{type(exc).__name__}: {exc}"
            if out is not None:
                info.setdefault("log", []).extend(list(getattr(out, "log", []) or []))
                for t in targets:
                    res = (getattr(out, "best", {}) or {}).get(t.key)
                    if res is None:
                        continue
                    before = self.length.get(t.key)
                    if self.adopt(t.key, t.ratio, res, f"polish_{stage_tag}"):
                        gain = (before or 0.0) - self.length[t.key]
                        prev_g = info["gains_mm"].get(ratio_str(t.ratio), 0.0)
                        info["gains_mm"][ratio_str(t.ratio)] = round(prev_g + gain, 3)
                        if ratio_str(t.ratio) not in info["adopted"]:
                            info["adopted"].append(ratio_str(t.ratio))
                    elif ratio_str(t.ratio) not in info["adopted"]:
                        info["rejected"].append(ratio_str(t.ratio))

        slots = str(self.opts.polish_impl) == "slots"
        info: dict[str, Any] = {"plan": lab, "start_s": round(start, 3), "end_s": round(end, 3),
                                "impl": "slots" if slots else "race", "race_n": self.opts.race_n, "gains_mm": {},
                                "adopted": [], "rejected": []}
        with self.timed("polish_s"):
            top_k = self.top_plans(max(1, int(self.opts.polish_top_plans)))
            # Round 4.5 Two-Stage Tournament Polish:
            # Stage A (28% window) polishes Top-2 distinct plans' heavy markers -> mid-polish Re-MILP ->
            # Stage B (72% window) focuses 100% of all slots on the TRUE winning plan (warm-started from Stage A!).
            # On small-CPU runners (conc == 1) with long budgets (deep/finals_180), split Stage B into
            # B1 (warm target mode, 65%) + B2 (diverse cold / subset mode, 35%) so freer modes never fall behind!
            if slots and len(top_k) >= 2 and (end - start) >= 12.0:
                mid = start + 0.28 * (end - start)
                info["tournament"] = {"stage_a_plans": [lb for _, lb in top_k], "mid_s": round(mid, 3)}
                _run_polish_stage(_collect_rows([pl for pl, _ in top_k]), mid, self.seed, "stageA")
                # Mid-polish Re-MILP with freshly sharpened lengths
                try:
                    mid_plan = cop.plan_measured_only(self.inst, self.columns(), self.eff, self.real_lengths(),
                                                      strategy="measured_only_mid")
                    if mid_plan is not None:
                        self.add_cand(mid_plan, "measured_only+mid")
                except Exception as exc:  # noqa: BLE001
                    self.err("plan_measured_only (mid-polish)", exc)
                new_lead = self.leading_plan()
                if new_lead is not None:
                    plan, lab = new_lead
                    info["plan_after_stage_a"] = lab
                rem_b = end - self.elapsed()
                if self.conc == 1 and rem_b >= 24.0:
                    mid_b = self.elapsed() + 0.65 * rem_b
                    _run_polish_stage(_collect_rows([plan]), mid_b, self.seed + 503, "stageB1", variant_offset=0)
                    _run_polish_stage(_collect_rows([plan]), end, self.seed + 1009, "stageB2", variant_offset=1)
                else:
                    _run_polish_stage(_collect_rows([plan]), end, self.seed + 503, "stageB")
            else:
                _run_polish_stage(_collect_rows([plan]), end, self.seed, "single")
        self.phases["polish"] = info
        self.emit("polish_done", adopted=info["adopted"], gains_mm=info["gains_mm"])

    # ----- phase 3b: post-polish measured-only re-MILP -----
    def post_milp(self) -> None:
        if not self.cands or not self.opts.polish:
            return
        info: dict[str, Any] = {}
        with self.timed("post_milp_s"):
            before = [f for f in (self.plan_real_fabric(p) for p, _ in self.cands) if f is not None]
            info["best_fabric_before_mm"] = round(min(before), 3) if before else None
            cols = self.columns()
            real = self.real_lengths()
            try:
                np_ = cop.plan_measured_only(self.inst, cols, self.eff, real, strategy="measured_only_post")
            except Exception as exc:  # noqa: BLE001
                self.err("plan_measured_only (post-polish)", exc)
                np_ = None
            if np_ is not None:
                f = None
                added = self.add_cand(np_, "measured_only+post")
                if added:
                    f = self.plan_real_fabric(np_)
                info["added"] = added
                info["new_fabric_mm"] = round(f, 3) if f is not None else None
                info["improved"] = bool(f is not None and before and f < min(before) - 1e-6)
        self.phases["post_milp"] = info

    # ----- phase 4: SLP -----
    def slp_pass(self, best: PlanResult) -> PlanResult | None:
        """SLP compaction (angles fixed, allow_rotation=False inside compact_marker_slp) of the markers with the most
        fabric (H x L). Keeps only improvements that stay strictly valid."""
        end = self.hard_end
        order = sorted(best.solution.markers, key=lambda m: -(m.plies * m.length))
        tot = sum(m.plies * m.length for m in order) or 1.0
        # round 3: SLP gained 37.8 m in 90.7 s over the 33 V2 runs (polish: 205 m in 112 s); light markers are skipped
        order = [m for i, m in enumerate(order) if i == 0 or m.plies * m.length / tot >= self.opts.slp_min_share]
        done: dict[tuple, Marker] = {}
        new_markers: dict[int, Marker] = {}
        extra = {"custom_piece_angles": self.custom_check} if self.custom_check else {}
        gains: dict[str, float] = {}
        for idx, m in enumerate(order):
            rem = end - self.elapsed()
            if rem < 1.5:
                break
            k = (ratio_key(m.ratio), tuple(m.spreads))
            if k not in done:
                t_s = max(1.0, min(5.0, rem / max(1, (len(order) - idx))))
                cur_m = m
                try:
                    inst1 = replace(self.inst, order={s: int(c) * m.plies for s, c in m.ratio.items()})
                    if self.opts.lbfgs_finish:
                        lb_t = min(3.5, t_s * 0.65)
                        cand_lb = nesting.compact_marker_lbfgs(inst1, cur_m, self.mode, time_s=lb_t, **extra)
                        if cand_lb.length < cur_m.length - 1e-6 and self.check_marker(m.ratio, cand_lb.placements, m.spreads)[0]:
                            cur_m = cand_lb
                    rem_slp = max(0.0, t_s - (self.elapsed() - (end - rem)))
                    if rem_slp >= 0.8:
                        cand = nesting.compact_marker_slp(inst1, cur_m, self.mode, time_s=rem_slp, **extra)
                        if cand.length < cur_m.length - 1e-6 and self.check_marker(m.ratio, cand.placements, m.spreads)[0]:
                            cur_m = cand
                except Exception as exc:  # noqa: BLE001
                    self.err("compact_marker_finisher", exc)
                    continue
                if cur_m.length < m.length - 1e-6:
                    done[k] = cur_m
                    gains[ratio_str(m.ratio)] = round(m.length - cur_m.length, 3)
                else:
                    continue
            c = done[k]
            new_markers[m.marker_id] = Marker(m.marker_id, dict(m.ratio), list(m.spreads),
                                              [replace(p, marker_id=m.marker_id) for p in c.placements],
                                              dict(m.meta, slp=True))
        self.phases["slp"] = {"gains_mm": gains, "markers": sorted(new_markers)}
        if not new_markers:
            return None
        sol = Solution([new_markers.get(m.marker_id, m) for m in best.solution.markers],
                       meta=dict(best.solution.meta, slp=True))
        pr = self.grade(sol, best.strategy + "+slp", composed=False,
                        notes={"slp_markers": sorted(new_markers), "base": best.strategy})
        if pr.valid and pr.fabric_mm < best.fabric_mm - 1e-6:
            self.emit("slp", gain_mm=round(best.fabric_mm - pr.fabric_mm, 3), markers=sorted(new_markers))
            return pr
        return None

    def slp_phase(self) -> None:
        self.refresh_incumbent("post-polish")        # plan-level incumbent after polish / re-MILP, SLP on or off
        best = self.incumbent
        if (not self.opts.slp or self.fallback_used or best is None or not best.valid
                or self.hard_end - self.elapsed() < 1.5):
            return
        self.emit("phase", name="slp", start_s=round(self.elapsed(), 3), end_s=round(self.hard_end, 3))
        with self.timed("slp_s"):
            better = self.slp_pass(best)
        if better is not None:
            self.extras.append((better.strategy, better.solution))
            self.extra_notes[better.strategy] = dict(better.notes)
            self.offer(better, "slp")

    # ----- phase 5: select -----
    def fallback_plans(self) -> list[PlanResult]:
        """Every plan nested by the shelf nester only, plus the single-size and the trivial one-size-per-marker plan."""
        self.fallback_used = True
        self.emit("fallback")
        plans: list[tuple[Any, str]] = [(p, f"{lab}+shelf") for p, lab in self.cands]
        try:
            ss = cop.single_size_plan(self.inst, self.eff, self.surrogate)
            if ss is not None and ss.markers and not self.plan_problems(ss):
                plans.append((ss, "single_size_plan+shelf"))
        except Exception as exc:  # noqa: BLE001
            self.err("single_size_plan (fallback)", exc)
        trivial = _Plan("trivial_one_size_per_marker", [
            _PM({s: 1}, split_plies(int(q), self.eff.max_plies))
            for s, q in sorted(self.inst.order.items(), key=lambda kv: size_sort_key(kv[0]))
            if q > 0 and self.inst.pieces_of(s)])
        plans.append((trivial, trivial.strategy))
        out = []
        for plan, lab in plans:
            for pm in plan.markers:
                ratio = {s: int(c) for s, c in ratio_key(pm.ratio)}
                self.adopt(ratio_key(ratio), ratio, self._shelf(ratio, "fallback plan"), "shelf")
            try:
                pr = self.grade(self.assemble(plan, lab), lab, composed=True, notes={"fallback": True})
                out.append(pr)
            except Exception as exc:  # noqa: BLE001
                self.err(f"fallback assemble {lab}", exc)
        return out

    def full_check_ranked(self, results: list[PlanResult]) -> list[PlanResult]:
        """Local selection: the authoritative check best-first until one plan passes; then (time permitting) the rest."""
        ranked = self.pick(results)
        best_first: list[PlanResult] = []
        for pr in ranked:
            if not best_first:
                if self.full_check(pr):
                    best_first.append(pr)
                else:
                    self.rejected.append({"strategy": pr.strategy, "why": pr.check.get("violations", [])[:3]})
                continue
            if self.opts.full_check_all and self.left() > 0.5 * self.reserve:
                if not self.full_check(pr):
                    self.rejected.append({"strategy": pr.strategy, "why": pr.check.get("violations", [])[:3]})
                    continue
            best_first.append(pr)
        return self.pick(best_first) if best_first else []

    def select(self, cands: list[tuple[str, Solution]], notes: dict[str, dict[str, Any]]) -> list[PlanResult]:
        """selection.select_best: full strict check of >= 3 distinct plans, ranked by REAL fabric. Any failure of the
        selection module falls back to the local best-first check."""
        info: dict[str, Any] = {"n_candidates": len(cands)}
        out: list[PlanResult] = []
        try:
            sel = _selection.select_best(self.inst, cands, self.mode, self.eff, self.custom_check, min_checked=3,
                                         time_left_s=max(0.0, self.left()))
            info.update(n_checked=sel.n_checked, n_valid=sel.n_valid, n_distinct=sel.n_distinct, module="selection")
            for rk in sel.ranked:
                rep = rk.report
                if not rk.valid or rep is None:
                    self.rejected.append({"strategy": rk.label, "why": (
                        [f"{v.code}: {v.message}" for v in rep.violations[:3]] if rep is not None else "not checked")})
                    continue
                m = dict(rep.metrics or {})
                out.append(PlanResult(rk.label, rk.solution, m, float(m.get("order_efficiency_pct", 0.0)), True,
                                      {"method": "full", "ok": True, "n_violations": 0, "violations": [],
                                       "stats": {k: v for k, v in rep.stats.items() if k != "marker_lengths_mm"}},
                                      dict(notes.get(rk.label, {}))))
        except Exception as exc:  # noqa: BLE001
            self.err("select_best", exc)
            info["module"] = "local fallback"
            out = []
            results = []
            for label, sol in cands:
                results.append(self.grade(sol, label, composed=True, notes=notes.get(label)))
            out = self.full_check_ranked(results)
            info.update(n_checked=len(out), n_valid=len(out))
        self.phases["select"] = info
        return out

    def finish(self) -> SolveResult:
        plans: list[PlanResult] = []
        with self.timed("check_s"):
            results = self.evaluate_all() if self.cands else []
            n_ok = len({self._sig(_Plan("x", [_PM(m.ratio, m.spreads) for m in r.solution.markers]))
                        for r in results if r.valid})
            if self.cands and n_ok < 3:
                more = self.evaluate_deferred(3 - n_ok)
                self.phases["deferred_plans"] = [r.strategy for r in more]
                results = results + more
            notes = {r.strategy: r.notes for r in results}
            notes.update({lab: n for lab, n in self.extra_notes.items()})
            if self.incumbent is not None:
                notes.setdefault(self.incumbent.strategy, self.incumbent.notes)
            cands = [(r.strategy, r.solution) for r in results if r.valid]
            cands += [x for x in self.extras if x[0] not in {c[0] for c in cands}]
            if self.incumbent is not None and self.incumbent.valid:
                cands.append((self.incumbent.strategy + ("" if self.incumbent.strategy not in {c[0] for c in cands}
                                                         else "#incumbent"), self.incumbent.solution))
            if cands:
                self.emit("phase", name="select", start_s=round(self.elapsed(), 3))
                plans = self.select(cands, notes)
            if not plans and self.incumbent is not None and self.incumbent.valid:
                plans = [self.incumbent]                              # incumbent preservation
            if not plans:
                fb = self.fallback_plans()
                plans = self.full_check_ranked(fb)
                if not plans:                                  # nothing can satisfy the limits: report the closest
                    plans = sorted(fb, key=lambda p: (len(p.check.get("violations", [])), p.fabric_mm))[:1] or fb
                    for p in plans:
                        self.full_check(p)
        if not plans:
            raise RuntimeError("no plan could be built, not even the shelf fallback: " + "; ".join(self.errors[-3:]))
        # final processing time on every plan (statement KPI 8), same clock for all
        total = self.elapsed()
        for p in plans:
            try:
                p.metrics = checker.compute_metrics(self.inst, p.solution.to_output_json(), total)
            except Exception as exc:  # noqa: BLE001
                self.err("compute_metrics", exc)
        self.timings["total_s"] = total
        status, reason = "OK", ""
        if plans[0].valid:
            sel = self.phases.get("select", {})
            reason = (f"{sum(1 for p in plans if p.valid)} valid plan(s) strictly checked "
                      f"(selection checked {sel.get('n_checked', '?')}); best by real fabric: {plans[0].strategy}")
        else:
            try:
                status, reason = _selection.classify_no_solution(self.inst, self.user, self.mode, self.custom_check,
                                                                 timed_out=self.left() <= 0)
            except Exception as exc:  # noqa: BLE001
                self.err("classify_no_solution", exc)
                status, reason = "UNKNOWN", f"no valid plan found; classification unavailable ({exc!r})"
        try:
            info = dict(nesting.engine_info())
        except Exception as exc:  # noqa: BLE001
            info = {"error": f"{type(exc).__name__}: {exc}"}
        engine = dict(info)
        engine.update({
            "pipeline": "finals_core.pipeline", "profile": self.profile, "budget_s": self.budget, "seed": self.seed,
            "workers": self.opts.workers, "parallel_nests": self.conc, "threads_per_nest": self.per_nest,
            "sep_mm": self.opts.sep_mm,
            "strategies": list(self.strategies), "feedback": self.opts.feedback, "slp": self.opts.slp,
            "polish": self.opts.polish, "bundle_split": self.opts.bundle_split,
            "options": {k: v for k, v in vars(self.opts).items()},
            "fallback_used": self.fallback_used, "n_nests": self.n_nests,
            "limit_reasons": dict(self.reasons), "limits": self.limit_report(),
            "layouts": {ratio_str(dict(k)): {"length_mm": round(v, 3), "engine": self.layouts[k].engine,
                                              "valid": self.colchk[k][0], "measured": k in self.measured,
                                              "source": (self.layouts[k].meta or {}).get(
                                                  "pipeline_source", self.source.get(k, "engine"))}
                        for k, v in self.length.items()},
            "rejected_plans": self.rejected[:30], "errors": self.errors[:30]})
        tr = build_transparency(engine=info, profile=self.profile, strategies=list(self.strategies))
        self.emit("done", valid=plans[0].valid, efficiency_pct=plans[0].efficiency_pct, plans=len(plans),
                  status=status)
        return SolveResult(plans[0], plans, self.proposed, self.eff, dict(self.timings), tr, engine, status, reason,
                           self.phases)


def solve_order(instance: Instance, mode: str, limits: Limits | None = None, *, profile: str = "demo_fast",
                seed: int = 0, custom_piece_angles: dict[str, int] | None = None, time_budget_s: float | None = None,
                progress: Callable[[dict[str, Any]], None] | None = None,
                options: dict[str, Any] | None = None, checkpoint: Callable[[PlanResult], None] | None = None,
                t_start: float | None = None) -> SolveResult:
    """Full cutting plan for one order, round-2 phases on ONE shared deadline (budget B, wall clock of everything):

        init -> scout (~30 % of B: unique columns of cop.DEFAULT_STRATEGIES nested, heavy first, 1-2 s floors)
        -> feedback (one round: replan_with_real(pessimism 2.5) per strategy + plan_measured_only)
        -> polish (~55 %: polish.polish_plan on the leading plan's top markers, never loses the incumbent)
        -> post-polish measured-only re-MILP -> SLP (~8 %, valid improvements only)
        -> selection.select_best (>= 3 distinct plans strictly checked, final choice by REAL fabric).

    Always returns a SolveResult. `best.valid` is True with status "OK"; otherwise best is the least-bad flagged plan
    and `status` is "INFEASIBLE" or "UNKNOWN" (selection.classify_no_solution) with `status_reason`.

    `checkpoint(plan_result)` is called every time a strictly valid plan improves the incumbent (first call right
    after the scout phase), so a caller can persist an early valid answer. `t_start` (time.perf_counter() value) lets
    the caller count the time spent before this call (instance loading).

    `options` (ablation / benchmark knobs, all optional): scout_frac 0.30, polish_frac 0.55, slp_frac 0.08,
    polish (bool), polish_targets 2, race_n 3, pessimism_pp 2.5, feedback_marker_cost 0.002 (x ideal length for the
    high_eff_ratio replan, 0 = off), k_caps (list; None = cop.k_scales, [] = off), expl_frac (NestRequest), plus
    sep_mm, workers (default os.cpu_count()), parallel (default max(1, min(3, workers // 4))), strategies,
    feedback (bool; False = only drop over-long columns), bundle_split, slp (bool), single_size_only, max_sets_cap,
    log_path, floor_s, fb_nest_frac, reserve_frac, feedback_max_s, full_check_all.

    `progress(event)` receives dicts {"event": name, "t": seconds, ...}: start, limits, plans, phase, nest_batch,
    nest_start, nest_done, column_invalid, checkpoint, feedback, polish_done, fallback, slp, error, done.
    """
    run = _Run(instance, mode, limits, profile=profile, seed=seed, custom_piece_angles=custom_piece_angles,
               time_budget_s=time_budget_s, progress=progress, options=options, t_start=t_start,
               checkpoint=checkpoint)
    try:
        run.guard("build", run.build)
        if run.surrogate is None:
            run.surrogate = cop.Surrogate(instance, mode)
        if run.cache is None:
            run.cache = nesting.NestCache()
        for name, fn in (("scout", run.scout), ("early_checkpoint", run.early_checkpoint),
                         ("feedback", run.feedback), ("polish", run.polish_phase), ("post_milp", run.post_milp),
                         ("slp", run.slp_phase)):
            run.guard(name, fn)
        return run.finish()
    finally:
        run.close()



def nest_single_marker(instance: Instance, ratio: dict[str, int] | None, mode: str, limits: Limits | None = None, *,
                       time_s: float = 15.0, seed: int = 0,
                       custom_piece_angles: dict[str, int] | None = None, sep_mm: float = DEFAULT_SEP_MM,
                       workers: int | None = None) -> tuple[Marker, dict[str, Any]]:
    """Statement 1.3: nest one marker for a user ratio (or a suggested one when ratio is None); returns the marker
    and {length_m, efficiency_pct, ratio, suggested} (+ valid, engine, time_s, feasible, warnings, limits)."""
    run = _Run(instance, mode, limits, profile="demo_fast", seed=seed, custom_piece_angles=custom_piece_angles,
               time_budget_s=float(time_s) + 5.0, progress=None,
               options={"sep_mm": sep_mm, "workers": workers})
    try:
        run.propose()
        run.surrogate = cop.Surrogate(instance, mode)
        run.cache = nesting.NestCache()
        suggested = ratio is None
        if suggested:
            ratio = cop.suggest_ratio(instance, run.eff, run.surrogate)
        ratio = {str(s): int(c) for s, c in dict(ratio).items() if int(c) > 0}
        bad = [s for s in ratio if s not in instance.order or not instance.pieces_of(s)]
        if not ratio or bad:
            raise ValueError(f"ratio needs sets of sizes that exist in the order, got {ratio!r} (unknown: {bad})")
        warnings = []
        if run.eff.max_sets is not None and sum(ratio.values()) > run.eff.max_sets:
            warnings.append(f"{sum(ratio.values())} sets exceed max_sets={run.eff.max_sets}")
        key = ratio_key(ratio)
        t0 = time.perf_counter()
        run.nest_one(key, ratio, max(1, int(round(time_s))), run.elapsed() + float(time_s) + 3.0, run.opts.workers)
        res = run.layouts[key]
        L = run.length[key]
        marker = Marker(1, dict(ratio), [1], [replace(p, marker_id=1) for p in res.placements],
                        meta={"engine": res.engine, "suggested": suggested})
        ok, why, _ = run.colchk[key]
        if run.eff.max_table_len is not None and L > run.eff.max_table_len:
            warnings.append(f"length {L:.1f} mm exceeds max_table_len={run.eff.max_table_len}")
        info = {"length_m": round(L / 1000.0, 6),
                "efficiency_pct": round(100.0 * instance.ratio_area(ratio) / (L * instance.W), 4) if L > 0 else 0.0,
                "ratio": dict(ratio), "suggested": suggested, "valid": ok, "violations": why, "engine": res.engine,
                "time_s": round(time.perf_counter() - t0, 3), "warnings": warnings,
                "limits": run.eff.to_dict()}
        return marker, info
    finally:
        run.close()



# ---------------------------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------------------------

def _load_custom_angles(arg: str | None) -> dict[str, int] | None:
    if not arg:
        return None
    p = Path(arg)
    doc = json.loads(p.read_text(encoding="utf-8-sig")) if p.is_file() else json.loads(arg)
    return {str(k): int(v) for k, v in dict(doc).items()}


def build_report(instance: Instance, mode: str, res: SolveResult, *, profile: str, seed: int) -> dict[str, Any]:
    best = res.best
    return {
        "instance": instance.name, "mode": mode, "profile": profile, "seed": seed, "valid": best.valid,
        "status": res.status, "status_reason": res.status_reason,
        "metrics": best.metrics, "best_strategy": best.strategy, "best_check": best.check,
        "plans": [p.summary() for p in res.plans],
        "limits": res.engine.get("limits", {}),
        "proposed_limits": res.proposed_limits.to_dict(), "effective_limits": res.effective_limits.to_dict(),
        "timings": {k: round(v, 3) for k, v in res.timings.items()},
        "phases": json.loads(json.dumps(res.phases, default=str)),
        "transparency": res.transparency,
        "engine": {k: v for k, v in res.engine.items() if k not in ("limits",)},
    }


EXIT_OK, EXIT_INFEASIBLE, EXIT_UNKNOWN = 0, 2, 3


def exit_code(res: SolveResult) -> int:
    """0 = valid plan written, 2 = provably INFEASIBLE, 3 = UNKNOWN (no valid plan found); never 0 without a
    strictly valid best plan."""
    if res.best.valid and res.status == "OK":
        return EXIT_OK
    return EXIT_INFEASIBLE if res.status == "INFEASIBLE" else EXIT_UNKNOWN


def main(argv: list[str] | None = None) -> int:
    t_start = time.perf_counter()                      # the wall clock of the pipeline starts here (loading included)
    ap = argparse.ArgumentParser(prog="python -m finals_core.pipeline", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="order JSON (W, order, pieces)")
    ap.add_argument("--mode", default="free_180", choices=MODES)
    ap.add_argument("--profile", default="demo_fast", choices=sorted(PROFILES))
    ap.add_argument("--out", default="OUT.json", help="statement output (2 root keys); written only for a valid plan")
    ap.add_argument("--report", default="REPORT.json", help="KPIs, plans, limits, timings, phases, transparency")
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time-budget", type=float, default=None, help="seconds (overrides the profile)")
    ap.add_argument("--custom-angles", default=None, help="JSON text or file: piece_id or size:piece_id -> 0|180")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--sep-mm", type=float, default=None)
    ap.add_argument("--strategies", nargs="+", default=None)
    ap.add_argument("--no-feedback", action="store_true")
    ap.add_argument("--no-slp", action="store_true")
    ap.add_argument("--no-polish", action="store_true")
    ap.add_argument("--bundle-split", choices=("balanced", "phase"), default=None)
    ap.add_argument("--log", default=None, help="JSONL event log")
    ap.add_argument("--options", default=None,
                    help="JSON object passed to solve_order(options=...); env FINALS_OPTIONS (JSON) when absent")
    a = ap.parse_args(argv)
    inst = load_instance(a.input)
    raw_opts = a.options if a.options is not None else os.environ.get("FINALS_OPTIONS", "").strip()
    options: dict[str, Any] = {}
    if raw_opts:
        try:
            options = dict(json.loads(raw_opts))
        except (ValueError, TypeError) as exc:
            ap.error(f"--options / FINALS_OPTIONS must be a JSON object: {exc}")
    if a.workers:
        options["workers"] = a.workers
    if a.sep_mm is not None:
        options["sep_mm"] = a.sep_mm
    if a.strategies:
        options["strategies"] = a.strategies
    if a.no_feedback:
        options["feedback"] = False
    if a.no_slp:
        options["slp"] = False
    if a.no_polish:
        options["polish"] = False
    if a.bundle_split:
        options["bundle_split"] = a.bundle_split
    if a.log:
        options["log_path"] = a.log

    written = {"fabric_mm": math.inf}

    def checkpoint(pr: PlanResult) -> None:
        """Early valid answer on disk (atomic replace); only a strictly better valid plan overwrites it."""
        if pr.valid and pr.fabric_mm < written["fabric_mm"] - 1e-6:
            write_json(a.out, pr.solution.to_output_json())
            written["fabric_mm"] = pr.fabric_mm

    res = solve_order(inst, a.mode, Limits(a.max_plies, a.max_sets, a.max_table_len), profile=a.profile,
                      seed=a.seed, custom_piece_angles=_load_custom_angles(a.custom_angles),
                      time_budget_s=a.time_budget, options=options, checkpoint=checkpoint, t_start=t_start)
    t_w = time.perf_counter()
    if res.best.valid:                               # never write OUT.json for an invalid best plan
        write_json(a.out, res.best.solution.to_output_json())
    res.timings["write_s"] = res.timings.get("write_s", 0.0) + time.perf_counter() - t_w
    res.timings["total_s"] = time.perf_counter() - t_start
    if res.best.metrics.get("processing_time_min") is not None:
        res.best.metrics["processing_time_min"] = round(res.timings["total_s"] / 60.0, 4)
    write_json(a.report, build_report(inst, a.mode, res, profile=a.profile, seed=a.seed), indent=1)
    m = res.best.metrics
    line = (f"{inst.name} {a.mode}: status={res.status} valid={res.best.valid} eta={res.best.efficiency_pct:.3f}% "
            f"fabric={m.get('total_fabric_m')} m markers={m.get('n_markers')} spreads={m.get('n_spreads')} "
            f"plans={len(res.plans)} time={res.timings.get('total_s', 0):.1f}s best={res.best.strategy}")
    if res.status != "OK":
        line += f"\n  {res.status_reason}"
    try:
        print(line)
    except UnicodeEncodeError:                      # a legacy console cannot show the Vietnamese reason
        print(line.encode("ascii", "replace").decode("ascii"))
    return exit_code(res)


if __name__ == "__main__":
    raise SystemExit(main())
