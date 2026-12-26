"""GCD-aware marker ratio (column) generation (owner: SA-2)."""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from math import ceil, comb, gcd
from functools import reduce
from typing import Any

from ..schema import Instance, Limits, ratio_key
from .surrogate import Surrogate

DEFAULT_MAX_SETS_CAP = 10
FULL_ENUM_SETS = 12            # every ratio is enumerated up to this many sets; above it a structured subset
MAX_FULL_ENUM_VECS = 5000      # safety bound on full enumeration when an order has many sizes (k >= 5)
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


def _even_proportional(D: list[int], n: int) -> tuple[int, ...] | None:
    """Largest-remainder all-even rounding of D * n / sum(D) for even n (high synergy in bundle_one_way)."""
    if n < 2 or n % 2 != 0:
        return None
    half_D = [d // 2 for d in D]
    if sum(half_D) < n // 2:
        return None
    half = _proportional(half_D, n // 2)
    if sum(half) != n // 2:
        return None
    return tuple(2 * x for x in half)


def _proportional_subset(D: list[int], subset: tuple[int, ...], n: int) -> tuple[int, ...] | None:
    """Largest-remainder rounding of n sets restricted to `subset` of size indices."""
    sub_D = [D[i] for i in subset]
    if sum(sub_D) < n or n < 1:
        return None
    sub_c = _proportional(sub_D, n)
    if sum(sub_c) != n:
        return None
    v = [0] * len(D)
    for idx, val in zip(subset, sub_c):
        v[idx] = val
    return tuple(v)


def _structured(D: list[int], n: int) -> set[tuple[int, ...]]:
    """A deterministic high-synergy subset of the ratios with exactly n sets (used when n > full-enum limit)."""
    k = len(D)
    out: set[tuple[int, ...]] = set()
    base = _proportional(D, n)
    if sum(base) == n:
        out.add(base)
        # 1-step and 2-step neighborhood transfers around the proportional base
        for i in range(k):
            for j in range(k):
                if i != j and base[j] > 0 and base[i] < D[i]:
                    v = list(base)
                    v[i] += 1
                    v[j] -= 1
                    out.add(tuple(v))
                if i != j and base[j] >= 2 and base[i] + 2 <= D[i]:
                    v = list(base)
                    v[i] += 2
                    v[j] -= 2
                    out.add(tuple(v))
    # All-even proportional rounding (eliminates odd-set bundle_one_way penalty)
    even_base = _even_proportional(D, n)
    if even_base is not None:
        out.add(even_base)
    # Exact multiples of smaller proportional ratios (m * proportional(D, n // m))
    for mult in (2, 3, 4):
        if n % mult == 0 and n // mult >= 2:
            sub = _proportional(D, n // mult)
            scaled = tuple(mult * x for x in sub)
            if sum(scaled) == n and all(scaled[i] <= D[i] for i in range(k)):
                out.add(scaled)
    # Single-size full markers
    for i in range(k):
        if D[i] >= n:
            v = [0] * k
            v[i] = n
            out.add(tuple(v))
    # Balanced & demand-proportional 2-size pairs (including S+XL and M+L interlocking pairs)
    for i, j in combinations(range(k), 2):
        splits = {n // 2, n - n // 2}
        if n >= 3:
            splits.update({n // 3, n - n // 3})
        denom = D[i] + D[j]
        if denom > 0:
            splits.add(round(n * D[i] / denom))
        for a in splits:
            b = n - a
            if a > 0 and b > 0 and D[i] >= a and D[j] >= b:
                v = [0] * k
                v[i], v[j] = a, b
                out.add(tuple(v))
    # Balanced 3-size triples (critical for covering remaining 3 sizes after one size finishes)
    if k >= 3 and n >= 3:
        for triple in combinations(range(k), 3):
            tv = _proportional_subset(D, triple, n)
            if tv is not None:
                out.add(tv)
    return out


def width_slack(instance: Instance, ratio: dict[str, int]) -> float:
    """Fast 1D strip-height stacking slack in [0, 1] of the largest body panels in `ratio` across `W`.

    Lower = tighter width-matching (e.g. 3*S_BK20 = 1399 <= 1450 on 232161, or 2*XL_BK1+2*XL_FT = 1427 <= 1450 on PPJ).
    Higher = severe height quantization dead-strip waste across `W` (e.g. XL alone on 228/9968).
    """
    W = float(instance.W)
    if W <= 0.0:
        return 0.0
    # Collect heights of top body panels (height >= 20% of W, top 4 per size)
    heights: list[float] = []
    for s, c in ratio.items():
        if int(c) <= 0:
            continue
        pcs = sorted(instance.pieces_of(s), key=lambda p: -(p.bbox[3] - p.bbox[1]))
        big = [float(p.bbox[3] - p.bbox[1]) for p in pcs[:4] if (p.bbox[3] - p.bbox[1]) >= 0.18 * W]
        if not big and pcs:
            big = [float(pcs[0].bbox[3] - pcs[0].bbox[1])]
        heights.extend(big)
    if not heights:
        return 0.0
    # Best-fit 1D packing slack over 1..4 panels drawn from `heights` (with repetition) fitting <= W
    uniq = sorted({round(h, 1) for h in heights if 0.0 < h <= W}, reverse=True)[:10]
    if not uniq:
        return 0.5
    best_fill = 0.0
    # 1-panel, 2-panel, 3-panel, and 4-panel sums across W
    sums1 = uniq
    best_fill = max(best_fill, sums1[0])
    sums2: list[float] = []
    for i, a in enumerate(sums1):
        for b in sums1[i:]:
            s2 = a + b
            if s2 <= W + 1e-6:
                sums2.append(s2)
                if s2 > best_fill:
                    best_fill = s2
    for a in sums1:
        for s2 in sums2:
            s3 = a + s2
            if s3 <= W + 1e-6 and s3 > best_fill:
                best_fill = s3
    for i, s2a in enumerate(sums2):
        for s2b in sums2[i:]:
            s4 = s2a + s2b
            if s4 <= W + 1e-6 and s4 > best_fill:
                best_fill = s4
    return max(0.0, min(1.0, (W - best_fill) / W))


def _residual_and_synergy_vecs(D: list[int], cap: int) -> dict[tuple[int, ...], str]:
    """High-synergy proportional multiples, balanced & asymmetric size pairs, full single-size markers,
    and exact GCD residual ratios."""
    k = len(D)
    tagged: dict[tuple[int, ...], str] = {}
    tot = sum(D)
    if k == 0 or tot <= 0:
        return tagged

    def _add_tag(v: tuple[int, ...], tag: str) -> None:
        n = sum(v)
        if 1 <= n <= cap and all(0 <= v[i] <= D[i] for i in range(k)):
            tagged.setdefault(v, tag)

    # 1. Proportional ratios across key set counts + all-even multiples (strong mixed-size synergy)
    prop_ns = sorted({n for n in (cap, cap - 1, cap - 2, cap // 2, (2 * cap) // 3, 4, 6, 8) if 2 <= n <= cap})
    anchors: list[tuple[int, ...]] = []
    for n in prop_ns:
        base = _proportional(D, n)
        if sum(base) == n:
            _add_tag(base, "synergy")
            anchors.append(base)
        ev = _even_proportional(D, n)
        if ev is not None:
            _add_tag(ev, "synergy")
            if ev not in anchors:
                anchors.append(ev)

    # 2. Full single-size markers (4x fewer unique item types in Sparrow; dominates on width-matched sizes)
    single_ns = sorted({n for n in (cap, cap - 1, cap - 2, max(4, cap // 2), 6, 8, 10) if 2 <= n <= cap})
    for i in range(k):
        for n in single_ns:
            if D[i] >= n:
                v = [0] * k
                v[i] = n
                _add_tag(tuple(v), "synergy")

    # 3. Balanced & asymmetric height-matched extreme/inner pairs (S+XL, M+L, S5-XL2, S3-XL6) when k >= 2
    if k >= 2:
        key_pairs = [(0, k - 1)]
        if k >= 4:
            key_pairs.append((1, 2))
        pair_ns = sorted({n for n in (cap, cap - 1, cap - 2, cap // 2, 6, 7, 8, 9, 10) if 2 <= n <= cap})
        for i, j in key_pairs:
            for n in pair_ns:
                splits = {n // 2, n - n // 2}
                if n >= 5:
                    splits.update({n // 3, n - n // 3, max(1, (2 * n) // 7), n - max(1, (2 * n) // 7)})
                for a in splits:
                    b = n - a
                    if a > 0 and b > 0 and D[i] >= a and D[j] >= b:
                        v = [0] * k
                        v[i], v[j] = a, b
                        _add_tag(tuple(v), "synergy")

    # 3. Exact GCD residual complements of anchor proportional ratios (enables zero-tail 2-marker plans)
    for base in anchors[:8]:
        U = min((D[i] // base[i] for i in range(k) if base[i] > 0), default=0)
        if U < 1:
            continue
        k_cands = sorted({kv for kv in (U, U - 1, U - 2, U // 2, (2 * U) // 3, (3 * U) // 4) if 1 <= kv <= U},
                         reverse=True)
        for kv in k_cands:
            R = [D[i] - kv * base[i] for i in range(k)]
            if not any(R):
                continue
            g_r = reduce(gcd, R)
            b0 = [r // g_r for r in R]
            n0 = sum(b0)
            if 1 <= n0 <= cap:
                q_max = min(g_r, cap // n0)
                added_q = 0
                for q in range(q_max, 0, -1):
                    if g_r % q == 0:
                        _add_tag(tuple(q * x for x in b0), "resid")
                        added_q += 1
                        if added_q >= 2:
                            break

    # 4. When gcd(D) > 1 and primitive order D_prim = D/g exceeds cap (e.g. V3207-BLUE),
    #    decompose D_prim into exact 2-part / 3-part complementary ratios fitting `cap`.
    g = reduce(gcd, D)
    if g > 1:
        D_prim = [x // g for x in D]
        s_prim = sum(D_prim)
        if s_prim > cap:
            for n in sorted({n for n in (cap, cap - 1, s_prim // 2, s_prim // 3) if 2 <= n <= cap}, reverse=True):
                p1 = _proportional(D_prim, n)
                if sum(p1) != n:
                    continue
                for mult in (1, 2):
                    rem = [D_prim[i] - mult * p1[i] for i in range(k)]
                    if any(x < 0 for x in rem) or not any(rem):
                        continue
                    g_rem = reduce(gcd, rem)
                    r0 = [x // g_rem for x in rem]
                    if 1 <= sum(r0) <= cap:
                        _add_tag(p1, "synergy")
                        q_max = min(g_rem, cap // sum(r0))
                        for q in range(q_max, 0, -1):
                            if g_rem % q == 0:
                                _add_tag(tuple(q * x for x in r0), "resid")
                                break
    return tagged


def _balance_distance(col: Column, sizes: list[str], D: list[int], total_D: int) -> float:
    """L1 distance between column's size share and the order's size share (lower = better balanced)."""
    if total_D <= 0 or col.n_sets <= 0:
        return 0.0
    return sum(abs(col.ratio.get(s, 0) / col.n_sets - d / total_D) for s, d in zip(sizes, D))


def order_gcd(instance: Instance) -> int:
    return reduce(gcd, [instance.order[s] for s in instance.sizes()] or [1])


def generate_columns(instance: Instance, limits: Limits, surrogate: Surrogate, *, max_sets_cap: int | None = None,
                     single_size_only: bool = False, max_columns: int = 5000) -> list[Column]:
    """Every useful ratio with 1 <= n_sets <= max_sets (limits or cap) and est_len <= max_table_len (if set).

    GCD-aware: besides all small ratios, the ratios proportional to D/d (d | gcd(D)), high-synergy mixed-size
    proportional multiples, balanced pairs (e.g. S+XL / M+L), and exact GCD residual ratios are included even when
    `cap > FULL_ENUM_SETS`. When more than `max_columns` remain, the best est_eff & high-synergy ratios per n_sets
    are kept (single sets and exact proportional ratios are protected).
    """
    sizes = instance.sizes()
    if not sizes:
        return []
    D = [int(instance.order[s]) for s in sizes]
    k = len(sizes)
    cap = int(limits.max_sets) if limits.max_sets else int(max_sets_cap or DEFAULT_MAX_SETS_CAP)
    cap = max(1, cap)
    vecs: dict[tuple[int, ...], str] = {}      # vector -> tag
    # Full enumeration up to FULL_ENUM_SETS (bounded for orders with many sizes k >= 5)
    full = min(cap, FULL_ENUM_SETS)
    while full > 1 and comb(full + k, k) - 1 > MAX_FULL_ENUM_VECS:
        full -= 1
    for v in _enum(D, full):
        vecs[v] = ""
    for n in range(full + 1, cap + 1):
        for v in _structured(D, n):
            vecs.setdefault(v, "")
    # High-synergy proportional multiples, balanced S+XL / M+L pairs, and exact GCD residual ratios
    for v, tag in _residual_and_synergy_vecs(D, cap).items():
        if not vecs.get(v):
            vecs[v] = tag
    g = reduce(gcd, D)
    for d in range(1, g + 1):
        if g % d == 0 and sum(D) // d <= cap:
            vecs[tuple(x // d for x in D)] = "prop"
    for i in range(k):
        v = [0] * k
        v[i] = 1
        vecs[tuple(v)] = "single"
    cols: list[Column] = []
    for v in sorted(vecs):
        if single_size_only and sum(1 for x in v if x) != 1:
            continue
        ratio = {s: c for s, c in zip(sizes, v) if c}
        n = sum(v)
        if n < 1 or n > cap:
            continue
        area = surrogate.ratio_area(ratio)
        eff = surrogate.est_eff(ratio)
        key = ratio_key(ratio)
        col = Column(ratio, key, n, area, area / (instance.W * eff), eff, surrogate.real.get(key))
        col.meta["tag"] = vecs[v]
        if col.real_len is not None:
            col.est_len = col.real_len
        if not column_fits_table(col, limits.max_table_len):
            continue
        cols.append(col)
    if len(cols) > max_columns:
        cols = _cap_columns(cols, max_columns, sizes=sizes, D=D)
    return cols


def _cap_columns(cols: list[Column], max_columns: int, *, sizes: list[str] | None = None,
                 D: list[int] | None = None) -> list[Column]:
    protected_tags = {"single", "prop"}
    priority_tags = {"synergy", "resid"}
    keep = [c for c in cols if c.meta.get("tag") in protected_tags]
    rest = [c for c in cols if c.meta.get("tag") not in protected_tags]
    left = max(0, max_columns - len(keep))
    levels = sorted({c.n_sets for c in rest})
    total_D = sum(D) if D else 0
    if left and levels:
        quota = ceil(left / len(levels))
        for n in levels:
            if sizes and D:
                grp = sorted(
                    (c for c in rest if c.n_sets == n),
                    key=lambda c: (
                        0 if c.meta.get("tag") in priority_tags else 1,
                        -round(c.est_eff, 6),
                        -len(c.ratio),
                        round(_balance_distance(c, sizes, D, total_D), 6),
                        c.key,
                    ),
                )
            else:
                grp = sorted(
                    (c for c in rest if c.n_sets == n),
                    key=lambda c: (0 if c.meta.get("tag") in priority_tags else 1, -c.est_eff, c.key),
                )
            keep.extend(grp[:quota])
    keep.sort(key=lambda c: (c.n_sets, c.key))
    return keep
