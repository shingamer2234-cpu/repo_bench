#!/usr/bin/env python3
"""Multi-core Linux B200 deployment, benchmarking & Finals competition runner for BOLT-5.

Stdlib-only orchestrator supporting two operating modes:
  1. Full Benchmark Mode (--benchmark):
     Runs the 10 official datasets x selected modes in parallel across auto-partitioned
     CPU budgets (8-16 cores/job by default, saturating 16/32/64/128+ core servers),
     auto-builds finals_core/nesting/libfast_v2.so when rustc is available, validates
     every OUT.json with BOTH strict and official 0.01mm finals_core.checker, writes
     bench_b200_results.json matching tools/compare_vs_bolt_core.py, and generates
     summary_b200.md.

  2. Single-Order Competition Mode (--input <order.json>):
     Allocates available CPU cores (up to 32 threads = 16 parallel Sparrow slots per
     seed) to one order for live Finals judging, with optional --multi-seed parallel
     racing (strictly valid lowest-fabric winner) and user limits (--max-plies,
     --max-sets, --max-table-len, --custom-angles).

Supports --dry-run on any OS (including Windows) with zero third-party dependencies.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import time
from typing import Any

MODES = ("one_way", "bundle_one_way", "free_180")
MODE_ORDER = {m: i for i, m in enumerate(MODES)}
PROFILES = ("demo_fast", "deep", "max")
OFFICIAL_EXCLUDE = {"dev3-105-pcs"}
THREADS_PER_SPARROW_SLOT = 2
DEFAULT_SINGLE_MAX_WORKERS = 32  # 16 parallel Sparrow slots (2 threads each)

REPO_ROOT = Path(__file__).resolve().parent.parent
RUST_SRC_REL = Path("finals_core/nesting/kernel_v2.rs")
RUST_LIB_REL = Path("finals_core/nesting/libfast_v2.so")
DEFAULT_BASELINE_REL = Path("finals_core/results/bench_max_gha_10x3x2.json")
COMPARE_SCRIPT_REL = Path("tools/compare_vs_bolt_core.py")


# ---------------------------------------------------------------------------
# Helpers: formatting, paths, environment
# ---------------------------------------------------------------------------

def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _fmt_cmd(cmd: list[str]) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline(cmd)
    return shlex.join(cmd)


def _child_env(single_blas: bool = True) -> dict[str, str]:
    """Environment for child pipeline processes.

    Caps OpenMP/BLAS thread pools to 1 so concurrent multi-core jobs do not
    oversubscribe CPU cores during NumPy/SciPy ridge solves while Sparrow uses
    its own explicit --workers budget.
    """
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    if single_blas:
        for var in (
            "OMP_NUM_THREADS",
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS",
            "NUMEXPR_NUM_THREADS",
        ):
            env[var] = "1"
    return env


def _resolve_repo_path(path_str: str, repo_root: Path) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p
    if p.exists():
        return p.resolve()
    return (repo_root / p).resolve()


def _parse_custom_angles_arg(arg: str | None, repo_root: Path) -> dict[str, int] | None:
    if not arg:
        return None
    p = Path(arg)
    if not p.is_file() and (repo_root / arg).is_file():
        p = repo_root / arg
    raw = json.loads(p.read_text(encoding="utf-8-sig")) if p.is_file() else json.loads(arg)
    return {str(k): int(v) for k, v in dict(raw).items()}


# ---------------------------------------------------------------------------
# Core partitioning
# ---------------------------------------------------------------------------

def _round_even_down(n: int) -> int:
    if n <= 1:
        return 1
    return max(2, (n // 2) * 2)


def compute_benchmark_partition(
    total_cpus: int,
    n_jobs: int,
    *,
    parallel_cases: int | None = None,
    workers_per_case: int | None = None,
    target_min_w: int = 8,
    target_max_w: int = 16,
    ideal_w: int = 12,
) -> tuple[int, int]:
    """Choose (parallel_jobs, workers_per_job) for multi-core benchmark runs.

    Auto mode aims to give each concurrent job 8-16 cores (even numbers so
    optimizer.Search slots = workers // 2 uses 100% of allocated threads) while
    maximizing total CPU saturation. On very large servers (> 16 * n_jobs cores),
    workers_per_job scales up to 32 (16 Sparrow slots).
    """
    cpus = max(1, int(total_cpus))
    jobs = max(1, int(n_jobs))

    if parallel_cases is not None and workers_per_case is not None:
        return max(1, min(jobs, int(parallel_cases))), max(1, int(workers_per_case))
    if parallel_cases is not None:
        p = max(1, min(jobs, int(parallel_cases)))
        w = _round_even_down(max(1, cpus // p)) if cpus // p >= 2 else max(1, cpus // p)
        return p, w
    if workers_per_case is not None:
        w = max(1, int(workers_per_case))
        p = max(1, min(jobs, cpus // w))
        return p, w

    if cpus < target_min_w:
        w = _round_even_down(cpus) if cpus >= 2 else cpus
        return 1, w

    max_candidate_w = target_max_w
    if cpus // jobs > target_max_w:
        max_candidate_w = min(DEFAULT_SINGLE_MAX_WORKERS, _round_even_down(cpus // jobs))

    candidates: list[tuple[int, int]] = []
    for w in range(target_min_w, max_candidate_w + 1, 2):
        p = min(jobs, cpus // w)
        if p >= 1:
            candidates.append((p, w))

    if not candidates:
        return 1, _round_even_down(cpus)

    # Maximize total used cores (p * w), then minimize waves ceil(jobs / p) for faster
    # turnaround when utilization is tied, then prefer w closest to ideal_w (12 cores = 6 slots).
    best_p, best_w = max(
        candidates,
        key=lambda pw: (
            pw[0] * pw[1],
            -math.ceil(jobs / pw[0]),
            -abs(pw[1] - ideal_w),
            pw[1],
        ),
    )
    return best_p, best_w


def compute_single_order_partition(
    total_cpus: int,
    *,
    multi_seed: int = 1,
    workers_override: int | None = None,
    max_workers: int = DEFAULT_SINGLE_MAX_WORKERS,
) -> tuple[int, int]:
    """Choose (parallel_seeds, workers_per_seed) for single-order Finals mode.

    Each seed receives up to `max_workers` threads (default 32 -> 16 Sparrow slots),
    rounded down to an even number when >= 2.
    """
    cpus = max(1, int(total_cpus))
    n_seeds = max(1, int(multi_seed))
    cap = max(1, int(max_workers))

    if workers_override is not None:
        w = max(1, int(workers_override))
        par = max(1, min(n_seeds, max(1, cpus // w)))
        return par, w

    if n_seeds == 1:
        w = min(cpus, cap)
        w = _round_even_down(w) if w >= 2 else w
        return 1, w

    # Run all seeds concurrently when each gets at least 4 cores; otherwise cap concurrency.
    par = min(n_seeds, max(1, cpus // 4)) if cpus >= 4 else 1
    w = min(cap, max(1, cpus // par))
    w = _round_even_down(w) if w >= 2 else w
    return par, w


# ---------------------------------------------------------------------------
# Rust native kernel builder
# ---------------------------------------------------------------------------

def rust_build_command(repo_root: Path) -> list[str]:
    return [
        "rustc",
        "--edition=2021",
        "-O",
        "-C",
        "target-cpu=native",
        "--crate-type",
        "cdylib",
        str(repo_root / RUST_SRC_REL),
        "-o",
        str(repo_root / RUST_LIB_REL),
    ]


def ensure_rust_kernel(
    repo_root: Path,
    *,
    rebuild: bool = False,
    skip_build: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Compile finals_core/nesting/libfast_v2.so if rustc is available on Linux."""
    src = repo_root / RUST_SRC_REL
    lib = repo_root / RUST_LIB_REL
    cmd = rust_build_command(repo_root)
    is_linux = sys.platform.startswith("linux")
    rustc_bin = shutil.which("rustc")

    info: dict[str, Any] = {
        "platform": platform.system(),
        "src_exists": src.is_file(),
        "lib_exists": lib.is_file(),
        "rustc": rustc_bin,
        "cmd": cmd,
        "status": "unknown",
    }

    if skip_build:
        info["status"] = "skipped_by_flag"
        return info
    if not src.is_file():
        info["status"] = "missing_source"
        return info

    needs_build = rebuild or (not lib.is_file()) or (src.stat().st_mtime > lib.stat().st_mtime)
    if dry_run:
        if not is_linux:
            info["status"] = "dry_run_non_linux"
        elif not rustc_bin:
            info["status"] = "dry_run_no_rustc"
        elif needs_build:
            info["status"] = "dry_run_would_build"
        else:
            info["status"] = "dry_run_up_to_date"
        return info

    if not is_linux:
        info["status"] = "skipped_non_linux"
        return info

    if not needs_build:
        info["status"] = "up_to_date"
        return info

    if not rustc_bin:
        info["status"] = "rustc_not_found"
        return info

    print(f"[RUST] Building {RUST_LIB_REL} ...", flush=True)
    print(f"       $ {_fmt_cmd(cmd)}", flush=True)
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(repo_root), capture_output=True, text=True, check=False)
    elapsed = round(time.perf_counter() - t0, 2)
    info["build_s"] = elapsed
    info["returncode"] = proc.returncode
    if proc.returncode == 0 and lib.is_file():
        info["lib_exists"] = True
        info["lib_bytes"] = lib.stat().st_size
        info["status"] = "built"
        print(f"[RUST] Built {RUST_LIB_REL} ({info['lib_bytes']:,} bytes) in {elapsed:.2f}s", flush=True)
    else:
        info["status"] = "build_failed"
        info["stderr"] = (proc.stderr or "")[-1000:]
        print(
            f"[RUST] WARNING: rustc failed (rc={proc.returncode}); continuing without libfast_v2.so.\n"
            f"{info['stderr']}",
            flush=True,
        )
    return info


# ---------------------------------------------------------------------------
# Pipeline command construction & strict + official validation
# ---------------------------------------------------------------------------

def build_pipeline_cmd(
    input_path: Path,
    *,
    mode: str,
    profile: str,
    time_budget: float,
    seed: int,
    workers: int,
    out_path: Path,
    report_path: Path,
    theta: str = "0",
    max_plies: int | None = None,
    max_sets: int | None = None,
    max_table_len: float | None = None,
    custom_angles: str | None = None,
    sep_mm: float | None = None,
    no_slp: bool = False,
    log_path: Path | None = None,
) -> list[str]:
    cmd = [
        sys.executable,
        "-m",
        "finals_core.pipeline",
        str(input_path),
        "--mode",
        mode,
        "--profile",
        profile,
        "--time-budget",
        f"{float(time_budget):g}",
        "--theta",
        str(theta),
        "--seed",
        str(int(seed)),
        "--workers",
        str(int(workers)),
        "--out",
        str(out_path),
        "--report",
        str(report_path),
    ]
    if max_plies is not None:
        cmd += ["--max-plies", str(int(max_plies))]
    if max_sets is not None:
        cmd += ["--max-sets", str(int(max_sets))]
    if max_table_len is not None:
        cmd += ["--max-table-len", f"{float(max_table_len):g}"]
    if custom_angles is not None:
        cmd += ["--custom-angles", str(custom_angles)]
    if sep_mm is not None:
        cmd += ["--sep-mm", f"{float(sep_mm):g}"]
    if no_slp:
        cmd.append("--no-slp")
    if log_path is not None:
        cmd += ["--log", str(log_path)]
    return cmd


def validate_output_both(
    repo_root: Path,
    input_path: Path,
    out_path: Path,
    *,
    mode: str,
    theta: float = 0.0,
    max_plies: int | None = None,
    max_sets: int | None = None,
    max_table_len: float | None = None,
    custom_angles: str | None = None,
    processing_time_s: float | None = None,
) -> dict[str, Any]:
    """Validate OUT.json with BOTH strict and official 0.01mm finals_core.checker.

    Lazily imports finals_core only during actual validation (never in --dry-run),
    falling back to subprocess CLI calls if direct import is unavailable.
    """
    if not out_path.is_file():
        return {
            "strict_ok": False,
            "official_ok": False,
            "strict_violations": ["missing_output: OUT.json not found"],
            "official_violations": ["missing_output: OUT.json not found"],
            "metrics": {},
            "order_area": 0.0,
            "W": 0.0,
        }

    repo_str = str(repo_root)
    if repo_str not in sys.path:
        sys.path.insert(0, repo_str)

    try:
        from finals_core import checker  # type: ignore[import-not-found]
        from finals_core.schema import Limits, load_instance, read_json, rotate_instance  # type: ignore[import-not-found]

        inst = rotate_instance(load_instance(str(input_path)), float(theta))
        out_doc = read_json(str(out_path))
        limits = Limits(max_plies, max_sets, max_table_len)
        custom = _parse_custom_angles_arg(custom_angles, repo_root) if mode == "free_180" else None

        strict_rep = checker.check_solution(
            inst, out_doc, mode, limits, custom, strict=True, processing_time_s=processing_time_s
        )
        official_rep = checker.check_solution(
            inst, out_doc, mode, limits, custom, strict=False, processing_time_s=processing_time_s
        )
        metrics = strict_rep.metrics or official_rep.metrics or {}
        return {
            "strict_ok": bool(strict_rep.ok),
            "official_ok": bool(official_rep.ok),
            "strict_violations": [f"{v.code}: {v.message}" for v in strict_rep.violations[:20]],
            "official_violations": [f"{v.code}: {v.message}" for v in official_rep.violations[:20]],
            "strict_stats": strict_rep.stats,
            "official_stats": official_rep.stats,
            "metrics": metrics,
            "order_area": float(inst.order_area),
            "W": float(inst.W),
        }
    except Exception as import_exc:
        if custom_angles is not None:
            # The CLI checker cannot enforce custom piece angles.
            error = f"custom_angle_validation_failed: {import_exc}"
            return {"strict_ok": False, "official_ok": False, "strict_violations": [error],
                    "official_violations": [error], "metrics": {}}
        # Subprocess fallback using python -m finals_core.checker
        def _run_cli(official: bool) -> tuple[bool, list[str], dict[str, Any]]:
            cmd = [
                sys.executable,
                "-m",
                "finals_core.checker",
                str(input_path),
                str(out_path),
                "--mode",
                mode,
                "--theta",
                f"{float(theta):g}",
            ]
            if max_plies is not None:
                cmd += ["--max-plies", str(int(max_plies))]
            if max_sets is not None:
                cmd += ["--max-sets", str(int(max_sets))]
            if max_table_len is not None:
                cmd += ["--max-table-len", f"{float(max_table_len):g}"]
            if official:
                cmd.append("--official")
            proc = subprocess.run(
                cmd, cwd=str(repo_root), capture_output=True, text=True, check=False, env=_child_env()
            )
            try:
                data = json.loads(proc.stdout)
                ok = bool(data.get("ok", False))
                viols = [
                    f"{v.get('code', 'err')}: {v.get('message', '')}"
                    for v in (data.get("violations") or [])[:20]
                ]
                return ok, viols, dict(data.get("metrics") or {})
            except Exception:
                return False, [f"checker_cli_error: rc={proc.returncode} ({import_exc})"], {}

        s_ok, s_v, s_m = _run_cli(official=False)
        o_ok, o_v, o_m = _run_cli(official=True)
        metrics = s_m or o_m
        W_val = 0.0
        try:
            in_doc = json.loads(input_path.read_text(encoding="utf-8-sig"))
            W_val = float(in_doc.get("W", 0.0) or 0.0)
        except Exception:
            pass
        return {
            "strict_ok": s_ok,
            "official_ok": o_ok,
            "strict_violations": s_v,
            "official_violations": o_v,
            "metrics": metrics,
            "order_area": float(metrics.get("order_area_mm2", 0.0) or 0.0),
            "W": W_val,
        }


# ---------------------------------------------------------------------------
# Benchmark Mode
# ---------------------------------------------------------------------------

def discover_official_cases(data_dir: Path, requested_cases: list[str] | None = None) -> list[Path]:
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Data directory not found: {data_dir}")
    all_json = sorted(p for p in data_dir.glob("*.json") if p.stem not in OFFICIAL_EXCLUDE)
    if not requested_cases:
        return all_json
    by_stem = {p.stem: p for p in data_dir.glob("*.json")}
    selected: list[Path] = []
    for name in requested_cases:
        stem = Path(name).stem
        if stem in by_stem:
            selected.append(by_stem[stem])
        elif Path(name).is_file():
            selected.append(Path(name).resolve())
        else:
            raise FileNotFoundError(f"Case '{name}' not found in {data_dir}")
    return selected


def _prepare_capped_input(input_path: Path, max_width: float | None, work_dir: Path, *, case_name: str | None = None) -> tuple[Path, float | None, float | None]:
    """Return (effective_input_path, orig_W, effective_W). Never mutates original input."""
    if max_width is None:
        return input_path, None, None
    doc = json.loads(input_path.read_text(encoding="utf-8-sig"))
    orig_w = float(doc["W"])
    new_w = min(orig_w, float(max_width))
    doc["W"] = int(new_w) if new_w.is_integer() else new_w
    work_dir.mkdir(parents=True, exist_ok=True)
    stem = case_name or input_path.stem
    capped_path = work_dir / f"{stem}_W{int(round(new_w))}.json"
    capped_path.write_text(json.dumps(doc), encoding="utf-8")
    return capped_path, orig_w, new_w


def _run_benchmark_job(
    repo_root: Path,
    input_path: Path,
    mode: str,
    seed: int,
    *,
    profile: str,
    time_budget: float,
    theta: str,
    workers: int,
    out_dir: Path,
    max_width: float | None,
    max_plies: int | None,
    max_sets: int | None,
    max_table_len: float | None,
    sep_mm: float | None,
    no_slp: bool,
    resume: bool,
) -> dict[str, Any]:
    case = input_path.stem
    tag = f"{case}__{mode}__s{seed}"
    runs_dir = out_dir / "runs"
    shards_dir = out_dir / "shards"
    runs_dir.mkdir(parents=True, exist_ok=True)
    shards_dir.mkdir(parents=True, exist_ok=True)

    out_path = runs_dir / f"{tag}_OUT.json"
    rep_path = runs_dir / f"{tag}_REPORT.json"
    log_path = runs_dir / f"{tag}.log"
    shard_path = shards_dir / f"{tag}.json"

    if resume and shard_path.is_file():
        try:
            prev = json.loads(shard_path.read_text(encoding="utf-8"))
            if prev.get("valid") and prev.get("official_ok") and out_path.is_file():
                print(
                    f"[SKIP/RESUME] {case:<18} {mode:<14} s{seed}: "
                    f"eta={prev['eta_pct']:.4f}% fabric={prev['fabric_m']:.3f}m",
                    flush=True,
                )
                return prev
        except Exception:
            pass

    eff_input_path, _, _ = _prepare_capped_input(input_path, max_width, out_dir / "inputs", case_name=case)

    cmd = build_pipeline_cmd(
        eff_input_path,
        mode=mode,
        profile=profile,
        time_budget=time_budget,
        seed=seed,
        workers=workers,
        out_path=out_path,
        report_path=rep_path,
        theta=theta,
        max_plies=max_plies,
        max_sets=max_sets,
        max_table_len=max_table_len,
        sep_mm=sep_mm,
        no_slp=no_slp,
    )

    t0 = time.perf_counter()
    with open(log_path, "w", encoding="utf-8") as lf:
        lf.write(f"$ {_fmt_cmd(cmd)}\n\n")
        lf.flush()
        proc = subprocess.run(
            cmd,
            cwd=str(repo_root),
            stdout=lf,
            stderr=subprocess.STDOUT,
            env=_child_env(single_blas=True),
            check=False,
        )
    wall_s = round(time.perf_counter() - t0, 2)

    report_doc: dict[str, Any] = {}
    if rep_path.is_file():
        try:
            report_doc = json.loads(rep_path.read_text(encoding="utf-8-sig"))
        except Exception:
            report_doc = {}

    eff_theta = float(report_doc.get("theta", 0.0 if theta == "auto" else float(theta)))
    val = validate_output_both(
        repo_root,
        eff_input_path,
        out_path,
        mode=mode,
        theta=eff_theta,
        max_plies=max_plies,
        max_sets=max_sets,
        max_table_len=max_table_len,
        processing_time_s=wall_s,
    )

    metrics = val.get("metrics") or report_doc.get("metrics") or {}
    eta_pct = float(metrics.get("order_efficiency_pct", 0.0) or 0.0)
    fabric_m = float(metrics.get("total_fabric_m", 0.0) or 0.0)
    violations = list(val.get("strict_violations") or [])
    if proc.returncode != 0 and not violations:
        violations.append(f"pipeline_exit: returncode={proc.returncode}")

    plans_list = report_doc.get("plans")
    n_plans = len(plans_list) if isinstance(plans_list, list) else 0
    timings = report_doc.get("timings") if isinstance(report_doc.get("timings"), dict) else {}
    best_strategy = str(report_doc.get("best_strategy", ""))

    rec: dict[str, Any] = {
        "case": case,
        "mode": mode,
        "seed": int(seed),
        "profile": profile,
        "time_budget": float(time_budget),
        "theta": eff_theta,
        "code": int(proc.returncode),
        "wall_s": wall_s,
        "cpus": int(workers),
        "valid": bool(val["strict_ok"] and proc.returncode == 0),
        "official_ok": bool(val["official_ok"]),
        "eta_pct": round(eta_pct, 4),
        "fabric_m": round(fabric_m, 6),
        "order_area": float(val.get("order_area", 0.0) or 0.0),
        "W": float(val.get("W", 0.0) or 0.0),
        "n_plans": n_plans,
        "best_strategy": best_strategy,
        "violations": violations,
        "timings": timings,
    }
    shard_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
    status = "OK" if (rec["valid"] and rec["official_ok"]) else "FAIL"
    print(
        f"[{status}] {case:<18} {mode:<14} s{seed} | "
        f"eta={rec['eta_pct']:7.4f}% fabric={rec['fabric_m']:8.3f}m "
        f"plans={n_plans} wall={wall_s:6.1f}s w={workers} rc={proc.returncode}",
        flush=True,
    )
    return rec


def run_benchmark_mode(args: argparse.Namespace, repo_root: Path) -> int:
    data_dir = _resolve_repo_path(args.data_dir, repo_root)
    cases = discover_official_cases(data_dir, args.cases)
    modes = list(args.modes)
    seeds = [int(s) for s in args.seeds]
    jobs: list[tuple[Path, str, int]] = [
        (case_path, mode, seed)
        for case_path in cases
        for mode in modes
        for seed in seeds
    ]
    total_cpus = int(args.cpus or os.cpu_count() or 4)
    par_jobs, workers_per_job = compute_benchmark_partition(
        total_cpus,
        len(jobs),
        parallel_cases=args.parallel_cases,
        workers_per_case=args.workers_per_case,
    )
    slots_per_job = max(1, workers_per_job // THREADS_PER_SPARROW_SLOT)
    used_cpus = par_jobs * workers_per_job
    waves = math.ceil(len(jobs) / par_jobs)
    est_wall_min = (waves * float(args.time_budget)) / 60.0

    out_dir = _resolve_repo_path(
        args.out_dir or f"b200_bench_{args.profile}_{int(args.time_budget)}s", repo_root
    )
    baseline_path = _resolve_repo_path(args.baseline, repo_root)
    results_json = out_dir / "bench_b200_results.json"
    summary_md = out_dir / "summary_b200.md"
    comparison_json = out_dir / "comparison_b200.json"
    limit_parts = []
    if args.max_width is not None:
        limit_parts.append(f"W<={args.max_width:g}")
    if args.max_plies is not None:
        limit_parts.append(f"p<={args.max_plies}")
    if args.max_sets is not None:
        limit_parts.append(f"s<={args.max_sets}")
    if args.max_table_len is not None:
        limit_parts.append(f"L<={args.max_table_len:g}")
    limit_suffix = (", " + "/".join(limit_parts)) if limit_parts else ""
    label_new = args.label_new or (
        f"BOLT-5 B200 ({workers_per_job}w/{slots_per_job}slots, {args.profile}/{int(args.time_budget)}s{limit_suffix})"
    )

    rust_info = ensure_rust_kernel(
        repo_root,
        rebuild=args.rebuild_rust,
        skip_build=args.no_rust_build,
        dry_run=args.dry_run,
    )

    print("=" * 78)
    print("BOLT-5 B200 MULTI-CORE FULL BENCHMARK PLAN" + (" [DRY-RUN]" if args.dry_run else ""))
    print("=" * 78)
    print(f"Repo root        : {repo_root}")
    print(f"Output dir       : {out_dir}")
    print(f"Datasets ({len(cases):2d})    : {', '.join(p.stem for p in cases)}")
    print(f"Modes ({len(modes)})        : {', '.join(modes)}")
    print(f"Seeds ({len(seeds)})        : {seeds}")
    print(f"Total jobs       : {len(jobs)}  (profile={args.profile}, budget={args.time_budget:g}s, theta={args.theta})")
    print(
        f"Rule limits      : max_width={args.max_width}, max_plies={args.max_plies}, "
        f"max_sets={args.max_sets}, max_table_len={args.max_table_len}"
    )
    print(
        f"CPU partition    : {total_cpus} cores detected -> {par_jobs} parallel jobs x "
        f"{workers_per_job} workers ({slots_per_job} Sparrow slots/job) = "
        f"{used_cpus}/{total_cpus} cores ({100.0 * used_cpus / total_cpus:.1f}%)"
    )
    print(f"Estimated time   : ~{waves} waves x {args.time_budget:g}s = ~{est_wall_min:.1f} min wall-clock")
    print(f"Rust kernel      : {rust_info['status']} ({RUST_LIB_REL})")
    if rust_info["status"].startswith("dry_run"):
        print(f"  build cmd      : {_fmt_cmd(rust_info['cmd'])}")
    print("=" * 78)

    compare_cmd = [
        sys.executable,
        str(repo_root / COMPARE_SCRIPT_REL),
        "--new",
        str(results_json),
        "--baseline",
        str(baseline_path),
        "--out-md",
        str(summary_md),
        "--out-json",
        str(comparison_json),
        "--label-new",
        label_new,
    ]

    if args.dry_run:
        show_n = len(jobs) if args.verbose else min(6, len(jobs))
        print(f"\nSample pipeline commands ({show_n}/{len(jobs)}):")
        for idx, (case_path, mode, seed) in enumerate(jobs[:show_n], start=1):
            tag = f"{case_path.stem}__{mode}__s{seed}"
            preview_in = (
                out_dir / "inputs" / f"{case_path.stem}_W{int(round(args.max_width))}.json"
                if args.max_width is not None
                else case_path
            )
            cmd = build_pipeline_cmd(
                preview_in,
                mode=mode,
                profile=args.profile,
                time_budget=args.time_budget,
                seed=seed,
                workers=workers_per_job,
                out_path=out_dir / "runs" / f"{tag}_OUT.json",
                report_path=out_dir / "runs" / f"{tag}_REPORT.json",
                theta=args.theta,
                max_plies=args.max_plies,
                max_sets=args.max_sets,
                max_table_len=args.max_table_len,
                sep_mm=args.sep_mm,
                no_slp=args.no_slp,
            )
            print(f"  [{idx:02d}] {_fmt_cmd(cmd)}")
        if len(jobs) > show_n:
            print(f"  ... ({len(jobs) - show_n} more jobs; pass --verbose to list all)")
        print("\nValidation per job : finals_core.checker strict=True AND official (0.01mm)")
        print(f"Merged results     : {results_json}")
        print(f"Compare command    : {_fmt_cmd(compare_cmd)}")
        print(f"Summary Markdown   : {summary_md}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    t_all = time.perf_counter()
    records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=par_jobs) as pool:
        futs = [
            pool.submit(
                _run_benchmark_job,
                repo_root,
                case_path,
                mode,
                seed,
                profile=args.profile,
                time_budget=args.time_budget,
                theta=args.theta,
                workers=workers_per_job,
                out_dir=out_dir,
                max_width=args.max_width,
                max_plies=args.max_plies,
                max_sets=args.max_sets,
                max_table_len=args.max_table_len,
                sep_mm=args.sep_mm,
                no_slp=args.no_slp,
                resume=args.resume,
            )
            for case_path, mode, seed in jobs
        ]
        for fut in as_completed(futs):
            records.append(fut.result())

    records.sort(
        key=lambda r: (
            str(r.get("case", "")),
            MODE_ORDER.get(str(r.get("mode", "")), 99),
            int(r.get("seed", 0)),
        )
    )
    results_json.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    total_wall_s = time.perf_counter() - t_all
    n_valid = sum(1 for r in records if r["valid"])
    n_off = sum(1 for r in records if r["official_ok"])
    print("\n" + "=" * 78)
    print(
        f"BENCHMARK COMPLETE in {total_wall_s / 60.0:.2f} min | "
        f"Strict valid: {n_valid}/{len(records)} | Official 0.01mm: {n_off}/{len(records)}"
    )
    print(f"Saved merged JSON: {results_json}")
    print("=" * 78 + "\n", flush=True)

    if baseline_path.is_file() and (repo_root / COMPARE_SCRIPT_REL).is_file():
        print(f"[COMPARE] Running: {_fmt_cmd(compare_cmd)}\n", flush=True)
        cmp_proc = subprocess.run(compare_cmd, cwd=str(repo_root), env=_child_env(False), check=False)
        if cmp_proc.returncode == 0:
            print(f"\n[COMPARE] Wrote {summary_md} and {comparison_json}", flush=True)
        else:
            print(f"[COMPARE] WARNING: compare_vs_bolt_core.py exited with {cmp_proc.returncode}", flush=True)
    else:
        print(f"[COMPARE] Skipped (baseline not found at {baseline_path})", flush=True)

    return 0 if n_valid == n_off == len(records) else 1


# ---------------------------------------------------------------------------
# Single-Order Competition Mode
# ---------------------------------------------------------------------------

def _run_single_seed(
    repo_root: Path,
    input_path: Path,
    *,
    mode: str,
    profile: str,
    time_budget: float,
    seed: int,
    workers: int,
    seed_dir: Path,
    theta: str,
    max_plies: int | None,
    max_sets: int | None,
    max_table_len: float | None,
    custom_angles: str | None,
    sep_mm: float | None,
    no_slp: bool,
) -> dict[str, Any]:
    seed_dir.mkdir(parents=True, exist_ok=True)
    out_path = seed_dir / "OUT.json"
    rep_path = seed_dir / "REPORT.json"
    log_path = seed_dir / "pipeline.log"

    cmd = build_pipeline_cmd(
        input_path,
        mode=mode,
        profile=profile,
        time_budget=time_budget,
        seed=seed,
        workers=workers,
        out_path=out_path,
        report_path=rep_path,
        theta=theta,
        max_plies=max_plies,
        max_sets=max_sets,
        max_table_len=max_table_len,
        custom_angles=custom_angles,
        sep_mm=sep_mm,
        no_slp=no_slp,
    )

    t0 = time.perf_counter()
    with open(log_path, "w", encoding="utf-8") as lf:
        lf.write(f"$ {_fmt_cmd(cmd)}\n\n")
        lf.flush()
        proc = subprocess.run(
            cmd,
            cwd=str(repo_root),
            stdout=lf,
            stderr=subprocess.STDOUT,
            env=_child_env(single_blas=True),
            check=False,
        )
    wall_s = round(time.perf_counter() - t0, 2)

    report_doc: dict[str, Any] = {}
    if rep_path.is_file():
        try:
            report_doc = json.loads(rep_path.read_text(encoding="utf-8-sig"))
        except Exception:
            report_doc = {}

    eff_theta = float(report_doc.get("theta", 0.0 if theta == "auto" else float(theta)))
    val = validate_output_both(
        repo_root,
        input_path,
        out_path,
        mode=mode,
        theta=eff_theta,
        max_plies=max_plies,
        max_sets=max_sets,
        max_table_len=max_table_len,
        custom_angles=custom_angles,
        processing_time_s=wall_s,
    )

    metrics = val.get("metrics") or report_doc.get("metrics") or {}
    strict_ok = bool(val["strict_ok"] and proc.returncode == 0)
    official_ok = bool(val["official_ok"])
    fabric_m = float(metrics.get("total_fabric_m", math.inf) or math.inf)
    eta_pct = float(metrics.get("order_efficiency_pct", 0.0) or 0.0)
    n_spreads = int(metrics.get("n_spreads", 10**9) or 10**9)
    n_markers = int(metrics.get("n_markers", 10**9) or 10**9)
    plans_list = report_doc.get("plans")
    n_plans = len(plans_list) if isinstance(plans_list, list) else 0

    print(
        f"[SEED {seed}] strict={'PASS' if strict_ok else 'FAIL'} "
        f"official={'PASS' if official_ok else 'FAIL'} | "
        f"eta={eta_pct:.4f}% fabric={fabric_m:.3f}m "
        f"markers={n_markers} spreads={n_spreads} plans={n_plans} wall={wall_s:.1f}s",
        flush=True,
    )

    return {
        "seed": seed,
        "returncode": int(proc.returncode),
        "wall_s": wall_s,
        "workers": workers,
        "theta": eff_theta,
        "strict_ok": strict_ok,
        "official_ok": official_ok,
        "strict_violations": val.get("strict_violations") or [],
        "official_violations": val.get("official_violations") or [],
        "metrics": metrics,
        "report": report_doc,
        "fabric_m": fabric_m,
        "eta_pct": eta_pct,
        "n_spreads": n_spreads,
        "n_markers": n_markers,
        "n_plans": n_plans,
        "out_path": out_path,
        "report_path": rep_path,
        "log_path": log_path,
    }


def _seed_rank_key(r: dict[str, Any]) -> tuple[int, int, float, int, int, int]:
    """Lowest key wins: strict valid > official valid > lowest fabric_m > fewer spreads > fewer markers."""
    fab = r["fabric_m"] if (isinstance(r["fabric_m"], (int, float)) and math.isfinite(r["fabric_m"]) and r["fabric_m"] > 0) else 1e18
    return (
        0 if r["strict_ok"] else 1,
        0 if r["official_ok"] else 1,
        round(fab, 6),
        int(r["n_spreads"]),
        int(r["n_markers"]),
        int(r["seed"]),
    )


def _print_competition_summary(
    input_path: Path,
    mode: str,
    winner: dict[str, Any],
    all_runs: list[dict[str, Any]],
    final_out: Path,
    final_rep: Path,
) -> None:
    m = winner.get("metrics") or {}
    rep = winner.get("report") or {}
    eff_lim = rep.get("effective_limits") or {}
    prop_lim = rep.get("proposed_limits") or {}
    strict_badge = "PASS / ĐẠT (strict 1e-6 mm²)" if winner["strict_ok"] else "FAIL / KHÔNG ĐẠT"
    off_badge = "PASS / ĐẠT (official 0.01 mm)" if winner["official_ok"] else "FAIL / KHÔNG ĐẠT"

    print("\n" + "=" * 78)
    print("BOLT-5 FINALS COMPETITION SUMMARY / KẾT QUẢ GIẢI ĐƠN HÀNG")
    print("=" * 78)
    print(f"Đơn hàng (Input)    : {input_path.name}  |  Chế độ (Mode): {mode}  |  Theta: {winner['theta']:g}°")
    if len(all_runs) > 1:
        print(f"Multi-seed race     : {len(all_runs)} seeds -> WINNER = seed {winner['seed']}")
        print("  Seed | Strict | Official | Eff (%)  | Fabric (m) | Markers | Spreads | Wall (s)")
        print("  -----+--------+----------+----------+------------+---------+---------+---------")
        for r in sorted(all_runs, key=lambda x: x["seed"]):
            mark = "*" if r["seed"] == winner["seed"] else " "
            fab_s = f"{r['fabric_m']:.3f}" if math.isfinite(r["fabric_m"]) else "N/A"
            print(
                f" {mark}{r['seed']:>4} | {'PASS' if r['strict_ok'] else 'FAIL':<6} | "
                f"{'PASS' if r['official_ok'] else 'FAIL':<8} | {r['eta_pct']:>7.4f}% | "
                f"{fab_s:>10} | {r['n_markers']:>7} | {r['n_spreads']:>7} | {r['wall_s']:>7.1f}"
            )
    print(f"Strict Checker      : {strict_badge}")
    print(f"Official Checker    : {off_badge}")
    print(f"Chiến lược tốt nhất : {rep.get('best_strategy', 'N/A')}  |  Số phương án (Plans): {winner['n_plans']}")
    print("-" * 78)
    print("8 CHỈ SỐ KPI CHÍNH THỨC (OFFICIAL 8 KPIs):")
    print(f"  1. Số sơ đồ (n_markers)              : {m.get('n_markers', 'N/A')}")
    print(f"  2. Tổng số bàn trải (n_spreads)      : {m.get('n_spreads', 'N/A')}")

    ml = m.get("marker_length_m") or {}
    me = m.get("marker_efficiency_pct") or {}
    if isinstance(ml, dict) and ml:
        ml_str = ", ".join(f"M{k}={float(v):.3f}m" for k, v in ml.items())
        me_str = ", ".join(f"M{k}={float(me.get(k, 0.0)):.2f}%" for k in ml)
        print(f"  3. Chiều dài từng sơ đồ              : {ml_str}")
        print(f"  4. Hiệu suất từng sơ đồ              : {me_str}")
    else:
        print("  3. Chiều dài từng sơ đồ              : N/A")
        print("  4. Hiệu suất từng sơ đồ              : N/A")

    print(f"     -> Hiệu suất toàn đơn hàng (η)    : {float(m.get('order_efficiency_pct', 0.0)):.4f}%")
    print(f"  5. Tổng chiều dài vải (total_fabric) : {float(m.get('total_fabric_m', 0.0)):.4f} m")
    print(f"  6. Định mức TB / SP (avg/product)    : {float(m.get('consumption_avg_m_per_product', 0.0)):.4f} m/SP")
    cps = m.get("consumption_per_size_m") or {}
    if isinstance(cps, dict) and cps:
        cps_str = ", ".join(f"{s}={float(v):.4f}m" for s, v in cps.items())
        print(f"     Định mức theo từng size           : {cps_str}")
    print(f"  7. Tổng vải hao hụt (waste_m)        : {float(m.get('waste_m', 0.0)):.4f} m")
    proc_min = m.get("processing_time_min")
    proc_str = f"{float(proc_min):.3f} phút" if proc_min is not None else "N/A"
    print(f"  8. Thời gian xử lý (processing_time) : {proc_str} (wall={winner['wall_s']:.1f}s)")

    if eff_lim or prop_lim:
        print("-" * 78)
        print(f"Giới hạn hiệu lực (effective_limits) : {eff_lim}")
        print(f"Giới hạn đề xuất  (proposed_limits)  : {prop_lim}")

    if winner["strict_violations"]:
        print("-" * 78)
        print("VIOLATIONS (strict):")
        for v in winner["strict_violations"][:10]:
            print(f"  - {v}")

    print("-" * 78)
    print(f"Output JSON : {final_out}")
    print(f"Report JSON : {final_rep}")
    print("=" * 78)


def run_single_order_mode(args: argparse.Namespace, repo_root: Path) -> int:
    input_path = _resolve_repo_path(args.input, repo_root)
    if not input_path.is_file():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        return 2

    mode = args.mode
    n_seeds = max(1, int(args.multi_seed))
    seeds = [int(args.seed) + i for i in range(n_seeds)]
    total_cpus = int(args.cpus or os.cpu_count() or 4)
    par_seeds, workers_per_seed = compute_single_order_partition(
        total_cpus,
        multi_seed=n_seeds,
        workers_override=args.workers,
        max_workers=args.max_workers,
    )
    slots_per_seed = max(1, workers_per_seed // THREADS_PER_SPARROW_SLOT)
    used_cpus = par_seeds * workers_per_seed

    out_dir = _resolve_repo_path(
        args.out_dir or f"b200_single_{input_path.stem}_{mode}", repo_root
    )
    final_out = out_dir / "OUT.json"
    final_rep = out_dir / "REPORT.json"

    rust_info = ensure_rust_kernel(
        repo_root,
        rebuild=args.rebuild_rust,
        skip_build=args.no_rust_build,
        dry_run=args.dry_run,
    )

    print("=" * 78)
    print("BOLT-5 B200 SINGLE-ORDER COMPETITION MODE" + (" [DRY-RUN]" if args.dry_run else ""))
    print("=" * 78)
    print(f"Input order      : {input_path}")
    print(f"Mode / Profile   : {mode} / {args.profile} (budget={args.time_budget:g}s, theta={args.theta})")
    print(
        f"User limits      : max_width={args.max_width}, max_plies={args.max_plies}, max_sets={args.max_sets}, "
        f"max_table_len={args.max_table_len}, custom_angles={args.custom_angles}"
    )
    print(
        f"CPU allocation   : {total_cpus} cores detected -> {par_seeds} parallel seed(s) x "
        f"{workers_per_seed} workers ({slots_per_seed} Sparrow slots/seed) = "
        f"{used_cpus}/{total_cpus} cores"
    )
    print(f"Seeds            : {seeds} (multi_seed={n_seeds})")
    print(f"Output dir       : {out_dir}")
    print(f"Rust kernel      : {rust_info['status']} ({RUST_LIB_REL})")
    if rust_info["status"].startswith("dry_run"):
        print(f"  build cmd      : {_fmt_cmd(rust_info['cmd'])}")
    print("=" * 78)

    if args.dry_run:
        preview_in = (
            out_dir / "inputs" / f"{input_path.stem}_W{int(round(args.max_width))}.json"
            if args.max_width is not None
            else input_path
        )
        print("\nPipeline command(s):")
        for s in seeds:
            s_dir = out_dir / f"seed_{s}"
            cmd = build_pipeline_cmd(
                preview_in,
                mode=mode,
                profile=args.profile,
                time_budget=args.time_budget,
                seed=s,
                workers=workers_per_seed,
                out_path=s_dir / "OUT.json",
                report_path=s_dir / "REPORT.json",
                theta=args.theta,
                max_plies=args.max_plies,
                max_sets=args.max_sets,
                max_table_len=args.max_table_len,
                custom_angles=args.custom_angles,
                sep_mm=args.sep_mm,
                no_slp=args.no_slp,
            )
            print(f"  [seed {s}] {_fmt_cmd(cmd)}")
        print("\nPost-run steps     : strict + official 0.01mm checker on every seed")
        if n_seeds > 1:
            print(f"Winner selection   : strictly valid, lowest total_fabric_m -> copy to {final_out}")
        print(f"Final outputs      : {final_out}  &  {final_rep}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    eff_input_path, _, _ = _prepare_capped_input(input_path, args.max_width, out_dir / "inputs", case_name=input_path.stem)
    results: list[dict[str, Any]] = []

    if n_seeds == 1:
        results.append(
            _run_single_seed(
                repo_root,
                eff_input_path,
                mode=mode,
                profile=args.profile,
                time_budget=args.time_budget,
                seed=seeds[0],
                workers=workers_per_seed,
                seed_dir=out_dir / f"seed_{seeds[0]}",
                theta=args.theta,
                max_plies=args.max_plies,
                max_sets=args.max_sets,
                max_table_len=args.max_table_len,
                custom_angles=args.custom_angles,
                sep_mm=args.sep_mm,
                no_slp=args.no_slp,
            )
        )
    else:
        with ThreadPoolExecutor(max_workers=par_seeds) as pool:
            futs = [
                pool.submit(
                    _run_single_seed,
                    repo_root,
                    eff_input_path,
                    mode=mode,
                    profile=args.profile,
                    time_budget=args.time_budget,
                    seed=s,
                    workers=workers_per_seed,
                    seed_dir=out_dir / f"seed_{s}",
                    theta=args.theta,
                    max_plies=args.max_plies,
                    max_sets=args.max_sets,
                    max_table_len=args.max_table_len,
                    custom_angles=args.custom_angles,
                    sep_mm=args.sep_mm,
                    no_slp=args.no_slp,
                )
                for s in seeds
            ]
            for fut in as_completed(futs):
                results.append(fut.result())

    eligible = [r for r in results if r["strict_ok"] and r["official_ok"]
                and r["out_path"].is_file() and r["report_path"].is_file()]
    if not eligible:
        print(f"No seed produced a complete, validated result. See seed logs in {out_dir}. "
              "Any existing final files are from an earlier run.", file=sys.stderr)
        return 1
    winner = min(eligible, key=_seed_rank_key)
    shutil.copy2(winner["out_path"], final_out)
    shutil.copy2(winner["report_path"], final_rep)

    _print_competition_summary(input_path, mode, winner, results, final_out, final_rep)
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="python tools/run_b200_bench.py",
        description="BOLT-5 B200 multi-core benchmark & Finals single-order orchestrator.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    mode_grp = ap.add_mutually_exclusive_group(required=True)
    mode_grp.add_argument(
        "--benchmark",
        action="store_true",
        help="Run Full Benchmark Mode across the 10 official datasets x selected modes",
    )
    mode_grp.add_argument(
        "--input",
        default=None,
        help="Run Single-Order Competition Mode on a single order JSON file",
    )

    # Shared solver options
    ap.add_argument("--profile", default="max", choices=PROFILES, help="BOLT-5 solver profile")
    ap.add_argument("--time-budget", type=float, default=240.0, help="Time budget per solve in seconds")
    ap.add_argument("--theta", default="0", help="Base orientation angle in degrees (or 'auto')")
    ap.add_argument("--seed", type=int, default=0, help="Base random seed")
    ap.add_argument("--out-dir", default=None, help="Directory for outputs, logs, and reports")
    ap.add_argument("--sep-mm", type=float, default=None, help="Optional piece separation clearance override (mm)")
    ap.add_argument("--no-slp", action="store_true", help="Disable post-search 3-stage compaction finisher")
    ap.add_argument(
        "--max-width",
        type=float,
        default=None,
        help="Optional fabric width cap in mm (e.g. 1450 -> W=min(W,1450) via temp copy)",
    )
    ap.add_argument("--max-plies", type=int, default=None, help="User/rule limit: max plies per spread (e.g. 80)")
    ap.add_argument("--max-sets", type=int, default=None, help="User/rule limit: max sets per marker")
    ap.add_argument("--max-table-len", type=float, default=None, help="User/rule limit: max table length in mm (e.g. 8000)")

    # CPU & Rust controls
    ap.add_argument(
        "--cpus",
        type=int,
        default=None,
        help="Override detected os.cpu_count() (useful for pinning or --dry-run testing)",
    )
    ap.add_argument("--rebuild-rust", action="store_true", help="Force recompile finals_core/nesting/libfast_v2.so")
    ap.add_argument("--no-rust-build", action="store_true", help="Skip automatic libfast_v2.so build check")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="Print core partitioning & exact commands without executing solves (zero external deps)",
    )
    ap.add_argument("--verbose", action="store_true", help="List every command in --dry-run benchmark mode")

    # Full Benchmark Mode options
    bench_grp = ap.add_argument_group("Full Benchmark Mode (--benchmark)")
    bench_grp.add_argument("--data-dir", default="finals_data", help="Directory containing official dataset JSONs")
    bench_grp.add_argument(
        "--cases",
        nargs="+",
        default=None,
        help="Optional subset of dataset stems to run (default: all 10 official datasets)",
    )
    bench_grp.add_argument(
        "--modes",
        nargs="+",
        default=list(MODES),
        choices=MODES,
        help="Orientation modes to benchmark",
    )
    bench_grp.add_argument("--seeds", nargs="+", type=int, default=[0], help="Seed(s) to run per (case, mode)")
    bench_grp.add_argument(
        "--parallel-cases",
        type=int,
        default=None,
        help="Number of concurrent (case, mode) jobs (default: auto from CPU count)",
    )
    bench_grp.add_argument(
        "--workers-per-case",
        type=int,
        default=None,
        help="Worker threads per job (default: auto 8-16 cores/job)",
    )
    bench_grp.add_argument(
        "--baseline",
        default=str(DEFAULT_BASELINE_REL),
        help="Baseline JSON for tools/compare_vs_bolt_core.py",
    )
    bench_grp.add_argument("--label-new", default=None, help="Custom display label in summary_b200.md")
    bench_grp.add_argument(
        "--resume",
        action="store_true",
        help="Skip (case, mode, seed) shards that already passed strict & official checks in --out-dir",
    )

    # Single-Order Competition Mode options
    single_grp = ap.add_argument_group("Single-Order Competition Mode (--input)")
    single_grp.add_argument("--mode", default="free_180", choices=MODES, help="Orientation mode for single order")
    single_grp.add_argument("--workers", type=int, default=None, help="Explicit worker threads per seed")
    single_grp.add_argument(
        "--max-workers",
        type=int,
        default=DEFAULT_SINGLE_MAX_WORKERS,
        help="Auto-allocation cap per seed (32 threads = 16 parallel Sparrow slots)",
    )
    single_grp.add_argument(
        "--multi-seed",
        type=int,
        default=1,
        help="Run N seeds in parallel and pick the strictly valid lowest-fabric winner",
    )
    single_grp.add_argument(
        "--custom-angles",
        default=None,
        help="User custom piece angles (JSON string or file path, for free_180)",
    )
    return ap


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.benchmark:
        return run_benchmark_mode(args, REPO_ROOT)
    return run_single_order_mode(args, REPO_ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
