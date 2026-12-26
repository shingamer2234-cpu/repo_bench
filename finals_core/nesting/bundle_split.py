"""bundle_one_way exact split on top of spyrrow (owner: SA-3).

For c_s sets of size s, k_s sets are fixed at 0 degrees (spyrrow item "id#s@0", allowed [0]) and c_s - k_s at
180 degrees ("id#s@180", allowed [180]); after nesting, the copies of each orientation are grouped back into
complete sets, so every (marker_id, set_id) has one angle. Default k_s = floor(c_s / 2); `phase_variants` gives
other splits (odd sizes alternating floor / ceil, all-0, ...).

Everything here is pure (no spyrrow, no geometry).
"""
from __future__ import annotations

from typing import Mapping

from ..schema import size_sort_key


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


# Every named split a race / phase search can ask for (see `named_variants`).
VARIANT_NAMES = ("floor", "alt_true", "alt_false", "ceil", "all0", "all180", "thirds_lo", "thirds_hi")

# Preference order of `phase_variants` (measured, finals/results/engine_tuning_r2.md section 3): alternating(True)
# (odd sizes ceil / floor / ceil ..., more sets at 0 degrees) beat the floor split in 6 of 8 (case, n_sets, seed)
# groups, mean -1.5 % length; alternating(False) mean -1.3 %; all ceil about 0; all-0 and all-180 +2..+7 % (worst).
PHASE_ORDER = ("alt_true", "alt_false", "floor", "ceil", "all0", "all180", "thirds_lo", "thirds_hi")


def named_variants(ratio: Mapping[str, int]) -> dict[str, dict[str, int]]:
    """All splits by name (VARIANT_NAMES), duplicates NOT removed: floor / alt_true / alt_false / ceil / all0 (every
    set at 0 degrees) / all180 / thirds_lo / thirds_hi. A race agent can pick any of them regardless of order."""
    sizes = _sizes(ratio)
    c = {s: int(ratio[s]) for s in sizes}
    floor = {s: c[s] // 2 for s in sizes}
    ceil = {s: (c[s] + 1) // 2 for s in sizes}
    odd = [s for s in sizes if c[s] % 2]

    def alternating(first_ceil: bool) -> dict[str, int]:
        out = dict(floor)
        for i, s in enumerate(odd):
            out[s] = ceil[s] if (i % 2 == 0) == first_ceil else floor[s]
        return out

    return {
        "floor": floor,
        "alt_true": alternating(True),
        "alt_false": alternating(False),
        "ceil": ceil,
        "all0": dict(c),
        "all180": {s: 0 for s in sizes},
        "thirds_lo": {s: c[s] // 3 for s in sizes},
        "thirds_hi": {s: (2 * c[s] + 2) // 3 for s in sizes},
    }


def phase_variants(ratio: Mapping[str, int], n: int = 4, order: tuple[str, ...] | None = None) -> list[dict[str, int]]:
    """Up to `n` distinct splits, best first (PHASE_ORDER unless `order` lists names from VARIANT_NAMES).

    Splits that coincide (for instance floor == ceil when every c_s is even) are dropped, keeping the first. The
    engine default `default_k` (floor) is the third candidate, not the first: use `default_k` itself when the
    plain default is wanted. all-0 is reachable with n >= 5 (n >= 4 when two earlier names coincide)."""
    named = named_variants(ratio)
    out: list[dict[str, int]] = []
    seen = set()
    for name in order or PHASE_ORDER:
        v = named[name]
        key = k_key(v)
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(v))
        if len(out) >= n:
            break
    return out
