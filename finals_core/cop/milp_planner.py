"""Exact cutting-plan MILP with HiGHS (scipy.optimize.milp) & Gilmore-Gomory LP dual pricing (owner: SA-2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil, gcd
import threading
from time import monotonic
from typing import Any, Mapping

import numpy as np

try:
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp
    from scipy.sparse import csc_matrix, diags, hstack, identity
    _HAS_SCIPY = True
except ImportError:  # pragma: no cover
    Bounds = LinearConstraint = linprog = milp = None  # type: ignore[assignment]
    csc_matrix = diags = hstack = identity = None  # type: ignore[assignment]
    _HAS_SCIPY = False

from ..schema import Instance, Limits
from .column_gen import Column, column_fits_table

_SPECIAL_RESID_TAGS = frozenset({"prop", "gcd_comp", "resid", "pair_exch"})
# SciPy's vendored HiGHS C++ runtime uses global scheduler state that can SIGSEGV on Linux
# when invoked concurrently from multiple Python threads (e.g. parallel slp_pass + MILP).
HIGHS_LOCK = threading.Lock()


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


def _filter_columns(instance: Instance, columns: list[Column], limits: Limits | None, *,
                    est_table_margin: float | None = None) -> tuple[list[str], list[tuple[Column, int]]]:
    """Filter columns respecting limits and order bounds, returning (sizes, [(col, U), ...])."""
    sizes = instance.sizes()
    if not sizes:
        return [], []
    lim = limits if limits is not None else Limits()
    size_set = set(sizes)
    cols: list[tuple[Column, int]] = []
    for c in columns:
        if lim.max_sets and c.n_sets > lim.max_sets:
            continue
        if lim.max_table_len:
            if c.real_len is not None:
                if c.real_len > lim.max_table_len + 1e-9:
                    continue
            elif est_table_margin is not None:
                if c.est_len > float(est_table_margin) * lim.max_table_len:
                    continue
            elif not column_fits_table(c, lim.max_table_len):
                continue
        if not c.ratio or any(s not in size_set for s in c.ratio):
            continue
        U = min((int(instance.order[s]) // k for s, k in c.ratio.items() if k > 0), default=0)
        if U >= 1:
            cols.append((c, U))
    return sizes, cols


def _build_matrix(sizes: list[str], cols: list[tuple[Column, int]]) -> np.ndarray:
    A = np.zeros((len(sizes), len(cols)), dtype=float)
    for j, (c, _) in enumerate(cols):
        for i, s in enumerate(sizes):
            A[i, j] = c.ratio.get(s, 0)
    return A


def _vec_of(c: Column, sizes: list[str]) -> tuple[int, ...]:
    return tuple(int(c.ratio.get(s, 0)) for s in sizes)


def _prim_vec(v: tuple[int, ...]) -> tuple[int, tuple[int, ...]]:
    g = gcd(*v)
    if g <= 1:
        return g, v
    return g, tuple(x // g for x in v)


def lp_dual_prices(instance: Instance, columns: list[Column], limits: Limits | None = None, *,
                   weights: Mapping[tuple, float] | None = None,
                   marker_cost_mm: float = 0.0) -> dict[str, float] | None:
    """Solve the continuous cutting-stock LP over `columns` and extract Gilmore-Gomory dual prices `pi[size]`
    (marginal mm of fabric per garment of each size).

    Returns None when SciPy/HiGHS is unavailable, `columns` is empty, or the LP is infeasible.
    """
    if not _HAS_SCIPY or linprog is None:
        return None
    sizes, cols = _filter_columns(instance, columns, limits)
    if not sizes or not cols:
        return None
    D = np.array([int(instance.order[s]) for s in sizes], dtype=float)
    A = _build_matrix(sizes, cols)
    U = np.array([u for _, u in cols], dtype=float)
    cost = np.array([c.length * (weights or {}).get(c.key, 1.0) for c, _ in cols], dtype=float)
    if marker_cost_mm:
        cost = cost + float(marker_cost_mm) / U
    try:
        with HIGHS_LOCK:
            lp = linprog(cost, A_eq=A, b_eq=D, bounds=(0.0, None), method="highs")
    except Exception:  # noqa: BLE001 - guard against missing/broken HiGHS backend
        return None
    if lp.status != 0 or lp.eqlin is None or lp.eqlin.marginals is None:
        return None
    marginals = np.asarray(lp.eqlin.marginals, dtype=float)
    if marginals.shape != (len(sizes),) or not np.all(np.isfinite(marginals)):
        return None
    return {s: float(val) for s, val in zip(sizes, marginals)}


def rank_by_reduced_cost(instance: Instance, candidate_columns: list[Column], measured_columns: list[Column],
                         limits: Limits | None = None, top_k: int = 20, *,
                         only_negative: bool = False) -> list[tuple[Column, float]]:
    """Rank unmeasured `candidate_columns` by Gilmore-Gomory reduced cost `est_len - sum(pi[s] * a[s])` using
    dual prices `pi` solved over `measured_columns`.

    Most negative reduced cost comes first (highest expected improvement per ply). Returns `[]` cleanly when
    SciPy/HiGHS is absent, `top_k <= 0`, or the measured LP is infeasible.
    """
    if top_k <= 0:
        return []
    pi = lp_dual_prices(instance, measured_columns, limits)
    if pi is None:
        return []
    measured_keys = {c.key for c in measured_columns}
    sizes, valid_cands = _filter_columns(instance, candidate_columns, limits)
    if not sizes or not valid_cands:
        return []
    scored: list[tuple[float, Column]] = []
    seen: set[tuple] = set()
    for c, _ in valid_cands:
        if c.key in measured_keys or c.key in seen:
            continue
        seen.add(c.key)
        rc = float(c.est_len) - sum(pi[s] * k for s, k in c.ratio.items() if k > 0)
        if only_negative and rc >= -1e-9:
            continue
        scored.append((rc, c))
    scored.sort(key=lambda item: (item[0], item[1].key))
    return [(c, rc) for rc, c in scored[: int(top_k)]]


top_reduced_cost_columns = rank_by_reduced_cost


def _direct_residual_partners(sizes: list[str], D_int: tuple[int, ...], cols: list[tuple[Column, int]],
                              anchor_indices: list[int], L: np.ndarray) -> list[int]:
    """Identify columns `b` in `cols` that complete an exact 2-marker plan `h1*a + h2*b = D` with an anchor `a`."""
    n_sizes = len(sizes)
    if n_sizes < 2 or not anchor_indices:
        return []
    prim_map: dict[tuple[int, ...], list[tuple[int, int]]] = {}
    vecs: list[tuple[int, ...]] = []
    for j, (c, _) in enumerate(cols):
        v = _vec_of(c, sizes)
        vecs.append(v)
        g, pv = _prim_vec(v)
        if g > 0:
            prim_map.setdefault(pv, []).append((g, j))

    partner_best_fabric: dict[int, float] = {}
    for a_idx in anchor_indices:
        v = vecs[a_idx]
        U_a = cols[a_idx][1]
        if U_a < 1:
            continue
        if U_a <= 24:
            k_vals = list(range(U_a, 0, -1))
        else:
            ks = set(range(U_a, max(0, U_a - 10), -1))
            ks.update(range(1, min(U_a, 5)))
            for num, den in ((1, 2), (1, 3), (2, 3), (1, 4), (3, 4), (4, 5)):
                kv = (U_a * num) // den
                if 1 <= kv <= U_a:
                    ks.add(kv)
            k_vals = sorted(ks, reverse=True)
        La = float(L[a_idx])
        for h1 in k_vals:
            R = tuple(D_int[i] - h1 * v[i] for i in range(n_sizes))
            if not any(R):
                continue
            g, pv = _prim_vec(R)
            matches = prim_map.get(pv)
            if not matches:
                continue
            for q, b_idx in matches:
                if b_idx == a_idx or g % q != 0:
                    continue
                h2 = g // q
                if 1 <= h2 <= cols[b_idx][1]:
                    fab = h1 * La + h2 * float(L[b_idx])
                    prev = partner_best_fabric.get(b_idx)
                    if prev is None or fab < prev:
                        partner_best_fabric[b_idx] = fab
    return sorted(partner_best_fabric, key=lambda j: (partner_best_fabric[j], cols[j][0].key))


def _prune_by_reduced_cost(sizes: list[str], D: np.ndarray, cols: list[tuple[Column, int]],
                           weights: Mapping[tuple, float] | None, marker_cost_mm: float, keep: int,
                           *, W: float = 1.0, deadline: float | None = None) -> list[tuple[Column, int]]:
    """LP-aware pruning that keeps:
    1. All measured columns (`c.real_len is not None`),
    2. Single-size cover columns (`len(c.key) == 1`) needed for exact-order feasibility,
    3. All LP-relaxation basic/positive columns,
    4. Lowest LP reduced-cost columns + highest-efficiency columns + exact 2-marker residual & small residual columns.
    """
    m = len(cols)
    if m <= keep:
        return cols

    measured_idx = [j for j, (c, _) in enumerate(cols) if c.real_len is not None]
    if len(measured_idx) == m:
        return cols

    L = np.array([c.length for c, _ in cols], dtype=float)
    eff = np.array([c.area / (W * c.length) if c.length > 0 else c.est_eff for c, _ in cols], dtype=float)
    U = np.array([u for _, u in cols], dtype=float)
    wt = np.array([(weights or {}).get(c.key, 1.0) for c, _ in cols], dtype=float)
    cost = L * wt + (float(marker_cost_mm) / U if marker_cost_mm else 0.0)

    single_idx = [j for j, (column, _) in enumerate(cols) if len(column.key) == 1]
    chosen = set(measured_idx)
    chosen.update(single_idx)

    # Solve fast continuous LP relaxation to obtain basic columns and reduced costs
    r = np.zeros(m, dtype=float)
    lp_basic: list[int] = []
    have_lp = False
    if _HAS_SCIPY and linprog is not None:
        A = _build_matrix(sizes, cols)
        try:
            rem_lp = None if deadline is None else deadline - monotonic()
            if rem_lp is not None and rem_lp <= 1e-4:
                have_lp = False
            else:
                options = {} if rem_lp is None else {"time_limit": max(0.01, rem_lp)}
                with HIGHS_LOCK:
                    lp = linprog(cost, A_eq=A, b_eq=D, bounds=[(0.0, float(u)) for u in U], method="highs", options=options)
                if lp.status == 0 and lp.x is not None and lp.eqlin is not None and lp.eqlin.marginals is not None:
                    marginals = np.asarray(lp.eqlin.marginals, dtype=float)
                    if np.all(np.isfinite(marginals)):
                        r = cost - A.T @ marginals
                        lp_basic = [j for j in range(m) if lp.x[j] > 1e-9]
                        chosen.update(lp_basic)
                        have_lp = True
        except Exception:  # noqa: BLE001 - fall back to efficiency/residual ranking
            have_lp = False

    if not have_lp:
        # Fallback reduced-cost proxy when LP fails or SciPy is absent: negative efficiency
        r = -eff

    remaining_avail = m - len(chosen)
    if remaining_avail <= 0:
        return [cols[j] for j in sorted(chosen)]

    extra_singles = max(0, len(single_idx) - len(sizes))
    budget = max(0, keep - max(0, len(chosen) - extra_singles))
    if (measured_idx or budget == 0) and budget < min(remaining_avail, max(16, keep // 4)):
        # Ensure measured columns still have strong unmeasured LP/residual partners to complete exact plans
        budget = min(remaining_avail, max(16, keep // 4))

    rc_order = sorted(range(m), key=lambda j: (round(float(r[j]), 6), -float(eff[j]), -cols[j][0].n_sets, -cols[j][1], cols[j][0].key))
    eff_order = sorted(range(m), key=lambda j: (-float(eff[j]), round(float(r[j]), 6), -cols[j][0].n_sets, cols[j][0].key))

    # Build anchors for exact 2-marker residual partner discovery
    anchors: list[int] = []
    seen_a: set[int] = set()
    for j in [*lp_basic, *eff_order[:6], *rc_order[:6], *measured_idx[:6]]:
        if j not in seen_a:
            seen_a.add(j)
            anchors.append(j)
    D_int = tuple(int(round(x)) for x in D)
    resid_partners = _direct_residual_partners(sizes, D_int, cols, anchors, L)

    # Quota split of remaining budget: ~25% residual/complementary, ~20% top efficiency, ~55% lowest reduced cost
    q_resid = min(budget, max(6, int(round(0.25 * budget)))) if budget >= 8 else max(0, budget // 3)
    q_eff = min(budget - q_resid, max(4, int(round(0.20 * budget)))) if budget >= 8 else 0

    def _take(candidates: list[int], limit: int) -> int:
        added = 0
        for j in candidates:
            if added >= limit:
                break
            if j not in chosen:
                chosen.add(j)
                added += 1
        return added

    # 1) Direct 2-marker residual partners, tagged GCD/proportional/exchange columns, and small residual columns
    tagged_order = [j for j in rc_order if cols[j][0].meta.get("tag") in _SPECIAL_RESID_TAGS]
    small_order = [j for j in rc_order if 2 <= cols[j][0].n_sets <= 4]
    resid_added = _take(resid_partners, q_resid)
    if resid_added < q_resid:
        resid_added += _take(tagged_order, q_resid - resid_added)
    if resid_added < q_resid:
        resid_added += _take(small_order, q_resid - resid_added)

    # 2) Highest-efficiency columns
    eff_added = _take(eff_order, q_eff)

    # 3) Lowest LP reduced-cost columns (fills the rest of the budget)
    rc_left = max(0, budget - resid_added - eff_added)
    _take(rc_order, rc_left)

    return [cols[j] for j in sorted(chosen)]


def _best_few_marker_plan(sizes: list[str], D_int: tuple[int, ...], cols: list[tuple[Column, int]],
                          wt: np.ndarray, marker_cost_mm: float, min_plies: int,
                          max_markers: int | None, deadline: float) -> tuple[float, list[tuple[int, int]]] | None:
    """Exact optimal 1-marker and (when allowed) 2-marker plan over `cols` in milliseconds.

    Returns (milp_objective, [(col_idx, plies), ...]) or None when no exact 1/2-marker cover exists.
    """
    m = len(cols)
    if m == 0:
        return None
    n_sizes = len(sizes)
    L = np.array([c.length for c, _ in cols], dtype=float)
    y_cost = float(marker_cost_mm) + 1e-6 * float(L.mean())
    mp = [min(max(1, int(min_plies)), u) for _, u in cols]

    vecs = [_vec_of(c, sizes) for c, _ in cols]
    prim_map: dict[tuple[int, ...], list[tuple[int, int]]] = {}
    for idx, v in enumerate(vecs):
        g, pv = _prim_vec(v)
        if g > 0:
            prim_map.setdefault(pv, []).append((g, idx))

    best_obj = float("inf")
    best_assign: list[tuple[int, int]] | None = None

    def incumbent():
        return (best_obj, best_assign) if best_assign is not None else None

    # 1-marker exact plans: H * a == D
    if max_markers is None or max_markers >= 1:
        gD, pvD = _prim_vec(D_int)
        for q, idx in prim_map.get(pvD, ()):
            if gD % q == 0:
                h1 = gD // q
                if mp[idx] <= h1 <= cols[idx][1]:
                    obj = h1 * float(L[idx] * wt[idx]) + y_cost
                    if obj < best_obj - 1e-9:
                        best_obj = obj
                        best_assign = [(idx, h1)]

    if max_markers == 1:
        return (best_obj, best_assign) if best_assign is not None else None

    # 2-marker exact plans: H1 * a + H2 * b == D
    if max_markers is None or max_markers >= 2:
        if n_sizes == 1:
            D0 = D_int[0]
            for i in range(m):
                a0 = vecs[i][0]
                for j in range(i + 1, m):
                    b0 = vecs[j][0]
                    for h1 in range(mp[i], cols[i][1] + 1):
                        if h1 % 32 == 1 and monotonic() >= deadline:
                            return incumbent()
                        rem = D0 - h1 * a0
                        if rem <= 0:
                            break
                        if rem % b0 == 0:
                            h2 = rem // b0
                            if mp[j] <= h2 <= cols[j][1]:
                                obj = h1 * float(L[i] * wt[i]) + h2 * float(L[j] * wt[j]) + 2.0 * y_cost
                                if obj < best_obj - 1e-9:
                                    best_obj = obj
                                    best_assign = [(i, h1), (j, h2)]
        else:
            # Handle single-size `a` via projection onto remaining sizes (O(m), avoids huge U loops)
            single_by_size: dict[int, list[int]] = {}
            multi_indices: list[int] = []
            for idx, v in enumerate(vecs):
                nz = [i for i, x in enumerate(v) if x > 0]
                if len(nz) == 1:
                    single_by_size.setdefault(nz[0], []).append(idx)
                elif len(nz) >= 2:
                    multi_indices.append(idx)

            for s0, s_idxs in single_by_size.items():
                rem_D = tuple(D_int[i] for i in range(n_sizes) if i != s0)
                g_rem, pv_rem = _prim_vec(rem_D)
                if g_rem <= 0:
                    continue
                # With two requested sizes, the partner can also be a single-size column.
                partners = [*multi_indices, *single_by_size.get(1, [])] if n_sizes == 2 and s0 == 0 else multi_indices
                for jdx in partners:
                    vj = vecs[jdx]
                    rem_v = tuple(vj[i] for i in range(n_sizes) if i != s0)
                    gj, pvj = _prim_vec(rem_v)
                    if gj <= 0 or pvj != pv_rem or g_rem % gj != 0:
                        continue
                    h2 = g_rem // gj
                    if not (mp[jdx] <= h2 <= cols[jdx][1]):
                        continue
                    left0 = D_int[s0] - h2 * vj[s0]
                    if left0 <= 0:
                        continue
                    for idx in s_idxs:
                        a0 = vecs[idx][s0]
                        if left0 % a0 == 0:
                            h1 = left0 // a0
                            if mp[idx] <= h1 <= cols[idx][1]:
                                obj = h1 * float(L[idx] * wt[idx]) + h2 * float(L[jdx] * wt[jdx]) + 2.0 * y_cost
                                if obj < best_obj - 1e-9:
                                    best_obj = obj
                                    best_assign = [(idx, h1), (jdx, h2)]

            # Multi-size `a` + any `b` via primitive residual lookup
            for idx in multi_indices:
                v = vecs[idx]
                U_a = cols[idx][1]
                lo = mp[idx]
                c_a = float(L[idx] * wt[idx])
                if monotonic() >= deadline:
                    return incumbent()
                for h1 in range(lo, U_a + 1):
                    if h1 % 32 == 1 and monotonic() >= deadline:
                        return incumbent()
                    R = tuple(D_int[i] - h1 * v[i] for i in range(n_sizes))
                    if not any(R):
                        continue
                    g, pv = _prim_vec(R)
                    matches = prim_map.get(pv)
                    if not matches:
                        continue
                    for q, jdx in matches:
                        if jdx <= idx and len(cols[jdx][0].ratio) >= 2:
                            continue
                        if jdx == idx or g % q != 0:
                            continue
                        h2 = g // q
                        if mp[jdx] <= h2 <= cols[jdx][1]:
                            obj = h1 * c_a + h2 * float(L[jdx] * wt[jdx]) + 2.0 * y_cost
                            if obj < best_obj - 1e-9:
                                best_obj = obj
                                best_assign = [(idx, h1), (jdx, h2)]

    return (best_obj, best_assign) if best_assign is not None else None


def _build_cut_plan(instance: Instance, limits: Limits, strategy: str, cols: list[tuple[Column, int]],
                    assign: list[tuple[int, int]], notes: dict[str, Any]) -> CutPlan | None:
    sizes = instance.sizes()
    # Defensive exactness verification: sum_m H_m c_ms == D_s for every size
    for s in sizes:
        if sum(h * cols[idx][0].ratio.get(s, 0) for idx, h in assign) != int(instance.order[s]):
            return None
    markers = [
        PlanMarker(dict(cols[idx][0].ratio), int(h), split_spreads(int(h), limits.max_plies), cols[idx][0].length,
                   cols[idx][0])
        for idx, h in assign if h > 0
    ]
    if not markers:
        return None
    markers.sort(key=lambda pm: (-pm.plies * pm.est_len, tuple(sorted(pm.ratio.items()))))
    F = sum(pm.plies * pm.est_len for pm in markers)
    eff = instance.order_area / (instance.W * F) if F > 0 else 0.0
    return CutPlan(strategy, markers, F, eff, True, notes)


def solve_cop_milp(instance: Instance, columns: list[Column], limits: Limits, *, marker_cost_mm: float = 0.0,
                   max_markers: int | None = None, time_limit_s: float = 2.0, strategy: str = "milp",
                   min_plies: int = 1, weights: Mapping[tuple, float] | None = None,
                   mip_rel_gap: float = 2e-3, prune: int | None = 200,
                   est_table_margin: float | None = None) -> CutPlan | None:
    """min sum_m H_m * L_m + marker_cost_mm * y_m  s.t.  sum_m H_m c_ms = D_s (exact), H_m <= U * y_m, integers.

    Columns violating the limits (max_sets, max_table_len) are ignored. `weights` (column key -> factor) only bends
    the objective (strategy preference); the returned plan always carries the true lengths. `min_plies` is the
    smallest H of a marker that is used. Returns None when infeasible (or no solution within the time limit).
    """
    deadline = monotonic() + max(0.0, time_limit_s)
    sizes, all_cols = _filter_columns(instance, columns, limits, est_table_margin=est_table_margin)
    if not sizes or not all_cols:
        return None
    D_int = tuple(int(instance.order[s]) for s in sizes)
    D = np.array(D_int, dtype=float)

    # Exact fast solver for max_markers <= 2 over ALL valid columns (global optimum in ms, no big-M timeout)
    if max_markers is not None and max_markers <= 2:
        if max_markers <= 0:
            return None
        wt_all = np.array([(weights or {}).get(c.key, 1.0) for c, _ in all_cols], dtype=float)
        exact_few = _best_few_marker_plan(sizes, D_int, all_cols, wt_all, marker_cost_mm, min_plies, max_markers, deadline)
        if exact_few is None:
            return None
        timed_out = monotonic() >= deadline
        return _build_cut_plan(instance, limits, strategy, all_cols, exact_few[1],
                               {"status": int(timed_out), "mip_gap": None if timed_out else 0.0, "n_columns": len(all_cols)})

    use_y = marker_cost_mm > 0.0 or max_markers is not None or int(min_plies) > 1
    cols = all_cols
    if prune and len(cols) > prune:
        cols = _prune_by_reduced_cost(sizes, D, cols, weights, marker_cost_mm, prune, W=instance.W, deadline=deadline)
        if use_y and len(cols) > prune:
            # _prune_by_reduced_cost preserves every single-size column (e.g. 40-50 cols across S:1..cap).
            # In big-M binary MILPs (use_y=True), intermediate unmeasured single-size columns bloat the
            # branch-and-bound tree. Keep min-sets and max-sets single-size covers per size (exact feasibility
            # + full-length single-size option) plus all measured and multi-size columns.
            singles_by_s: dict[str, list[int]] = {}
            for j, (c, _) in enumerate(cols):
                if len(c.key) == 1 and c.real_len is None:
                    singles_by_s.setdefault(c.key[0][0], []).append(j)
            keep_single: set[int] = set()
            for idxs in singles_by_s.values():
                idxs_sorted = sorted(idxs, key=lambda j: cols[j][0].n_sets)
                keep_single.add(idxs_sorted[0])
                keep_single.add(idxs_sorted[-1])
            cols = [
                cols[j]
                for j in range(len(cols))
                if (len(cols[j][0].key) != 1 or cols[j][0].real_len is not None or j in keep_single)
            ]
    m = len(cols)
    if m == 0:
        return None

    L = np.array([c.length for c, _ in cols], dtype=float)
    wt = np.array([(weights or {}).get(c.key, 1.0) for c, _ in cols], dtype=float)
    U = np.array([u for _, u in cols], dtype=float)
    y_cost = float(marker_cost_mm) + 1e-6 * float(L.mean())

    # Exact 1/2-marker primal candidate when marker count is penalized (capped time so HiGHS MILP always runs)
    few_best: tuple[float, list[tuple[int, int]]] | None = None
    if marker_cost_mm > 0.0:
        few_deadline = min(deadline, monotonic() + min(0.06, 0.25 * max(0.0, deadline - monotonic())))
        few_best = _best_few_marker_plan(sizes, D_int, cols, wt, marker_cost_mm, min_plies, max_markers, few_deadline)

    if not _HAS_SCIPY or milp is None or monotonic() >= deadline:
        if few_best is not None:
            return _build_cut_plan(instance, limits, strategy, cols, few_best[1],
                                   {"status": 1, "mip_gap": None, "n_columns": m})
        return None

    A = _build_matrix(sizes, cols)
    rem_milp = max(0.01, deadline - monotonic())
    if not use_y:
        # Pure integer cutting-stock MILP (no binary y / big-M rows): solves in milliseconds
        rows = [LinearConstraint(csc_matrix(A), D, D)]
        with HIGHS_LOCK:
            res = milp(L * wt, constraints=rows, integrality=np.ones(m), bounds=Bounds(np.zeros(m), U),
                       options={"time_limit": rem_milp, "mip_rel_gap": float(mip_rel_gap), "disp": False})
    else:
        mp = np.minimum(np.maximum(1, int(min_plies)), U)          # a marker never needs more plies than U
        cost = np.concatenate([L * wt, np.full(m, y_cost)])
        # variables x = [H_1..H_m, y_1..y_m]
        I = identity(m, format="csc")
        rows = [LinearConstraint(hstack([csc_matrix(A), csc_matrix((len(sizes), m))], format="csc"), D, D),
                LinearConstraint(hstack([I, diags(-U)], format="csc"), -np.inf, 0.0),          # H <= U y
                LinearConstraint(hstack([I, diags(-mp)], format="csc"), 0.0, np.inf)]          # H >= mp y
        if max_markers is not None:
            rows.append(LinearConstraint(csc_matrix(np.hstack([np.zeros((1, m)), np.ones((1, m))])), 0.0,
                                         float(max_markers)))
        ub = np.concatenate([U, np.ones(m)])
        with HIGHS_LOCK:
            res = milp(cost, constraints=rows, integrality=np.ones(2 * m), bounds=Bounds(np.zeros(2 * m), ub),
                       options={"time_limit": rem_milp, "mip_rel_gap": float(mip_rel_gap), "disp": False})

    milp_assign: list[tuple[int, int]] | None = None
    milp_obj = float("inf")
    if res.x is not None and res.status in (0, 1):
        H = np.rint(res.x[:m]).astype(int)
        if np.allclose(A @ H, D):
            milp_assign = [(idx, int(h)) for idx, h in enumerate(H) if h > 0]
            milp_obj = sum(h * float(L[idx] * wt[idx]) for idx, h in milp_assign) + len(milp_assign) * y_cost

    if not use_y and monotonic() < deadline and (milp_assign is None or (getattr(res, "mip_gap", 0) or 0) > 1e-9):
        # HiGHS can accept a nonzero relative gap. Check the compact exact covers
        # against that incumbent while there is still time in this call's budget.
        few_best = _best_few_marker_plan(sizes, D_int, cols, wt, marker_cost_mm, min_plies, 2, deadline)

    if milp_assign is None and few_best is None:
        if prune and len(all_cols) > m and res.status == 2 and monotonic() < deadline:       # pruned pool infeasible: retry with every column
            return solve_cop_milp(instance, columns, limits, marker_cost_mm=marker_cost_mm, max_markers=max_markers,
                                  time_limit_s=max(0.0, deadline - monotonic()), strategy=strategy, min_plies=min_plies, weights=weights,
                                  mip_rel_gap=mip_rel_gap, prune=None, est_table_margin=est_table_margin)
        return None

    if few_best is not None and (milp_assign is None or few_best[0] < milp_obj - 1e-9):
        return _build_cut_plan(instance, limits, strategy, cols, few_best[1],
                               {"status": int(res.status), "mip_gap": getattr(res, "mip_gap", None), "n_columns": m})

    assert milp_assign is not None
    return _build_cut_plan(instance, limits, strategy, cols, milp_assign,
                           {"status": int(res.status), "mip_gap": getattr(res, "mip_gap", None), "n_columns": m})
