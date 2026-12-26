"""Paired GitHub Actions benchmark runner for BOLT-Z300 vs HYBRID V1-300s.

Compatible with both bench_rap.py schema and tools/gha_orchestrator verification
(emits out/pair.json and out/output_hashes.json).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time

CHECKER_SHA256 = "532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_cpu_model() -> str:
    p = Path("/proc/cpuinfo")
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def read_mem_total() -> str:
    p = Path("/proc/meminfo")
    if p.is_file():
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        if lines:
            return lines[0]
    return "unknown"


def verify_payload_hashes(root: Path) -> tuple[str, int]:
    manifest_path = root / "payload_hashes.json"
    if not manifest_path.is_file():
        raise RuntimeError("Missing payload_hashes.json in unpacked workspace")
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    checked = 0
    for rel, expected in manifest.items():
        p = root / rel
        if not p.is_file():
            raise RuntimeError(f"Missing frozen payload file: {rel}")
        actual = sha256_file(p)
        if actual != expected:
            raise RuntimeError(f"Payload SHA mismatch for {rel}: {actual} != {expected}")
        checked += 1
    return sha256_bytes(raw), checked


def run_one_method(
    *,
    root: Path,
    method: str,
    script: Path,
    inp: Path,
    inp_sha: str,
    checker_path: Path,
    work_dir: Path,
    budget_s: int,
    seed: int,
) -> dict:
    work_dir.mkdir(parents=True, exist_ok=True)
    sol_path = work_dir / "solution.json"
    events_path = work_dir / "events.jsonl"
    stdout_path = work_dir / "stdout.log"

    cmd = [
        sys.executable,
        "-B",
        "-u",
        str(script),
        str(inp),
        str(sol_path),
        str(events_path),
        str(budget_s),
        str(seed),
    ]

    env = dict(os.environ)
    if method == "trial":
        patched = str(root / "patched")
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{patched}:{existing}" if existing else patched
    else:
        # Keep v1_300 environment identical to HYBRID_V1_BTC300 (compare.py sets patched for 2B only).
        env.pop("PYTHONPATH", None)

    with stdout_path.open("wb") as log_fh:
        start = time.monotonic()
        proc = subprocess.Popen(
            cmd,
            start_new_session=True,
            cwd=work_dir,
            env=env,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
        )
        timeout = False
        try:
            proc.wait(timeout=max(0.001, float(budget_s) - (time.monotonic() - start)))
        except subprocess.TimeoutExpired:
            timeout = True
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
    wall = time.monotonic() - start

    if sha256_file(inp) != inp_sha:
        raise RuntimeError(f"Input drift detected after running {method}")
    if sha256_file(checker_path) != CHECKER_SHA256:
        raise RuntimeError(f"Checker drift detected after running {method}")

    verdict: dict = {}
    if sol_path.is_file():
        grade = subprocess.run(
            [sys.executable, "-B", str(root / "grade.py"), str(inp), str(sol_path)],
            cwd=root,
            capture_output=True,
            timeout=180,
        )
        (work_dir / "grade.log").write_bytes(grade.stdout + b"\n" + grade.stderr)
        if grade.returncode != 0:
            raise RuntimeError(f"Grader error for {method}: rc={grade.returncode}")
        verdict = json.loads(grade.stdout.decode("utf-8"))

    ok = bool(
        verdict.get("valid")
        and verdict.get("margin_ok")
        and not timeout
        and proc.returncode == 0
        and wall <= float(budget_s)
    )
    return {
        "wall": round(float(wall), 4),
        "timeout": bool(timeout),
        "rc": int(proc.returncode),
        "valid": ok,
        "n": int(verdict["n"]) if ok else 0,
        "u": float(verdict["utilization"]) if ok else 0.0,
        "min_gap_lb_mm": verdict.get("min_gap_lb_mm"),
        "verdict": verdict,
    }


def write_output_hashes(out_dir: Path) -> None:
    hashes: dict[str, str] = {}
    for p in sorted(out_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(out_dir).as_posix()
        if rel in {"output_hashes.json", "process.log"}:
            continue
        hashes[rel] = sha256_file(p)
    (out_dir / "output_hashes.json").write_text(
        json.dumps(hashes, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    if len(sys.argv) != 4:
        print("Usage: python pair_runner.py <plan.json> <job_id> <out_dir>", file=sys.stderr)
        return 2

    if sys.platform != "linux" or os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("pair_runner.py must run on GitHub Actions Linux runners only")

    plan_path = Path(sys.argv[1]).resolve()
    job_id = sys.argv[2]
    out_dir = Path(sys.argv[3]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    root = Path.cwd().resolve()

    payload_sha, checked_files = verify_payload_hashes(root)
    checker_path = root / "frozen" / "checker" / "checker.py"
    if sha256_file(checker_path) != CHECKER_SHA256:
        raise RuntimeError("Checker SHA mismatch")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan["checker"] != CHECKER_SHA256:
        raise RuntimeError("Plan checker hash mismatch")
    spec = next((x for x in plan["jobs"] if x["job"] == job_id), None)
    if spec is None:
        raise RuntimeError(f"Job {job_id!r} not found in {plan_path}")

    inp = root / "in" / f"{spec['case']}.json"
    if sha256_file(inp) != spec["sha256"]:
        raise RuntimeError(f"Input SHA mismatch for {spec['case']}")

    # Pin exact 3 CPUs matching V1-300s protocol.
    cores = sorted(os.sched_getaffinity(0))[: int(plan["cpus"])]
    if len(cores) != int(plan["cpus"]) or len(cores) != 3:
        raise RuntimeError(f"Expected 3 CPUs, got {cores}")
    os.sched_setaffinity(0, cores)

    # Keep temporary solver working directories OUTSIDE out_dir so only clean
    # outputs/logs/solutions get archived in result.enc.
    run_tmp = root / "_run_tmp" / job_id
    run_tmp.mkdir(parents=True, exist_ok=True)

    method_scripts = {
        "v1": root / "v1_300.py",
        "trial": root / "trial.py",
    }

    shard_plan = json.loads((root / "shard_plan.json").read_text(encoding="utf-8"))
    row = {
        "job": job_id,
        "spec": spec,
        "budget": int(plan["budget"]),
        "checker": CHECKER_SHA256,
        "freeze": shard_plan.get("manifest_sha256") or payload_sha,
        "shard_payload_sha": payload_sha,
        "verified_payload_files": checked_files,
        "plan_sha": sha256_file(plan_path),
        "cores": cores,
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "repo": os.environ.get("GITHUB_REPOSITORY"),
        "cpu": read_cpu_model(),
        "ram": read_mem_total(),
    }

    print(
        f"[pair_runner] job={job_id} case={spec['case']} seed={spec['seed']} "
        f"order={spec['order']} budget={plan['budget']}s cores={cores}",
        flush=True,
    )

    for method in spec["order"]:
        m_work = run_tmp / method
        res = run_one_method(
            root=root,
            method=method,
            script=method_scripts[method],
            inp=inp,
            inp_sha=spec["sha256"],
            checker_path=checker_path,
            work_dir=m_work,
            budget_s=int(plan["budget"]),
            seed=int(spec["seed"]),
        )
        row[method] = res
        print(
            f"[pair_runner]   {method}: valid={res['valid']} n={res['n']} "
            f"u={res['u']:.6f} wall={res['wall']:.2f}s gap_lb={res['min_gap_lb_mm']}",
            flush=True,
        )

        # Copy compact diagnostic artifacts into out_dir/<method>/ for collection.
        dst_m = out_dir / method
        dst_m.mkdir(parents=True, exist_ok=True)
        for fname in (
            "events.jsonl",
            "stdout.log",
            "grade.log",
            "solution.json",
            "v1_tile.log",
            "v1_H_base.log",
            "v1_H_ext.log",
        ):
            src_f = m_work / fname
            if src_f.is_file():
                (dst_m / fname).write_bytes(src_f.read_bytes())

    v1_res, tr_res = row["v1"], row["trial"]
    row["dn"] = int(tr_res["n"] - v1_res["n"])
    row["dp"] = round(100.0 * (tr_res["u"] - v1_res["u"]), 6)
    row["saved_mm2"] = round(9000000.0 * (tr_res["u"] - v1_res["u"]), 3)

    (out_dir / "pair.json").write_text(
        json.dumps(row, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    write_output_hashes(out_dir)
    print(
        f"[pair_runner] DONE job={job_id}: v1={v1_res['n']} trial={tr_res['n']} "
        f"dn={row['dn']:+d} dp={row['dp']:+.4f}pp",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
