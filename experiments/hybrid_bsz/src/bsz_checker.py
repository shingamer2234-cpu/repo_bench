"""Independent BSZ-aware contest judge wrapping the frozen Round 1 checker.

Validates:
  1. All original Round 1 rules (schema, rigid proper rotation <= 1e-6 mm,
     boundary [0, L] x [0, W], complete kits, pairwise gap >= 1.0 - 1e-6 mm).
  2. Industrial orientation rules for mode B (One-Way), S (Set-Wise 0/180),
     and Z (Free 360), including optional per-piece `XOAY` / `base_angle`.
  3. Optional strict safety margin audit (>= 1.0001 mm).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

# Support both assembled tree (root/checker) and source tree (hybrid_v1/frozen/checker)
_HERE = Path(__file__).resolve().parent
for _cand in (
    _HERE / "checker",
    _HERE.parent / "checker",
    _HERE.parent.parent / "hybrid_v1" / "frozen" / "checker",
    _HERE.parent.parent / "hybrid_v1" / "frozen" / "solver",
):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import checker as base_checker  # noqa: E402
from orientation import (  # noqa: E402
    DEFAULT_ANGLE_TOL_DEG,
    OrientationSpec,
    check_bsz_orientations,
    parse_orientation_spec,
)


def check_bsz(
    data: dict[str, Any],
    output: dict[str, Any],
    *,
    mode: str | None = None,
    tolerance_deg: float = DEFAULT_ANGLE_TOL_DEG,
    exhaustive: bool = False,
) -> dict[str, Any]:
    """Run frozen Round 1 checker + B/S/Z orientation verification."""
    spec: OrientationSpec = parse_orientation_spec(data, cli_mode=mode, tolerance_deg=tolerance_deg)
    verdict = dict(base_checker.check(data, output, exhaustive=exhaustive))
    ori_ok, ori_errors, kit_dirs = check_bsz_orientations(data, output, spec=spec)

    errors = list(verdict.get("errors", []))
    if not ori_ok:
        errors.extend(ori_errors)
        verdict["errors"] = errors[:100]
        verdict["valid"] = False
        verdict["n"] = 0
        area = int(data["L"]) * int(data["W"])
        verdict["WA"] = float(area)
        verdict["utilization"] = 0.0

    verdict["mode"] = spec.mode
    verdict["orientation_valid"] = bool(ori_ok)
    verdict["orientation_errors"] = ori_errors
    verdict["kit_directions"] = {str(k): v for k, v in sorted(kit_dirs.items())}
    return verdict


def check_bsz_with_margin(
    data: dict[str, Any],
    output: dict[str, Any],
    *,
    mode: str | None = None,
    required_margin: float = 1.0001,
    tolerance_deg: float = DEFAULT_ANGLE_TOL_DEG,
) -> tuple[bool, dict[str, Any], dict[str, Any]]:
    """Run BSZ checker + safety margin_audit (>= 1.0001 mm)."""
    try:
        import safety  # type: ignore  # noqa: E402
    except ImportError:
        safety = None

    verdict = check_bsz(data, output, mode=mode, tolerance_deg=tolerance_deg)
    if not verdict.get("valid"):
        return False, verdict, {"checker_valid": False, "margin_ok": False}

    if safety is None:
        return True, verdict, {"checker_valid": True, "margin_ok": True, "note": "safety_unavailable"}

    audit = safety.margin_audit(data, output, required=required_margin)
    ok = bool(verdict["valid"] and audit.get("margin_ok"))
    return ok, verdict, audit


def main() -> int:
    parser = argparse.ArgumentParser(description="Independent BSZ layout checker (B / S / Z modes)")
    parser.add_argument("input", type=Path, help="Problem input JSON")
    parser.add_argument("output", type=Path, help="Solver output JSON")
    parser.add_argument("--mode", choices=["B", "S", "Z"], default=None, help="Override mode (B, S, Z)")
    parser.add_argument("--margin", type=float, default=None, help="Optional strict margin check (e.g. 1.0001)")
    parser.add_argument("--exhaustive", action="store_true", help="Exhaustive pairwise gap check")
    args = parser.parse_args()

    data = base_checker.load_json_text(args.input.read_text(encoding="utf-8-sig"))
    output = base_checker.load_json_text(args.output.read_text(encoding="utf-8-sig"))

    if args.margin is not None:
        ok, verdict, audit = check_bsz_with_margin(data, output, mode=args.mode, required_margin=args.margin)
        verdict["margin_audit"] = audit
        verdict["margin_ok"] = ok
        print(json.dumps(verdict, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    verdict = check_bsz(data, output, mode=args.mode, exhaustive=args.exhaustive)
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return 0 if verdict["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
