"""Exact HYBRID V1 300s baseline adapter (HYBRID_V1_BTC300 protocol).

Usage:
    python v1_300.py <input.json> <output.json> <events.jsonl> <budget_s> <seed>

Applies the exact timing edits from HYBRID_V1_BTC300/run.py inside an isolated
per-run working directory so shared frozen payload files are never mutated.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

T0 = time.monotonic()
CHECKER_SHA256 = "532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_exact(text: str, old: str, new: str, count: int = 1) -> str:
    got = text.count(old)
    if got != count:
        raise AssertionError(f"Expected {count} occurrence(s) of {old!r}, got {got}")
    return text.replace(old, new)


def build_v1_300_workdir(frozen_dir: Path, patched_dir: Path, work_dir: Path, inp_path: Path, seed: int, budget: int) -> None:
    orig_hashes = json.loads((frozen_dir / "hashes.json").read_bytes())
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "out").mkdir(exist_ok=True)
    (work_dir / "in").mkdir(exist_ok=True)

    # Link or copy all frozen files; always copy files compare.py mutates in-place.
    mutated_in_place = {
        "compare.py",
        "solver/parity_i1/parity_i1.py",
        "solver/parity_i1/analytic.py",
    }
    new_hashes: dict[str, str] = {}
    for rel, expected_sha in orig_hashes.items():
        src = frozen_dir / rel
        raw = src.read_bytes()
        if sha256_bytes(raw) != expected_sha:
            raise RuntimeError(f"Frozen file hash mismatch for {rel}")
        dst = work_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in mutated_in_place:
            dst.write_bytes(raw)
        else:
            try:
                os.symlink(src.resolve(), dst)
            except OSError:
                shutil.copy2(src, dst)
        new_hashes[rel] = expected_sha

    # Symlink installed patched spyrrow directory.
    patched_dst = work_dir / "patched"
    if not patched_dst.exists():
        try:
            os.symlink(patched_dir.resolve(), patched_dst)
        except OSError:
            shutil.copytree(patched_dir, patched_dst)

    if budget == 300:
        # Exact HYBRID_V1_BTC300/run.py replacements.
        cmp_text = (work_dir / "compare.py").read_bytes().decode("utf-8-sig")
        for old, new, n in [
            ("budget=120,", "budget=300,", 1),
            ("str(dest)],120,cores", "str(dest)],300,cores", 1),
            ("t0+113)", "t0+282.5)", 1),
            ("'--budget','120'", "'--budget','300'", 1),
            ("116 if tile else 120", "290 if tile else 300", 1),
            ("116 if tile else 118.8", "290 if tile else 297.0", 2),
            ("t0+116.5", "t0+291.25", 1),
            ("if elapsed>120:", "if elapsed>300:", 1),
        ]:
            cmp_text = replace_exact(cmp_text, old, new, n)
        ast.parse(cmp_text)
        cmp_bytes = cmp_text.encode("utf-8")
        (work_dir / "compare.py").write_bytes(cmp_bytes)
        new_hashes["compare.py"] = sha256_bytes(cmp_bytes)

        p_rel = "solver/parity_i1/parity_i1.py"
        p_text = (work_dir / p_rel).read_bytes().decode("utf-8-sig")
        for old, new in [
            ("C3_HARD_END_S = 103.0", "C3_HARD_END_S = 257.5"),
            ("FINAL_HARD_END_S = 107.0", "FINAL_HARD_END_S = 267.5"),
            ("c1_cap = 60.0 if use_i1c", "c1_cap = 150.0 if use_i1c"),
        ]:
            p_text = replace_exact(p_text, old, new, 1)
        ast.parse(p_text)
        p_bytes = p_text.encode("utf-8")
        (work_dir / p_rel).write_bytes(p_bytes)
        new_hashes[p_rel] = sha256_bytes(p_bytes)
    elif budget != 120:
        raise ValueError(f"v1_300.py supports budget 300 or 120, got {budget}")

    assert new_hashes["checker/checker.py"] == CHECKER_SHA256
    (work_dir / "hashes.json").write_bytes(json.dumps(new_hashes, sort_keys=True).encode("utf-8"))

    # Stage input and single-case plan.json for compare.py.
    inp_bytes = inp_path.read_bytes()
    case_id = inp_path.stem
    (work_dir / "in" / f"{case_id}.json").write_bytes(inp_bytes)
    plan_doc = {
        "b0": [
            {
                "case_id": case_id,
                "sha256": sha256_bytes(inp_bytes),
                "seed": int(seed),
                "order": ["H"],
            }
        ]
    }
    (work_dir / "plan.json").write_text(json.dumps(plan_doc), encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 6:
        print("Usage: python v1_300.py <input> <output> <events> <budget> <seed>", file=sys.stderr)
        return 2

    inp_path = Path(sys.argv[1]).resolve()
    out_path = Path(sys.argv[2]).resolve()
    events_path = Path(sys.argv[3]).resolve()
    budget = int(round(float(sys.argv[4])))
    seed = int(sys.argv[5])

    script_root = Path(__file__).resolve().parent
    frozen_dir = script_root / "frozen"
    patched_dir = script_root / "patched"
    if not frozen_dir.is_dir():
        frozen_dir = Path.cwd() / "frozen"
    if not patched_dir.is_dir():
        patched_dir = Path.cwd() / "patched"

    work_dir = out_path.parent / "v1_work"
    build_v1_300_workdir(frozen_dir, patched_dir, work_dir, inp_path, seed, budget)
    setup_s = time.monotonic() - T0

    env = dict(os.environ)
    env.setdefault("GITHUB_RUN_ID", "local")
    # Ensure child subprocesses run cleanly with unbuffered Python output.
    proc = subprocess.run(
        [sys.executable, "-B", "-u", "compare.py", "b0"],
        cwd=work_dir,
        env=env,
        check=False,
    )

    h_sol = work_dir / "out" / "H.json"
    if h_sol.is_file():
        tmp = out_path.with_suffix(".tmp")
        shutil.copyfile(h_sol, tmp)
        os.replace(tmp, out_path)

    rows_file = work_dir / "out" / "rows.jsonl"
    row_info = {}
    if rows_file.is_file():
        lines = [ln for ln in rows_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        if lines:
            try:
                row_info = json.loads(lines[-1])
            except ValueError:
                row_info = {"parse_error": True}

    events_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "t": round(time.monotonic() - T0, 4),
        "event": "v1_done",
        "budget": budget,
        "seed": seed,
        "setup_s": round(setup_s, 4),
        "returncode": int(proc.returncode),
        "has_solution": out_path.is_file(),
        "n": row_info.get("n"),
        "valid": row_info.get("valid"),
        "wall_s": row_info.get("wall_s"),
        "details": row_info.get("details"),
    }
    with events_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, default=str) + "\n")

    # Preserve tile.log and H_base.log for diagnosis, clean up heavy temp folders if needed.
    for log_name in ("tile.log", "H_base.log", "H_ext.log"):
        src_log = work_dir / "out" / log_name
        if src_log.is_file():
            shutil.copyfile(src_log, out_path.parent / f"v1_{log_name}")

    return int(proc.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
