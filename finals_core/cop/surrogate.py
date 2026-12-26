"""Surrogate marker length / efficiency model: a learning curve in the nest time (owner: R2-N, V1 by SA-2).

est_len(ratio, time_s) = ratio_area / (W * est_eff(ratio, time_s)).   `time_s` = nest time the marker will get
(None = DEFAULT_TIME_S = 8 s, the point V1 was calibrated at, so the old call style keeps working).

Model (every constant fitted offline, see "Fit" below; deterministic, pure python, no randomness)::

    L_m   = ratio_area / W                                  ideal length of the marker (mm)
    P     = pieces of the marker ; vpp = vertices per piece of the marker
    bf    = area-weighted bbox fill of the pieces (piece area / bounding-box area), a property of the instance
    einf  = (A + MODE_DELTA[mode] + B_BBOX * (bf - 0.75)) * (1 - E_END / L_m)      efficiency with unlimited time;
            the (1 - E_END / L_m) factor is the end loss of a marker (a fixed length ~62 mm is wasted at its ends)
    gap   = G * (P / 100)^BETA * clip(1 + V_VTX * (vpp - 25) / 25, 0.3, 2) * ln(1 + T0 / max(t, 0.5))
    eff   = clip(einf - gap + offset, EFF_FLOOR, EFF_CEIL)

`gap` shrinks with the nest time t (monotone non-decreasing efficiency in t) and grows with the number of pieces
(more pieces need more time to converge) and with the vertices per piece. `offset` is a correction learned by
`observe` (a constant, so the curve stays monotone in t).

observe(ratio, length, time_s=None): the best observed length of that ratio becomes exact (est_len / est_eff of that
ratio return it for any time_s), and `offset` is refitted as the ridge-shrunk mean residual
(real eff - model eff at the observed time) of all observed ratios. base_eff (constructor) pins the efficiency of the
reference marker (one set of every size, DEFAULT_TIME_S) to that value, like V1 base_eff did.

Fit (offline, scripts in C:/Users/Administrator/.kiro/crew/workspace/r2n/, robust soft-L1 least squares):
  data = 790 real nests of the V1 sweeps (demo_fast + stress, 11 datasets x 3 modes, 20 s budget, 3 nests in parallel
  with 4 workers each; engine layouts only, shelf fallbacks and the toy dev3 set dropped; the nest time of each layout
  is replayed from pipeline.allocate_times because the logs do not record it) + 14 SA-3 points (PyPI spyrrow, 2
  workers, sep 0.02, free_180: 228 4 sets at 2/5/10/20 s = 80.4/82.6/83.7/84.5 %, IN51 85.1/86.3/86.8/88.5 %; at 10 s
  n_sets 2/4/6/8: 228 78.2/83.7/82.4/81.3 %, IN51 87.6/86.8/87.6/86.9 %). The SA-3 points sit 4.1 pp above the sweep
  regime (isolated nest, 2 workers, whole time slot; the sweep nests share 12 threads), fitted as a separate offset and
  NOT part of the model: the constants below describe the in-pipeline regime (use base_eff / observe to move it).
  A = 0.8786, MODE_DELTA bundle_one_way -0.0116, one_way -0.0242 (SA-3: one_way 1.7-7 pp below free_180), B_BBOX =
  0.5508 (the instance property that explains the dataset level: corr 0.96 with the per-dataset offsets, 228 and 9968
  are the poorest at bbox fill 0.67 / 0.63, Z80252 the best at 0.82), E_END = 61.8 mm, G = 0.0148, T0 = 62 s,
  BETA = 0.3, V_VTX = 0.5 (more vertices per piece converge slower; at its bound).
  Pinned, not fitted: BETA (the sweep alone prefers ~0.1: weak piece effect, confounded because heavy markers get more
  time; SA-3 on 228 implies > 1; 0.3 is the compromise) and the SA-3 weight (x30: their nest times are exact, the
  sweep times are replayed, and the replay errors flatten the time slope). A marker gains about 2.5 pp from 2 s to
  20 s and 1.1 pp more from 20 s to 90 s. The mix of sizes (1 size vs 4) and the number of sets >= 5 showed no
  measurable effect on efficiency (< 0.3 pp), so they are not modelled.
  Held-out error (MAE in pp, V1 -> now): leave-one-dataset-out on the sweep nests 3.22 -> 1.79 (bias +1.49 -> -0.06);
  random 25 % of the sweep nests 3.17 -> 1.74; SA-3 20 s points left out 4.00 -> 1.75; SA-3 n_sets != 4 left out
  3.93 -> 1.05. The within (dataset, mode) rank correlation of predicted vs real efficiency is weak (0.30, V1 0.16): the
  residual scatter of one nest is ~1.5 pp. Evidence and commands in the R2-N report.
"""
from __future__ import annotations

import math
from typing import Mapping

from ..schema import Instance, ratio_key

DEFAULT_TIME_S = 8.0                      # time assumed when the caller gives none (V1 calibration point)
MIN_TIME_S = 0.5
A_EFF = 0.8786                            # free_180 efficiency with unlimited time of a marker with bbox fill 0.75
MODE_DELTA = {"free_180": 0.0, "bundle_one_way": -0.0116, "one_way": -0.0242}
B_BBOX = 0.5508                           # efficiency per unit of bbox fill (instance property)
BBOX_REF = 0.75
E_END_MM = 61.80                          # marker length lost at its two ends
KIT_LEN_REF_MM = 450.0                    # shortest real kit (466 mm); instances with smaller kits (toys) scale E_END down
G_GAP = 0.0148                            # gap to the unlimited-time efficiency at 1 s, 100 pieces, 25 vertices/piece
BETA = 0.3                                # pieces exponent of the gap
T0_S = 62.06                              # gap = G * ln(1 + T0 / t): ~ -0.9 pp per doubling of t at 10 s, flatter beyond T0
V_VTX = 0.5                               # relative gap change per +25 vertices per piece
EFF_FLOOR = 0.45
EFF_CEIL = 0.93
RIDGE = 1.0                               # shrinks the learned offset towards 0 when few ratios were observed


class Surrogate:
    """Estimates the nested length of a marker ratio before nesting; learns from real nests.

    est_len(ratio, time_s=None) = instance.ratio_area(ratio) / (W * est_eff(ratio, time_s)). After
    observe(ratio, length) the estimate of that exact ratio is the best observed length, and the model of the others
    is shifted by the mean residual of the observed ratios.
    """

    def __init__(self, instance: Instance, mode: str, base_eff: float | None = None):
        self.instance = instance
        self.mode = mode
        self.base_eff = base_eff
        self.real: dict[tuple, float] = {}            # ratio_key -> best observed length (mm)
        self._obs_time: dict[tuple, float] = {}       # ratio_key -> nest time of that best length
        self._kit: dict[str, float] = {}
        self._kit_pv: dict[str, tuple[int, int]] = {}
        self._bbox_fill: float | None = None
        self._kit_len: float | None = None
        self._shift: float | None = None              # base_eff anchor
        self._offset = 0.0                            # learned by observe

    # ---- helpers -------------------------------------------------------------------------------------------
    def kit_area(self, size: str) -> float:
        """Cached area of one set (mm^2)."""
        a = self._kit.get(size)
        if a is None:
            a = self._kit[size] = self.instance.kit_area(size)
        return a

    def ratio_area(self, ratio: Mapping[str, int]) -> float:
        return sum(int(c) * self.kit_area(s) for s, c in ratio.items() if c)

    def _pieces_verts(self, size: str) -> tuple[int, int]:
        pv = self._kit_pv.get(size)
        if pv is None:
            ps = self.instance.pieces_of(size)
            pv = self._kit_pv[size] = (sum(p.quantity for p in ps), sum(p.quantity * len(p.vertices) for p in ps))
        return pv

    @property
    def bbox_fill(self) -> float:
        """Area-weighted piece area / bounding-box area over the sizes of the order (instance property)."""
        if self._bbox_fill is None:
            area = box = 0.0
            for s in self.instance.sizes():
                for p in self.instance.pieces_of(s):
                    x0, y0, x1, y1 = p.bbox
                    area += p.quantity * p.area
                    box += p.quantity * (x1 - x0) * (y1 - y0)
            self._bbox_fill = area / box if box > 0 else BBOX_REF
        return self._bbox_fill

    @property
    def kit_len_mm(self) -> float:
        """Mean ideal length of one set over the sizes of the order (mm)."""
        if self._kit_len is None:
            sizes = self.instance.sizes()
            self._kit_len = (sum(self.kit_area(s) for s in sizes) / len(sizes) / self.instance.W) if sizes else 0.0
        return self._kit_len

    # ---- model ---------------------------------------------------------------------------------------------
    def _raw_eff(self, ratio: Mapping[str, int], time_s: float | None) -> float:
        """The fitted curve, without base_eff anchor, learned offset and clipping."""
        t = max(MIN_TIME_S, float(DEFAULT_TIME_S if time_s is None else time_s))
        pieces = verts = 0
        for s, c in ratio.items():
            if c:
                p, v = self._pieces_verts(s)
                pieces += int(c) * p
                verts += int(c) * v
        pieces = max(pieces, 1)
        vpp = verts / pieces if verts else 25.0
        length_mm = max(self.ratio_area(ratio) / self.instance.W, 1.0)
        einf = (A_EFF + MODE_DELTA.get(self.mode, 0.0) + B_BBOX * (self.bbox_fill - BBOX_REF))
        einf *= max(0.5, 1.0 - E_END_MM * min(1.0, self.kit_len_mm / KIT_LEN_REF_MM) / length_mm)
        vf = min(2.0, max(0.3, 1.0 + V_VTX * (vpp - 25.0) / 25.0))
        gap = G_GAP * (pieces / 100.0) ** BETA * vf * math.log1p(T0_S / t)
        return einf - gap

    def _reference(self) -> dict[str, int]:
        """The marker base_eff refers to: one set of every size."""
        return {s: 1 for s in self.instance.sizes()} or {"M": 1}

    def _anchor(self) -> float:
        if self.base_eff is None:
            return 0.0
        if self._shift is None:
            self._shift = float(self.base_eff) - self._raw_eff(self._reference(), None)
        return self._shift

    def model_eff(self, ratio: Mapping[str, int], time_s: float | None = None) -> float:
        """Model efficiency of a ratio (never the observed value)."""
        e = self._raw_eff(ratio, time_s) + self._anchor() + self._offset
        return min(EFF_CEIL, max(EFF_FLOOR, e))

    # ---- contract ------------------------------------------------------------------------------------------
    def est_eff(self, ratio: Mapping[str, int], time_s: float | None = None) -> float:
        key = ratio_key(ratio)
        L = self.real.get(key)
        if L is not None and L > 0:
            return self.ratio_area(ratio) / (self.instance.W * L)
        return self.model_eff({s: c for s, c in key} or {"M": 1}, time_s)

    def est_len(self, ratio: Mapping[str, int], time_s: float | None = None) -> float:
        key = ratio_key(ratio)
        L = self.real.get(key)
        if L is not None and L > 0:
            return L
        return self.ratio_area(ratio) / (self.instance.W * self.est_eff(ratio, time_s))

    def observe(self, ratio: Mapping[str, int], length: float, time_s: float | None = None) -> None:
        """Record a real nest (length in mm, nest time in s). The best length of a ratio is kept."""
        key = ratio_key(ratio)
        if not key or not length or length <= 0:
            return
        length = float(length)
        old = self.real.get(key)
        if old is None or length < old:
            self.real[key] = length
            self._obs_time[key] = float(DEFAULT_TIME_S if time_s is None else time_s)
        self._refit()

    def _refit(self) -> None:
        """offset = sum(residual) / (m + RIDGE) over the m observed ratios (residual = real eff - model eff)."""
        self._offset = 0.0
        anchor = self._anchor()
        res = []
        for key, L in sorted(self.real.items()):
            r = {s: c for s, c in key}
            eff = self.ratio_area(r) / (self.instance.W * L)
            raw = min(EFF_CEIL, max(EFF_FLOOR, self._raw_eff(r, self._obs_time.get(key)) + anchor))
            res.append(eff - raw)
        if res:
            self._offset = sum(res) / (len(res) + RIDGE)

