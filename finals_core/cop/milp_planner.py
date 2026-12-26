"""Exact cutting-plan MILP with HiGHS (scipy.optimize.milp) (owner: SA-2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil
from typing import Any, Mapping

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import csc_matrix, diags, hstack, identity

from ..schema import Instance, Limits
from .column_gen import Column, column_fits_table


@dataclass
class PlanMarker:
    ratio: dict[str, int]
    plies: int                  # H_m = sum(spreads)
    spreads: list[int]          # each <= max_plies
    est_len: float              # mm (real length when the column was nested)
    column: Column | None = None


@dataclass
class CutPlan:
    """sum_m plies_m * ratio_m[s] == order[s] for every size (exact)."""

    strategy: str
    markers: list[PlanMarker]
    est_fabric_mm: float        # sum plies * est_len
    est_eff: float              # order_area / (W * est_fabric_mm)
    feasible: bool = True
    notes: dict[str, Any] = field(default_factory=dict)

    @property
    def n_spreads(self) -> int:
        return sum(len(m.spreads) for m in self.markers)


def split_spreads(H: int, max_plies: int | None) -> list[int]:
    """Split H plies into the fewest spreads <= max_plies, balanced (e.g. 130, 50 -> [44, 43, 43])."""
    H = int(H)
    if H <= 0:
        return []
    if not max_plies or max_plies <= 0 or H <= max_plies:
        return [H]
    k = ceil(H / int(max_plies))
    q, r = divmod(H, k)
    return [q + 1] * r + [q] * (k - r)


def plan_signature(plan: CutPlan) -> tuple:
    """Hashable identity of a plan: ((ratio key, plies), ...)."""
    return tuple(sorted((tuple(sorted(m.ratio.items())), m.plies) for m in plan.markers))


def _prune_by_reduced_cost(sizes, D, cols, weights, marker_cost_mm, keep, protect=None):
    """Keep the `keep` columns with the smallest LP reduced cost (+ the single-set columns, for feasibility, and the
    columns whose key is in `protect`, e.g. the measured ones)."""
    n = len(sizes)
    A = np.zeros((n, len(cols)))
    for j, (c, _) in enumerate(cols):
        for i, s in enumerate(sizes):
            A[i, j] = c.ratio.get(s, 0)
    U = np.array([u for _, u in cols], dtype=float)
    cost = np.array([c.length * (weights or {}).get(c.key, 1.0) for c, _ in cols]) + marker_cost_mm / U
    lp = linprog(cost, A_eq=A, b_eq=D, bounds=(0, None), method="highs")
    if lp.status != 0:
        return cols
    r = cost - A.T @ lp.eqlin.marginals
    order = sorted(range(len(cols)), key=lambda j: (r[j], cols[j][0].key))
    chosen = set(order[:keep])
    chosen.update(j for j, (c, _) in enumerate(cols) if c.n_sets == 1 or (protect and c.key in protect))
    return [cols[j] for j in sorted(chosen)]


def solve_cop_milp(instance: Instance, columns: list[Column], limits: Limits, *, marker_cost_mm: float = 0.0,
                   max_markers: int | None = None, time_limit_s: float = 2.0, strategy: str = "milp",
                   min_plies: int = 1, weights: Mapping[tuple, float] | None = None,
                   mip_rel_gap: float = 2e-3, prune: int | None = 200,
                   protect: frozenset | set | None = None) -> CutPlan | None:
    """min sum_m H_m * L_m + marker_cost_mm * y_m  s.t.  sum_m H_m c_ms = D_s (exact), H_m <= U * y_m, integers.

    Columns violating the limits (max_sets, max_table_len) are ignored. `weights` (column key -> factor) only bends
    the objective (strategy preference); the returned plan always carries the true lengths. `min_plies` is the
    smallest H of a marker that is used. Returns None when infeasible (or no solution within the time limit).
    """
    sizes = instance.sizes()
    D = np.array([int(instance.order[s]) for s in sizes], dtype=float)
    if not sizes:
        return None
    cols = []
    for c in columns:
        if limits.max_sets and c.n_sets > limits.max_sets:
            continue
        if not column_fits_table(c, limits.max_table_len):
            continue
        if any(s not in sizes for s in c.ratio):
            continue
        U = min(int(instance.order[s]) // k for s, k in c.ratio.items() if k > 0)
        if U >= 1:
            cols.append((c, U))
    if prune and len(cols) > prune:
        cols = _prune_by_reduced_cost(sizes, D, cols, weights, marker_cost_mm, prune, protect)
    m = len(cols)
    if m == 0:
        return None
    A = np.zeros((len(sizes), m))
    for j, (c, _) in enumerate(cols):
        for i, s in enumerate(sizes):
            A[i, j] = c.ratio.get(s, 0)
    L = np.array([c.length for c, _ in cols])
    wt = np.array([(weights or {}).get(c.key, 1.0) for c, _ in cols])
    U = np.array([u for _, u in cols], dtype=float)
    mp = np.minimum(np.maximum(1, int(min_plies)), U)          # a marker never needs more plies than U
    cost = np.concatenate([L * wt, np.full(m, float(marker_cost_mm) + 1e-6 * float(L.mean()))])
    # variables x = [H_1..H_m, y_1..y_m]
    I = identity(m, format="csc")
    rows = [LinearConstraint(hstack([csc_matrix(A), csc_matrix((len(sizes), m))], format="csc"), D, D),
            LinearConstraint(hstack([I, diags(-U)], format="csc"), -np.inf, 0.0)]          # H <= U y
    if mp.max() > 1:       # H >= mp y; for mp = 1 it is implied (y costs > 0) and it triggers a HiGHS presolve bug
        rows.append(LinearConstraint(hstack([I, diags(-mp)], format="csc"), 0.0, np.inf))
    if max_markers is not None:
        rows.append(LinearConstraint(csc_matrix(np.hstack([np.zeros((1, m)), np.ones((1, m))])), 0.0,
                                     float(max_markers)))
    ub = np.concatenate([U, np.ones(m)])
    opts = {"time_limit": float(time_limit_s), "mip_rel_gap": float(mip_rel_gap), "disp": False}
    res = milp(cost, constraints=rows, integrality=np.ones(2 * m), bounds=Bounds(np.zeros(2 * m), ub), options=opts)
    if res.x is None and res.status == 2 and m <= 400:
        # HiGHS (scipy 1.16) presolve can declare a feasible exact cover infeasible: retry once without presolve
        res = milp(cost, constraints=rows, integrality=np.ones(2 * m), bounds=Bounds(np.zeros(2 * m), ub),
                   options={**opts, "presolve": False})
    if res.x is None or res.status not in (0, 1):
        if prune and len(columns) > m and res.status == 2:       # pruned pool infeasible: retry with every column
            return solve_cop_milp(instance, columns, limits, marker_cost_mm=marker_cost_mm, max_markers=max_markers,
                                  time_limit_s=time_limit_s, strategy=strategy, min_plies=min_plies, weights=weights,
                                  mip_rel_gap=mip_rel_gap, prune=None, protect=protect)
        return None
    H = np.rint(res.x[:m]).astype(int)
    if not np.allclose(A @ H, D):          # defensive: exactness is non-negotiable
        return None
    markers = []
    for (c, _), h in zip(cols, H):
        if h > 0:
            markers.append(PlanMarker(dict(c.ratio), int(h), split_spreads(int(h), limits.max_plies), c.length, c))
    markers.sort(key=lambda pm: (-pm.plies * pm.est_len, tuple(sorted(pm.ratio.items()))))
    F = sum(pm.plies * pm.est_len for pm in markers)
    eff = instance.order_area / (instance.W * F) if F > 0 else 0.0
    return CutPlan(strategy, markers, F, eff, True,
                   {"status": int(res.status), "mip_gap": getattr(res, "mip_gap", None), "n_columns": m})
