"""Independent grader using the unchanged contest checker and safety margin audit."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

CHECKER_SHA256 = "532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b"
REQUIRED_MARGIN_MM = 1.0001


def _find_frozen_root() -> Path:
    here = Path(__file__).resolve().parent
    for cand in (here / "frozen", here.parent / "hybrid_v1" / "frozen", Path.cwd() / "frozen"):
        if (cand / "checker" / "checker.py").is_file() and (cand / "solver" / "safety.py").is_file():
            return cand
    raise FileNotFoundError("Cannot locate frozen checker/checker.py and solver/safety.py")


def grade_files(inp_path: Path, sol_path: Path, required_margin: float = REQUIRED_MARGIN_MM) -> dict:
    frozen = _find_frozen_root()
    checker_file = frozen / "checker" / "checker.py"
    actual_sha = hashlib.sha256(checker_file.read_bytes()).hexdigest()
    if actual_sha != CHECKER_SHA256:
        raise RuntimeError(f"Checker SHA mismatch: {actual_sha} != {CHECKER_SHA256}")

    sys.path[:0] = [str(frozen / "checker"), str(frozen / "solver")]
    from checker import check_files, load_json_text  # noqa: E402
    from safety import margin_audit  # noqa: E402

    verdict = check_files(inp_path, sol_path)
    checker_valid = bool(verdict.get("valid", False))
    n = int(verdict.get("n", 0)) if checker_valid else 0
    util = float(verdict.get("utilization", 0.0)) if checker_valid else 0.0
    errors = [str(e) for e in verdict.get("errors", [])[:10]]

    margin_ok = False
    min_gap_lb = None
    if checker_valid:
        data = load_json_text(inp_path.read_text(encoding="utf-8-sig"))
        sol = load_json_text(sol_path.read_text(encoding="utf-8-sig"))
        audit = margin_audit(data, sol, required=required_margin)
        margin_ok = bool(audit.get("margin_ok", False))
        lb = audit.get("minimum_gap_lower_bound_mm")
        min_gap_lb = None if lb is None else round(float(lb), 6)
        if not margin_ok:
            errors.append(f"margin_audit_failed:min_gap_lb={min_gap_lb}<{required_margin}")

    return {
        "valid": bool(checker_valid and margin_ok),
        "checker_valid": checker_valid,
        "margin_ok": margin_ok,
        "min_gap_lb_mm": min_gap_lb,
        "n": n if (checker_valid and margin_ok) else 0,
        "raw_n": n,
        "utilization": util if (checker_valid and margin_ok) else 0.0,
        "checker_sha256": actual_sha,
        "errors": errors,
    }


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python grade.py <input.json> <solution.json>", file=sys.stderr)
        return 2
    res = grade_files(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(res, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
