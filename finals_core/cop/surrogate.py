"""Surrogate marker length / efficiency model (owner: SA-2).

est_len(ratio) = ratio_area / (W * est_eff(ratio)).

Default model (calibration, docs section 3: free_180, 4 sets 8 s -> 82.8 %, 8 sets 15 s -> 82.4 %):
    eff(n sets) = base(mode) - end_penalty(n)  for n < 4,   base(mode) + SLOPE * (min(n, 10) - 4)  for n >= 4,
    single-size markers (n >= 2) lose a little (fewer shapes to interlock).
`observe(ratio, length)` makes that ratio exact and refits a small ridge-regularised least-squares correction
(constant, n_sets, size mix) on the residuals of all observed ratios. Deterministic, no randomness.
"""
from __future__ import annotations

from typing import Mapping

from ..schema import Instance, ratio_key

# efficiency of a marker with >= 4 sets (spyrrow, sep 0.02 mm, 8-15 s); one_way ~3 pp, bundle_one_way ~1 pp lower
MODE_BASE_EFF = {"free_180": 0.825, "bundle_one_way": 0.815, "one_way": 0.795}
END_PENALTY = {1: 0.115, 2: 0.060, 3: 0.025}      # small markers: end effects
SLOPE_PER_SET = 0.0005                            # +0.05 pp per extra set up to 10 sets (assumption)
SLOPE_MAX_SETS = 10
SINGLE_SIZE_PENALTY = 0.004
EFF_FLOOR = 0.45
EFF_CEIL = 0.93
RIDGE = 1.0                                       # shrinks the correction towards 0 when few ratios were observed


def _features(n: int, k: int) -> tuple[float, float, float]:
    return 1.0, (min(n, 12) - 6) / 6.0, (min(k, 4) - 1) / 3.0


class Surrogate:
    """Estimates the nested length of a marker ratio before nesting; learns from real nests.

    est_len(ratio) = instance.ratio_area(ratio) / (W * est_eff(ratio)). After observe(ratio, length) the estimate of
    that exact ratio is the real length, and the model of the others is refitted (n_sets, size mix, mode).
    """

    def __init__(self, instance: Instance, mode: str, base_eff: float | None = None):
        self.instance = instance
        self.mode = mode
        self.base_eff = base_eff
        self.real: dict[tuple, float] = {}
        self._kit: dict[str, float] = {}
        self._coef = (0.0, 0.0, 0.0)

    # ---- helpers -------------------------------------------------------------------------------------------
    def kit_area(self, size: str) -> float:
        """Cached area of one set (mm^2)."""
        a = self._kit.get(size)
        if a is None:
            a = self._kit[size] = self.instance.kit_area(size)
        return a

    def ratio_area(self, ratio: Mapping[str, int]) -> float:
        return sum(int(c) * self.kit_area(s) for s, c in ratio.items() if c)

    @property
    def base(self) -> float:
        if self.base_eff is not None:
            return float(self.base_eff)
        return MODE_BASE_EFF.get(self.mode, MODE_BASE_EFF["free_180"])

    def default_eff(self, n: int, k: int) -> float:
        """Prior efficiency of a marker with n sets of k distinct sizes."""
        if n >= 4:
            e = self.base + SLOPE_PER_SET * (min(n, SLOPE_MAX_SETS) - 4)
        else:
            e = self.base - END_PENALTY.get(max(n, 1), END_PENALTY[1])
        if k == 1 and n >= 2:
            e -= SINGLE_SIZE_PENALTY
        return e

    def model_eff(self, n: int, k: int) -> float:
        f = _features(n, k)
        e = self.default_eff(n, k) + sum(c * x for c, x in zip(self._coef, f))
        return min(EFF_CEIL, max(EFF_FLOOR, e))

    # ---- contract ------------------------------------------------------------------------------------------
    def est_eff(self, ratio: Mapping[str, int]) -> float:
        key = ratio_key(ratio)
        L = self.real.get(key)
        if L is not None and L > 0:
            return self.ratio_area(ratio) / (self.instance.W * L)
        n = sum(c for _, c in key)
        return self.model_eff(max(n, 1), max(len(key), 1))

    def est_len(self, ratio: Mapping[str, int]) -> float:
        key = ratio_key(ratio)
        L = self.real.get(key)
        if L is not None and L > 0:
            return L
        return self.ratio_area(ratio) / (self.instance.W * self.est_eff(ratio))

    def observe(self, ratio: Mapping[str, int], length: float) -> None:
        key = ratio_key(ratio)
        if not key or not length or length <= 0:
            return
        self.real[key] = float(length)
        self._refit()

    def _refit(self) -> None:
        """Ridge least squares of (observed eff - prior eff) on [1, n_sets, n_sizes]."""
        rows = []
        for key, L in sorted(self.real.items()):
            r = dict(key)
            n, k = sum(r.values()), len(r)
            eff = self.ratio_area(r) / (self.instance.W * L)
            rows.append((_features(n, k), eff - self.default_eff(n, k)))
        if not rows:
            self._coef = (0.0, 0.0, 0.0)
            return
        # normal equations (X'X + ridge I) c = X'y, 3 unknowns, solved by Gaussian elimination (no numpy needed)
        A = [[0.0] * 3 for _ in range(3)]
        b = [0.0] * 3
        for f, y in rows:
            for i in range(3):
                b[i] += f[i] * y
                for j in range(3):
                    A[i][j] += f[i] * f[j]
        for i in range(3):
            A[i][i] += RIDGE
        self._coef = tuple(_solve3(A, b))


def _solve3(A: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        if abs(piv) < 1e-12:
            return [0.0] * n
        for r in range(c + 1, n):
            f = M[r][c] / piv
            for k in range(c, n + 1):
                M[r][k] -= f * M[c][k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x
