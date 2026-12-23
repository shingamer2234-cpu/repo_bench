"""Assemble a standalone runnable Hybrid-BSZ tree from frozen hybrid_v1 + BSZ overlay.

The frozen directory (`experiments/hybrid_v1/frozen/`) is NEVER modified.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
FROZEN_DIR = HERE.parent / "hybrid_v1" / "frozen"
SRC_DIR = HERE / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bsz_patch import apply_all_patches  # noqa: E402


def verify_frozen_integrity(frozen_dir: Path = FROZEN_DIR) -> tuple[bool, int]:
    """Verify every SHA-256 entry in `experiments/hybrid_v1/frozen/hashes.json`."""
    hashes_file = frozen_dir / "hashes.json"
    if not hashes_file.is_file():
        raise FileNotFoundError(f"Frozen hashes.json not found at {hashes_file}")
    entries = json.loads(hashes_file.read_text(encoding="utf-8"))
    for rel, expected in entries.items():
        target = frozen_dir / rel
        if not target.is_file():
            raise FileNotFoundError(f"Frozen file missing: {target}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError(f"Frozen integrity mismatch for {rel}: {actual} != {expected}")
    return True, len(entries)


def assemble(dest: Path, *, frozen_dir: Path = FROZEN_DIR, src_dir: Path = SRC_DIR, verify_frozen: bool = True) -> Path:
    """Copy frozen hybrid_v1 into `dest`, overlay BSZ files, and patch Branch 2A."""
    if verify_frozen:
        verify_frozen_integrity(frozen_dir)

    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(frozen_dir, dest)

    # Overlay BSZ & 300s source modules into dest
    overlay_files = [
        ("orientation.py", "orientation.py"),
        ("bsz_checker.py", "bsz_checker.py"),
        ("compensated_milp.py", "compensated_milp.py"),
        ("hv_tile.py", "hv_tile.py"),
        ("lns_multiscale.py", "lns_multiscale.py"),
        ("orthogonal_solver.py", "orthogonal_solver.py"),
        ("phase2_search.py", "phase2_search.py"),
        ("pace_kernel.py", "pace_kernel.py"),
        ("pace_kernel.py", "solver/parity_i1/analytic.py"),
        ("multi.py", "solver/parity_i1/multi.py"),
        ("vinh/validate_layout.py", "vinh/validate_layout.py"),
        ("vinh/algorithms/sparrow_layout.py", "vinh/algorithms/sparrow_layout.py"),
        ("vinh/algorithms/tile_layout.py", "vinh/algorithms/tile_layout.py"),
    ]
    for src_rel, dst_rel in overlay_files:
        src_file = src_dir / src_rel
        dst_file = dest / dst_rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_file, dst_file)

    # Copy compiled Wave 4 fast Rust kernel (libfast_v2.so) if built on Linux
    v2_so = src_dir / "libfast_v2.so"
    if v2_so.is_file():
        shutil.copy2(v2_so, dest / "libfast_v2.so")
        shutil.copy2(v2_so, dest / "solver" / "parity_i1" / "libfast_v2.so")

    # Apply anchor-verified patches onto the copied Branch 2A files
    apply_all_patches(dest)

    # Link prepared patched spyrrow runtime if available on Linux
    runtime_dir = frozen_dir.parent / ".runtime"
    patched_link = dest / "patched"
    if runtime_dir.is_dir() and not patched_link.exists():
        try:
            patched_link.symlink_to(runtime_dir.resolve(), target_is_directory=True)
        except OSError:
            shutil.copytree(runtime_dir, patched_link)

    # Ensure executables stay executable on POSIX
    for rel_bin in (
        "solver/parity_i1/bin/sparrow_i1",
        "solver/PS_WARM/bin/rebuilt_irregular",
    ):
        bin_path = dest / rel_bin
        if bin_path.is_file():
            try:
                bin_path.chmod(bin_path.stat().st_mode | 0o111)
            except OSError:
                pass

    return dest


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path, help="Destination directory for assembled Hybrid-BSZ tree")
    args = parser.parse_args()
    out = assemble(args.dest)
    print(f"Assembled Hybrid-BSZ into: {out}")
