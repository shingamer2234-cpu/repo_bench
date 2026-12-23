"""Launch the measured G2 layout from a disposable copy. Does not patch the checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def assemble(dest):
    files = json.loads((HERE / "manifest.json").read_bytes())
    for name, info in files.items():
        src = ROOT / info["source"]
        target = dest / name
        if not target.resolve().is_relative_to(dest.resolve()) or not src.resolve().is_relative_to(ROOT):
            raise ValueError(f"Unexpected package path: {name}")
        if hashlib.sha256(src.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError(f"File differs from G2 benchmark: {src}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)
        if name.endswith(".py"):
            compile(target.read_bytes(), name, "exec")
        if target.name in {"sparrow_i1", "rebuilt_irregular", "warm_runner"}:
            target.chmod(0o755)
    return len(files)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--verify-only", action="store_true", help="Check hashes and Python syntax without running G2")
    args = p.parse_args()
    if not args.verify_only:
        if not args.input or not args.output or not args.input.is_file():
            p.error("Supply a readable --input and a separate --output")
        if args.output.resolve() == args.input.resolve() or args.output.with_suffix(".metrics.json").resolve() in {args.input.resolve(), args.output.resolve()}:
            p.error("Input, output and metrics must have separate paths")
        if sys.platform != "linux" or platform.machine() != "x86_64":
            p.error("Use Linux x86-64 with an executable temporary directory")
    with tempfile.TemporaryDirectory(prefix="bolt-g2-") as tmp:
        dest = Path(tmp)
        count = assemble(dest)
        if args.verify_only:
            print(f"Verified {count} G2 files")
            return
        out = args.output.resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        env.pop("PYTHONPATH", None)
        for key in ("SPARROW_I1_EXE", "SPARROW_PARITY_EXE", "SPARROW_BLOCK_EXE", "SPARROW_GROW_EXE", "PS_NATIVE_EXE", "SBLOCK_SHRINK"):
            env.pop(key, None)
        cmd = [sys.executable, str(dest/"solver/solve.py"), "--input", str(args.input.resolve()),
               "--output", str(out), "--seed", str(args.seed), "--budget", "120",
               "--early-exit-excess", "0.01"]
        if hasattr(os, "sched_getaffinity"):
            os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:3])
        previous = out.stat().st_mtime_ns if out.exists() else None
        subprocess.run(cmd, cwd=dest, env=env, check=True)
        if not out.is_file() or out.stat().st_mtime_ns == previous:
            raise RuntimeError("G2 produced no output")


if __name__ == "__main__":
    main()
