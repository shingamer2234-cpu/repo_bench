"""Orientation policy abstraction (Mode Z now; clean hooks for Mode B and Mode S).

Modes:
  - Z: Free 360-degree rotation (original competition problem).
       Phase 1 uses MBR-aligned 8 discrete angles (0/90/180/270 + MBR offset);
       continuous squeeze and global compression unlock full 360 degrees.
       180-degree tile flips in chaining are allowed.
  - B: Grainline bidirectional lock ({0, 180} +/- tilt_deg). 180-deg tile flips allowed.
  - S: Grainline unidirectional lock ({0} +/- tilt_deg). 180-deg tile flips forbidden.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

from shapely.geometry import Polygon


@dataclass(frozen=True)
class OrientationPolicy:
    mode: str = "Z"
    tilt_deg: float = 0.0

    def __post_init__(self) -> None:
        if self.mode not in {"Z", "B", "S"}:
            raise ValueError(f"Unsupported orientation mode: {self.mode!r}")
        if self.tilt_deg < 0.0 or not math.isfinite(self.tilt_deg):
            raise ValueError(f"Invalid tilt_deg: {self.tilt_deg!r}")

    @property
    def allow_180_flip(self) -> bool:
        return self.mode in {"Z", "B"}

    @property
    def continuous_allowed(self) -> bool:
        return self.mode == "Z"

    def discrete_angles_for_polygon(
        self, vertices: list[list[float]] | list[tuple[float, float]], *, include_long_edge: bool = False
    ) -> list[float]:
        if self.mode == "Z":
            corners = list(Polygon(vertices).minimum_rotated_rectangle.exterior.coords)
            dx = corners[1][0] - corners[0][0]
            dy = corners[1][1] - corners[0][1]
            offset = (45.0 - math.degrees(math.atan2(dy, dx))) % 90.0 - 45.0
            shifts = [0.0, offset]
            if include_long_edge:
                best_len, edge_off = -1.0, 0.0
                n = len(vertices)
                for i in range(n):
                    ex = vertices[(i + 1) % n][0] - vertices[i][0]
                    ey = vertices[(i + 1) % n][1] - vertices[i][1]
                    elen = math.hypot(ex, ey)
                    if elen > best_len:
                        best_len = elen
                        edge_off = (45.0 - math.degrees(math.atan2(ey, ex))) % 90.0 - 45.0
                if min(abs(edge_off - offset), abs(edge_off)) > 2.0:
                    shifts.append(edge_off)
            raw = sorted({round((a + s) % 360.0, 6) for a in (0.0, 90.0, 180.0, 270.0) for s in shifts})
            # Deduplicate angles closer than 1.0 deg to keep spyrrow fast
            angles: list[float] = []
            for a in raw:
                if all(min(abs(a - b), 360.0 - abs(a - b)) > 1.0 for b in angles):
                    angles.append(a)
            return angles
        base = [0.0, 180.0] if self.mode == "B" else [0.0]
        if self.tilt_deg <= 1e-9:
            return base
        step = max(0.5, self.tilt_deg / 2.0)
        offsets = [-self.tilt_deg, -step, 0.0, step, self.tilt_deg]
        return sorted({round((b + o) % 360.0, 6) for b in base for o in offsets})

    def spyrrow_build_orientations(
        self, pieces: dict[str, Any], *, include_long_edge: bool = False
    ) -> dict[str, list[float] | None]:
        out: dict[str, list[float] | None] = {}
        for pid, piece in pieces.items():
            if getattr(piece, "radius", 0):
                out[pid] = [0.0]
            else:
                out[pid] = self.discrete_angles_for_polygon(piece.vertices, include_long_edge=include_long_edge)
        return out

    def spyrrow_squeeze_orientations(self, pieces: dict[str, Any]) -> dict[str, list[float] | None]:
        if self.continuous_allowed:
            return {pid: ([0.0] if getattr(piece, "radius", 0) else None) for pid, piece in pieces.items()}
        return self.spyrrow_build_orientations(pieces)

    def sparrow_i1_rotation_spec(self, piece: dict[str, Any], *, phase: str = "continuous") -> dict[str, Any]:
        if "radius" in piece:
            return {"mode": "discrete", "angles": [0.0]}
        if self.mode == "Z":
            if phase == "aligned":
                return {"mode": "discrete", "angles": [0.0, 90.0, 180.0, 270.0]}
            if phase == "aligned8":
                return {"mode": "discrete", "angles": self.discrete_angles_for_polygon(piece["vertices"])}
            return {"mode": "continuous"}
        return {"mode": "discrete", "angles": self.discrete_angles_for_polygon(piece["vertices"])}
