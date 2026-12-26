"""Benchmark sweep and ablations (owner: SA-6).

Sweep (Gate 1 data; default 11 datasets x 3 modes):

    python -m finals_core.benchmark --profile demo_fast --modes one_way bundle_one_way free_180 \
        [--cases 228 9968 ...] [--jobs 2] [--ablation sep005|bundle_phase|single_size|no_feedback|stress|all] \
        [--tag T] [--out finals_core/results/bench_<tag>.json]

Report (Gate 2): rewrite the generated part of finals_core/REPORT_BENCH.md from result files:

    python -m finals_core.benchmark report --inputs finals_core/results/bench_*.json [--out finals_core/REPORT_BENCH.md]

V1 vs V2 (round 2): compare two result files (delta = new - base, W/T/L with tie |dF| <= 10 mm, fabric saved,
worst regression, time per phase, invalid counts, valid plans, freer-mode-lower table, focus cases), or add the same
section to the report:

    python -m finals_core.benchmark compare --base A.json --new B.json [--label-base V1 --label-new V2]
        [--out compare.json] [--md compare.md]
    python -m finals_core.benchmark report --inputs ... --compare-base A.json --compare-new B.json

Every row also records the pipeline status (OK / INFEASIBLE / UNKNOWN: report "status", else exit code 0 / 2 / 3,
else UNKNOWN), the valid-plan count and the REPORT.json timings. Exit 2 / 3 without an OUT.json is an invalid row
whose violation text names the status.

Every case runs in its own subprocess (isolation + hard timeout = budget + margin):

    python -m finals_core.pipeline INPUT --mode M --profile P --out OUT --report REPORT
        [--max-plies N] [--max-sets N] [--max-table-len MM] [--seed S] [--time-budget S] [--options JSON]

`--options JSON` is the pipeline contract for ablations (it maps to solve_order(options=...)); the same JSON is
also exported as env FINALS_OPTIONS. REPORT.json is read tolerantly: best strategy ("best_strategy" or
"best.strategy"), plans ("plans" list), "proposed_limits", "effective_limits" and a processing time
("timings.total_s" | "timings.total" | "processing_time_s"; the wall time is the fallback).

`--solver module:function` replaces the pipeline subprocess (tests): the function is
`fn(instance, mode, limits, profile, seed, options) -> (output_doc, report_dict)` and runs in a subprocess too
(`python -m finals_core.benchmark _run_solver ...`), so the timeout and crash handling are the same.

Grading never trusts the solver: OUT is re-checked with finals_core.checker.check_solution strict (the user limits,
plus the limits the report says were effective) and official (0.01 mm tolerance). A timeout, a crash, a missing or
unreadable output all count as invalid. eta_all (statement 7) = sum order areas / sum (W * fabric) over the valid
rows; the invalid rows are counted next to it, never hidden.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
import glob
import importlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Iterable, Mapping, Sequence

from .checker import check_solution
from .schema import MODES, Instance, Limits, dataset_files, load_instance, read_json, write_json

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = Path(__file__).resolve().parent / "results"
REPORT_MD = Path(__file__).resolve().parent / "REPORT_BENCH.md"
DEFAULT_MARGIN_S = 60.0
DEFAULT_MIN_FREE_RAM_GB = 3.0
FALLBACK_BUDGETS = {"demo_fast": 20.0, "deep": 90.0, "finals_180": 180.0, "finals_300": 300.0}
THREAD_ENV = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}

# Ablation presets: `options` go to solve_order(options=...), `limits` are user limits, `modes` is the default mode
# list for the preset when --modes is not given. "base" = the plain run every ablation is compared with.
PRESETS: dict[str, dict[str, Any]] = {
    "base": {"options": {}, "limits": {}},
    "sep005": {"options": {"sep_mm": 0.005}, "limits": {}},
    "bundle_balanced": {"options": {"bundle_split": "balanced"}, "limits": {}, "modes": ["bundle_one_way"]},
    "bundle_phase": {"options": {"bundle_split": "phase"}, "limits": {}, "modes": ["bundle_one_way"]},
    "single_size": {"options": {"single_size_only": True}, "limits": {}},
    "no_feedback": {"options": {"feedback": False}, "limits": {}},
    "no_slp": {"options": {"slp": False}, "limits": {}},
    "stress": {"options": {}, "limits": {"max_plies": 50, "max_sets": 6, "max_table_len": 8000.0}},
}
ABLATIONS = [p for p in PRESETS if p != "base"]


# ----------------------------------------------------------------------------------------------------------------
# machine guard
# ----------------------------------------------------------------------------------------------------------------

def free_ram_gb() -> float:
    """Free physical RAM in GB (psutil, else the OS call; +inf when unknown so the guard never blocks blindly)."""
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:  # noqa: BLE001
        pass
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("tp", ctypes.c_ulonglong),
                            ("ap", ctypes.c_ulonglong), ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong),
                            ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("ae", ctypes.c_ulonglong)]

            ms = MS()
            ms.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
            return ms.ap / 2 ** 30
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 2 ** 20
    except Exception:  # noqa: BLE001
        pass
    return float("inf")


class Guard:
    """Launch gate for parallel jobs. The first job always starts; a further one starts only while fewer than `jobs`
    run and free RAM > min_free_gb. After a start no other job starts for `settle_s` (a fresh solver has not
    allocated its memory yet, so the free-RAM reading would still be too optimistic)."""

    def __init__(self, jobs: int, min_free_gb: float = DEFAULT_MIN_FREE_RAM_GB, settle_s: float = 3.0,
                 poll_s: float = 1.0, free_fn: Callable[[], float] | None = None):
        cap = max(1, (os.cpu_count() or 2) - 1)
        self.jobs = max(1, min(int(jobs), cap))
        self.min_free_gb = float(min_free_gb)
        self.settle_s = float(settle_s)
        self.poll_s = float(poll_s)
        self.free_fn = free_fn or free_ram_gb
        self.running = 0
        self.max_running = 0
        self.waits = 0
        self._last = 0.0
        self._cv = threading.Condition()

    def acquire(self) -> None:
        with self._cv:
            while True:
                if self.running == 0:
                    break
                if (self.running < self.jobs and time.monotonic() - self._last >= self.settle_s
                        and self.free_fn() > self.min_free_gb):
                    break
                self.waits += 1
                self._cv.wait(self.poll_s)
            self.running += 1
            self.max_running = max(self.max_running, self.running)
            self._last = time.monotonic()

    def release(self) -> None:
        with self._cv:
            self.running -= 1
            self._cv.notify_all()


# ----------------------------------------------------------------------------------------------------------------
# one case
# ----------------------------------------------------------------------------------------------------------------

def profile_budget_s(profile: str) -> float:
    try:
        from .pipeline import PROFILES
        return float(PROFILES[profile]["time_budget_s"])
    except Exception:  # noqa: BLE001
        return FALLBACK_BUDGETS.get(profile, 90.0)


def _limit_args(limits: Limits) -> list[str]:
    out: list[str] = []
    if limits.max_plies is not None:
        out += ["--max-plies", str(int(limits.max_plies))]
    if limits.max_sets is not None:
        out += ["--max-sets", str(int(limits.max_sets))]
    if limits.max_table_len is not None:
        out += ["--max-table-len", repr(float(limits.max_table_len))]
    return out


def build_command(input_path: str | Path, mode: str, profile: str, out: str | Path, report: str | Path,
                  limits: Limits, seed: int, options: Mapping[str, Any], *, solver: str | None = None,
                  time_budget_s: float | None = None, python: str | None = None) -> list[str]:
    """The subprocess command line: the real pipeline CLI, or the _run_solver stand-in for --solver."""
    py = python or sys.executable
    if solver:
        cmd = [py, "-m", "finals_core.benchmark", "_run_solver", "--solver", solver]
    else:
        cmd = [py, "-m", "finals_core.pipeline"]
    cmd += [str(input_path), "--mode", mode, "--profile", profile, "--out", str(out), "--report", str(report)]
    cmd += _limit_args(limits)
    cmd += ["--seed", str(int(seed))]
    if time_budget_s is not None:
        cmd += ["--time-budget", repr(float(time_budget_s))]
    if options:
        cmd += ["--options", json.dumps(dict(options), sort_keys=True)]
    return cmd


def _kill_tree(proc: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
        else:
            import signal
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:  # noqa: BLE001
        pass
    try:
        proc.kill()
    except Exception:  # noqa: BLE001
        pass


def run_subprocess(cmd: Sequence[str], timeout_s: float, log_path: Path, env: Mapping[str, str]) -> dict[str, Any]:
    """Run cmd with a hard timeout (the whole process tree is killed). Returns returncode / timeout / wall_s."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    kw: dict[str, Any] = {}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    timed_out = False
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(list(cmd), cwd=str(REPO_ROOT), env=dict(env), stdout=log, stderr=subprocess.STDOUT, **kw)
        try:
            proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
    return {"returncode": proc.returncode, "timeout": timed_out, "wall_s": time.perf_counter() - t0}


def _tail(path: Path, n: int = 400) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[-n:].strip()
    except OSError:
        return ""


def _num(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def read_report_fields(report: Mapping[str, Any] | None) -> dict[str, Any]:
    """Tolerant reader of the pipeline's REPORT.json (see the module docstring)."""
    r = report if isinstance(report, Mapping) else {}
    best = r.get("best") if isinstance(r.get("best"), Mapping) else {}
    strategy = r.get("best_strategy") or best.get("strategy")
    plans = r.get("plans")
    timings = r.get("timings") if isinstance(r.get("timings"), Mapping) else {}
    proc = None
    for v in (timings.get("total_s"), timings.get("total"), r.get("processing_time_s")):
        proc = _num(v)
        if proc is not None:
            break
    lim = r.get("limits") if isinstance(r.get("limits"), Mapping) else {}
    proposed = r.get("proposed_limits") or lim.get("proposed")
    effective = r.get("effective_limits") or lim.get("effective")
    eng = r.get("engine") if isinstance(r.get("engine"), Mapping) else {}
    status = r.get("status") or eng.get("status")
    reason = r.get("status_reason") or eng.get("status_reason")
    n_valid = (sum(1 for p in plans if isinstance(p, Mapping) and p.get("valid")) if isinstance(plans, list)
               else None)
    tim = {str(k): round(v, 3) for k, x in timings.items() if (v := _num(x)) is not None}
    return {"best_strategy": strategy, "n_plans": len(plans) if isinstance(plans, list) else None,
            "n_valid_plans": n_valid, "timings": tim or None,
            "status": str(status).upper() if status else None, "status_reason": str(reason)[:200] if reason else None,
            "processing_s": proc, "proposed_limits": proposed if isinstance(proposed, Mapping) else None,
            "effective_limits": effective if isinstance(effective, Mapping) else None}


STATUSES = ("OK", "INFEASIBLE", "UNKNOWN")
EXIT_STATUS = {0: "OK", 2: "INFEASIBLE", 3: "UNKNOWN"}      # pipeline CLI contract (docs/CLAUDE_FINALS_R2.md)


def pipeline_status(fields: Mapping[str, Any], returncode: int | None, timed_out: bool, valid: bool) -> str:
    """OK / INFEASIBLE / UNKNOWN: the report's own status wins, then the exit code (0 OK, 2 INFEASIBLE, 3 UNKNOWN);
    a timeout, a crash or any other exit is UNKNOWN. An invalid output is never OK."""
    st = fields.get("status")
    if st not in STATUSES:
        st = None if timed_out else EXIT_STATUS.get(returncode if returncode is not None else -1)
    if st is None:
        return "OK" if valid else "UNKNOWN"
    return "UNKNOWN" if st == "OK" and not valid else st


def grade(instance: Instance, out_path: Path, mode: str, user_limits: Limits,
          effective_limits: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Independent re-check of an output file: strict (user limits, + the report's effective limits) and official."""
    res: dict[str, Any] = {"valid": False, "strict_ok": False, "official_ok": False, "violations": [],
                           "n_violations": 0, "metrics": {}}
    try:
        doc = read_json(out_path)
    except Exception as exc:  # noqa: BLE001
        res["violations"] = [f"unreadable_output: {type(exc).__name__}: {str(exc)[:120]}"]
        res["n_violations"] = 1
        return res
    try:
        strict = check_solution(instance, doc, mode, user_limits, strict=True)
        official = check_solution(instance, doc, mode, user_limits, strict=False)
        viol = [f"{v.code}: {v.message}" for v in strict.violations]
        eff_ok = True
        if effective_limits:
            merged = user_limits.merged(Limits.from_dict(effective_limits))
            if merged != user_limits:
                eff = check_solution(instance, doc, mode, merged, strict=True)
                eff_ok = eff.ok
                viol += [f"effective_limits {v.code}: {v.message}" for v in eff.violations
                         if f"{v.code}: {v.message}" not in viol]
    except Exception as exc:  # noqa: BLE001
        res["violations"] = [f"grader_error: {type(exc).__name__}: {str(exc)[:160]}"]
        res["n_violations"] = 1
        return res
    res.update({"valid": bool(strict.ok and official.ok and eff_ok), "strict_ok": bool(strict.ok),
                "official_ok": bool(official.ok), "violations": viol, "n_violations": len(viol),
                "metrics": strict.metrics})
    return res


def _marker_stats(metrics: Mapping[str, Any]) -> list[dict[str, Any]]:
    out = []
    for m in metrics.get("markers", []) or []:
        ratio = "-".join(f"{s}{c}" for s, c in m.get("ratio", {}).items())
        out.append({"marker_id": m.get("marker_id"), "ratio": ratio, "efficiency_pct": m.get("efficiency_pct"),
                    "length_m": m.get("length_m"), "plies": m.get("plies"), "fabric_m": m.get("fabric_m")})
    return out


def run_case(case_path: str | Path, mode: str, *, profile: str = "demo_fast", preset: str = "base",
             limits: Limits | None = None, options: Mapping[str, Any] | None = None, seed: int = 0,
             solver: str | None = None, time_budget_s: float | None = None, margin_s: float = DEFAULT_MARGIN_S,
             timeout_s: float | None = None, workdir: str | Path | None = None,
             python: str | None = None) -> dict[str, Any]:
    """Run one (case, mode) in a subprocess and grade the output. Never raises for a solver failure."""
    case_path = Path(case_path)
    limits = limits or Limits()
    options = dict(options or {})
    instance = load_instance(case_path)
    work = Path(workdir) if workdir else RESULTS_DIR / "work" / "adhoc"
    work.mkdir(parents=True, exist_ok=True)
    stem = f"{case_path.stem}__{mode}"
    out, rep, log = work / f"{stem}.out.json", work / f"{stem}.report.json", work / f"{stem}.log"
    for p in (out, rep):
        p.unlink(missing_ok=True)
    budget = time_budget_s if time_budget_s is not None else profile_budget_s(profile)
    timeout = timeout_s if timeout_s is not None else budget + margin_s
    env = dict(os.environ)
    env.update(THREAD_ENV)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    if options:
        env["FINALS_OPTIONS"] = json.dumps(options, sort_keys=True)
    cmd = build_command(case_path, mode, profile, out, rep, limits, seed, options, solver=solver,
                        time_budget_s=time_budget_s, python=python)
    run = run_subprocess(cmd, timeout, log, env)
    raw = None
    if rep.exists():
        try:
            raw = read_json(rep)
        except Exception:  # noqa: BLE001
            raw = None
    fields = read_report_fields(raw)
    row: dict[str, Any] = {
        "case": case_path.stem, "mode": mode, "profile": profile, "preset": preset, "seed": seed,
        "W": instance.W, "order_area_mm2": instance.order_area, "wall_s": round(run["wall_s"], 3),
        "timeout": bool(run["timeout"]), "returncode": run["returncode"], "timeout_s": round(timeout, 1),
        "best_strategy": fields["best_strategy"], "n_plans": fields["n_plans"],
        "proposed_limits": fields["proposed_limits"], "effective_limits": fields["effective_limits"],
        "out": str(out), "report": str(rep) if rep.exists() else None, "log": str(log),
    }
    if run["timeout"]:
        g = {"valid": False, "strict_ok": False, "official_ok": False, "metrics": {}, "n_violations": 1,
             "violations": [f"timeout: killed after {timeout:.0f} s (budget {budget:.0f} s + margin)"]}
    elif not out.exists():
        # exit 2 / 3 = the pipeline wrote no OUT.json on purpose (INFEASIBLE / UNKNOWN): invalid, status shown
        st0 = pipeline_status(fields, run["returncode"], False, False)
        why = f"no_output: exit code {run['returncode']}, status {st0}"
        if fields.get("status_reason"):
            why += f" ({fields['status_reason']})"
        tail = _tail(log)
        g = {"valid": False, "strict_ok": False, "official_ok": False, "metrics": {}, "n_violations": 1,
             "violations": [why + (f"; log tail: {tail[-200:]}" if tail else "")]}
    else:
        g = grade(instance, out, mode, limits, fields["effective_limits"])
        if run["returncode"] not in (0, None) and g["valid"]:
            g["violations"].append(f"note: pipeline exit code {run['returncode']} (output is valid)")
    m = g["metrics"]
    proc = fields["processing_s"] if fields["processing_s"] is not None else run["wall_s"]
    row.update({
        "valid": g["valid"], "strict_ok": g["strict_ok"], "official_ok": g["official_ok"],
        "n_violations": g["n_violations"], "violations": g["violations"][:3],
        "n_markers": m.get("n_markers"), "n_spreads": m.get("n_spreads"),
        "fabric_m": m.get("total_fabric_m"), "eta_pct": m.get("order_efficiency_pct"),
        "fabric_area_mm2": m.get("fabric_area_mm2"), "waste_m": m.get("waste_m"),
        "processing_s": round(float(proc), 3), "markers": _marker_stats(m),
        "status": pipeline_status(fields, run["returncode"], bool(run["timeout"]), bool(g["valid"])),
        "status_reason": fields["status_reason"], "n_valid_plans": fields["n_valid_plans"],
        "timings": fields["timings"],
    })
    if not g["valid"]:
        row["log_tail"] = _tail(log, 300)
    return row


# ----------------------------------------------------------------------------------------------------------------
# aggregates and comparison
# ----------------------------------------------------------------------------------------------------------------

def _agg(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    valid = [r for r in rows if r.get("valid") and r.get("fabric_area_mm2")]
    order = sum(r["order_area_mm2"] for r in valid)
    fabric = sum(r["fabric_area_mm2"] for r in valid)
    etas = [(r["eta_pct"], r["case"], r["mode"]) for r in valid if r.get("eta_pct") is not None]
    low = min(etas) if etas else None
    return {
        "n": len(rows), "n_valid": len(valid), "n_invalid": len(rows) - len(valid),
        "n_timeout": sum(1 for r in rows if r.get("timeout")),
        "n_infeasible": sum(1 for r in rows if r.get("status") == "INFEASIBLE"),
        "n_unknown": sum(1 for r in rows if r.get("status") == "UNKNOWN"),
        "eta_all_pct": round(100.0 * order / fabric, 4) if fabric > 0 else None,
        "mean_eta_pct": round(sum(e[0] for e in etas) / len(etas), 4) if etas else None,
        "min_eta_pct": low[0] if low else None, "min_eta_at": f"{low[1]}/{low[2]}" if low else None,
        "total_fabric_m": round(sum(r["fabric_m"] for r in valid), 3),
        "total_processing_s": round(sum(r.get("processing_s") or 0.0 for r in rows), 2),
        "total_wall_s": round(sum(r.get("wall_s") or 0.0 for r in rows), 2),
        "max_processing_s": round(max((r.get("processing_s") or 0.0 for r in rows), default=0.0), 2),
    }


def aggregate(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregates per mode and overall (eta_all = sum order areas / sum W*F over the valid rows)."""
    modes = sorted({r["mode"] for r in rows}, key=lambda m: MODES.index(m) if m in MODES else 99)
    return {"overall": _agg(rows), "by_mode": {m: _agg([r for r in rows if r["mode"] == m]) for m in modes}}


def _key(r: Mapping[str, Any]) -> tuple[str, str]:
    return r["case"], r["mode"]


def compare(base: Mapping[str, Any], other: Mapping[str, Any]) -> dict[str, Any]:
    """`other` against `base` on the (case, mode) keys both ran validly: eta_all, fabric and time deltas."""
    b = {_key(r): r for r in base["rows"]}
    o = {_key(r): r for r in other["rows"]}
    shared = sorted(k for k in b if k in o and b[k].get("valid") and o[k].get("valid"))
    rows = []
    for k in shared:
        rb, ro = b[k], o[k]
        rows.append({"case": k[0], "mode": k[1], "eta_base": rb["eta_pct"], "eta_other": ro["eta_pct"],
                     "d_eta_pp": round(ro["eta_pct"] - rb["eta_pct"], 4),
                     "d_fabric_m": round(ro["fabric_m"] - rb["fabric_m"], 3),
                     "d_processing_s": round((ro.get("processing_s") or 0) - (rb.get("processing_s") or 0), 2)})

    def eta_all(side: Mapping[tuple[str, str], Mapping[str, Any]]) -> float | None:
        f = sum(side[k]["fabric_area_mm2"] for k in shared)
        return round(100.0 * sum(side[k]["order_area_mm2"] for k in shared) / f, 4) if f > 0 else None

    ea_b, ea_o = eta_all(b), eta_all(o)
    return {
        "base_preset": base["meta"].get("preset"), "other_preset": other["meta"].get("preset"),
        "n_shared": len(shared), "eta_all_base_pct": ea_b, "eta_all_other_pct": ea_o,
        "d_eta_all_pp": round(ea_o - ea_b, 4) if ea_b is not None and ea_o is not None else None,
        "d_fabric_m": round(sum(r["d_fabric_m"] for r in rows), 3),
        "d_processing_s": round(sum(r["d_processing_s"] for r in rows), 2),
        "invalid_base": sum(1 for r in base["rows"] if not r.get("valid")),
        "invalid_other": sum(1 for r in other["rows"] if not r.get("valid")),
        "rows": rows,
    }


# ----------------------------------------------------------------------------------------------------------------
# sweep
# ----------------------------------------------------------------------------------------------------------------

def resolve_cases(names: Sequence[str] | None) -> list[Path]:
    """Stems of finals_data files, or paths; default = all 11 files."""
    files = dataset_files()
    if not names:
        return files
    by_stem = {p.stem: p for p in files}
    out = []
    for n in names:
        if n in by_stem:
            out.append(by_stem[n])
        elif Path(n).exists():
            out.append(Path(n))
        elif (Path(n).with_suffix(".json")).exists():
            out.append(Path(n).with_suffix(".json"))
        else:
            raise SystemExit(f"unknown case {n!r}; known: {', '.join(sorted(by_stem))}")
    return out


def _git_sha() -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(REPO_ROOT), capture_output=True,
                           text=True, timeout=20)
        return r.stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def run_sweep(cases: Sequence[str | Path], modes: Sequence[str], *, profile: str = "demo_fast", preset: str = "base",
              tag: str | None = None, jobs: int = 1, limits: Limits | None = None,
              options: Mapping[str, Any] | None = None, seed: int = 0, solver: str | None = None,
              time_budget_s: float | None = None, margin_s: float = DEFAULT_MARGIN_S, timeout_s: float | None = None,
              out_path: str | Path | None = None, workdir: str | Path | None = None, resume: bool = False,
              min_free_ram_gb: float = DEFAULT_MIN_FREE_RAM_GB, settle_s: float = 3.0,
              free_fn: Callable[[], float] | None = None, python: str | None = None,
              log: Callable[[str], None] | None = print) -> dict[str, Any]:
    """Run every (case, mode) of one preset. The result file is rewritten after each row (a crash keeps the rest)."""
    spec = PRESETS.get(preset, {"options": {}, "limits": {}})
    opts = {**spec.get("options", {}), **dict(options or {})}
    lim = limits or Limits()
    lim = lim.merged(Limits.from_dict(spec.get("limits")))
    tag = tag or profile
    paths = [Path(c) for c in cases]
    out_path = Path(out_path) if out_path else RESULTS_DIR / f"bench_{tag}.json"
    work = Path(workdir) if workdir else out_path.parent / "work" / out_path.stem
    meta = {"tag": tag, "profile": profile, "preset": preset, "modes": list(modes),
            "cases": [p.stem for p in paths], "options": opts, "limits": lim.to_dict(), "seed": seed,
            "solver": solver or "finals_core.pipeline", "jobs": jobs, "git_sha": _git_sha(),
            "python": platform.python_version(), "cpu_count": os.cpu_count(),
            "started": time.strftime("%Y-%m-%d %H:%M:%S"), "complete": False,
            "time_budget_s": time_budget_s if time_budget_s is not None else profile_budget_s(profile),
            "margin_s": margin_s, "free_ram_gb_at_start": round(free_ram_gb(), 2)}
    done: dict[tuple[str, str], dict[str, Any]] = {}
    if resume and out_path.exists():
        try:
            for r in read_json(out_path).get("rows", []):
                done[_key(r)] = r
        except Exception:  # noqa: BLE001
            done = {}
    rows: list[dict[str, Any]] = list(done.values())
    lock = threading.Lock()
    guard = Guard(jobs, min_free_ram_gb, settle_s, free_fn=free_fn)
    t_start = time.perf_counter()

    def snapshot(final: bool = False) -> dict[str, Any]:
        srt = sorted(rows, key=lambda r: (r["case"], MODES.index(r["mode"]) if r["mode"] in MODES else 99))
        res = {"meta": {**meta, "complete": final, "sweep_wall_s": round(time.perf_counter() - t_start, 1),
                        "max_parallel": guard.max_running},
               "rows": srt, "aggregates": aggregate(srt)}
        write_json(out_path, res, indent=1)
        return res

    def job(case: Path, mode: str) -> None:
        guard.acquire()
        try:
            row = run_case(case, mode, profile=profile, preset=preset, limits=lim, options=opts, seed=seed,
                           solver=solver, time_budget_s=time_budget_s, margin_s=margin_s, timeout_s=timeout_s,
                           workdir=work, python=python)
        except Exception as exc:  # noqa: BLE001 - one bad case must not stop the sweep
            row = {"case": case.stem, "mode": mode, "profile": profile, "preset": preset, "valid": False,
                   "timeout": False, "status": "UNKNOWN",
                   "violations": [f"harness_error: {type(exc).__name__}: {str(exc)[:200]}"],
                   "n_violations": 1, "order_area_mm2": 0.0, "processing_s": 0.0, "wall_s": 0.0}
        finally:
            guard.release()
        with lock:
            rows.append(row)
            snapshot()
            if log:
                log(f"[{preset}] {row['case']:<24}{row['mode']:<15}"
                    f"{'OK ' if row['valid'] else 'BAD'} {row.get('status') or '-'} eta={row.get('eta_pct')} fabric_m={row.get('fabric_m')} "
                    f"t={row.get('processing_s')}s {row['violations'][:1] if not row['valid'] else ''}")

    todo = [(c, m) for c in paths for m in modes if (c.stem, m) not in done]
    snapshot()
    with ThreadPoolExecutor(max_workers=guard.jobs) as ex:
        for f in [ex.submit(job, c, m) for c, m in todo]:
            f.result()
    res = snapshot(final=True)
    md_path = out_path.with_suffix(".md")
    md_path.write_text(render_sweep_markdown(res), encoding="utf-8")
    return res


# ----------------------------------------------------------------------------------------------------------------
# markdown
# ----------------------------------------------------------------------------------------------------------------

def md_table(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> str:
    def cell(v: Any) -> str:
        if v is None:
            return "-"
        if isinstance(v, float):
            return f"{v:.2f}"
        return str(v).replace("|", "/").replace("\n", " ")

    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(lines)


def _lim_str(d: Mapping[str, Any] | None) -> str:
    if not d:
        return "-"
    return " / ".join(f"{k.replace('max_', '')}={d[k]}" for k in ("max_plies", "max_sets", "max_table_len")
                      if d.get(k) is not None) or "-"


def rows_table(rows: Sequence[Mapping[str, Any]]) -> str:
    hdr = ["case", "mode", "valid", "status", "violations", "markers", "spreads", "fabric m", "eta %", "proc s",
           "wall s", "best strategy", "plans", "proposed limits (plies / sets / len)"]
    body = []
    for r in rows:
        v = "; ".join(x[:70] for x in r.get("violations", [])[:3]) if not r.get("valid") else ""
        body.append([r["case"], r["mode"], "yes" if r.get("valid") else "NO", r.get("status"), v, r.get("n_markers"),
                     r.get("n_spreads"), r.get("fabric_m"), r.get("eta_pct"), r.get("processing_s"),
                     r.get("wall_s"), r.get("best_strategy"), r.get("n_plans"), _lim_str(r.get("proposed_limits"))])
    return md_table(hdr, body)


def agg_table(aggs: Mapping[str, Any]) -> str:
    hdr = ["scope", "cases", "invalid", "timeouts", "infeasible", "unknown", "eta_all %", "mean eta %", "min eta %",
           "min at", "fabric m", "total proc s", "max proc s"]
    body = []
    for name, a in [*aggs["by_mode"].items(), ("ALL", aggs["overall"])]:
        body.append([name, a["n"], a["n_invalid"], a["n_timeout"], a.get("n_infeasible", 0), a.get("n_unknown", 0),
                     a["eta_all_pct"], a["mean_eta_pct"],
                     a["min_eta_pct"], a["min_eta_at"], a["total_fabric_m"], a["total_processing_s"],
                     a["max_processing_s"]])
    return md_table(hdr, body)


def render_sweep_markdown(res: Mapping[str, Any]) -> str:
    m = res["meta"]
    head = (f"# Bench `{m['tag']}` / preset `{m['preset']}` / profile `{m['profile']}`\n\n"
            f"git {m.get('git_sha')}, seed {m['seed']}, options `{json.dumps(m['options'])}`, "
            f"limits `{json.dumps(m['limits'])}`, jobs {m['jobs']}, started {m['started']}\n\n")
    return head + agg_table(res["aggregates"]) + "\n\n" + rows_table(res["rows"]) + "\n"


# ----------------------------------------------------------------------------------------------------------------
# REPORT_BENCH.md
# ----------------------------------------------------------------------------------------------------------------

HEADER_BEGIN = "<!-- BENCH:HEADER:BEGIN (hand-written, kept by the generator) -->"
HEADER_END = "<!-- BENCH:HEADER:END -->"
GEN_BEGIN = "<!-- BENCH:GENERATED:BEGIN (rewritten by `python -m finals_core.benchmark report`) -->"
GEN_END = "<!-- BENCH:GENERATED:END -->"
DEFAULT_HEADER = """# REPORT_BENCH: Gate 1 / Gate 2 benchmark

Hand-written part (edit freely; the generator keeps everything between the HEADER markers): conclusions for round 2,
caveats of the run (machine, time budgets, anything that was not run), and the commands that produced the tables.

- Reproduce: `python -m finals_core.benchmark --profile demo_fast --jobs 1`, then
  `python -m finals_core.benchmark report --inputs finals_core/results/bench_*.json`.
"""


def load_results(patterns: Sequence[str]) -> list[dict[str, Any]]:
    paths: list[str] = []
    for p in patterns:
        hit = sorted(glob.glob(p))
        paths += hit if hit else ([p] if Path(p).exists() else [])
    out = []
    for p in dict.fromkeys(paths):
        d = read_json(p)
        if isinstance(d, dict) and "rows" in d and "meta" in d:
            d["_path"] = str(p)
            out.append(d)
    return out


def _groups(results: Sequence[dict[str, Any]]) -> dict[tuple[str, str], dict[str, dict[str, Any]]]:
    """(tag, profile) -> preset -> result. A later file wins when a preset repeats."""
    g: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for r in results:
        g.setdefault((r["meta"]["tag"], r["meta"]["profile"]), {})[r["meta"]["preset"]] = r
    return g


def _pivot(rows: Sequence[Mapping[str, Any]], value: Callable[[Mapping[str, Any]], Any]) -> str:
    cases = sorted({r["case"] for r in rows})
    modes = [m for m in MODES if any(r["mode"] == m for r in rows)]
    idx = {_key(r): r for r in rows}
    body = [[c, *[value(idx[(c, m)]) if (c, m) in idx else None for m in modes]] for c in cases]
    return md_table(["case", *modes], body)


def _eta_cell(r: Mapping[str, Any]) -> str:
    return f"{r['eta_pct']:.2f}" if r.get("valid") and r.get("eta_pct") is not None else "INVALID"


def bottlenecks(rows: Sequence[Mapping[str, Any]], n_cases: int = 5, n_markers: int = 10, n_runs: int = 5) -> str:
    valid = [r for r in rows if r.get("valid") and r.get("eta_pct") is not None]
    low = sorted(valid, key=lambda r: r["eta_pct"])[:n_cases]
    mk = []
    for r in valid:
        for k in r.get("markers", []):
            if k.get("fabric_m") is not None and k.get("efficiency_pct") is not None:
                mk.append((k["fabric_m"] * (1 - k["efficiency_pct"] / 100.0), r, k))
    mk.sort(key=lambda t: -t[0])
    runs = sorted(rows, key=lambda r: -(r.get("processing_s") or 0.0))[:n_runs]
    s = "Lowest-eta cases:\n\n" + md_table(
        ["case", "mode", "eta %", "fabric m", "markers", "best strategy"],
        [[r["case"], r["mode"], r["eta_pct"], r["fabric_m"], r["n_markers"], r["best_strategy"]] for r in low])
    s += "\n\nMarkers wasting the most fabric (waste m = fabric m x (1 - eta)):\n\n" + md_table(
        ["case", "mode", "marker", "ratio", "plies", "length m", "eta %", "waste m"],
        [[r["case"], r["mode"], k["marker_id"], k["ratio"], k["plies"], k["length_m"], k["efficiency_pct"], w]
         for w, r, k in mk[:n_markers]])
    s += "\n\nLongest runs:\n\n" + md_table(
        ["case", "mode", "processing s", "wall s", "timeout", "valid"],
        [[r["case"], r["mode"], r.get("processing_s"), r.get("wall_s"), r.get("timeout"), r.get("valid")]
         for r in runs])
    return s


def build_generated(results: Sequence[dict[str, Any]], compare_md: str | None = None) -> str:
    if not results and not compare_md:
        return "_No result files were given._\n"
    out: list[str] = []
    groups = _groups(results)
    shown_total = 0.0
    for (tag, profile), presets in sorted(groups.items()):
        base = presets.get("base")
        title = f"`{tag}` ({profile})"
        if base is None:
            out.append(f"## {title}: no base run in the inputs\n")
        else:
            rows = base["rows"]
            n_cases = len({r["case"] for r in rows})
            a = base["aggregates"]["overall"]
            m = base["meta"]
            out.append(f"## Gate 1: {title}\n")
            out.append(f"{a['n_valid']}/{a['n']} runs valid ({n_cases} cases x {len({r['mode'] for r in rows})} "
                       f"modes), {a['n_invalid']} invalid, {a['n_timeout']} timeouts. Strict + official checker, "
                       f"re-graded by the harness. git {m.get('git_sha')}, seed {m['seed']}, "
                       f"started {m['started']}, complete={m.get('complete')}.\n")
            out.append(rows_table(rows) + "\n")
            out.append(f"### Order efficiency per case (eta %), {title}\n")
            out.append(_pivot(rows, _eta_cell) + "\n")
            out.append(f"### eta_all per mode and overall, {title}\n")
            out.append("eta_all = sum of order areas / sum of (W x fabric), valid runs only (statement section 7).\n")
            out.append(agg_table(base["aggregates"]) + "\n")
            out.append(f"### Total processing time, {title}\n")
            out.append(md_table(["scope", "total proc s", "total proc min", "max per case s"],
                                [[k, v["total_processing_s"], round(v["total_processing_s"] / 60.0, 2),
                                  v["max_processing_s"]] for k, v in
                                 [*base["aggregates"]["by_mode"].items(), ("ALL", a)]]) + "\n")
            shown_total += a["total_processing_s"]
        stress = presets.get("stress")
        if stress:
            sa = stress["aggregates"]["overall"]
            out.append(f"### Limit stress, {title}\n")
            out.append(f"Limits {json.dumps(stress['meta']['limits'])}: {sa['n_valid']}/{sa['n']} valid, "
                       f"{sa['n_invalid']} invalid.\n")
            out.append(rows_table(stress["rows"]) + "\n")
        abl = [(p, r) for p, r in sorted(presets.items()) if p not in ("base", "stress")]
        if base is not None and (abl or stress):
            out.append(f"### Ablations vs base, {title}\n")
            cmp_rows = []
            details = []
            for p, r in [*abl, *([("stress", stress)] if stress else [])]:
                c = compare(base, r)
                cmp_rows.append([p, c["n_shared"], c["eta_all_base_pct"], c["eta_all_other_pct"], c["d_eta_all_pp"],
                                 c["d_fabric_m"], c["d_processing_s"], c["invalid_base"], c["invalid_other"]])
                if c["rows"]:
                    details.append(f"`{p}`: delta eta (pp) per case\n\n" + _pivot(
                        [{"case": x["case"], "mode": x["mode"], "d": x["d_eta_pp"], "valid": True} for x in c["rows"]],
                        lambda r: f"{r['d']:+.2f}"))
            out.append(md_table(["preset", "shared runs", "eta_all base %", "eta_all preset %", "delta pp",
                                 "delta fabric m", "delta proc s", "invalid base", "invalid preset"], cmp_rows) + "\n")
            if "bundle_balanced" in presets and "bundle_phase" in presets:
                c = compare(presets["bundle_phase"], presets["bundle_balanced"])
                out.append(f"bundle_balanced vs bundle_phase ({c['n_shared']} shared runs): eta_all "
                           f"{c['eta_all_base_pct']} -> {c['eta_all_other_pct']} (delta {c['d_eta_all_pp']} pp), "
                           f"fabric {c['d_fabric_m']:+} m.\n")
            out += [d + "\n" for d in details]
        if base is not None:
            out.append(f"### Top bottlenecks, {title}\n")
            out.append(bottlenecks(base["rows"]) + "\n")
    if compare_md:
        out.append(compare_md)
    out.append("## Provenance\n")
    out.append(md_table(["file", "tag", "profile", "preset", "runs", "invalid", "git", "complete"],
                        [[Path(r["_path"]).name, r["meta"]["tag"], r["meta"]["profile"], r["meta"]["preset"],
                          r["aggregates"]["overall"]["n"], r["aggregates"]["overall"]["n_invalid"],
                          r["meta"].get("git_sha"), r["meta"].get("complete")] for r in results]) + "\n")
    return "\n".join(out)


def write_report(patterns: Sequence[str], out_md: str | Path = REPORT_MD, *,
                 compare_base: str | Path | None = None, compare_new: str | Path | None = None,
                 label_base: str = "V1", label_new: str = "V2") -> str:
    """Rewrite the generated part of REPORT_BENCH.md; the text between the HEADER markers is kept. With
    compare_base + compare_new a "V1 vs V2" section (see compare_runs) is added before the provenance table."""
    out_md = Path(out_md)
    header = DEFAULT_HEADER
    if out_md.exists():
        m = re.search(re.escape(HEADER_BEGIN) + r"\n(.*?)\n?" + re.escape(HEADER_END), out_md.read_text(encoding="utf-8"),
                      re.S)
        if m:
            header = m.group(1).rstrip("\n") + "\n"
    cmp_md = None
    if compare_base and compare_new:
        cmp_md = render_compare_markdown(compare_files(compare_base, compare_new, label_base, label_new)) + "\n"
    text = (f"{HEADER_BEGIN}\n{header}{HEADER_END}\n\n{GEN_BEGIN}\n"
            f"{build_generated(load_results(patterns), cmp_md)}\n{GEN_END}\n")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(text, encoding="utf-8")
    return text


# ----------------------------------------------------------------------------------------------------------------
# V1 vs V2 comparison
# ----------------------------------------------------------------------------------------------------------------
# `python -m finals_core.benchmark compare --base A.json --new B.json [--label-base V1 --label-new V2] [--out c.json]`
# and the "V1 vs V2" section of REPORT_BENCH.md. Conventions: delta = new - base; fabric saved = base - new (m);
# W/T/L is per (case, mode) on the total fabric, a tie is |dF| <= 10 mm (statement section 7); a valid row beats an
# invalid one; two invalid rows are not counted.

TIE_M = 0.010
PHASE_KEYS = ("init_s", "plan_s", "scout_s", "feedback_s", "polish_s", "post_milp_s", "slp_s", "check_s", "write_s",
              "total_s")
FOCUS_CASES = ("9968", "228", "V3207-BLUE")
STRICTER_FREER = (("one_way", "bundle_one_way"), ("bundle_one_way", "free_180"), ("one_way", "free_180"))


def _extras(row: Mapping[str, Any]) -> tuple[int | None, dict[str, float] | None]:
    """(valid plans, timings) of a row; rows written before the harness stored them are read from their REPORT.json."""
    nv, tim = row.get("n_valid_plans"), row.get("timings")
    if (nv is None or tim is None) and row.get("report"):
        try:
            f = read_report_fields(read_json(row["report"]))
        except Exception:  # noqa: BLE001
            f = {}
        nv = f.get("n_valid_plans") if nv is None else nv
        tim = tim or f.get("timings")
    return nv, (dict(tim) if tim else None)


def outcome(rb: Mapping[str, Any], rn: Mapping[str, Any]) -> tuple[str, float | None]:
    """('W' | 'T' | 'L' | '-', dF in m): the new run against the base run on total fabric."""
    vb, vn = bool(rb.get("valid")), bool(rn.get("valid"))
    if vb and vn:
        d = round(rn["fabric_m"] - rb["fabric_m"], 6)
        return ("W" if d < -TIE_M else "L" if d > TIE_M else "T"), d
    if vn:
        return "W", None
    if vb:
        return "L", None
    return "-", None


def _eta_all(rows: Sequence[Mapping[str, Any]]) -> float | None:
    f = sum(r["fabric_area_mm2"] for r in rows)
    return 100.0 * sum(r["order_area_mm2"] for r in rows) / f if f > 0 else None


def _r(v: float | None, n: int = 4) -> float | None:
    return None if v is None else round(v, n)


def non_monotone(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Cases where a freer mode is LOWER than a stricter one (both valid). The order area is the same in every mode,
    so a lower eta is the same event as more fabric."""
    idx = {_key(r): r for r in rows if r.get("valid") and r.get("eta_pct") is not None and r.get("fabric_m")}
    out = []
    for c in sorted({k[0] for k in idx}):
        for stricter, freer in STRICTER_FREER:
            a, b = idx.get((c, stricter)), idx.get((c, freer))
            if a and b and b["fabric_m"] > a["fabric_m"] + 1e-6 and b["eta_pct"] < a["eta_pct"]:
                out.append({"case": c, "stricter": stricter, "freer": freer, "eta_stricter": a["eta_pct"],
                            "eta_freer": b["eta_pct"], "gap_pp": round(b["eta_pct"] - a["eta_pct"], 4),
                            "gap_fabric_m": round(b["fabric_m"] - a["fabric_m"], 3)})
    return out


def compare_runs(base: Mapping[str, Any], new: Mapping[str, Any], label_base: str = "V1",
                 label_new: str = "V2") -> dict[str, Any]:
    """Full comparison of two result files (see the conventions above). Tolerant of V1 rows (no status, no timings)."""
    b = {_key(r): r for r in base["rows"]}
    n = {_key(r): r for r in new["rows"]}
    keys = sorted(set(b) | set(n), key=lambda k: (k[0], MODES.index(k[1]) if k[1] in MODES else 99))
    pairs = []
    for k in keys:
        rb, rn = b.get(k), n.get(k)
        row: dict[str, Any] = {"case": k[0], "mode": k[1], "in_base": rb is not None, "in_new": rn is not None}
        for side, r in (("base", rb), ("new", rn)):
            if r is None:
                continue
            nv, tim = _extras(r)
            row.update({f"valid_{side}": bool(r.get("valid")), f"eta_{side}": r.get("eta_pct"),
                        f"fabric_m_{side}": r.get("fabric_m"), f"proc_s_{side}": r.get("processing_s"),
                        f"plans_valid_{side}": nv, f"plans_{side}": r.get("n_plans"), f"status_{side}": r.get("status"),
                        f"_timings_{side}": tim})
        if rb is not None and rn is not None:
            row["outcome"], row["d_fabric_m"] = outcome(rb, rn)
            both = rb.get("valid") and rn.get("valid")
            row["d_eta_pp"] = _r(rn["eta_pct"] - rb["eta_pct"]) if both else None
        pairs.append(row)
    shared = [k for k in keys if k in b and k in n and b[k].get("valid") and n[k].get("valid")]
    scopes: dict[str, Any] = {}
    for scope in [*[m for m in MODES if any(k[1] == m for k in keys)], "ALL"]:
        sel = [k for k in keys if scope == "ALL" or k[1] == scope]
        rb_all = [b[k] for k in sel if k in b]
        rn_all = [n[k] for k in sel if k in n]
        sh = [k for k in sel if k in shared]
        ab, an = _agg(rb_all), _agg(rn_all)
        sb, sn = _eta_all([b[k] for k in sh]), _eta_all([n[k] for k in sh])
        wtl = [p["outcome"] for p in pairs if (scope == "ALL" or p["mode"] == scope) and "outcome" in p]
        scopes[scope] = {
            "n_base": ab["n"], "n_new": an["n"], "invalid_base": ab["n_invalid"], "invalid_new": an["n_invalid"],
            "eta_all_base_pct": ab["eta_all_pct"], "eta_all_new_pct": an["eta_all_pct"],
            "d_eta_all_pp": _r(an["eta_all_pct"] - ab["eta_all_pct"])
            if ab["eta_all_pct"] is not None and an["eta_all_pct"] is not None else None,
            "n_shared": len(sh), "eta_all_shared_base_pct": _r(sb), "eta_all_shared_new_pct": _r(sn),
            "d_eta_all_shared_pp": _r(sn - sb) if sb is not None and sn is not None else None,
            "fabric_saved_m": round(sum(b[k]["fabric_m"] - n[k]["fabric_m"] for k in sh), 3),
            "wins": wtl.count("W"), "ties": wtl.count("T"), "losses": wtl.count("L"),
            "proc_s_base": ab["total_processing_s"], "proc_s_new": an["total_processing_s"],
        }
    regress = [p for p in pairs if p.get("d_fabric_m") is not None and p["d_fabric_m"] > 0]
    worst = max(regress, key=lambda p: p["d_fabric_m"], default=None)
    phases: dict[str, dict[str, Any]] = {}
    for p in pairs:
        for side in ("base", "new"):
            for key, v in (p.get(f"_timings_{side}") or {}).items():
                e = phases.setdefault(key, {"base_s": 0.0, "new_s": 0.0, "n_base": 0, "n_new": 0})
                e[f"{side}_s"] = round(e[f"{side}_s"] + v, 3)
                e[f"n_{side}"] += 1
    for key in PHASE_KEYS:
        phases.setdefault(key, {"base_s": 0.0, "new_s": 0.0, "n_base": 0, "n_new": 0})
    for p in pairs:
        p.pop("_timings_base", None)
        p.pop("_timings_new", None)

    def invalid_list(side: Mapping[tuple[str, str], Mapping[str, Any]]) -> list[dict[str, Any]]:
        return [{"case": k[0], "mode": k[1], "status": r.get("status"), "timeout": bool(r.get("timeout")),
                 "violation": (r.get("violations") or [""])[0][:160]}
                for k, r in sorted(side.items()) if not r.get("valid")]

    return {
        "label_base": label_base, "label_new": label_new,
        "meta_base": {k: base["meta"].get(k) for k in ("tag", "profile", "preset", "git_sha", "started")},
        "meta_new": {k: new["meta"].get(k) for k in ("tag", "profile", "preset", "git_sha", "started")},
        "tie_mm": TIE_M * 1000.0, "scopes": scopes, "pairs": pairs,
        "worst_regression": None if worst is None else {k: worst[k] for k in ("case", "mode", "d_fabric_m",
                                                                                "d_eta_pp")},
        "phases": phases, "invalid_base": invalid_list(b), "invalid_new": invalid_list(n),
        "non_monotone_base": non_monotone(base["rows"]), "non_monotone_new": non_monotone(new["rows"]),
        "focus": [p for p in pairs if p["case"] in FOCUS_CASES],
    }


def _f(v: Any, n: int = 2, sign: bool = False) -> str:
    return "-" if v is None else (f"{v:+.{n}f}" if sign else f"{v:.{n}f}")


def _plans(p: Mapping[str, Any], side: str) -> str:
    nv, n = p.get(f"plans_valid_{side}"), p.get(f"plans_{side}")
    return "-" if n is None and nv is None else f"{'?' if nv is None else nv}/{'?' if n is None else n}"


def _wtl_cell(p: Mapping[str, Any]) -> str:
    o = p.get("outcome")
    if o is None:
        return "-"
    d = p.get("d_fabric_m")
    return o if d is None else f"{o} {d:+.2f}"


def render_compare_markdown(c: Mapping[str, Any], level: int = 2) -> str:
    lb, ln, h = c["label_base"], c["label_new"], "#" * level
    pairs = c["pairs"]
    mb, mn = c["meta_base"], c["meta_new"]
    out = [f"{h} {lb} vs {ln}\n",
           f"{lb}: tag `{mb['tag']}` / {mb['profile']} / {mb['preset']}, git {mb['git_sha']}. {ln}: tag `{mn['tag']}` / "
           f"{mn['profile']} / {mn['preset']}, git {mn['git_sha']}. Delta = {ln} - {lb}; fabric saved = {lb} - {ln}; "
           f"W/T/L on total fabric, tie = |dF| <= {c['tie_mm']:g} mm; a valid run beats an invalid one.\n"]
    sc = c["scopes"]
    out.append(f"{h}# eta_all, fabric, W/T/L, time and invalid runs per mode\n")
    out.append(md_table(
        ["scope", f"valid {lb}", f"valid {ln}", f"invalid {lb}", f"invalid {ln}", f"eta_all {lb} %",
         f"eta_all {ln} %", "delta pp", "shared", f"delta pp (shared)", "fabric saved m", "W", "T", "L",
         f"proc s {lb}", f"proc s {ln}"],
        [[k, v["n_base"] - v["invalid_base"], v["n_new"] - v["invalid_new"], v["invalid_base"], v["invalid_new"],
          _f(v["eta_all_base_pct"]), _f(v["eta_all_new_pct"]), _f(v["d_eta_all_pp"], 2, True), v["n_shared"],
          _f(v["d_eta_all_shared_pp"], 2, True), _f(v["fabric_saved_m"], 1, True), v["wins"], v["ties"], v["losses"],
          _f(v["proc_s_base"], 1), _f(v["proc_s_new"], 1)] for k, v in sc.items()]) + "\n")
    w = c["worst_regression"]
    out.append("Worst regression: " + (
        f"`{w['case']}` / {w['mode']}: {w['d_fabric_m']:+.2f} m fabric, {_f(w['d_eta_pp'], 2, True)} pp eta."
        if w else "none (no shared valid run uses more fabric).") + "\n")
    inv = [(lb, x) for x in c["invalid_base"]] + [(ln, x) for x in c["invalid_new"]]
    if inv:
        out.append(f"{h}# Invalid runs\n")
        out.append(md_table(["side", "case", "mode", "status", "timeout", "first violation"],
                            [[s, x["case"], x["mode"], x["status"], x["timeout"], x["violation"]] for s, x in inv])
                   + "\n")
    out.append(f"{h}# W/T/L per case x mode (W/T/L, dF m = {ln} - {lb}; negative dF = less fabric)\n")
    out.append(_pivot([p for p in pairs if "outcome" in p], _wtl_cell) + "\n")
    out.append(f"{h}# Valid plans per case x mode (valid/total plans)\n")
    out.append(md_table(["case", "mode", lb, ln],
                        [[p["case"], p["mode"], _plans(p, "base"), _plans(p, "new")] for p in pairs]) + "\n")
    ph = c["phases"]
    names = [*PHASE_KEYS, *sorted(k for k in ph if k not in PHASE_KEYS)]
    out.append(f"{h}# Time per phase (s, summed over the runs whose REPORT.json has the key; "
               f"`-` = key absent on that side)\n")
    out.append(md_table(["phase", f"{lb} s", f"{ln} s", "delta s", f"runs {lb}", f"runs {ln}"],
                        [[k, _f(ph[k]["base_s"], 1) if ph[k]["n_base"] else None,
                          _f(ph[k]["new_s"], 1) if ph[k]["n_new"] else None,
                          _f(ph[k]["new_s"] - ph[k]["base_s"], 1, True) if ph[k]["n_base"] and ph[k]["n_new"] else None,
                          ph[k]["n_base"], ph[k]["n_new"]] for k in names]) + "\n")
    out.append(f"{h}# A freer mode LOWER than a stricter one (both valid)\n")
    for side, lab in (("base", lb), ("new", ln)):
        nm = c[f"non_monotone_{side}"]
        out.append(f"{lab}: {len(nm)} case(s)" + (":\n" if nm else ".\n"))
        if nm:
            out.append(md_table(["case", "stricter", "freer", "eta stricter %", "eta freer %", "gap pp",
                                 "extra fabric m"],
                                [[x["case"], x["stricter"], x["freer"], x["eta_stricter"], x["eta_freer"],
                                  _f(x["gap_pp"], 2, True), _f(x["gap_fabric_m"], 2, True)] for x in nm]) + "\n")
    out.append(f"{h}# Focus cases ({', '.join(FOCUS_CASES)})\n")
    foc = c["focus"]
    out.append(md_table(
        ["case", "mode", f"eta {lb} %", f"eta {ln} %", "delta pp", f"fabric {lb} m", f"fabric {ln} m", "dF m", "W/T/L",
         f"proc s {lb}", f"proc s {ln}", f"plans {lb}", f"plans {ln}"],
        [[p["case"], p["mode"], _f(p.get("eta_base")), _f(p.get("eta_new")), _f(p.get("d_eta_pp"), 2, True),
          _f(p.get("fabric_m_base")), _f(p.get("fabric_m_new")), _f(p.get("d_fabric_m"), 2, True),
          p.get("outcome", "-"), _f(p.get("proc_s_base"), 1), _f(p.get("proc_s_new"), 1), _plans(p, "base"),
          _plans(p, "new")] for p in foc]) + "\n" if foc else "_none of the focus cases is in the inputs._\n")
    return "\n".join(out)


def compare_files(base_path: str | Path, new_path: str | Path, label_base: str = "V1",
                  label_new: str = "V2") -> dict[str, Any]:
    docs = []
    for p in (base_path, new_path):
        d = read_json(p)
        if not (isinstance(d, dict) and "rows" in d and "meta" in d):
            raise SystemExit(f"{p}: not a benchmark result file (needs 'meta' and 'rows')")
        docs.append(d)
    return compare_runs(docs[0], docs[1], label_base, label_new)


# ----------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------

def _run_solver_main(argv: Sequence[str]) -> int:
    """`--solver module:function` stand-in for the pipeline CLI (same flags, runs in the subprocess)."""
    ap = argparse.ArgumentParser(prog="benchmark _run_solver")
    ap.add_argument("input")
    ap.add_argument("--solver", required=True)
    ap.add_argument("--mode", required=True, choices=MODES)
    ap.add_argument("--profile", default="demo_fast")
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--time-budget", type=float, default=None)
    ap.add_argument("--options", default=None)
    a = ap.parse_args(list(argv))
    mod, _, fn = a.solver.partition(":")
    solver = getattr(importlib.import_module(mod), fn)
    options = json.loads(a.options) if a.options else {}
    doc, report = solver(load_instance(a.input), a.mode, Limits(a.max_plies, a.max_sets, a.max_table_len),
                         a.profile, a.seed, options)
    write_json(a.report, report if report is not None else {})
    if doc is None:        # like the pipeline: no OUT.json, exit 2 INFEASIBLE / 3 UNKNOWN
        return {"INFEASIBLE": 2}.get(str((report or {}).get("status", "")).upper(), 3)
    write_json(a.out, doc)
    return 0


def _parse_limits(a: argparse.Namespace) -> Limits:
    return Limits(a.max_plies, a.max_sets, a.max_table_len)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "_run_solver":
        return _run_solver_main(argv[1:])
    if argv and argv[0] == "report":
        ap = argparse.ArgumentParser(prog="benchmark report")
        ap.add_argument("--inputs", nargs="+", default=[str(RESULTS_DIR / "bench_*.json")])
        ap.add_argument("--out", default=str(REPORT_MD))
        ap.add_argument("--compare-base", default=None, help="add a 'V1 vs V2' section: base result JSON")
        ap.add_argument("--compare-new", default=None, help="add a 'V1 vs V2' section: new result JSON")
        ap.add_argument("--label-base", default="V1")
        ap.add_argument("--label-new", default="V2")
        a = ap.parse_args(argv[1:])
        if bool(a.compare_base) != bool(a.compare_new):
            ap.error("--compare-base and --compare-new go together")
        write_report(a.inputs, a.out, compare_base=a.compare_base, compare_new=a.compare_new,
                     label_base=a.label_base, label_new=a.label_new)
        print(f"wrote {a.out}")
        return 0
    if argv and argv[0] == "compare":
        ap = argparse.ArgumentParser(prog="benchmark compare")
        ap.add_argument("--base", required=True, help="result JSON of the base run (V1)")
        ap.add_argument("--new", required=True, help="result JSON of the new run (V2)")
        ap.add_argument("--label-base", default="V1")
        ap.add_argument("--label-new", default="V2")
        ap.add_argument("--out", default=None, help="write the comparison as JSON (compare.json)")
        ap.add_argument("--md", default=None, help="also write the markdown section to this file")
        a = ap.parse_args(argv[1:])
        cmp = compare_files(a.base, a.new, a.label_base, a.label_new)
        md = render_compare_markdown(cmp)
        if a.out:
            write_json(a.out, cmp, indent=1)
        if a.md:
            Path(a.md).write_text(md, encoding="utf-8")
        sys.stdout.buffer.write((md + "\n").encode("utf-8", "replace"))
        return 0
    ap = argparse.ArgumentParser(prog="benchmark", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", default="demo_fast")
    ap.add_argument("--modes", nargs="+", choices=MODES, default=None)
    ap.add_argument("--cases", nargs="+", default=None, help="dataset stems or json paths (default: all 11)")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--ablation", nargs="+", default=None, choices=[*ABLATIONS, "all"],
                    help="run these presets instead of the base run (each writes its own result file)")
    ap.add_argument("--tag", default=None, help="result tag (default: the profile name)")
    ap.add_argument("--out", default=None, help="result JSON (default finals_core/results/bench_<tag>.json); "
                                                "ablation presets add __<preset> before the suffix")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--options", default=None, help="extra solve_order options as JSON (merged over the preset)")
    ap.add_argument("--time-budget", type=float, default=None)
    ap.add_argument("--margin", type=float, default=DEFAULT_MARGIN_S, help="seconds added to the budget (timeout)")
    ap.add_argument("--timeout", type=float, default=None, help="hard timeout per case (overrides budget + margin)")
    ap.add_argument("--solver", default=None, help="module:function used instead of the pipeline (tests)")
    ap.add_argument("--min-free-ram-gb", type=float, default=DEFAULT_MIN_FREE_RAM_GB)
    ap.add_argument("--resume", action="store_true", help="keep the rows already in the result file")
    ap.add_argument("--no-report", action="store_true", help="do not refresh REPORT_BENCH.md after the sweep")
    a = ap.parse_args(argv)
    cases = resolve_cases(a.cases)
    tag = a.tag or a.profile
    base_out = Path(a.out) if a.out else RESULTS_DIR / f"bench_{tag}.json"
    presets = ["base"] if not a.ablation else (ABLATIONS if "all" in a.ablation else list(dict.fromkeys(a.ablation)))
    extra = json.loads(a.options) if a.options else {}
    rc = 0
    for p in presets:
        modes = a.modes or PRESETS[p].get("modes") or list(MODES)
        out = base_out if p == "base" else base_out.with_name(f"{base_out.stem}__{p}{base_out.suffix}")
        res = run_sweep(cases, modes, profile=a.profile, preset=p, tag=tag, jobs=a.jobs, limits=_parse_limits(a),
                        options=extra, seed=a.seed, solver=a.solver, time_budget_s=a.time_budget,
                        margin_s=a.margin, timeout_s=a.timeout, out_path=out, resume=a.resume,
                        min_free_ram_gb=a.min_free_ram_gb)
        agg = res["aggregates"]["overall"]
        print(f"[{p}] {agg['n_valid']}/{agg['n']} valid, eta_all={agg['eta_all_pct']}, "
              f"processing {agg['total_processing_s']} s -> {out}")
        rc = rc or (1 if agg["n_invalid"] else 0)
    if not a.no_report and a.out is None:
        write_report([str(base_out.parent / "bench_*.json")], REPORT_MD)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
