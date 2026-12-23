"""Industrial garment orientation specification and helpers for B / S / Z modes.

Modes (kit-level, matching industrial marker-making conventions):
  - B (One-Way / All-Same):
      Every polygon piece on the sheet must be placed at its `base_angle`
      (default 0 deg, or per-piece `XOAY` / `base_angle` / `rotation`).
      No 180-deg block or tile flips are permitted.
  - S (Set-Wise / Alternate-Way):
      Within each kit (`set_id`), every polygon piece must share the same kit
      direction `d in {0, 1}`: either all at `base_angle` (forward, +0 deg) or
      all at `(base_angle + 180) % 360` (reversed, +180 deg). Different kits on
      the sheet may have opposite directions. Whole-block / whole-tile 180-deg
      flips are valid because they invert all kits inside the block together.
  - Z (Free):
      Every piece may rotate freely in [0, 360) degrees (Round 1 behavior).

Circles (`radius` pieces) are rotation-invariant in all three modes.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import copy
from dataclasses import dataclass
import math
import os
from typing import Any

import numpy as np

VALID_MODES = ("B", "S", "Z")
DEFAULT_ANGLE_TOL_DEG = 0.05

_MODE_KEYS = ("mode", "marker_mode", "direction_mode", "orientation_mode", "bsz_mode")
_PIECE_ANGLE_KEYS = ("XOAY", "xoay", "base_angle", "rotation", "angle", "orientation")

FWD_SUFFIX = "__fwd"
REV_SUFFIX = "__rev"


def normalize_angle_deg(angle: float) -> float:
    """Normalize an angle in degrees into [0.0, 360.0)."""
    val = float(angle) % 360.0
    if abs(val - 360.0) < 1e-12 or abs(val) < 1e-12:
        return 0.0
    return val


def angular_diff_deg(a: float, b: float) -> float:
    """Shortest unsigned angular distance on a circle, in [0.0, 180.0]."""
    return abs((float(a) - float(b) + 180.0) % 360.0 - 180.0)


def normalize_mode(mode: str | None, default: str = "Z") -> str:
    """Validate and normalize a mode token to 'B', 'S', or 'Z'."""
    if mode is None or str(mode).strip() == "":
        return default
    norm = str(mode).strip().upper()
    if norm not in VALID_MODES:
        raise ValueError(f"Unsupported orientation mode {mode!r}; expected one of {VALID_MODES}")
    return norm


@dataclass(frozen=True)
class OrientationSpec:
    """Resolved B/S/Z orientation rules for a problem instance."""

    mode: str
    base_angles: dict[str, float]
    circle_ids: frozenset[str]
    tolerance_deg: float = DEFAULT_ANGLE_TOL_DEG

    @property
    def allow_block_flip_180(self) -> bool:
        """Whether rotating a whole block/tile by 180 deg preserves kit validity."""
        return self.mode in ("S", "Z")

    @property
    def lock_continuous_rotation(self) -> bool:
        """Whether continuous angle perturbation / angular gradient must be locked."""
        return self.mode in ("B", "S")

    @property
    def is_free(self) -> bool:
        return self.mode == "Z"

    def is_circle(self, piece_id: str) -> bool:
        return piece_id in self.circle_ids

    def base_angle(self, piece_id: str) -> float:
        if piece_id in self.circle_ids:
            return 0.0
        return self.base_angles.get(piece_id, 0.0)

    def rev_angle(self, piece_id: str) -> float:
        if piece_id in self.circle_ids:
            return 0.0
        return normalize_angle_deg(self.base_angle(piece_id) + 180.0)

    def allowed_angles(self, piece_id: str) -> list[float] | None:
        """Allowed rotation angles for a single piece (None = continuous 360 deg)."""
        if piece_id in self.circle_ids:
            return [0.0]
        if self.mode == "B":
            return [self.base_angle(piece_id)]
        if self.mode == "S":
            return [self.base_angle(piece_id), self.rev_angle(piece_id)]
        return None

    def classify_direction(self, piece_id: str, angle_deg: float) -> int | None:
        """Classify a polygon's placement angle relative to its base_angle.

        Returns:
          - 0 if within tolerance of base_angle (forward)
          - 1 if within tolerance of base_angle + 180 (reversed)
          - None if neither (angle violates B/S discrete orientation)
        """
        if piece_id in self.circle_ids:
            return 0
        base = self.base_angle(piece_id)
        if angular_diff_deg(angle_deg, base) <= self.tolerance_deg:
            return 0
        if angular_diff_deg(angle_deg, base + 180.0) <= self.tolerance_deg:
            return 1
        return None


def _extract_piece_base_angle(piece: dict[str, Any]) -> float:
    for key in _PIECE_ANGLE_KEYS:
        if key in piece and piece[key] is not None:
            val = piece[key]
            if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
                return normalize_angle_deg(float(val))
            raise ValueError(f"Piece {piece.get('id')!r} has invalid {key!r}: {val!r}")
    return 0.0


def parse_orientation_spec(
    data: dict[str, Any],
    cli_mode: str | None = None,
    *,
    tolerance_deg: float = DEFAULT_ANGLE_TOL_DEG,
) -> OrientationSpec:
    """Resolve B/S/Z mode and per-piece base angles from problem JSON, CLI, or env.

    Precedence:
      1. Explicit non-empty `cli_mode` argument (when caller explicitly overrides)
      2. Problem JSON field (`mode` / `marker_mode` / `direction_mode` / `orientation_mode`)
      3. Environment variable `BOLT_MODE`
      4. Default `'Z'` (free rotation, Round 1 compatible)
    """
    json_mode = None
    if isinstance(data, dict):
        for key in _MODE_KEYS:
            if key in data and data[key] is not None and str(data[key]).strip() != "":
                json_mode = normalize_mode(str(data[key]))
                break

    if cli_mode is not None and str(cli_mode).strip() != "":
        mode = normalize_mode(cli_mode)
    elif json_mode is not None:
        mode = json_mode
    else:
        mode = normalize_mode(os.environ.get("BOLT_MODE"), default="Z")

    base_angles: dict[str, float] = {}
    circle_ids: set[str] = set()
    for p in data.get("pieces", []):
        if not isinstance(p, dict) or "id" not in p:
            continue
        pid = str(p["id"])
        if "radius" in p:
            circle_ids.add(pid)
            base_angles[pid] = 0.0
        else:
            base_angles[pid] = _extract_piece_base_angle(p)

    return OrientationSpec(
        mode=mode,
        base_angles=base_angles,
        circle_ids=frozenset(circle_ids),
        tolerance_deg=float(tolerance_deg),
    )


def resolve_cli_and_json_mode(data: dict[str, Any], cli_mode: str | None) -> str:
    """Resolve mode for CLI entrypoints where JSON overrides default, but explicit CLI wins."""
    if cli_mode is not None and str(cli_mode).strip() != "":
        return normalize_mode(cli_mode)
    return parse_orientation_spec(data, cli_mode=None).mode


def split_kit_counts(k: int, mode: str) -> tuple[int, int]:
    """Return `(k_fwd, k_rev)` kit counts for packing `k` kits under `mode`.

    - Mode 'B': all `k` kits forward -> `(k, 0)`.
    - Mode 'S':
        * `k == 1` -> `(1, 0)` (whole-block/tile 180-deg flip supplies `(0, 1)`).
        * `k >= 2` -> `((k + 1) // 2, k // 2)` (balanced head-to-toe split).
    - Mode 'Z': `(k, 0)` (unused; Z uses continuous rotation).
    """
    k = int(k)
    if k <= 0:
        return (0, 0)
    if mode == "S" and k >= 2:
        return ((k + 1) // 2, k // 2)
    return (k, 0)


def fit_proper_rotation_with_angle(
    original: np.ndarray,
    submitted: np.ndarray,
) -> tuple[np.ndarray, float, float]:
    """Orthogonal Procrustes constrained to det(R)=+1 (row-vector convention).

    Returns `(fitted_vertices, max_residual_mm, ccw_angle_deg)` where
    `ccw_angle_deg in [0.0, 360.0)` matches `core.transform(vertices, degrees, translation)`.
    """
    orig = np.asarray(original, dtype=np.float64)
    sub = np.asarray(submitted, dtype=np.float64)
    center_a, center_b = orig.mean(axis=0), sub.mean(axis=0)
    a, b = orig - center_a, sub - center_b
    u, _, vt = np.linalg.svd(a.T @ b)
    if np.linalg.det(u @ vt) < 0:
        u[:, -1] *= -1
    rot_t = u @ vt
    fitted = a @ rot_t + center_b
    residual = float(np.max(np.linalg.norm(fitted - sub, axis=1)))
    # In row-vector convention: fitted = a @ rot_t + center_b where
    # rot_t = [[cos t, sin t], [-sin t, cos t]], matching core.transform(+t CCW).
    angle_deg = normalize_angle_deg(math.degrees(math.atan2(float(rot_t[0, 1]), float(rot_t[0, 0]))))
    return fitted, residual, angle_deg


def strip_virtual_suffix(item_id: str) -> tuple[str, str | None]:
    """Split a virtual S-mode item id (`pid__fwd` / `pid__rev`) into `(base_pid, tag)`."""
    if item_id.endswith(FWD_SUFFIX):
        return item_id[: -len(FWD_SUFFIX)], "fwd"
    if item_id.endswith(REV_SUFFIX):
        return item_id[: -len(REV_SUFFIX)], "rev"
    return item_id, None


def flip_virtual_id(item_id: str) -> str:
    """Swap `__fwd` <-> `__rev` when a tile is rotated by 180 degrees."""
    base, tag = strip_virtual_suffix(item_id)
    if tag == "fwd":
        return base + REV_SUFFIX
    if tag == "rev":
        return base + FWD_SUFFIX
    return item_id


def check_bsz_orientations(
    data: dict[str, Any],
    output: dict[str, Any],
    spec: OrientationSpec | None = None,
) -> tuple[bool, list[dict[str, Any]], dict[int, int]]:
    """Validate B / S / Z orientation constraints on a contest-format output dict.

    Returns `(ok, errors, kit_directions)` where `kit_directions[set_id]` is
    `0` (forward) or `1` (reversed) for each kit that contains at least one polygon.
    """
    spec = spec or parse_orientation_spec(data)
    if spec.mode == "Z":
        return True, [], {}

    pieces = {p["id"]: p for p in data.get("pieces", [])}
    placements = output.get("placements", []) if isinstance(output, dict) else []

    errors: list[dict[str, Any]] = []
    kit_dirs: dict[int, set[int]] = defaultdict(set)
    kit_dir_detail: dict[int, list[tuple[int, str, float, int]]] = defaultdict(list)

    for idx, rec in enumerate(placements):
        if not isinstance(rec, dict):
            continue
        pid = rec.get("piece_id")
        sid = rec.get("set_id")
        if pid not in pieces or not isinstance(sid, int):
            continue
        piece = pieces[pid]
        if "radius" in piece:
            continue
        if "vertices" not in rec:
            continue

        orig = np.asarray(piece["vertices"], dtype=np.float64)
        sub = np.asarray(rec["vertices"], dtype=np.float64)
        if orig.shape != sub.shape:
            continue
        _, _, angle_deg = fit_proper_rotation_with_angle(orig, sub)
        base = spec.base_angle(pid)
        direction = spec.classify_direction(pid, angle_deg)

        if spec.mode == "B":
            if direction != 0:
                errors.append(
                    {
                        "code": "ORIENTATION_B",
                        "message": (
                            f"Mode B requires piece {pid!r} at {base:.3f} deg "
                            f"(got {angle_deg:.3f} deg, diff={angular_diff_deg(angle_deg, base):.4f} deg)"
                        ),
                        "placement": idx,
                        "set_id": sid,
                        "piece_id": pid,
                        "expected_deg": base,
                        "actual_deg": round(angle_deg, 6),
                    }
                )
            else:
                kit_dirs[sid].add(0)
        elif spec.mode == "S":
            if direction is None:
                rev = spec.rev_angle(pid)
                errors.append(
                    {
                        "code": "ORIENTATION_S_ANGLE",
                        "message": (
                            f"Mode S requires piece {pid!r} at {base:.3f} or {rev:.3f} deg "
                            f"(got {angle_deg:.3f} deg)"
                        ),
                        "placement": idx,
                        "set_id": sid,
                        "piece_id": pid,
                        "expected_deg": [base, rev],
                        "actual_deg": round(angle_deg, 6),
                    }
                )
            else:
                kit_dirs[sid].add(direction)
                kit_dir_detail[sid].append((idx, pid, round(angle_deg, 4), direction))

    resolved_dirs: dict[int, int] = {}
    if spec.mode == "S":
        for sid, dirs in sorted(kit_dirs.items()):
            if len(dirs) > 1:
                errors.append(
                    {
                        "code": "ORIENTATION_S_KIT_MIXED",
                        "message": (
                            f"Mode S violation: kit set_id={sid} mixes forward (0 deg) "
                            f"and reversed (180 deg) polygons"
                        ),
                        "set_id": sid,
                        "pieces": [
                            {"placement": i, "piece_id": pid, "angle_deg": ang, "dir": d}
                            for i, pid, ang, d in kit_dir_detail[sid][:12]
                        ],
                    }
                )
            elif len(dirs) == 1:
                resolved_dirs[sid] = next(iter(dirs))
    elif spec.mode == "B":
        for sid in sorted(kit_dirs):
            resolved_dirs[sid] = 0

    return len(errors) == 0, errors[:100], resolved_dirs


def relabel_bsz(
    data: dict[str, Any],
    placed: list[dict[str, Any]],
    spec: OrientationSpec | None = None,
) -> dict[str, Any]:
    """Group physical placements into complete kits with B/S/Z-consistent `set_id`s.

    - Mode 'Z': identical to `pipeline.relabel` (independent per piece type).
    - Mode 'B': keeps only polygon placements matching `base_angle` (within tolerance)
      plus all circles, and assigns `set_id = 1..n`.
    - Mode 'S': partitions polygon placements into `fwd` (`base_angle`) and `rev`
      (`base_angle + 180`), forms `n_fwd` forward kits (`set_id = 1..n_fwd`) and
      `n_rev` reversed kits (`set_id = n_fwd+1..n_fwd+n_rev`), and assigns circles
      across all `n_fwd + n_rev` kits.
    """
    spec = spec or parse_orientation_spec(data)
    pieces_list = data["pieces"]
    pieces_map = {p["id"]: p for p in pieces_list}

    if spec.mode == "Z":
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for q in placed:
            grouped[q["piece_id"]].append(q)
        n = min((len(grouped[p["id"]]) // int(p["quantity"]) for p in pieces_list), default=0)
        output = []
        for p in pieces_list:
            qty = int(p["quantity"])
            for k, q in enumerate(grouped[p["id"]][: n * qty]):
                output.append(dict(q, set_id=k // qty + 1))
        return {"placements": output}

    poly_pieces = [p for p in pieces_list if "radius" not in p]
    circ_pieces = [p for p in pieces_list if "radius" in p]

    fwd_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    rev_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    circ_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for q in placed:
        pid = q["piece_id"]
        if pid not in pieces_map:
            continue
        p = pieces_map[pid]
        if "radius" in p:
            circ_by_pid[pid].append(q)
            continue
        orig = np.asarray(p["vertices"], dtype=np.float64)
        sub = np.asarray(q["vertices"], dtype=np.float64)
        if orig.shape != sub.shape:
            continue
        _, _, angle_deg = fit_proper_rotation_with_angle(orig, sub)
        direction = spec.classify_direction(pid, angle_deg)
        if direction == 0:
            fwd_by_pid[pid].append(q)
        elif direction == 1 and spec.mode == "S":
            rev_by_pid[pid].append(q)

    n_circ = (
        min(len(circ_by_pid[p["id"]]) // int(p["quantity"]) for p in circ_pieces)
        if circ_pieces
        else None
    )

    if not poly_pieces:
        n_total = n_circ or 0
        output = []
        for p in circ_pieces:
            qty = int(p["quantity"])
            for k, q in enumerate(circ_by_pid[p["id"]][: n_total * qty]):
                output.append(dict(q, set_id=k // qty + 1))
        return {"placements": output}

    n_fwd = min(len(fwd_by_pid[p["id"]]) // int(p["quantity"]) for p in poly_pieces)
    n_rev = (
        min(len(rev_by_pid[p["id"]]) // int(p["quantity"]) for p in poly_pieces)
        if spec.mode == "S"
        else 0
    )

    if n_circ is not None and (n_fwd + n_rev) > n_circ:
        excess = (n_fwd + n_rev) - n_circ
        cut_rev = min(n_rev, excess)
        n_rev -= cut_rev
        n_fwd = max(0, n_fwd - (excess - cut_rev))

    n_total = n_fwd + n_rev
    output: list[dict[str, Any]] = []
    for p in poly_pieces:
        pid = p["id"]
        qty = int(p["quantity"])
        for k, q in enumerate(fwd_by_pid[pid][: n_fwd * qty]):
            output.append(dict(q, set_id=k // qty + 1))
        for k, q in enumerate(rev_by_pid[pid][: n_rev * qty]):
            output.append(dict(q, set_id=n_fwd + k // qty + 1))
    for p in circ_pieces:
        pid = p["id"]
        qty = int(p["quantity"])
        for k, q in enumerate(circ_by_pid[pid][: n_total * qty]):
            output.append(dict(q, set_id=k // qty + 1))
    return {"placements": output}


# ---------------------------------------------------------------------------
# Branch 2A Sparrow doc boundary codec (transparent S/B support)
# ---------------------------------------------------------------------------

def encode_sparrow_doc_bsz(
    doc: dict[str, Any],
    data: dict[str, Any],
    spec: OrientationSpec | None = None,
) -> tuple[dict[str, Any], bool]:
    """Encode a Branch 2A Sparrow document with B/S orientation locks.

    Returns `(encoded_doc, virtual_split_used)`:
      - Mode 'Z': returns `(doc, False)` unchanged.
      - Mode 'B': locks every polygon item to `[base_angle]`; keeps IDs `0..P-1`.
      - Mode 'S':
          * Cold doc (no `solution`): splits each polygon item `idx` into virtual
            `2*idx` (`fwd`, `k_fwd*qty`, `[base_angle]`) and `2*idx+1` (`rev`,
            `k_rev*qty`, `[rev_angle]`). Circles stay `2*idx` (`k*qty`, `[0.0]`).
          * Warm doc (has `solution.layout.placed_items`): classifies each placed
            polygon as `fwd` or `rev` from its actual angle, snaps its angle to
            `base_angle` or `rev_angle`, remaps `item_id` to `2*idx` or `2*idx+1`,
            and sets exact demands to match the warm layout.
    """
    spec = spec or parse_orientation_spec(data)
    if spec.mode == "Z":
        return doc, False

    pieces = data["pieces"]
    out = copy.deepcopy(doc)

    if spec.mode == "B":
        for item in out.get("items", []):
            idx = int(item["id"])
            p = pieces[idx]
            if "radius" in p:
                item["orientation"] = {"rotation": {"mode": "discrete", "angles": [0.0]}}
            else:
                ang = spec.base_angle(p["id"])
                item["orientation"] = {"rotation": {"mode": "discrete", "angles": [ang]}}
        sol = out.get("solution")
        if isinstance(sol, dict):
            layout = sol.get("layout")
            if isinstance(layout, dict) and isinstance(layout.get("placed_items"), list):
                for pi in layout["placed_items"]:
                    p = pieces[int(pi["item_id"])]
                    if "radius" in p:
                        pi["transformation"]["rotation"] = 0.0
                    else:
                        pi["transformation"]["rotation"] = spec.base_angle(p["id"])
        return out, False

    # Mode 'S': virtual forward/reverse item split (2*idx = fwd, 2*idx+1 = rev)
    orig_items_by_id = {int(it["id"]): it for it in out.get("items", [])}
    sol = out.get("solution")
    has_warm = (
        isinstance(sol, dict)
        and isinstance(sol.get("layout"), dict)
        and isinstance(sol["layout"].get("placed_items"), list)
        and len(sol["layout"]["placed_items"]) > 0
    )

    if has_warm:
        placed = sol["layout"]["placed_items"]
        demand_by_vid: Counter[int] = Counter()
        for pi in placed:
            idx = int(pi["item_id"])
            p = pieces[idx]
            if "radius" in p:
                vid = 2 * idx
                pi["item_id"] = vid
                pi["transformation"]["rotation"] = 0.0
                demand_by_vid[vid] += 1
            else:
                pid = p["id"]
                base = spec.base_angle(pid)
                rev = spec.rev_angle(pid)
                cur = float(pi["transformation"]["rotation"])
                if angular_diff_deg(cur, base) <= angular_diff_deg(cur, rev):
                    vid = 2 * idx
                    pi["transformation"]["rotation"] = base
                else:
                    vid = 2 * idx + 1
                    pi["transformation"]["rotation"] = rev
                pi["item_id"] = vid
                demand_by_vid[vid] += 1

        new_items: list[dict[str, Any]] = []
        for idx, p in enumerate(pieces):
            base_item = orig_items_by_id[idx]
            if "radius" in p:
                d = int(demand_by_vid.get(2 * idx, 0))
                if d > 0:
                    it_c = copy.deepcopy(base_item)
                    it_c["id"] = 2 * idx
                    it_c["demand"] = d
                    it_c["orientation"] = {"rotation": {"mode": "discrete", "angles": [0.0]}}
                    new_items.append(it_c)
            else:
                pid = p["id"]
                d_fwd = int(demand_by_vid.get(2 * idx, 0))
                d_rev = int(demand_by_vid.get(2 * idx + 1, 0))
                if d_fwd > 0:
                    it_f = copy.deepcopy(base_item)
                    it_f["id"] = 2 * idx
                    it_f["demand"] = d_fwd
                    it_f["orientation"] = {"rotation": {"mode": "discrete", "angles": [spec.base_angle(pid)]}}
                    new_items.append(it_f)
                if d_rev > 0:
                    it_r = copy.deepcopy(base_item)
                    it_r["id"] = 2 * idx + 1
                    it_r["demand"] = d_rev
                    it_r["orientation"] = {"rotation": {"mode": "discrete", "angles": [spec.rev_angle(pid)]}}
                    new_items.append(it_r)
        out["items"] = new_items
        return out, True

    # Cold doc: infer total kits k from item demands
    k_candidates = []
    for idx, p in enumerate(pieces):
        qty = int(p["quantity"])
        if idx in orig_items_by_id and qty > 0:
            k_candidates.append(int(orig_items_by_id[idx]["demand"]) // qty)
    k = max(k_candidates) if k_candidates else 1
    k_fwd, k_rev = split_kit_counts(k, "S")

    new_items = []
    for idx, p in enumerate(pieces):
        if idx not in orig_items_by_id:
            continue
        base_item = orig_items_by_id[idx]
        qty = int(p["quantity"])
        if "radius" in p:
            it_c = copy.deepcopy(base_item)
            it_c["id"] = 2 * idx
            it_c["demand"] = k * qty
            it_c["orientation"] = {"rotation": {"mode": "discrete", "angles": [0.0]}}
            new_items.append(it_c)
        else:
            pid = p["id"]
            if k_fwd > 0:
                it_f = copy.deepcopy(base_item)
                it_f["id"] = 2 * idx
                it_f["demand"] = k_fwd * qty
                it_f["orientation"] = {"rotation": {"mode": "discrete", "angles": [spec.base_angle(pid)]}}
                new_items.append(it_f)
            if k_rev > 0:
                it_r = copy.deepcopy(base_item)
                it_r["id"] = 2 * idx + 1
                it_r["demand"] = k_rev * qty
                it_r["orientation"] = {"rotation": {"mode": "discrete", "angles": [spec.rev_angle(pid)]}}
                new_items.append(it_r)
    out["items"] = new_items
    return out, True


def decode_sparrow_result_bsz(
    res: dict[str, Any] | None,
    data: dict[str, Any],
    virtual_split_used: bool,
) -> dict[str, Any] | None:
    """Decode virtual S-mode `item_id`s (`2*idx`, `2*idx+1`) back to physical `0..P-1`."""
    if res is None or not virtual_split_used:
        return res
    out = copy.deepcopy(res)
    sol = out.get("solution")
    if isinstance(sol, dict):
        layout = sol.get("layout")
        if isinstance(layout, dict) and isinstance(layout.get("placed_items"), list):
            for pi in layout["placed_items"]:
                pi["item_id"] = int(pi["item_id"]) // 2
    # Merge virtual items list back into physical indices for downstream helpers
    if isinstance(out.get("items"), list):
        merged: dict[int, dict[str, Any]] = {}
        for it in out["items"]:
            phys_id = int(it["id"]) // 2
            if phys_id not in merged:
                merged[phys_id] = copy.deepcopy(it)
                merged[phys_id]["id"] = phys_id
            else:
                merged[phys_id]["demand"] = int(merged[phys_id]["demand"]) + int(it["demand"])
        out["items"] = [merged[i] for i in sorted(merged)]
    return out
