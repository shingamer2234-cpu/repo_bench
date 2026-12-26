"""Final plan selection and no-solution classification (round 2; owner: R2-F).

`select_best` is the last gate before an answer is written: only `checker.check_solution(strict=True)` decides
validity, and the winner is the valid plan with the least REAL fabric (ties within 10 mm: fewer spreads, then fewer
markers). `classify_no_solution` separates provable INFEASIBLE inputs from UNKNOWN (search failed / timed out).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Mapping

from .checker import CheckReport, check_solution
from .schema import Instance, Limits, Solution, ratio_key, size_sort_key, transform

TIE_MM = 10.0   # statement section 7: |dF| <= 10 mm is a tie
_EPS_MM = 1e-6  # same as the strict checker edge tolerance: a piece exactly W tall / table-long is feasible
_TIME_SAFETY = 1.2   # an extra check starts only when the time left covers 1.2 x the slowest check so far


@dataclass
class Ranked:
    label: str
    solution: Solution
    fabric_mm: float            # real total fabric sum_m H_m * L_m
    n_spreads: int
    n_markers: int
    report: CheckReport | None  # full strict check (None = not checked)

    @property
    def valid(self) -> bool:
        return self.report is not None and self.report.ok


@dataclass
class SelectionResult:
    best: Ranked | None
    ranked: list[Ranked] = field(default_factory=list)   # valid first, by real fabric
    n_checked: int = 0
    n_valid: int = 0
    n_distinct: int = 0


def plan_fabric_mm(solution: Solution) -> float:
    """sum_m plies_m * length_m (mm) of a solution."""
    return float(sum(m.plies * m.length for m in solution.markers))


def plan_signature(solution: Solution) -> tuple:
    """Distinctness key: sorted (ratio_key, plies, round(length, 1)) of the markers."""
    return tuple(sorted((ratio_key(m.ratio), int(m.plies), round(float(m.length), 1)) for m in solution.markers))


def _n_spreads(solution: Solution) -> int:
    return int(sum(len(m.spreads) for m in solution.markers))


def _pick_best(valid: list[Ranked]) -> Ranked | None:
    """Least real fabric; every plan within TIE_MM of that minimum is a tie: fewer spreads, then fewer markers,
    then less fabric. (Anchoring the tie band at the minimum keeps the rule transitive.)"""
    if not valid:
        return None
    f_min = min(r.fabric_mm for r in valid)
    tied = [r for r in valid if r.fabric_mm - f_min <= TIE_MM]
    return min(tied, key=lambda r: (r.n_spreads, r.n_markers, r.fabric_mm))


def select_best(instance: Instance, candidates: list[tuple[str, Solution]], mode: str, limits: Limits | None,
                custom_piece_angles: Mapping[str, int] | None = None, *, min_checked: int = 3,
                time_left_s: float | None = None) -> SelectionResult:
    """Full strict check (checker.check_solution) of the candidates, cheapest real fabric first, at least
    `min_checked` DISTINCT ones (more while time_left_s allows). Rank valid ones by real fabric; a tie
    (|dF| <= TIE_MM) goes to fewer spreads, then fewer markers. Marker penalties of the planner never enter the
    final choice. best = None when no candidate is valid.

    Candidates with the same plan_signature count as ONE distinct plan (one entry in `ranked`, one towards
    `min_checked`). A signature does not fix the placements, so the next duplicate is checked only when the previous
    one is invalid; the first valid one represents the signature. Candidates not checked because the time ran out
    stay at the end of `ranked` with report = None (valid is False). `time_left_s` is a budget for the checks beyond
    `min_checked`: the slowest check so far (x1.2) must still fit in what is left.
    """
    t0 = time.perf_counter()
    groups: dict[tuple, list[Ranked]] = {}           # signature -> the candidates sharing it, in the given order
    for label, sol in candidates:
        groups.setdefault(plan_signature(sol), []).append(
            Ranked(label, sol, plan_fabric_mm(sol), _n_spreads(sol), len(sol.markers), None))
    ordered = sorted(groups.values(), key=lambda g: g[0].fabric_mm)     # stable: equal fabric keeps the given order
    need = max(1, int(min_checked))

    def out_of_time(n_done: int, slowest: float) -> bool:
        if n_done < need or time_left_s is None:
            return False
        return time_left_s - (time.perf_counter() - t0) < _TIME_SAFETY * slowest

    distinct: list[Ranked] = []                      # one entry per signature (see the shortcut note)
    n_checked = 0
    slowest = 0.0
    for group in ordered:
        rep = group[0]
        for i, r in enumerate(group):
            if out_of_time(n_checked, slowest):
                break                                # no more time: the rest stays unchecked
            t1 = time.perf_counter()
            r.report = check_solution(instance, r.solution.to_output_json(), mode, limits, custom_piece_angles,
                                      strict=True)
            slowest = max(slowest, time.perf_counter() - t1)
            if i == 0:
                n_checked += 1
            if r.valid:
                rep = r
                break
        distinct.append(rep)

    valid = sorted((r for r in distinct if r.valid), key=lambda r: r.fabric_mm)
    best = _pick_best(valid)
    if best is not None:
        valid.remove(best)
        valid.insert(0, best)
    invalid = [r for r in distinct if r.report is not None and not r.report.ok]
    unchecked = [r for r in distinct if r.report is None]
    n_valid = len(valid)
    return SelectionResult(best, valid + invalid + unchecked, n_checked, n_valid, len(distinct))


def _allowed_angles(mode: str, key: str, piece_id: str, custom: Mapping[str, int]) -> list[int]:
    """Angles a piece may take: 0 only for one_way, 0 / 180 otherwise, narrowed by a custom angle. A custom angle
    outside the mode's set contradicts the mode: keep the mode's set (a superset, so no false INFEASIBLE)."""
    base = [0] if mode == "one_way" else [0, 180]
    req = custom.get(key, custom.get(piece_id))
    if req is not None and int(req) in base:
        return [int(req)]
    return base


def classify_no_solution(instance: Instance, limits: Limits | None, mode: str,
                         custom_piece_angles: Mapping[str, int] | None = None, *,
                         timed_out: bool = False) -> tuple[str, str]:
    """("INFEASIBLE", reason) when provably impossible (a piece taller than W in every allowed angle, a piece longer
    than max_table_len in every allowed angle, max_sets < 1, max_plies < 1, an ordered size without pieces, ...),
    else ("UNKNOWN", reason) (search failed or time ran out). Reasons in Vietnamese for the UI.

    A piece exactly W tall (or exactly max_table_len long) is feasible: touching the edge is allowed."""
    limits = limits or Limits()
    custom = {str(k): int(v) for k, v in (custom_piece_angles or {}).items()}
    reasons: list[str] = []
    ordered = [s for s, q in instance.order.items() if int(q) > 0]
    if not ordered:
        reasons.append("Đơn hàng rỗng: không có kích cỡ nào có số lượng > 0 để cắt.")
    if limits.max_sets is not None and limits.max_sets < 1:
        reasons.append(f"Số bộ tối đa trên một sơ đồ là {limits.max_sets} (< 1): không thể đặt bộ nào lên sơ đồ.")
    if limits.max_plies is not None and limits.max_plies < 1:
        reasons.append(f"Số lớp tối đa trên một bàn trải là {limits.max_plies} (< 1): không thể trải lớp vải nào.")
    for s in sorted(ordered, key=size_sort_key):
        if not instance.pieces_of(s):
            reasons.append(f"Kích cỡ {s} được đặt hàng ({instance.order[s]}) nhưng không có chi tiết rập nào.")
    for s in instance.sizes():
        for p in instance.pieces_of(s):
            angles = _allowed_angles(mode, p.key, p.id, custom)
            heights, lengths = [], []
            for a in angles:
                pts = transform(p.vertices, a, 0.0, 0.0)
                ys = [v[1] for v in pts]
                xs = [v[0] for v in pts]
                heights.append(max(ys) - min(ys))
                lengths.append(max(xs) - min(xs))
            if min(heights) > instance.W + _EPS_MM:
                reasons.append(f"Chi tiết {p.key} cao {min(heights):.2f} mm theo chiều khổ vải, lớn hơn khổ vải "
                               f"W = {instance.W:g} mm ở mọi góc xoay cho phép ({'/'.join(map(str, angles))}°).")
            if limits.max_table_len is not None and min(lengths) > limits.max_table_len + _EPS_MM:
                reasons.append(f"Chi tiết {p.key} dài {min(lengths):.2f} mm theo chiều dọc vải, lớn hơn chiều dài "
                               f"bàn cắt {limits.max_table_len:g} mm ở mọi góc xoay cho phép "
                               f"({'/'.join(map(str, angles))}°).")
    if reasons:
        return "INFEASIBLE", " ".join(reasons)
    if timed_out:
        return "UNKNOWN", "Hết thời gian tìm kiếm mà chưa có phương án hợp lệ; chưa thể kết luận là vô nghiệm."
    return "UNKNOWN", "Không tìm được phương án hợp lệ, nhưng chưa chứng minh được là vô nghiệm."
