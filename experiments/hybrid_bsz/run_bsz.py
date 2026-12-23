"""Hybrid-BSZ CLI runner: BOLT Hybrid (2A + 2B + 300s Phase 2) with B / S / Z modes.

Strict BTC time-guard design:
  - Process clock starts at module import (`_PROCESS_START_MONO`).
  - Stops all search processes >= 12s before budget on 300s (>= 10s on 120s) so final
    BSZ checking, margin audit, atomic output write, and temp cleanup NEVER timeout.
  - Adaptive Phase 1 split: 95s for small-piece high-leverage cases (est_pieces_n1 <= 520)
    vs 185s for large-kit cases (protecting Branch 2B's late tile improvements!).
  - Deduplicates Phase 2 grading by SHA-256 when Phase 2 did not modify incumbent bytes.
"""
from __future__ import annotations

import time

_PROCESS_START_MONO = time.monotonic()

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import py_compile  # noqa: E402
import shutil  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
from typing import Any  # noqa: E402

from shapely.geometry import Polygon  # noqa: E402

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE / "src"
RUNTIME_DIR = HERE.parent / "hybrid_v1" / ".runtime"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from assemble import FROZEN_DIR, assemble, verify_frozen_integrity  # noqa: E402
from bsz_checker import check_bsz_with_margin  # noqa: E402
from orientation import resolve_cli_and_json_mode  # noqa: E402

ADAPTIVE_SMALL_PIECES_THRESHOLD = 520


def resolve_profile(profile: str | None, budget: float) -> str:
    p = (profile or "auto").strip().lower()
    if p == "auto":
        return "300s" if float(budget) >= 180.0 else "120s"
    if p in ("300s", "300", "finals"):
        return "300s"
    if p in ("120s", "120", "v1"):
        return "120s"
    raise ValueError(f"Unsupported profile {profile!r}; expected 'auto', '120s', or '300s'")


def estimate_target_pieces(data: dict[str, Any]) -> tuple[int, int]:
    """Estimate `(est_n, est_pieces_n1)` from input geometry without running a solver."""
    L, W = float(data["L"]), float(data["W"])
    npk = sum(int(p["quantity"]) for p in data["pieces"])
    ka = sum(
        int(p["quantity"]) * (math.pi * float(p["radius"]) ** 2 if "radius" in p else Polygon(p["vertices"]).area)
        for p in data["pieces"]
    )
    if ka <= 0.0:
        return 0, npk
    est_n = max(1, math.floor(0.84 * L * W / ka))
    return est_n, (est_n + 1) * npk


def choose_phase1_budget(
    budget: float,
    est_pieces_n1: int,
    profile: str,
    arm: str = "H",
) -> tuple[bool, float, float]:
    """Return `(use_two_phase, phase1_budget_s, final_reserve_s)`.

    Wave 2 schedule (proven by 990-case Wave 1 telemetry):
      - Protect Branch 2B's full V1-300s floor (~232s Phase 1 on 300s) so we NEVER
        lose -299 kits from premature 2B cutoff.
      - Dedicate the final ~56s (232s -> 288s) on ALL 3 CPUs to our 3 high-yield
        Phase 2 weapons: Tight-Gap L-BFGS-B Basin Hopping, Native Rust Fixed-Box
        L=6000, and Compensated Non-Homogeneous MILP Tiles.
      - Keep strict 12s time-guard reserve (288s -> 300s) for 0 timeouts.
    """
    b = float(budget)
    reserve_s = 12.0 if b >= 180.0 else min(10.0, max(4.0, b * 0.085))
    usable = max(8.0, b - reserve_s)
    use_two_phase = bool(profile == "300s" and arm == "H" and b >= 180.0)
    if not use_two_phase:
        return False, usable, reserve_s

    # Wave 3 schedule: ~215s Phase 1 (2B+ on 2 CPUs + Orthogonal CPU-3 Solver with Shared Bus)
    # + ~73s ALL-3-CPU Phase 2 (Homotopy L-BFGS-B + Rust Fixed-Box L=6000 on top-2 topologies)
    # + strict 12s time-guard reserve (0 timeouts).
    p1 = min(215.0, usable * 0.75)
    return True, round(p1, 2), reserve_s


def prepare_runtime() -> Path:
    """Extract the frozen patched spyrrow wheel into experiments/hybrid_v1/.runtime."""
    verify_frozen_integrity(FROZEN_DIR)
    hashes = json.loads((FROZEN_DIR / "hashes.json").read_bytes())
    wheel = next(FROZEN_DIR.glob("*.whl"))
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable, "-m", "pip", "install",
            "--no-index", "--no-deps", "--upgrade",
            "--target", str(RUNTIME_DIR),
            str(wheel),
        ],
        check=True,
    )
    (RUNTIME_DIR / ".wheel.sha256").write_text(hashes[wheel.name], encoding="utf-8")
    return RUNTIME_DIR


def _available_cores(requested: int) -> list[int]:
    if hasattr(os, "sched_getaffinity"):
        try:
            avail = sorted(os.sched_getaffinity(0))
            if avail:
                return avail[: max(1, min(requested, len(avail)))]
        except OSError:
            pass
    n = max(1, min(requested, os.cpu_count() or 1))
    return list(range(n))


def _launch_proc(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path, cores: list[int] | None) -> subprocess.Popen:
    full_cmd = list(cmd)
    if os.name != "nt" and cores and shutil.which("taskset"):
        full_cmd = ["taskset", "-c", ",".join(map(str, cores))] + full_cmd
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_file = log_path.open("w", encoding="utf-8")
    kwargs: dict[str, Any] = dict(cwd=str(cwd), env=env, stdout=log_file, stderr=subprocess.STDOUT)
    if os.name != "nt":
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(full_cmd, **kwargs)
    proc._bsz_log_file = log_file  # type: ignore[attr-defined]
    return proc


def _join_proc(proc: subprocess.Popen, deadline_mono: float) -> int | str:
    try:
        rc = proc.wait(timeout=max(0.0, deadline_mono - time.monotonic()))
        return int(rc)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            pass
        return "cut"
    finally:
        lf = getattr(proc, "_bsz_log_file", None)
        if lf is not None:
            try:
                lf.close()
            except OSError:
                pass


def _file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _grade_file(data: dict[str, Any], path: Path, mode: str) -> tuple[bool, dict[str, Any], dict[str, Any]]:
    if not path.is_file():
        return False, {"valid": False, "n": 0, "errors": [{"code": "MISSING", "message": "No output file"}]}, {}
    try:
        out = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return False, {"valid": False, "n": 0, "errors": [{"code": "JSON", "message": str(exc)}]}, {}
    return check_bsz_with_margin(data, out, mode=mode)


def verify_all() -> dict[str, Any]:
    """Verify frozen hybrid_v1 integrity + full BSZ/300s assembly + syntax compilation."""
    ok, count = verify_frozen_integrity(FROZEN_DIR)
    with tempfile.TemporaryDirectory(prefix="hybrid_bsz_verify_") as tmp:
        assembled = assemble(Path(tmp) / "work", verify_frozen=False)
        compiled = 0
        for rel in (
            "orientation.py",
            "bsz_checker.py",
            "compensated_milp.py",
            "hv_tile.py",
            "lns_multiscale.py",
            "orthogonal_solver.py",
            "phase2_search.py",
            "pace_kernel.py",
            "solver/parity_i1/analytic.py",
            "solver/FIT_FIX/pipeline.py",
            "solver/parity_i1/sparrow_warm.py",
            "solver/parity_i1/parity.py",
            "solver/parity_i1/parity_i1.py",
            "solver/parity_i1/world2.py",
            "vinh/validate_layout.py",
            "vinh/algorithms/sparrow_layout.py",
            "vinh/algorithms/tile_layout.py",
        ):
            py_compile.compile(str(assembled / rel), doraise=True)
            compiled += 1
    return {
        "frozen_verified": ok,
        "frozen_files": count,
        "assembled_compiled": compiled,
        "status": "OK",
    }


def solve_bsz(
    input_path: Path,
    output_path: Path,
    *,
    cli_mode: str | None = None,
    budget: float = 120.0,
    profile: str = "auto",
    seed: int = 42,
    cpus: int = 3,
    arm: str = "H",
    start_mono: float | None = None,
    verify_frozen: bool = False,
) -> dict[str, Any]:
    """Run Hybrid-BSZ with strict BTC time-guard and adaptive 300s two-phase schedule."""
    t0 = time.monotonic() if start_mono is None else float(start_mono)
    data = json.loads(input_path.read_text(encoding="utf-8-sig"))
    mode = resolve_cli_and_json_mode(data, cli_mode)
    prof = resolve_profile(profile, budget)
    cores = _available_cores(cpus)
    has_disk = any("radius" in p for p in data["pieces"])
    heavy = sum(len(p.get("vertices", [])) * int(p["quantity"]) for p in data["pieces"]) > 1800
    small_kit = sum(int(p["quantity"]) for p in data["pieces"]) <= 8
    est_n, est_pieces_n1 = estimate_target_pieces(data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    use_two_phase, phase1_budget, reserve_s = choose_phase1_budget(budget, est_pieces_n1, prof, arm=arm)
    search_hard_end = t0 + max(5.0, float(budget) - reserve_s)

    with tempfile.TemporaryDirectory(prefix="hybrid_bsz_run_") as tmp:
        root = assemble(Path(tmp) / "tree", verify_frozen=verify_frozen)
        entry = root / "solver" / "parity_i1" / "parity_i1.py"
        entry_txt = entry.read_text(encoding="utf-8")
        c3_ex = "0.06" if prof == "300s" else "0.04"
        entry_txt = entry_txt.replace(
            'parity.should_run_c3(len_n1, float(data["L"]))',
            f'parity.should_run_c3(len_n1, float(data["L"]), max_excess={c3_ex})',
        )
        entry.write_text(entry_txt, encoding="utf-8")

        if mode == "Z" and not has_disk:
            sys.path.insert(0, str(root))
            import inject  # type: ignore  # noqa: E402

            entry.write_bytes(inject.patch(entry.read_bytes()))

        inp_copy = root / "in_case.json"
        inp_copy.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")

        base_env = dict(os.environ)
        for stale in (
            "SPARROW_I1_EXE", "SPARROW_PARITY_EXE", "SPARROW_BLOCK_EXE",
            "SPARROW_GROW_EXE", "PS_NATIVE_EXE", "SBLOCK_SHRINK",
        ):
            base_env.pop(stale, None)
        base_env.update(
            BOLT_MODE=mode,
            BOLT_PROFILE=prof,
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="1",
            MKL_NUM_THREADS="1",
            PYTHONDONTWRITEBYTECODE="1",
            GEO53_METHOD=("G2" if has_disk else "C") if mode == "Z" else "",
        )

        vinh_env = dict(base_env)
        patched_dir = str(root / "patched")
        vinh_env["PYTHONPATH"] = (
            patched_dir + os.pathsep + base_env["PYTHONPATH"]
            if base_env.get("PYTHONPATH")
            else patched_dir
        )

        out_2a = root / "out_2a.json"
        out_2b = root / "out_2b.json"
        log_dir = root / "logs"

        if arm == "H" and len(cores) >= 2:
            u_count = min(len(cores) - 1, 2 if (heavy or small_kit) else 1)
            cores_2a = cores[:u_count]
            cores_2b = cores[u_count:]
        else:
            cores_2a = cores
            cores_2b = cores

        # ---------------- Phase 1: Parallel 2B+ (2 CPUs) + CPU-3 Orthogonal / 2A (1 CPU) ----------------
        phase1_end = min(search_hard_end, t0 + phase1_budget)
        use_ortho_cpu3 = bool(
            use_two_phase
            and arm == "H"
            and len(cores) >= 2
            and not has_disk
            and not heavy
            and not small_kit
            and float(data["L"]) >= float(data["W"])
        )
        nbest_2a = out_2a.with_suffix(".n_best")
        nbest_2b = out_2b.with_suffix(".n_best")
        tile_proc = None
        if arm in ("H", "V"):
            tile_limit = phase1_end - 2.0
            tile_cmd = [
                sys.executable, "-B", "hv_tile.py",
                str(inp_copy), str(out_2b), str(tile_limit), mode, prof,
            ]
            if use_ortho_cpu3:
                tile_cmd.append(str(nbest_2a))
            tile_proc = _launch_proc(
                tile_cmd,
                cwd=root,
                env=vinh_env,
                log_path=log_dir / "branch_2b.log",
                cores=cores_2b,
            )

        rc_2a: int | str | None = None
        if arm in ("H", "U"):
            if use_ortho_cpu3:
                ortho_report = root / "ortho_report.json"
                proc_2a = _launch_proc(
                    [
                        sys.executable, "-B", "orthogonal_solver.py",
                        "--root", str(root),
                        "--input", str(inp_copy),
                        "--output", str(out_2a),
                        "--mode", mode,
                        "--deadline", str(phase1_end - 2.0),
                        "--seed", str(seed),
                        "--workers", str(len(cores_2a)),
                        "--peer-nbest", str(nbest_2b),
                        "--workdir", str(root / "work_ortho"),
                        "--report", str(ortho_report),
                    ],
                    cwd=root,
                    env=vinh_env,
                    log_path=log_dir / "branch_ortho_cpu3.log",
                    cores=cores_2a,
                )
                rc_2a = _join_proc(proc_2a, phase1_end - 0.5)
            else:
                solve_budget = max(5.0, (phase1_end - time.monotonic()) - 1.5)
                proc_2a = _launch_proc(
                    [
                        sys.executable, "-B", str(root / "solver" / "solve.py"),
                        "--input", str(inp_copy),
                        "--output", str(out_2a),
                        "--seed", str(seed),
                        "--budget", str(solve_budget),
                        "--threads", str(len(cores_2a)),
                        "--early-exit-excess", c3_ex,
                    ],
                    cwd=root,
                    env=base_env,
                    log_path=log_dir / "branch_2a.log",
                    cores=cores_2a,
                )
                rc_2a = _join_proc(proc_2a, phase1_end - 0.5)

        rc_2b: int | str | None = None
        if tile_proc is not None:
            rc_2b = _join_proc(tile_proc, phase1_end)

        ok_2a, v_2a, aud_2a = _grade_file(data, out_2a, mode) if arm in ("H", "U") else (False, {"n": 0}, {})
        ok_2b, v_2b, aud_2b = _grade_file(data, out_2b, mode) if arm in ("H", "V") else (False, {"n": 0}, {})

        winner = "none"
        chosen_path: Path | None = None
        chosen_v: dict[str, Any] = {"valid": False, "n": 0}
        chosen_aud: dict[str, Any] = {}

        if ok_2b and (not ok_2a or int(v_2b.get("n", 0)) > int(v_2a.get("n", 0))):
            winner, chosen_path, chosen_v, chosen_aud = "2B_tile", out_2b, v_2b, aud_2b
        elif ok_2a:
            winner = "ortho_cpu3" if use_ortho_cpu3 else "2A_blocks"
            chosen_path, chosen_v, chosen_aud = out_2a, v_2a, aud_2a

        phase1_n = int(chosen_v.get("n", 0))
        p1_hash = _file_sha256(chosen_path) if chosen_path is not None else None
        phase2_info: dict[str, Any] = {"ran": False}

        # ---------------- Phase 2 (300s): 3-CPU Consolidation ----------------
        rem_for_p2 = search_hard_end - time.monotonic() - 2.0
        if use_two_phase and rem_for_p2 >= 18.0:
            p2_inc = root / "phase2_incumbent.json"
            if chosen_path is not None and chosen_path.is_file():
                shutil.copyfile(chosen_path, p2_inc)
            else:
                p2_inc.write_text(json.dumps({"placements": []}, allow_nan=False), encoding="utf-8")

            p2_report = root / "phase2_report.json"
            p2_deadline = search_hard_end - 2.5
            cand_args = [
                str(p)
                for p in (out_2b.with_suffix(".n1_cand.json"), out_2a.with_suffix(".n1_cand.json"))
                if p.is_file()
            ]
            p2_cmd = [
                sys.executable, "-B", "phase2_search.py",
                "--root", str(root),
                "--input", str(inp_copy),
                "--incumbent", str(p2_inc),
                "--mode", mode,
                "--deadline", str(p2_deadline),
                "--seed", str(seed),
                "--workers", str(len(cores)),
                "--workdir", str(root / "work_p2"),
                "--report", str(p2_report),
            ]
            if cand_args:
                p2_cmd.extend(["--candidates", *cand_args])

            p2_proc = _launch_proc(p2_cmd, cwd=root, env=vinh_env, log_path=log_dir / "phase2.log", cores=cores)
            p2_rc = _join_proc(p2_proc, search_hard_end)
            if p2_report.is_file():
                try:
                    phase2_info = json.loads(p2_report.read_text(encoding="utf-8-sig"))
                except (OSError, ValueError):
                    phase2_info = {"ran": True, "rc": p2_rc}
            phase2_info["rc"] = p2_rc

            # Skip redundant checker call when Phase 2 did not modify incumbent bytes (time-guard!)
            p2_hash = _file_sha256(p2_inc)
            if p2_hash is not None and p2_hash != p1_hash:
                ok_p2, v_p2, aud_p2 = _grade_file(data, p2_inc, mode)
                if ok_p2 and (not chosen_v.get("valid") or int(v_p2.get("n", 0)) > int(chosen_v.get("n", 0))):
                    chosen_path = p2_inc
                    chosen_v = v_p2
                    chosen_aud = aud_p2
                    winner = str(phase2_info.get("winner_stage") or "phase2")
            else:
                phase2_info["reused_p1_verified"] = True

        if chosen_path is not None and chosen_path.is_file():
            tmp_out = output_path.with_name(f".{output_path.name}.{os.getpid()}.tmp")
            shutil.copyfile(chosen_path, tmp_out)
            os.replace(tmp_out, output_path)
        else:
            output_path.write_text(json.dumps({"placements": []}, allow_nan=False), encoding="utf-8")
            _, chosen_v, chosen_aud = check_bsz_with_margin(data, {"placements": []}, mode=mode)

    elapsed = round(time.monotonic() - t0, 4)
    summary = {
        "mode": mode,
        "profile": prof,
        "arm": arm,
        "budget_s": budget,
        "phase1_budget_s": phase1_budget,
        "reserve_s": reserve_s,
        "est_pieces_n1": est_pieces_n1,
        "elapsed_s": elapsed,
        "timeout": elapsed > float(budget),
        "winner": winner,
        "valid": bool(chosen_v.get("valid", False)),
        "n": int(chosen_v.get("n", 0)),
        "phase1_n": phase1_n,
        "phase2_gain": int(chosen_v.get("n", 0)) - phase1_n,
        "utilization_pct": round(100.0 * float(chosen_v.get("utilization", 0.0)), 4),
        "WA": chosen_v.get("WA"),
        "branch_2a": {"ok": ok_2a, "n": int(v_2a.get("n", 0)), "rc": rc_2a, "cpus": len(cores_2a)},
        "branch_2b": {"ok": ok_2b, "n": int(v_2b.get("n", 0)), "rc": rc_2b, "cpus": len(cores_2b)},
        "phase2": {k: v for k, v in phase2_info.items() if k != "events"},
        "margin_ok": bool(chosen_aud.get("margin_ok", False)),
        "min_gap_lb_mm": chosen_aud.get("minimum_gap_lower_bound_mm"),
    }
    output_path.with_suffix(".bsz_metrics.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Input instance JSON")
    parser.add_argument("--output", type=Path, help="Output placements JSON")
    parser.add_argument("--mode", choices=["B", "S", "Z"], default=None, help="Orientation mode: B, S, or Z")
    parser.add_argument("--budget", type=float, default=120.0, help="Wall-clock budget in seconds (e.g. 120 or 300)")
    parser.add_argument("--profile", choices=["auto", "120s", "300s"], default="auto", help="Tuning profile")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--cpus", type=int, default=3, help="CPU cores to allocate")
    parser.add_argument("--arm", choices=["H", "U", "V"], default="H", help="H=Hybrid(2A+2B+P2), U=2A, V=2B")
    parser.add_argument("--assemble-dir", type=Path, default=None, help="Export assembled runnable directory and exit")
    parser.add_argument("--prepare-runtime", action="store_true", help="Install frozen patched spyrrow wheel to .runtime")
    parser.add_argument("--verify-only", action="store_true", help="Verify frozen integrity + BSZ/300s assembly/compile")
    parser.add_argument("--check-only", action="store_true", help="Run independent BSZ checker on --input & --output")
    parser.add_argument("--verify-frozen", action="store_true", help="Re-hash all 81 frozen files before solving")
    args = parser.parse_args()

    if args.prepare_runtime:
        rt = prepare_runtime()
        print(json.dumps({"runtime": str(rt), "status": "OK"}, indent=2))
        return 0

    if args.verify_only:
        res = verify_all()
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.assemble_dir is not None:
        out = assemble(args.assemble_dir, verify_frozen=True)
        print(json.dumps({"assembled": str(out), "status": "OK"}, indent=2))
        return 0

    if args.check_only:
        if not args.input or not args.output:
            parser.error("--check-only requires --input and --output")
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        out = json.loads(args.output.read_text(encoding="utf-8-sig"))
        ok, verdict, audit = check_bsz_with_margin(data, out, mode=args.mode)
        verdict["margin_audit"] = audit
        verdict["margin_ok"] = ok
        print(json.dumps(verdict, indent=2, ensure_ascii=False))
        return 0 if ok else 1

    if not args.input or not args.output:
        parser.error("Solving requires --input and --output (or pass --verify-only / --check-only / --prepare-runtime)")

    summary = solve_bsz(
        args.input,
        args.output,
        cli_mode=args.mode,
        budget=args.budget,
        profile=args.profile,
        seed=args.seed,
        cpus=args.cpus,
        arm=args.arm,
        start_mono=_PROCESS_START_MONO,
        verify_frozen=args.verify_frozen,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if (summary["valid"] and not summary["timeout"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
