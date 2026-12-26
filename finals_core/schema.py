"""Shared data model and exact I/O for the IT Hackathon 2026 final round (cutting plan + marker nesting).

Owner after the scaffold: SA-1. Other modules depend on every public name here: add fields with defaults and new
helpers freely, never rename or remove one (see docs/CLAUDE_FINALS_COP_NESTING_E2E.md, section "Contracts").

Geometry convention (statement section 5): a piece vertex P = (x, y) is placed at Q = T + Rot(theta) P with
theta in {0, 180} degrees only, no mirror, vertex order unchanged. theta = 0: (tx + x, ty + y);
theta = 180: (tx - x, ty - y). The x axis runs along the fabric, y across the width W, origin bottom-left, mm.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np

SIZE_ORDER = ("S", "M", "L", "XL")
MODES = ("one_way", "bundle_one_way", "free_180")
MODE_LABELS_VI = {
    "one_way": "Tất cả 1 chiều",
    "bundle_one_way": "Mỗi bộ 1 chiều",
    "free_180": "Tự do (xoay 180°)",
}
TOL_MM = 0.01            # official tolerance (statement section 6): vertices, overlaps, fabric edges
DEFAULT_SEP_MM = 0.02    # engine clearance between pieces: > TOL_MM, so a valid result never needs the tolerance
OUTPUT_DECIMALS = 6      # decimals written for output vertices


class InputError(ValueError):
    """The input JSON does not have the statement's structure."""


def polygon_area(vertices: Iterable[Iterable[float]]) -> float:
    """Signed shoelace area (counter-clockwise positive), mm^2."""
    v = [(float(p[0]), float(p[1])) for p in vertices]
    s = 0.0
    for i in range(len(v)):
        x0, y0 = v[i]
        x1, y1 = v[(i + 1) % len(v)]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def transform(vertices: Iterable[Iterable[float]], angle: int, tx: float, ty: float) -> list[list[float]]:
    """Q = T + Rot(angle) P for angle 0 or 180 (exact: no trigonometry)."""
    if angle == 0:
        return [[tx + float(x), ty + float(y)] for x, y in vertices]
    if angle == 180:
        return [[tx - float(x), ty - float(y)] for x, y in vertices]
    raise ValueError(f"angle must be 0 or 180, got {angle!r}")


def rigid_fit(local: Iterable[Iterable[float]], placed: Iterable[Iterable[float]]) -> dict[int, tuple[float, float, float]]:
    """Least-squares fit of `placed` to Q = T + Rot(angle) P, vertex order kept, for angle 0 and 180.

    Returns {angle: (tx, ty, max_vertex_error_mm)}. Both arrays must be (n, 2) with the same n.
    """
    P = np.asarray(local, dtype=float)
    Q = np.asarray(placed, dtype=float)
    if P.ndim != 2 or P.shape != Q.shape or P.shape[1] != 2 or P.shape[0] == 0:
        raise ValueError(f"vertex arrays must both be (n, 2), got {P.shape} and {Q.shape}")
    out: dict[int, tuple[float, float, float]] = {}
    for ang, sg in ((0, 1.0), (180, -1.0)):
        d = Q - sg * P
        t = d.mean(axis=0)
        err = float(np.hypot(d[:, 0] - t[0], d[:, 1] - t[1]).max())
        out[ang] = (float(t[0]), float(t[1]), err)
    return out


def rotate_instance(instance: "Instance", theta: float) -> "Instance":
    """The same order with every pattern turned by `theta` degrees counter-clockwise (one base angle for the whole
    result). Right angles use exact integers. theta = 0 returns the instance itself."""
    angle = float(theta) % 360.0
    if angle == 0.0:
        return instance
    if angle % 90.0 == 0.0:
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[int(angle // 90)]
    else:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return replace(instance, pieces=tuple(
        replace(p, vertices=tuple((c * x - s * y, s * x + c * y) for x, y in p.vertices)) for p in instance.pieces))


def bbox(vertices: Iterable[Iterable[float]]) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for x, y in vertices:
        xs.append(float(x))
        ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


def size_sort_key(size: str) -> tuple[int, str]:
    return (SIZE_ORDER.index(size), size) if size in SIZE_ORDER else (len(SIZE_ORDER), size)


@dataclass(frozen=True)
class Piece:
    """One pattern piece of one size, exactly as in the input file (vertices at 0 degrees)."""

    id: str
    size: str
    quantity: int
    vertices: tuple[tuple[float, float], ...]

    @property
    def area(self) -> float:
        return abs(polygon_area(self.vertices))

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        return bbox(self.vertices)

    @property
    def key(self) -> str:
        """Unique key of a (size, piece id) pair: "S:R1"."""
        return f"{self.size}:{self.id}"

    def placed(self, angle: int, tx: float, ty: float) -> list[list[float]]:
        return transform(self.vertices, angle, tx, ty)


@dataclass
class Instance:
    """One order (statement section 3.1). Sizes with order 0 or missing are not cut."""

    name: str
    W: float
    order: dict[str, int]
    pieces: tuple[Piece, ...]

    def with_order(self, order: Mapping[str, int]) -> "Instance":
        """Copy of this instance with another order (e.g. one marker's ratio x plies for a single-marker check)."""
        return Instance(self.name, self.W, {str(k): int(v) for k, v in order.items()}, self.pieces)

    def sizes(self) -> list[str]:
        """Sizes to cut (order > 0 and at least one piece), S, M, L, XL first."""
        have = {p.size for p in self.pieces}
        return sorted((s for s, q in self.order.items() if q > 0 and s in have), key=size_sort_key)

    def pieces_of(self, size: str) -> list[Piece]:
        return [p for p in self.pieces if p.size == size]

    def piece(self, size: str, piece_id: str) -> Piece:
        for p in self.pieces:
            if p.size == size and p.id == piece_id:
                return p
        raise KeyError(f"no piece {piece_id!r} of size {size!r}")

    def kit_area(self, size: str) -> float:
        """Area of one set (bộ) of this size, mm^2."""
        return sum(p.quantity * p.area for p in self.pieces if p.size == size)

    def kit_pieces(self, size: str) -> int:
        return sum(p.quantity for p in self.pieces if p.size == size)

    @property
    def order_area(self) -> float:
        """Total piece area of the whole order (all sizes, all products), mm^2."""
        return sum(q * self.kit_area(s) for s, q in self.order.items() if q > 0)

    @property
    def total_products(self) -> int:
        return sum(q for q in self.order.values() if q > 0)

    def ideal_length_mm(self) -> float:
        """Fabric length at 100 % efficiency (order area / W), mm."""
        return self.order_area / self.W

    def ratio_area(self, ratio: Mapping[str, int]) -> float:
        """Piece area of one marker with `ratio` sets per size, mm^2."""
        return sum(int(c) * self.kit_area(s) for s, c in ratio.items() if c)


def load_instance(src: str | os.PathLike | Mapping[str, Any], name: str | None = None) -> Instance:
    """Parse an input JSON (path or dict). W is read from the file (9968.json has W = 1390)."""
    if isinstance(src, Mapping):
        doc = dict(src)
        nm = name or "instance"
    else:
        p = Path(src)
        doc = json.loads(p.read_text(encoding="utf-8-sig"))
        nm = name or p.stem
    try:
        W = float(doc["W"])
        order = {str(k): int(v) for k, v in dict(doc["order"]).items()}
        raw = list(doc["pieces"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InputError(f"input needs W, order and pieces: {exc}") from exc
    if not (W > 0 and math.isfinite(W)):
        raise InputError(f"W must be a positive number, got {doc.get('W')!r}")
    if any(v < 0 for v in order.values()):
        raise InputError("order quantities must be >= 0")
    pieces = []
    seen = set()
    for i, r in enumerate(raw):
        try:
            pid, size, qty = str(r["id"]), str(r["size"]), int(r.get("quantity", 1))
            verts = tuple((float(x), float(y)) for x, y in r["vertices"])
        except (KeyError, TypeError, ValueError) as exc:
            raise InputError(f"piece #{i}: needs id, size, quantity, vertices: {exc}") from exc
        if len(verts) < 3 or qty < 1:
            raise InputError(f"piece #{i} ({pid}, {size}): needs >= 3 vertices and quantity >= 1")
        if (size, pid) in seen:
            raise InputError(f"duplicate piece {pid!r} for size {size!r}")
        seen.add((size, pid))
        pieces.append(Piece(pid, size, qty, verts))
    inst = Instance(nm, W, order, tuple(pieces))
    for s in [s for s, q in order.items() if q > 0]:
        if not inst.pieces_of(s):
            raise InputError(f"size {s!r} is ordered but has no pieces")
    return inst


@dataclass
class Limits:
    """User limits (statement 3.1). None = not entered: the software proposes a value and shows it."""

    max_plies: int | None = None        # layers per spread (số lớp tối đa trên một bàn trải)
    max_sets: int | None = None         # sets per marker, all sizes (số bộ tối đa trên một sơ đồ)
    max_table_len: float | None = None  # mm (chiều dài bàn cắt)

    def merged(self, proposed: "Limits") -> "Limits":
        """User values win; the missing ones come from `proposed`."""
        return Limits(
            self.max_plies if self.max_plies is not None else proposed.max_plies,
            self.max_sets if self.max_sets is not None else proposed.max_sets,
            self.max_table_len if self.max_table_len is not None else proposed.max_table_len,
        )

    def to_dict(self) -> dict[str, Any]:
        return {"max_plies": self.max_plies, "max_sets": self.max_sets, "max_table_len": self.max_table_len}

    @staticmethod
    def from_dict(d: Mapping[str, Any] | None) -> "Limits":
        d = d or {}

        def num(k, cast):
            v = d.get(k)
            return None if v in (None, "", 0) else cast(v)

        return Limits(num("max_plies", int), num("max_sets", int), num("max_table_len", float))


@dataclass
class Placement:
    """One placed piece. `angle`, `tx`, `ty` are engine data; the output JSON keeps only the 5 statement keys."""

    marker_id: int
    set_id: int
    size: str
    piece_id: str
    angle: int
    tx: float
    ty: float
    vertices: list[list[float]]
    locked: bool = False

    def to_output(self) -> dict[str, Any]:
        return {"marker_id": int(self.marker_id), "set_id": int(self.set_id), "size": self.size,
                "piece_id": self.piece_id,
                "vertices": [[round(x, OUTPUT_DECIMALS), round(y, OUTPUT_DECIMALS)] for x, y in self.vertices]}


def make_placement(piece: Piece, angle: int, tx: float, ty: float, *, marker_id: int = 0, set_id: int = 0,
                   locked: bool = False) -> Placement:
    return Placement(marker_id, set_id, piece.size, piece.id, int(angle), float(tx), float(ty),
                     piece.placed(int(angle), float(tx), float(ty)), locked)


def marker_length(placements: Iterable[Placement]) -> float:
    """Marker length = farthest x of all pieces, measured from x = 0 (statement section 6)."""
    m = 0.0
    for p in placements:
        for x, _ in p.vertices:
            m = max(m, x)
    return m


def shift_placements(placements: list[Placement], dx: float, dy: float = 0.0) -> list[Placement]:
    """Translate placements rigidly (tx, ty and vertices together)."""
    out = []
    for p in placements:
        out.append(Placement(p.marker_id, p.set_id, p.size, p.piece_id, p.angle, p.tx + dx, p.ty + dy,
                             [[x + dx, y + dy] for x, y in p.vertices], p.locked))
    return out


def normalize_left(placements: list[Placement]) -> list[Placement]:
    """Shift so the left-most vertex sits at x = 0 (a gap on the left would be wasted fabric)."""
    if not placements:
        return placements
    x0 = min(x for p in placements for x, _ in p.vertices)
    return shift_placements(placements, -x0, 0.0) if abs(x0) > 0 else placements


@dataclass
class Marker:
    """One marker (sơ đồ): sets per size, the spreads (plies per spread) and its placements."""

    marker_id: int
    ratio: dict[str, int]
    spreads: list[int]
    placements: list[Placement]
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def plies(self) -> int:
        return int(sum(self.spreads))

    @property
    def n_sets(self) -> int:
        return int(sum(self.ratio.values()))

    @property
    def length(self) -> float:
        return marker_length(self.placements)


@dataclass
class Solution:
    """A full cutting plan. `to_output_json` writes exactly the 2 root keys of the statement."""

    markers: list[Marker]
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def total_fabric_mm(self) -> float:
        """F = sum_m H_m * L_m, mm."""
        return float(sum(m.plies * m.length for m in self.markers))

    def marker(self, marker_id: int) -> Marker:
        for m in self.markers:
            if m.marker_id == marker_id:
                return m
        raise KeyError(f"no marker {marker_id!r}")

    @classmethod
    def from_output_json(cls, instance: Instance, doc: Mapping[str, Any], *, tol: float = TOL_MM) -> "Solution":
        """Rebuild a Solution from an output document: angle / tx / ty by the exact 0/180 rigid match of each
        placement against its pattern piece, the Marker ratio from its sets (one size per set), the spreads.

        The vertices of every placement are kept exactly as in `doc`, so `to_output_json()` returns the same
        document (up to the 6-decimal rounding of the writer). Raises InputError when the document cannot be
        interpreted (unknown marker / piece, wrong vertex count, no 0/180 match within `tol`); it does not judge
        validity (overlaps, order...): use checker.check_solution for that.
        """
        try:
            raw_markers = list(doc["markers"])
            raw_places = list(doc["placements"])
        except (KeyError, TypeError) as exc:
            raise InputError(f"output needs markers and placements: {exc}") from exc
        markers: dict[int, Marker] = {}
        for m in raw_markers:
            try:
                mid = int(m["marker_id"])
                spreads = [int(h) for h in m["spreads"]]
            except (KeyError, TypeError, ValueError) as exc:
                raise InputError(f"bad marker {m!r}: {exc}") from exc
            if mid in markers:
                raise InputError(f"duplicate marker_id {mid}")
            markers[mid] = Marker(mid, {}, spreads, [])
        set_size: dict[tuple[int, int], str] = {}
        for i, pl in enumerate(raw_places):
            try:
                mid, sid = int(pl["marker_id"]), int(pl["set_id"])
                size, pid = str(pl["size"]), str(pl["piece_id"])
                verts = [[float(x), float(y)] for x, y in pl["vertices"]]
            except (KeyError, TypeError, ValueError) as exc:
                raise InputError(f"placement #{i} malformed: {exc}") from exc
            if mid not in markers:
                raise InputError(f"placement #{i} refers to unknown marker {mid}")
            try:
                piece = instance.piece(size, pid)
            except KeyError as exc:
                raise InputError(f"placement #{i}: unknown piece {size}:{pid}") from exc
            if len(verts) != len(piece.vertices):
                raise InputError(f"placement #{i} ({size}:{pid}): {len(verts)} vertices, pattern has "
                                 f"{len(piece.vertices)}")
            fit = rigid_fit(piece.vertices, verts)
            ang = min(fit, key=lambda a: fit[a][2])
            tx, ty, err = fit[ang]
            if not err <= tol:
                raise InputError(f"placement #{i} ({size}:{pid}) is not a 0/180 rigid motion (error {err:.4g} mm)")
            markers[mid].placements.append(Placement(mid, sid, size, pid, ang, tx, ty, verts))
            set_size.setdefault((mid, sid), size)
        for (mid, _sid), size in set_size.items():
            r = markers[mid].ratio
            r[size] = r.get(size, 0) + 1
        for m in markers.values():
            m.ratio = {s: m.ratio[s] for s in sorted(m.ratio, key=size_sort_key)}
        return cls(list(markers.values()))

    def to_output_json(self) -> dict[str, Any]:
        markers = [{"marker_id": int(m.marker_id), "spreads": [int(h) for h in m.spreads]} for m in self.markers]
        placements = []
        for m in self.markers:
            for p in m.placements:
                q = p.to_output()
                q["marker_id"] = int(m.marker_id)
                placements.append(q)
        return {"markers": markers, "placements": placements}


def write_json(path: str | os.PathLike, obj: Any, *, indent: int | None = None) -> None:
    """Atomic JSON write (tmp + rename)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=indent, allow_nan=False), encoding="utf-8")
    os.replace(tmp, p)


def read_json(path: str | os.PathLike) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def ratio_key(ratio: Mapping[str, int]) -> tuple[tuple[str, int], ...]:
    """Canonical hashable key of a ratio (sizes with 0 sets dropped, S M L XL order)."""
    return tuple(sorted(((s, int(c)) for s, c in ratio.items() if int(c) > 0), key=lambda t: size_sort_key(t[0])))


def ratio_str(ratio: Mapping[str, int]) -> str:
    """Readable ratio, e.g. "S2-M2-L1-XL1"."""
    return "-".join(f"{s}{c}" for s, c in ratio_key(ratio)) or "empty"


def data_dir() -> Path:
    """The finals dataset folder (env FINALS_DATA overrides)."""
    env = os.environ.get("FINALS_DATA", "").strip()
    return Path(env) if env else Path(__file__).resolve().parents[1] / "finals_data"


def dataset_files() -> list[Path]:
    return sorted(data_dir().glob("*.json"))
