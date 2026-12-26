"""End-to-end solver (owner: SA-5).

    python -m finals_core.pipeline INPUT.json --mode free_180 --profile demo_fast --out OUT.json --report REPORT.json
        [--max-plies N] [--max-sets N] [--max-table-len MM] [--seed S] [--time-budget S]

OUT.json is exactly the statement's output (2 root keys); REPORT.json has the 8 KPIs, every plan (>= 3), the
proposed / effective limits, timings and the transparency metadata. Exit code 0 when the best plan is strictly valid.

Flow of `solve_order`: limits (user + proposed) -> surrogate -> one exact plan per strategy -> unique columns over all
plans -> nesting time per column proportional to its weight -> real lengths fed back (re-MILP, new columns nested
while time remains) -> every plan assembled and checked strictly -> best plan by fabric -> optional SLP compaction ->
fallback plan (shelf nester) when nothing is valid. Nothing in here depends on a particular dataset.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field, replace
import inspect
import json
import math
import os
from pathlib import Path
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Mapping, Sequence

from . import checker, cop, nesting
from .schema import (DEFAULT_SEP_MM, MODES, Instance, Limits, Marker, Placement, Solution, load_instance,
                     make_placement, marker_length, ratio_key, ratio_str, rotate_instance, size_sort_key, write_json)
from .optimizer import Search, classify_archetype
from .transparency import build_transparency

PROFILES: dict[str, dict[str, Any]] = {
    "demo_fast": {"time_budget_s": 20.0},
    "deep": {"time_budget_s": 90.0},
    "max": {"time_budget_s": 240.0},       # optimizer.Search: plan and nest in one loop
}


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


@dataclass
class _Opts:
    sep_mm: float = DEFAULT_SEP_MM
    workers: int = 0
    parallel: int = 0
    strategies: list[str] | None = None
    feedback: bool = True
    bundle_split: str = "phase"
    slp: bool = True
    single_size_only: bool = False
    max_sets_cap: int | None = None
    log_path: str | None = None
    floor_s: int | None = None
    feedback_rounds: int = 2
    full_check_all: bool = True
    exact_pair_seed: bool = False

    @staticmethod
    def parse(options: Mapping[str, Any] | None) -> "_Opts":
        o = _Opts()
        for k, v in (options or {}).items():
            if hasattr(o, k) and v is not None:
                setattr(o, k, v)
        o.workers = int(o.workers) if o.workers else max(1, os.cpu_count() or 2)
        # nests run side by side when there are many threads: spyrrow scales poorly past ~4 workers per nest
        o.parallel = int(o.parallel) if o.parallel else max(1, min(3, o.workers // 4))
        o.sep_mm = float(o.sep_mm)
        return o


# ---------------------------------------------------------------------------------------------------------------
# one solve
# ---------------------------------------------------------------------------------------------------------------

class _Run:
    def __init__(self, instance: Instance, mode: str, limits: Limits | None, *, profile: str, seed: int,
                 custom_piece_angles: dict[str, int] | None, time_budget_s: float | None,
                 progress: Callable[[dict[str, Any]], None] | None, options: Mapping[str, Any] | None,
                 stop: threading.Event | None = None):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
        if time_budget_s is None:
            if profile not in PROFILES:
                raise ValueError(f"profile must be one of {sorted(PROFILES)}, got {profile!r}")
            time_budget_s = float(PROFILES[profile]["time_budget_s"])
        self.t0 = time.perf_counter()
        self.inst = instance
        self.mode = mode
        self.user = limits or Limits()
        self.profile = profile
        self.seed = int(seed)
        self.custom = dict(custom_piece_angles) if custom_piece_angles else None
        self.custom_check = self.custom if mode == "free_180" else None
        self.budget = float(time_budget_s)
        self.reserve = max(1.0, 0.10 * self.budget)
        self.progress = progress
        self.stop = stop or threading.Event()
        self.start: list[Any] = []
        self.opts = _Opts.parse(options)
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
        self.cands: list[tuple[Any, str]] = []        # (plan, label)
        self.raw_plans: list[Any] = []
        self.rejected: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.layouts: dict[tuple, Any] = {}           # ratio_key -> NestResult (validated or best effort)
        self.length: dict[tuple, float] = {}
        self.colchk: dict[tuple, tuple[bool, list[str], set[str]]] = {}
        self.timings: dict[str, float] = {}
        self.fallback_used = False
        self.n_nests = 0
        self.trace: list[dict[str, float]] = []

    # ----- plumbing -----
    def elapsed(self) -> float:
        return time.perf_counter() - self.t0

    def left(self) -> float:
        return self.budget - self.elapsed()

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

    def close(self) -> None:
        if self.log_fh:
            try:
                self.log_fh.close()
            except Exception:  # noqa: BLE001
                pass

    # ----- limits -----
    def propose(self) -> None:
        try:
            proposed, reasons = cop.propose_limits(self.inst, self.user, self.mode)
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
        if self.mode == "bundle_one_way" and self.opts.bundle_split == "balanced":
            try:
                from .nesting import bundle_split
                bundle_k = bundle_split.default_k(ratio)
            except Exception as exc:  # noqa: BLE001
                self.err("default_k", exc)
        return nesting.NestRequest(ratio=dict(ratio), mode=self.mode, time_s=float(t_s), seed=self.seed,
                                   sep_mm=self.opts.sep_mm, workers=int(workers), max_len=self.eff.max_table_len,
                                   custom_piece_angles=self.custom_check, bundle_k=bundle_k)

    def _shelf(self, ratio: Mapping[str, int], why: str) -> Any:
        """Always-valid layout: nesting.shelf_nest, else the pipeline's own bounding-box columns."""
        t = time.perf_counter()
        try:
            res = nesting.shelf_nest(self.inst, self._request(ratio, 1.0, 1))
            if not res.placements:
                raise RuntimeError("shelf_nest returned no placements")
        except Exception as exc:  # noqa: BLE001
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
        """Strict check of one marker alone (instance.order = ratio x plies)."""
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

    def _store(self, key: tuple, ratio: Mapping[str, int], res: Any) -> None:
        length = marker_length(res.placements)
        ok, why, codes = self.check_marker(ratio, res.placements)
        with self.lock:
            self.layouts[key] = res
            self.length[key] = length
            self.colchk[key] = (ok, why, codes)

    def nest_one(self, key: tuple, ratio: dict[str, int], t_planned: int, end_t: float, workers: int) -> None:
        """Nest one column (engine -> shelf fallback on any failure), validate it strictly, remember it."""
        rem = end_t - time.perf_counter() + self.t0
        t_s = min(int(t_planned), int(rem)) if t_planned > 0 else 0
        res, why = None, ""
        if t_s >= 1:
            ck = (key, self.mode, self.opts.sep_mm, int(t_s), tuple(sorted((self.custom_check or {}).items())),
                  self.opts.bundle_split)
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
        if res is None:
            res = self._shelf(ratio, why)
        self._store(key, ratio, res)
        ok, reasons, codes = self.colchk[key]
        is_shelf = ("shelf" in str(res.engine).lower()
                    or "shelf" in str((res.meta or {}).get("pipeline_source", "")).lower())
        # a layout that is only too long stays (the planner drops / replans that column); any other failure of an
        # engine layout is replaced by the always-valid shelf layout
        if not ok and not is_shelf and codes != {"limit_length"}:
            self.emit("column_invalid", ratio=ratio_str(ratio), reasons=reasons)
            self._store(key, ratio, self._shelf(ratio, "engine layout failed the strict check"))
        res = self.layouts[key]
        try:
            self.surrogate.observe(ratio, self.length[key])
        except Exception as exc:  # noqa: BLE001
            self.err("surrogate.observe", exc)
        self.emit("nest_done", ratio=ratio_str(ratio), length_mm=round(self.length[key], 3),
                  efficiency=round(self.inst.ratio_area(ratio) / (self.length[key] * self.inst.W), 4)
                  if self.length[key] > 0 else 0.0, engine=res.engine, valid=self.colchk[key][0])

    def nest_batch(self, items: list[tuple[tuple, dict[str, int], float]], end_t: float, label: str) -> None:
        """items: (key, ratio, weight). Columns not yet nested get time proportional to the weight, heaviest first."""
        todo = sorted((it for it in items if it[0] not in self.layouts), key=lambda it: -it[2])
        if not todo:
            return
        avail = max(0.0, end_t - self.elapsed())
        conc = max(1, min(self.opts.parallel, len(todo)))
        times = allocate_times([it[2] for it in todo], avail, floor_s=self.floor, concurrency=conc, cap_s=avail)
        wpn = max(1, self.opts.workers // conc)
        self.emit("nest_batch", phase=label, columns=len(todo), avail_s=round(avail, 2), concurrency=conc,
                  times=times)
        t_start = time.perf_counter()
        if conc == 1:
            for it, t in zip(todo, times):
                self.nest_one(it[0], it[1], t, end_t, wpn)
        else:
            with ThreadPoolExecutor(max_workers=conc) as ex:
                futs = [ex.submit(self.nest_one, it[0], it[1], t, end_t, wpn) for it, t in zip(todo, times)]
                for f in futs:
                    try:
                        f.result()
                    except Exception as exc:  # noqa: BLE001 - nest_one never raises on purpose; belt and braces
                        self.err("nest_batch", exc)
        self.timings[f"nest_{label}_s"] = self.timings.get(f"nest_{label}_s", 0.0) + time.perf_counter() - t_start

    def layout_of(self, ratio: Mapping[str, int]) -> Any:
        key = ratio_key(ratio)
        if key not in self.layouts:
            self._store(key, dict(ratio), self._shelf(ratio, "layout needed without a nest"))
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

    def add_cand(self, plan: Any, label: str) -> bool:
        if plan is None or not getattr(plan, "markers", None) or getattr(plan, "feasible", True) is False:
            self.rejected.append({"strategy": label, "why": "planner returned no feasible plan"})
            return False
        problems = self.plan_problems(plan)
        if problems:
            self.rejected.append({"strategy": label, "why": problems[:3]})
            return False
        sig = tuple(sorted((ratio_key(pm.ratio), tuple(pm.spreads)) for pm in plan.markers))
        for other, lab in self.cands:
            if tuple(sorted((ratio_key(pm.ratio), tuple(pm.spreads)) for pm in other.markers)) == sig:
                self.rejected.append({"strategy": label, "why": f"identical to {lab}"})
                return False
        self.cands.append((plan, label))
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
            if k in self.length:
                c.real_len = self.length[k]
        return cols

    def assemble(self, plan: Any, label: str) -> Solution:
        markers = []
        for i, pm in enumerate(plan.markers, start=1):
            res = self.layout_of(pm.ratio)
            ratio = {s: int(c) for s, c in ratio_key(pm.ratio)}
            markers.append(Marker(i, ratio, [int(h) for h in pm.spreads],
                                  [replace(p, marker_id=i) for p in res.placements],
                                  meta={"engine": res.engine, "nest_time_s": res.time_s,
                                        "source": (res.meta or {}).get("pipeline_source", "engine")}))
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
        """Valid plans, least fabric first (the statement's ranking); equal fabric goes to fewer spreads."""
        return sorted((p for p in results if p.valid),
                      key=lambda p: (round(p.fabric_mm, 3), p.metrics.get("n_spreads", 0), p.metrics.get("n_markers", 0)))

    # ----- profile "max" -----
    def incumbent(self, plan: Any, layouts: Mapping[tuple, Any]) -> None:
        """Hand every better complete plan to the listener, so a caller may stop at any time and keep it."""
        if not self.progress:
            return
        markers = [Marker(i, dict(pm.ratio), list(pm.spreads),
                          [replace(p, marker_id=i) for p in layouts[ratio_key(pm.ratio)].placements])
                   for i, pm in enumerate(plan.markers, start=1)]
        self.progress({"event": "incumbent", "t": round(self.elapsed(), 3), "strategy": plan.strategy,
                       "fabric_m": round(plan.est_fabric_mm / 1000.0, 6), "efficiency_pct": round(100 * plan.est_eff, 4),
                       "markers": markers})

    def search(self) -> None:
        """Plan and nest in one loop. Only the user's limits bind; the proposed ones are read off the best plan."""
        self.emit("start", instance=self.inst.name, mode=self.mode, budget_s=self.budget, profile=self.profile)
        self.strategies = ["max_efficiency"]
        self.reserve = max(1.0, 0.04 * self.budget)
        self.eff = Limits(self.user.max_plies or cop.strategies.PRACTICAL_PLIES, self.user.max_sets,
                          self.user.max_table_len)
        arch = classify_archetype(self.inst)
        slp = min(arch.slp_share * self.budget, 18.0 if arch.slp_share > 0.06 else 14.0) if self.opts.slp else 0.0
        search = Search(self, self.budget - self.reserve - slp)
        search.optimise()
        for key, e in search.pool.items():
            if e.best is not None:
                self.layouts[key], self.length[key] = e.best, e.length
                self.colchk[key] = ((True, [], set()) if self.eff.max_table_len is None or e.length <= self.eff.max_table_len
                                    else (False, ["limit_length: longer than the table"], {"limit_length"}))
        for plan, name in search.plans():
            self.add_cand(plan, name)
        self.strategies = [name for _, name in self.cands]
        self.timings["search_s"] = self.elapsed()
        self.trace = search.trace

    def limits_from(self, best: PlanResult) -> None:
        """Statement 3.1: the proposed limits are the values of the most efficient plan found."""
        ms = best.solution.markers
        length = math.ceil(max(m.length for m in ms) / 10.0) * 10.0
        self.proposed = Limits(self.user.max_plies or max(h for m in ms for h in m.spreads),
                               self.user.max_sets or max(m.n_sets for m in ms), self.user.max_table_len or length)
        found = "Giá trị của phương án ít vải nhất đã tìm được."
        self.reasons = {k: "Giữ giá trị người dùng nhập." if getattr(self.user, k) else found
                        for k in ("max_plies", "max_sets", "max_table_len")}
        self.eff = self.user.merged(self.proposed)

    # ----- phases -----
    def build(self) -> None:
        t = time.perf_counter()
        self.emit("start", instance=self.inst.name, mode=self.mode, budget_s=self.budget, profile=self.profile)
        self.propose()
        self.emit("limits", proposed=self.proposed.to_dict(), effective=self.eff.to_dict())
        self.surrogate = cop.Surrogate(self.inst, self.mode)
        self.cache = nesting.NestCache()
        names = list(self.opts.strategies or [])
        if not names:
            names = ["single_size_baseline"] if self.opts.single_size_only else list(cop.STRATEGY_NAMES)
        self.strategies = names
        try:
            self.raw_plans = list(cop.build_plans(self.inst, self.eff, self.surrogate, tuple(names)))
        except Exception as exc:  # noqa: BLE001
            self.err("build_plans", exc)
            self.raw_plans = []
        for p in self.raw_plans:
            self.add_cand(p, getattr(p, "strategy", "plan"))
        self.timings["plan_s"] = time.perf_counter() - t
        self.emit("plans", count=len(self.cands), strategies=[lab for _, lab in self.cands],
                  rejected=len(self.rejected))

    def nest_deadline(self) -> float:
        slp = min(0.12 * self.budget, 12.0) if self.opts.slp else 0.0
        return self.budget - self.reserve - slp

    def nest_initial(self) -> None:
        if not self.cands:
            return
        items = self.weights([p for p, _ in self.cands])
        end = self.elapsed() + max(0.0, self.nest_deadline() - self.elapsed()) * (0.55 if self.opts.feedback else 1.0)
        self.nest_batch(items, end, "initial")

    def too_long(self) -> bool:
        mt = self.eff.max_table_len
        return mt is not None and any(v > mt for v in self.length.values())

    def feedback(self) -> None:
        if not self.cands or not (self.opts.feedback or self.too_long()):
            return
        base = [(p, lab) for p, lab in self.cands]
        for rnd in range(max(0, int(self.opts.feedback_rounds))):
            nd = self.nest_deadline()
            if nd - self.elapsed() < 1.5:
                break
            t = time.perf_counter()
            cols = self.columns()
            real = dict(self.length)
            mt = self.eff.max_table_len
            added = 0
            for plan, lab in base:
                if not self.opts.feedback and not any(
                        mt is not None and real.get(ratio_key(pm.ratio), 0.0) > mt for pm in plan.markers):
                    continue
                strat = getattr(plan, "strategy", lab)
                try:
                    np_ = cop.replan_with_real(self.inst, strat, cols, self.eff, real)
                except Exception as exc:  # noqa: BLE001
                    self.err(f"replan_with_real {strat}", exc)
                    continue
                if self.add_cand(np_, f"{strat}+fb{rnd + 1}"):
                    added += 1
            self.emit("feedback", round=rnd + 1, new_plans=added)
            items = [it for it in self.weights([p for p, _ in self.cands]) if it[0] not in self.layouts]
            if not items:
                self.timings["feedback_s"] = self.timings.get("feedback_s", 0.0) + time.perf_counter() - t
                break
            last = rnd + 1 >= int(self.opts.feedback_rounds)
            end = self.elapsed() + max(0.0, nd - self.elapsed()) * (1.0 if last else 0.6)
            self.nest_batch(items, end, f"feedback{rnd + 1}")
            self.timings["feedback_s"] = self.timings.get("feedback_s", 0.0) + time.perf_counter() - t

    def evaluate_all(self) -> list[PlanResult]:
        res = []
        for plan, lab in self.cands:
            try:
                res.append(self.grade(self.assemble(plan, lab), lab, composed=True))
            except Exception as exc:  # noqa: BLE001
                self.err(f"assemble {lab}", exc)
                self.rejected.append({"strategy": lab, "why": f"assemble failed: {exc}"})
        return res

    def fallback_plans(self) -> list[PlanResult]:
        """Every plan nested by the shelf nester only, plus the trivial one-size-per-marker plan."""
        self.fallback_used = True
        self.emit("fallback")
        plans: list[tuple[Any, str]] = [(p, f"{lab}+shelf") for p, lab in self.cands]
        trivial = _Plan("trivial_one_size_per_marker", [
            _PM({s: 1}, split_plies(int(q), self.eff.max_plies))
            for s, q in sorted(self.inst.order.items(), key=lambda kv: size_sort_key(kv[0]))
            if q > 0 and self.inst.pieces_of(s)])
        plans.append((trivial, trivial.strategy))
        out = []
        for plan, lab in plans:
            for pm in plan.markers:
                ratio = {s: int(c) for s, c in ratio_key(pm.ratio)}
                self._store(ratio_key(ratio), ratio, self._shelf(ratio, "fallback plan"))
            try:
                pr = self.grade(self.assemble(plan, lab), lab, composed=True, notes={"fallback": True})
                out.append(pr)
            except Exception as exc:  # noqa: BLE001
                self.err(f"fallback assemble {lab}", exc)
        return out

    def full_check_ranked(self, results: list[PlanResult]) -> list[PlanResult]:
        """Run the authoritative check best-first until one plan passes; then (time permitting) on the rest."""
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

    def _call_finisher(self, fn: Callable[..., Marker], inst1: Instance, marker: Marker, time_s: float,
                       extra: Mapping[str, Any] | None = None) -> Marker:
        """Invoke a marker finisher, forwarding optional kwargs only when the callable accepts them."""
        kwargs: dict[str, Any] = {"time_s": float(time_s)}
        try:
            params = inspect.signature(fn).parameters
            has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
            if "custom_piece_angles" in params or has_varkw:
                kwargs["custom_piece_angles"] = self.custom_check
            for k, v in (extra or {}).items():
                if k in params or has_varkw:
                    kwargs[k] = v
        except (TypeError, ValueError):
            if self.custom_check is not None:
                kwargs["custom_piece_angles"] = self.custom_check
        return fn(inst1, marker, self.mode, **kwargs)

    def _reverse_180_polish(self, inst1: Instance, marker: Marker, time_s: float) -> Marker:
        """180-degree strip reversal warm-start (patched spyrrow only): attacks the left wall that forward
        compression leaves anchored. Strictly valid for free_180, bundle_one_way, and one_way (rotated back)."""
        if time_s < 2.5 or self.custom_check is not None:
            return marker
        try:
            if not nesting.engine_info().get("patched"):
                return marker
        except Exception:
            return marker
        L0 = marker.length
        W = float(self.inst.W)
        # Rotate entire strip 180 deg around (L0/2, W/2): Q_new = (L0 - Qx, W - Qy), angle -> (angle + 180) % 360
        rev_pls: list[Placement] = []
        for p in marker.placements:
            pc = self.inst.piece(p.size, p.piece_id)
            rev_pls.append(make_placement(pc, (int(p.angle) + 180) % 360, L0 - p.tx, W - p.ty,
                                          marker_id=0, set_id=p.set_id, locked=p.locked))
        rev_pls = normalize_left(rev_pls)
        # For one_way, all reversed pieces sit at 180 deg; compress in bundle_one_way(k=0) then flip back 180 deg -> 0 deg.
        if self.mode == "one_way":
            run_mode = "bundle_one_way"
            bundle_k = {s: 0 for s in marker.ratio}
        elif self.mode == "bundle_one_way":
            run_mode = "bundle_one_way"
            # Count how many sets of each size sit at 0 deg after reversal
            set_ang: dict[int, tuple[str, int]] = {}
            for p in rev_pls:
                set_ang.setdefault(p.set_id, (p.size, int(p.angle)))
            bundle_k = {s: sum(1 for sz, a in set_ang.values() if sz == s and a == 0) for s in marker.ratio}
        else:
            run_mode = "free_180"
            bundle_k = None
        req = nesting.NestRequest(
            ratio=dict(marker.ratio), mode=run_mode, time_s=float(time_s), seed=self.seed + 777,
            sep_mm=0.0015, workers=min(4, max(1, self.opts.workers)), max_len=self.eff.max_table_len,
            bundle_k=bundle_k, warm_start=rev_pls, expl_frac=0.65,
            spyrrow_kwargs={"poly_simpl_tolerance": 1e-4, "early_termination": False},
        )
        res = nesting.nest_marker(inst1, req)
        cand_pls = res.placements
        if self.mode == "one_way":
            Lr = marker_length(cand_pls)
            cand_pls = normalize_left([
                make_placement(self.inst.piece(p.size, p.piece_id), (int(p.angle) + 180) % 360,
                               Lr - p.tx, W - p.ty, marker_id=marker.marker_id, set_id=p.set_id, locked=p.locked)
                for p in cand_pls
            ])
        else:
            cand_pls = [replace(p, marker_id=marker.marker_id) for p in cand_pls]
        if marker_length(cand_pls) < L0 - 1e-4:
            return Marker(marker.marker_id, dict(marker.ratio), list(marker.spreads), cand_pls,
                          dict(marker.meta, rev180=True))
        return marker

    def _polish_marker(self, key: tuple, marker: Marker, per_marker_s: float, end: float,
                       *, allow_rev180: bool = False) -> tuple[tuple, Marker | None, list[str]]:
        """Monotone finisher pipeline: [rev180 if patched] -> slp_compaction -> lbfgs_finisher -> brief tail_repair."""
        rem_global = end - self.elapsed()
        if rem_global < 0.8 or self.stop.is_set():
            return key, None, []
        budget_m = min(float(per_marker_s), rem_global)
        m_deadline = time.perf_counter() + budget_m
        inst1 = replace(self.inst, order={s: int(c) * marker.plies for s, c in marker.ratio.items()})
        cur = marker
        stages_won: list[str] = []

        def _try_stage(stage_name: str, fn: Callable[..., Marker] | None, t_stage: float,
                       extra: Mapping[str, Any] | None = None) -> bool:
            nonlocal cur
            if fn is None or t_stage <= 0.0 or self.stop.is_set():
                return False
            try:
                cand = self._call_finisher(fn, inst1, cur, t_stage, extra=extra)
            except Exception as exc:  # noqa: BLE001
                self.err(stage_name, exc)
                return False
            if (
                cand is not None
                and cand is not cur
                and cand.length < cur.length - 1e-6
                and self.check_marker(marker.ratio, cand.placements, marker.spreads, marker_id=marker.marker_id)[0]
            ):
                cur = cand
                stages_won.append(stage_name)
                return True
            return False

        # Stage 0 (optional, top marker only, patched spyrrow): 180-deg strip reversal warm-start squeeze
        if allow_rev180:
            left_m = min(m_deadline - time.perf_counter(), end - self.elapsed())
            if left_m >= 5.5 and not self.stop.is_set():
                try:
                    cand_rev = self._reverse_180_polish(inst1, cur, min(5.0, 0.45 * left_m))
                    if (
                        cand_rev is not cur
                        and cand_rev.length < cur.length - 1e-6
                        and self.check_marker(marker.ratio, cand_rev.placements, marker.spreads, marker_id=marker.marker_id)[0]
                    ):
                        cur = cand_rev
                        stages_won.append("reverse_180")
                except Exception as exc:  # noqa: BLE001
                    self.err("reverse_180", exc)

        # Stage 1: HiGHS SLP compaction (MUST keep min_accept_gap > 0 so Shapely distance collision check stays active!)
        slp_fn = getattr(nesting, "compact_marker_slp", None)
        left_m = min(m_deadline - time.perf_counter(), end - self.elapsed())
        if slp_fn is not None and left_m >= 0.3 and not self.stop.is_set():
            t_slp = min(5.5, 0.55 * left_m)
            won_slp = _try_stage(
                "compact_marker_slp",
                slp_fn,
                t_slp,
                extra={"target_gap": 0.005, "min_accept_gap": 0.001},
            )
            if not won_slp:
                # If layout clearance was < 0.001 mm (skipped), retry once at tighter safe gap (0.002, 0.0005)
                last_info = getattr(slp_fn, "last", None) or {}
                if last_info.get("why") == "init_infeasible" or (last_info.get("slp") or {}).get("skip"):
                    left_r = min(m_deadline - time.perf_counter(), end - self.elapsed())
                    if left_r >= 0.5:
                        _try_stage(
                            "compact_marker_slp",
                            slp_fn,
                            min(4.5, 0.50 * left_r),
                            extra={"target_gap": 0.002, "min_accept_gap": 0.0005},
                        )

        # Stage 2: Zero-gap translation-only Homotopy L-BFGS-B (returns immediately if libfast_v2.so is absent)
        left_m = min(m_deadline - time.perf_counter(), end - self.elapsed())
        if left_m >= 0.3 and not self.stop.is_set():
            _try_stage("compact_marker_lbfgs", getattr(nesting, "compact_marker_lbfgs", None), min(5.5, 0.75 * left_m))

        # Stage 3: Brief tail-shortening cavity repair ONLY if time remains (capped <= 1.2s; never runs before SLP)
        left_m = min(m_deadline - time.perf_counter(), end - self.elapsed())
        if left_m >= 0.4 and not self.stop.is_set():
            _try_stage("repair_marker_tail", getattr(nesting, "repair_marker_tail", None), min(1.2, left_m))

        return key, (cur if stages_won else None), stages_won

    def slp_pass(self, best: PlanResult) -> PlanResult | None:
        """Post-search 3-stage compaction of the winning plan's markers (H x L descending, parallel when workers >= 4).

        Runs `repair_marker_tail -> compact_marker_lbfgs -> compact_marker_slp` monotonically per unique marker;
        keeps only strictly shorter improvements that pass the strict checker.
        """
        end = self.budget - 0.5 * self.reserve
        order = sorted(best.solution.markers, key=lambda m: -(m.plies * m.length))
        unique_markers: list[tuple[tuple, Marker]] = []
        seen_keys: set[tuple] = set()
        for m in order:
            k = (ratio_key(m.ratio), tuple(m.spreads))
            if k not in seen_keys:
                seen_keys.add(k)
                unique_markers.append((k, m))

        done: dict[tuple, Marker] = {}
        stages_by_key: dict[tuple, list[str]] = {}
        t_start = time.perf_counter()

        rem = end - self.elapsed()
        if unique_markers and rem >= 1.5 and not self.stop.is_set():
            max_workers = (
                min(len(unique_markers), max(1, self.opts.workers // 2))
                if self.opts.workers >= 4 and len(unique_markers) > 1
                else 1
            )
            if max_workers > 1:
                per_marker_s = max(1.0, min(14.0, rem * max_workers / max(1, len(unique_markers))))
                with ThreadPoolExecutor(max_workers=max_workers) as ex:
                    futs = [
                        ex.submit(self._polish_marker, k, m, per_marker_s, end, allow_rev180=(idx == 0))
                        for idx, (k, m) in enumerate(unique_markers)
                    ]
                    for f in futs:
                        try:
                            k, cand, won = f.result()
                            if cand is not None:
                                done[k] = cand
                                stages_by_key[k] = won
                        except Exception as exc:  # noqa: BLE001
                            self.err("slp_pass_worker", exc)
            else:
                for idx, (k, m) in enumerate(unique_markers):
                    rem_i = end - self.elapsed()
                    if rem_i < 1.0 or self.stop.is_set():
                        break
                    per_marker_s = max(1.0, min(10.0, rem_i / max(1, len(unique_markers) - idx)))
                    _, cand, won = self._polish_marker(k, m, per_marker_s, end, allow_rev180=(idx == 0))
                    if cand is not None:
                        done[k] = cand
                        stages_by_key[k] = won

        new_markers: dict[int, Marker] = {}
        stages_by_marker: dict[int, list[str]] = {}
        for m in order:
            k = (ratio_key(m.ratio), tuple(m.spreads))
            if k not in done:
                continue
            c = done[k]
            new_markers[m.marker_id] = Marker(
                m.marker_id,
                dict(m.ratio),
                list(m.spreads),
                [replace(p, marker_id=m.marker_id) for p in c.placements],
                dict(c.meta, slp=True),
            )
            stages_by_marker[m.marker_id] = list(stages_by_key.get(k, []))

        self.timings["slp_s"] = time.perf_counter() - t_start
        if not new_markers:
            return None
        sol = Solution([new_markers.get(m.marker_id, m) for m in best.solution.markers],
                       meta=dict(best.solution.meta, slp=True))
        pr = self.grade(
            sol,
            best.strategy + "+slp",
            composed=False,
            notes={"slp_markers": sorted(new_markers), "base": best.strategy, "finisher_stages": stages_by_marker},
        )
        if pr.valid and pr.fabric_mm < best.fabric_mm - 1e-6:
            self.emit("slp", gain_mm=round(best.fabric_mm - pr.fabric_mm, 3), markers=sorted(new_markers))
            return pr
        return None

    def finish(self) -> SolveResult:
        t = time.perf_counter()
        results = self.evaluate_all() if self.cands else []
        plans = self.full_check_ranked(results) if results else []
        if not plans:
            fb = self.fallback_plans()
            plans = self.full_check_ranked(fb)
            if not plans:                                  # nothing can satisfy the limits: report the closest
                plans = sorted(fb, key=lambda p: (len(p.check.get("violations", [])), p.fabric_mm))[:1] or fb
                for p in plans:
                    self.full_check(p)
        self.timings["check_s"] = time.perf_counter() - t
        if plans and plans[0].valid and self.opts.slp and not self.stop.is_set() and not self.fallback_used and self.left() > 0.5 * self.reserve + 1.5:
            try:
                better = self.slp_pass(plans[0])
            except Exception as exc:  # noqa: BLE001
                self.err("slp_pass", exc)
                better = None
            if better is not None:
                plans = self.pick([better] + plans)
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
        if self.profile == "max" and plans[0].valid:
            self.limits_from(plans[0])
        try:
            info = dict(nesting.engine_info())
        except Exception as exc:  # noqa: BLE001
            info = {"error": f"{type(exc).__name__}: {exc}"}
        engine = dict(info)
        if self.trace:
            engine["trace"] = self.trace
        engine.update({
            "pipeline": "finals_core.pipeline", "profile": self.profile, "budget_s": self.budget, "seed": self.seed,
            "workers": self.opts.workers, "parallel_nests": self.opts.parallel, "sep_mm": self.opts.sep_mm,
            "strategies": list(self.strategies), "feedback": self.opts.feedback, "slp": self.opts.slp,
            "bundle_split": self.opts.bundle_split, "fallback_used": self.fallback_used, "n_nests": self.n_nests,
            "limit_reasons": dict(self.reasons), "limits": self.limit_report(),
            "layouts": {ratio_str(dict(k)): {"length_mm": round(v, 3), "engine": self.layouts[k].engine,
                                              "valid": self.colchk[k][0],
                                              "source": (self.layouts[k].meta or {}).get("pipeline_source", "engine")}
                        for k, v in self.length.items()},
            "rejected_plans": self.rejected[:30], "errors": self.errors[:30]})
        tr = build_transparency(engine=info, profile=self.profile, strategies=list(self.strategies))
        self.emit("done", valid=plans[0].valid, efficiency_pct=plans[0].efficiency_pct, plans=len(plans))
        return SolveResult(plans[0], plans, self.proposed, self.eff, dict(self.timings), tr, engine)


def solve_order(instance: Instance, mode: str, limits: Limits | None = None, *, profile: str = "demo_fast",
                seed: int = 0, custom_piece_angles: dict[str, int] | None = None, time_budget_s: float | None = None,
                progress: Callable[[dict[str, Any]], None] | None = None,
                options: dict[str, Any] | None = None, stop: threading.Event | None = None,
                start: Sequence[Any] = ()) -> SolveResult:
    """Full cutting plan for one order. Always returns a strictly valid best plan (fallback when needed).

    `options` (ablation / benchmark knobs, all optional): sep_mm (float, default 0.02), workers (int, default
    os.cpu_count()), strategies (list of cop.STRATEGY_NAMES), feedback (bool, default True: re-MILP with real
    lengths), bundle_split ("balanced" | "phase", default "phase"), slp (bool, default True: SLP finisher),
    single_size_only (bool), max_sets_cap (int), log_path (str: JSONL events). Extra knobs: parallel (nests run side
    by side, default min(3, workers // 4)), floor_s (minimum nest seconds per column), feedback_rounds (default 2),
    full_check_all (bool, default True).

    `start` (profile "max"): layouts of this very instance to begin with, as returned by `choose_theta`.
    `stop` (profile "max"): set it from another thread to end the search now; the plans found so far are returned.

    `progress(event)` receives dicts {"event": name, "t": seconds, ...}: start, limits, plans, nest_batch,
    nest_start, nest_done, column_invalid, feedback, fallback, slp, error, done.

    The returned plans are sorted best first (least fabric; equal fabric goes to fewer spreads). If the user
    limits cannot be met by any layout (e.g. max_table_len shorter than one set) the least-bad plan comes back with
    valid=False and the violations in `check`: callers must look at `best.valid`.
    """
    run = _Run(instance, mode, limits, profile=profile, seed=seed, custom_piece_angles=custom_piece_angles,
               time_budget_s=time_budget_s, progress=progress, options=options, stop=stop)
    run.start = list(start)
    try:
        try:
            if profile == "max":
                run.search()
            else:
                run.build()
                run.nest_initial()
                run.feedback()
        except Exception as exc:  # noqa: BLE001 - whatever broke, finish() still produces a valid plan
            run.err("optimisation", exc)
            if run.surrogate is None:
                run.surrogate = cop.Surrogate(instance, mode)
            if run.cache is None:
                run.cache = nesting.NestCache()
            if not hasattr(run, "strategies"):
                run.strategies = []
        return run.finish()
    finally:
        run.close()


THETA_CHOICES = (0.0, 90.0)          # in 60 measured runs every angle chosen lay within 5 degrees of one of these
THETA_NESTS = 2                     # seeds per angle
THETA_SHARE = 0.15                  # at most this part of the time is spent on the angle
THETA_MIN_GAIN = 0.01               # 90 degrees has to be this much shorter: two seeds alone differ by about 1 %


def choose_theta(instance: Instance, mode: str, limits: Limits | None = None, *, time_s: float = 36.0, seed: int = 0,
                 custom_piece_angles: dict[str, int] | None = None, workers: int | None = None) -> tuple[float, list[Any]]:
    """The base angle proposed for this order and the layouts already made at it.

    The same few sets are nested at each angle of THETA_CHOICES. Pass the layouts on as `solve_order(start=...)`: the
    search then starts from them, so choosing the angle costs only the nests of the angle that lost. An angle at which
    a piece is taller than the fabric is skipped."""
    run = _Run(instance, mode, limits, profile="max", seed=seed, custom_piece_angles=custom_piece_angles,
               time_budget_s=time_s, progress=None, options={"workers": workers})
    search = Search(run, time_s)
    key = search.proportional(min(4, search.max_sets))
    turned = {a: rotate_instance(instance, a) for a in THETA_CHOICES}
    usable = [a for a, inst in turned.items()
              if all(p.bbox[3] - p.bbox[1] <= inst.W for s in inst.sizes() for p in inst.pieces_of(s))]
    if len(usable) < 2:
        return (usable or [0.0])[0], []
    jobs = [(a, n) for n in range(THETA_NESTS) for a in usable]
    rounds = math.ceil(len(jobs) / search.slots)
    seconds = max(1.0, math.floor(min(time_s / rounds, search.nest_seconds(key) / search.scale)))

    def nest(job: tuple[float, int]) -> tuple[float, Any]:
        angle, n = job
        try:
            return angle, search.nest(turned[angle], key, seconds, seed * 1000 + 900 + n)
        except Exception as exc:  # noqa: BLE001 - an angle without a layout simply cannot win
            run.err(f"angle {angle}", exc)
            return angle, None

    with ThreadPoolExecutor(max_workers=search.slots) as pool:
        made = [(a, r) for a, r in pool.map(nest, jobs) if r is not None]
    shortest = {a: min((r.length for b, r in made if b == a), default=math.inf) for a in usable}
    theta = min(usable, key=lambda a: shortest[a] * (1.0 + THETA_MIN_GAIN * (a != usable[0]))) if made else usable[0]
    return theta, [r for a, r in made if a == theta]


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
        best = Search(run, run.elapsed() + float(time_s)).focus(key).best
        run._store(key, ratio, best if best is not None else run._shelf(ratio, "engine gave no layout"))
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
        "metrics": best.metrics, "best_strategy": best.strategy, "best_check": best.check,
        "plans": [p.summary() for p in res.plans],
        "limits": res.engine.get("limits", {}),
        "proposed_limits": res.proposed_limits.to_dict(), "effective_limits": res.effective_limits.to_dict(),
        "timings": {k: round(v, 3) for k, v in res.timings.items()},
        "transparency": res.transparency,
        "engine": {k: v for k, v in res.engine.items() if k not in ("limits",)},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m finals_core.pipeline", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="order JSON (W, order, pieces)")
    ap.add_argument("--mode", default="free_180", choices=MODES)
    ap.add_argument("--profile", default="demo_fast", choices=sorted(PROFILES))
    ap.add_argument("--out", default="OUT.json", help="statement output (2 root keys)")
    ap.add_argument("--report", default="REPORT.json", help="KPIs, plans, limits, timings, transparency")
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time-budget", type=float, default=None, help="seconds (overrides the profile)")
    ap.add_argument("--theta", default="0",
                    help="base angle in degrees for the whole order, or auto to let the program propose it (15 %% of the time)")
    ap.add_argument("--custom-angles", default=None, help="JSON text or file: piece_id or size:piece_id -> 0|180")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--sep-mm", type=float, default=None)
    ap.add_argument("--strategies", nargs="+", default=None)
    ap.add_argument("--no-feedback", action="store_true")
    ap.add_argument("--no-slp", action="store_true")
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
    if a.bundle_split:
        options["bundle_split"] = a.bundle_split
    if a.log:
        options["log_path"] = a.log
    limits, custom = Limits(a.max_plies, a.max_sets, a.max_table_len), _load_custom_angles(a.custom_angles)
    budget = a.time_budget or float(PROFILES[a.profile]["time_budget_s"])
    if a.theta == "auto":
        share = THETA_SHARE * budget
        t = time.perf_counter()
        theta, start = choose_theta(inst, a.mode, limits, time_s=share, seed=a.seed, custom_piece_angles=custom, workers=a.workers)
        budget -= time.perf_counter() - t
    else:
        theta, start = float(a.theta), []
    inst = rotate_instance(inst, theta)
    res = solve_order(inst, a.mode, limits, profile=a.profile, seed=a.seed, custom_piece_angles=custom,
                      time_budget_s=budget, options=options, start=start)
    write_json(a.out, res.best.solution.to_output_json())
    write_json(a.report, {**build_report(inst, a.mode, res, profile=a.profile, seed=a.seed), "theta": theta}, indent=1)
    m = res.best.metrics
    print(f"{inst.name} {a.mode}: valid={res.best.valid} eta={res.best.efficiency_pct:.3f}% "
          f"fabric={m.get('total_fabric_m')} m markers={m.get('n_markers')} spreads={m.get('n_spreads')} "
          f"plans={len(res.plans)} time={res.timings.get('total_s', 0):.1f}s best={res.best.strategy}")
    return 0 if res.best.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
