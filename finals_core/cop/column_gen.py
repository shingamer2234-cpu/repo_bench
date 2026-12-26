"""GCD-aware marker ratio (column) generation (owner: SA-2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from math import ceil, gcd
from functools import reduce
from typing import Any

from ..schema import Instance, Limits, ratio_key
from .surrogate import Surrogate

DEFAULT_MAX_SETS_CAP = 10
FULL_ENUM_SETS = 12            # every ratio is enumerated up to this many sets; above it a structured subset
TABLE_MARGIN = 0.97            # an estimated length is only accepted up to 97 % of the table


@dataclass
class Column:
    """A candidate marker: sets per size. est_len / est_eff from the surrogate; real_len once nested."""

    ratio: dict[str, int]
    key: tuple
    n_sets: int
    area: float                 # piece area of one marker, mm^2
    est_len: float              # mm
    est_eff: float              # 0..1
    real_len: float | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def length(self) -> float:
        """Real length when known, else the estimate (mm)."""
        return self.real_len if self.real_len is not None else self.est_len


def column_fits_table(col: Column, max_table_len: float | None) -> bool:
    """Real length must be <= table, an estimate only up to 97 % of it."""
    if not max_table_len:
        return True
    if col.real_len is not None:
        return col.real_len <= max_table_len + 1e-9
    return col.est_len <= TABLE_MARGIN * max_table_len


def _enum(D: list[int], N: int) -> list[tuple[int, ...]]:
    """Every c with 0 <= c_i <= D_i and 1 <= sum c <= N."""
    out: list[tuple[int, ...]] = []
    k = len(D)
    cur = [0] * k

    def rec(i: int, left: int) -> None:
        if i == k:
            if left < N:
                out.append(tuple(cur))
            return
        for v in range(0, min(D[i], left) + 1):
            cur[i] = v
            rec(i + 1, left - v)
        cur[i] = 0

    rec(0, N)
    return out


def _proportional(D: list[int], n: int) -> tuple[int, ...]:
    """Largest-remainder rounding of D * n / sum(D)."""
    tot = sum(D)
    raw = [d * n / tot for d in D]
    c = [int(x) for x in raw]
    order = sorted(range(len(D)), key=lambda i: (-(raw[i] - c[i]), i))
    for i in order[: n - sum(c)]:
        c[i] += 1
    return tuple(min(c[i], D[i]) for i in range(len(D)))


def _structured(D: list[int], n: int) -> set[tuple[int, ...]]:
    """A deterministic subset of the ratios with exactly n sets (n > FULL_ENUM_SETS)."""
    k = len(D)
    out: set[tuple[int, ...]] = set()
    base = _proportional(D, n)
    if sum(base) == n:
        out.add(base)
        for i in range(k):
            for j in range(k):
                if i != j and base[j] > 0 and base[i] < D[i]:
                    v = list(base)
                    v[i] += 1
                    v[j] -= 1
                    out.add(tuple(v))
    for i in range(k):
        if D[i] >= n:
            v = [0] * k
            v[i] = n
            out.add(tuple(v))
    for i, j in combinations(range(k), 2):
        a = n // 2
        if D[i] >= a and D[j] >= n - a:
            v = [0] * k
            v[i], v[j] = a, n - a
            out.add(tuple(v))
    return out


def order_gcd(instance: Instance) -> int:
    return reduce(gcd, [instance.order[s] for s in instance.sizes()] or [1])


def piece_extents(instance: Instance) -> dict[str, float]:
    """Longest piece x-extent (bbox width, mm) per size: a marker is at least that long (angles 0 / 180 only)."""
    out: dict[str, float] = {}
    for p in instance.pieces:
        b = p.bbox
        out[p.size] = max(out.get(p.size, 0.0), b[2] - b[0])
    return out


def make_column(instance: Instance, surrogate: Surrogate, ratio: dict[str, int], tag: str = "",
                ext: dict[str, float] | None = None) -> Column:
    """One Column from a ratio, with the surrogate's estimate (the real length when the surrogate knows it). An
    estimate is never shorter than the longest piece of the ratio (a thin long piece makes area / (W * eff) tiny)."""
    area = surrogate.ratio_area(ratio)
    eff = surrogate.est_eff(ratio)
    key = ratio_key(ratio)
    est = area / (instance.W * eff)
    real = surrogate.real.get(key)
    if real is None:
        ext = ext if ext is not None else piece_extents(instance)
        floor = max([ext.get(s, 0.0) for s, c in ratio.items() if c] or [0.0])
        if floor > est:
            est = floor
            eff = area / (instance.W * est) if est > 0 else eff
    col = Column(dict(ratio), key, sum(ratio.values()), area, est, eff, real)
    col.meta["tag"] = tag
    if col.real_len is not None:
        col.est_len = col.real_len
    return col


def generate_columns(instance: Instance, limits: Limits, surrogate: Surrogate, *, max_sets_cap: int | None = None,
                     single_size_only: bool = False, max_columns: int = 5000) -> list[Column]:
    """Every useful ratio with 1 <= n_sets <= max_sets (limits or cap) and est_len <= max_table_len (if set).

    GCD-aware: besides all small ratios, the ratios proportional to D/d (d | gcd(D)) are always kept. When more than
    `max_columns` remain, the best est_eff per n_sets are kept (single sets and proportional ratios are protected).
    """
    sizes = instance.sizes()
    if not sizes:
        return []
    D = [int(instance.order[s]) for s in sizes]
    cap = int(limits.max_sets) if limits.max_sets else int(max_sets_cap or DEFAULT_MAX_SETS_CAP)
    cap = max(1, cap)
    vecs: dict[tuple[int, ...], str] = {}      # vector -> tag
    full = min(cap, FULL_ENUM_SETS)
    for v in _enum(D, full):
        vecs[v] = ""
    for n in range(full + 1, cap + 1):
        for v in _structured(D, n):
            vecs[v] = ""
    g = reduce(gcd, D)
    for d in range(1, g + 1):
        if g % d == 0 and sum(D) // d <= cap:
            vecs[tuple(x // d for x in D)] = "prop"
    k = len(sizes)
    for i in range(k):
        v = [0] * k
        v[i] = 1
        vecs[tuple(v)] = "single"
    cols: list[Column] = []
    allc: list[Column] = []
    ext = piece_extents(instance)
    for v in sorted(vecs):
        if single_size_only and sum(1 for x in v if x) != 1:
            continue
        ratio = {s: c for s, c in zip(sizes, v) if c}
        n = sum(v)
        if n < 1 or n > cap:
            continue
        col = make_column(instance, surrogate, ratio, vecs[v], ext)
        allc.append(col)
        if not column_fits_table(col, limits.max_table_len):
            continue
        cols.append(col)
    if not cols and limits.max_table_len:
        # the 97 % margin dropped everything: accept the estimates that still fit the table itself
        cols = [c for c in allc if c.length <= limits.max_table_len]
    if len(cols) > max_columns:
        cols = _cap_columns(cols, max_columns)
    return cols


def _cap_columns(cols: list[Column], max_columns: int) -> list[Column]:
    keep = [c for c in cols if c.meta.get("tag")]
    rest = [c for c in cols if not c.meta.get("tag")]
    left = max(0, max_columns - len(keep))
    levels = sorted({c.n_sets for c in rest})
    if left and levels:
        quota = ceil(left / len(levels))
        for n in levels:
            grp = sorted((c for c in rest if c.n_sets == n), key=lambda c: (-c.est_eff, c.key))
            keep.extend(grp[:quota])
    keep.sort(key=lambda c: (c.n_sets, c.key))
    return keep
