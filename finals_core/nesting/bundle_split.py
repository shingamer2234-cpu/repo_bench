"""bundle_one_way exact split on top of spyrrow (owner: SA-3).

For c_s sets of size s, k_s sets are fixed at 0 degrees (spyrrow item "id#s@0", allowed [0]) and c_s - k_s at
180 degrees ("id#s@180", allowed [180]); after nesting, the copies of each orientation are grouped back into
complete sets, so every (marker_id, set_id) has one angle. Default k_s = floor(c_s / 2); `phase_variants` gives
other splits (odd sizes alternating floor / ceil, all-0, ...).

Everything here is pure (no spyrrow, no geometry).
"""
from __future__ import annotations

from itertools import product
from typing import Mapping, Sequence

from ..schema import size_sort_key

DEFAULT_PHASE_ORDER: tuple[str, ...] = (
    "floor",
    "alt_true",
    "outer_inner",
    "outer_inner_inv",
    "alt_false",
    "ceil",
    "small_large",
    "all_0",
    "all_180",
    "thirds_low",
    "thirds_high",
)

AREA_PHASE_ORDER: tuple[str, ...] = (
    "floor",
    "area_bal",
    "area_bal_inv",
    "area_half",
    "alt_true",
    "outer_inner",
    "outer_inner_inv",
    "alt_false",
    "ceil",
    "small_large",
    "all_0",
    "all_180",
    "thirds_low",
    "thirds_high",
)


def _sizes(ratio: Mapping[str, int]) -> list[str]:
    return sorted((s for s, c in ratio.items() if int(c) > 0), key=size_sort_key)


def default_k(ratio: Mapping[str, int]) -> dict[str, int]:
    """Sets at 0 degrees per size: floor(c_s / 2) (the rest, ceil(c_s / 2), go to 180)."""
    return {s: int(ratio[s]) // 2 for s in _sizes(ratio)}


def normalize_k(ratio: Mapping[str, int], k: Mapping[str, int] | None) -> dict[str, int]:
    """Validate a split: one k_s with 0 <= k_s <= c_s for every size of the ratio; missing sizes get the default."""
    base = default_k(ratio)
    if k is None:
        return base
    out = {}
    for s in _sizes(ratio):
        v = int(k[s]) if s in k else base[s]
        if not 0 <= v <= int(ratio[s]):
            raise ValueError(f"bundle_k[{s!r}] = {v} outside 0..{int(ratio[s])}")
        out[s] = v
    return out


def split_counts(ratio: Mapping[str, int], k: Mapping[str, int] | None = None) -> dict[str, tuple[int, int]]:
    """{size: (sets at 0 degrees, sets at 180 degrees)}; the two numbers add up to c_s."""
    kk = normalize_k(ratio, k)
    return {s: (kk[s], int(ratio[s]) - kk[s]) for s in kk}


def set_angles(ratio: Mapping[str, int], k: Mapping[str, int] | None = None) -> dict[str, list[int]]:
    """{size: [angle of set 0, angle of set 1, ...]}: the first k_s sets at 0, the others at 180."""
    return {s: [0] * a + [180] * b for s, (a, b) in split_counts(ratio, k).items()}


def k_key(k: Mapping[str, int] | None) -> tuple | None:
    """Hashable canonical form of a split (None stays None)."""
    return None if k is None else tuple(sorted((s, int(v)) for s, v in k.items()))


def split_area_imbalance(ratio: Mapping[str, int], k: Mapping[str, int] | None,
                         size_areas: Mapping[str, float]) -> float:
    """Absolute area difference |area(0 deg) - area(180 deg)| for a split."""
    kk = normalize_k(ratio, k)
    return abs(sum((2 * kk[s] - int(ratio[s])) * float(size_areas[s]) for s in kk))


def _complement(c: Mapping[str, int], k: Mapping[str, int]) -> dict[str, int]:
    return {s: c[s] - k[s] for s in c}


def area_balanced_splits(ratio: Mapping[str, int], size_areas: Mapping[str, float]) -> list[dict[str, int]]:
    """Return up to 3 distinct area-balanced splits: [best_odd, complement, best_half].

    1. `best_odd`: exact minimum |area(0) - area(180)| over odd-count sizes (k_s in {floor, ceil}, even sizes fixed at
       c_s / 2). Exact 2^|odd| enumeration when |odd| <= 12, greedy largest-first fallback otherwise.
    2. `complement`: exact 0/180 mirror of `best_odd` (omitted when identical).
    3. `best_half`: lowest-imbalance split distinct from the first two within the local half-neighborhood
       k_s in [floor(c_s/2) - 1, ceil(c_s/2) + 1] (allowing even sizes to shift by +/-1 to better balance odd sizes).
    """
    sizes = _sizes(ratio)
    if not sizes:
        return [{}]
    c = {s: int(ratio[s]) for s in sizes}
    floor = {s: c[s] // 2 for s in sizes}
    ceil = {s: (c[s] + 1) // 2 for s in sizes}
    areas = {s: float(size_areas[s]) for s in sizes}
    total_sets = sum(c.values())
    odd = [s for s in sizes if c[s] % 2]

    def score(k: Mapping[str, int]) -> tuple[float, float, int, tuple]:
        diff = sum((2 * k[s] - c[s]) * areas[s] for s in sizes)
        return (round(abs(diff), 9), abs(sum(k.values()) - 0.5 * total_sets), 0 if diff >= -1e-9 else 1, k_key(k) or ())

    odd_ranked: list[dict[str, int]] = []
    if not odd:
        best = dict(floor)
        odd_ranked = [best]
    elif len(odd) <= 12:
        for mask in range(1 << len(odd)):
            cand = dict(floor)
            for i, s in enumerate(odd):
                if (mask >> i) & 1:
                    cand[s] = ceil[s]
            odd_ranked.append(cand)
        odd_ranked.sort(key=score)
        best = odd_ranked[0]
    else:
        # Greedy largest-first bin balancing fallback for synthetic high-size-count ratios
        best = dict(floor)
        diff = 0.0
        for s in sorted(odd, key=lambda x: (-areas[x], x)):
            if diff <= 0.0:
                best[s] = ceil[s]
                diff += areas[s]
            else:
                best[s] = floor[s]
                diff -= areas[s]
        odd_ranked = [best, _complement(c, best)]

    comp = _complement(c, best)
    out: list[dict[str, int]] = [dict(best)]
    seen = {k_key(best)}
    if k_key(comp) not in seen:
        seen.add(k_key(comp))
        out.append(comp)

    # Best distinct half-balanced split in the +/-1 neighborhood around half
    domains = [range(max(0, floor[s] - 1), min(c[s], ceil[s] + 1) + 1) for s in sizes]
    combo_count = 1
    for dom in domains:
        combo_count *= len(dom)

    half_cands: list[dict[str, int]] = []
    if combo_count <= 4096:
        for vals in product(*domains):
            cand = dict(zip(sizes, vals))
            if k_key(cand) not in seen:
                half_cands.append(cand)
    else:
        for cand in odd_ranked:
            if k_key(cand) not in seen:
                half_cands.append(cand)
        for s in sizes:
            for delta in (-1, 1):
                v = best[s] + delta
                if 0 <= v <= c[s]:
                    cand = dict(best)
                    cand[s] = v
                    if k_key(cand) not in seen:
                        half_cands.append(cand)

    if half_cands:
        half_cands.sort(key=score)
        out.append(half_cands[0])
    return out


def named_variants(ratio: Mapping[str, int],
                   size_areas: Mapping[str, float] | None = None) -> dict[str, dict[str, int]]:
    """Named 0/180 splits for `ratio`.

    Includes `outer_inner` / `outer_inner_inv` which pair outer garment sizes (e.g. S + XL) against inner sizes
    (e.g. M + L) in canonical size order so 0/180 areas stay balanced even without explicit `size_areas`. When
    `size_areas` is provided, exact area-balanced splits (`area_bal`, `area_bal_inv`, `area_half`) are also included.
    """
    sizes = _sizes(ratio)
    c = {s: int(ratio[s]) for s in sizes}
    floor = {s: c[s] // 2 for s in sizes}
    ceil = {s: (c[s] + 1) // 2 for s in sizes}
    odd = [s for s in sizes if c[s] % 2]
    m = len(odd)

    def alternating(first_ceil: bool) -> dict[str, int]:
        out = dict(floor)
        for i, s in enumerate(odd):
            out[s] = ceil[s] if (i % 2 == 0) == first_ceil else floor[s]
        return out

    def outer_inner(first_ceil: bool) -> dict[str, int]:
        if m <= 2:
            return alternating(first_ceil)
        out = dict(floor)
        for i, s in enumerate(odd):
            pair_idx = min(i, m - 1 - i)
            out[s] = ceil[s] if (pair_idx % 2 == 0) == first_ceil else floor[s]
        return out

    def small_large() -> dict[str, int]:
        if m <= 2:
            return alternating(True)
        out = dict(floor)
        cut = (m + 1) // 2
        for i, s in enumerate(odd):
            out[s] = ceil[s] if i < cut else floor[s]
        return out

    variants: dict[str, dict[str, int]] = {
        "floor": floor,
        "alt_true": alternating(True),
        "alt_false": alternating(False),
        "outer_inner": outer_inner(True),
        "outer_inner_inv": outer_inner(False),
        "small_large": small_large(),
        "ceil": ceil,
        "all_0": dict(c),
        "all_180": {s: 0 for s in sizes},
        "thirds_low": {s: c[s] // 3 for s in sizes},
        "thirds_high": {s: (2 * c[s] + 2) // 3 for s in sizes},
    }

    if size_areas is not None:
        bal = area_balanced_splits(ratio, size_areas)
        best = bal[0]
        comp = _complement(c, best)
        half = bal[2] if len(bal) >= 3 else (bal[1] if len(bal) == 2 and k_key(bal[1]) != k_key(comp) else best)
        variants["area_bal"] = dict(best)
        variants["area_bal_inv"] = dict(comp)
        variants["area_half"] = dict(half)

    return variants


def phase_variants(ratio: Mapping[str, int], n: int = 4, order: Sequence[str] | None = None,
                   size_areas: Mapping[str, float] | None = None) -> list[dict[str, int]]:
    """Up to `n` distinct splits, the engine default first.

    Default order without `size_areas`: floor, alt_true, outer_inner (e.g. S+XL vs M+L), outer_inner_inv, alt_false,
    ceil, small_large, all_0, all_180, thirds. When `size_areas` is provided, exact area-balanced splits (`area_bal`,
    `area_bal_inv`, `area_half`) are prioritized immediately after `floor`. Duplicate splits are dropped.
    """
    if n <= 0:
        return []
    variants = named_variants(ratio, size_areas=size_areas)
    seq = tuple(order) if order is not None else (AREA_PHASE_ORDER if size_areas is not None else DEFAULT_PHASE_ORDER)
    out: list[dict[str, int]] = []
    seen = set()
    for name in seq:
        v = variants[name]
        key = k_key(v)
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(v))
        if len(out) >= n:
            break
    return out
