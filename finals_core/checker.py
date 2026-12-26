"""Strict checker for the final round output (statement section 6) + the 8 KPIs (section 3.2).

Owner: SA-1.

    python -m finals_core.checker INPUT.json OUTPUT.json --mode free_180 [--max-plies N] [--max-sets N]
        [--max-table-len MM] [--official]

Two strictness levels:

* ``strict=True`` (default, the level every produced solution must pass): overlaps must have intersection area
  <= 1e-6 mm^2, pieces stay inside the fabric within 1e-6 mm, and the 0/180 rigid motion must hold within 1e-3 mm.
  It never relies on the official 0.01 mm tolerance.
* ``strict=False`` (official): the statement's 0.01 mm tolerance. Two pieces may penetrate each other by up to
  0.01 mm (both polygons are shrunk by tol/2 with mitred joins, then they must not intersect); a piece may cross
  x = 0, y = 0, y = W by up to 0.01 mm; vertices must match the 0/180 rigid motion within 0.01 mm.

A document is "dat" (ok) only with zero violations. The checker never raises on a malformed document: it returns
violations (codes: format, spreads, piece, shape, transform, nan, bounds, overlap, orientation, bundle,
limit_plies, limit_sets, limit_length, order, internal).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
import numbers
import time
from typing import Any, Iterable, Mapping

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.strtree import STRtree

from .schema import MODES, TOL_MM, Instance, Limits, load_instance, read_json, rigid_fit, rotate_instance

STRICT_AREA_MM2 = 1e-6
STRICT_EDGE_MM = 1e-6
STRICT_VERTEX_MM = 1e-3          # strict mode: written coordinates are rounded to 1e-6, so 1e-3 is generous
OFFICIAL_AREA_MM2 = 1e-9         # official: area left after shrinking both pieces by tol/2
MAX_OVERLAP_REPORTED = 50        # per marker; the rest is summarised in one violation
ROOT_KEYS = {"markers", "placements"}
MARKER_KEYS = {"marker_id", "spreads"}
PLACEMENT_KEYS = {"marker_id", "set_id", "size", "piece_id", "vertices"}


@dataclass
class Violation:
    code: str
    message: str
    marker_id: int | None = None
    set_id: int | None = None
    piece: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class CheckReport:
    ok: bool
    violations: list[Violation]
    metrics: dict[str, Any] = field(default_factory=dict)
    stats: dict[str, Any] = field(default_factory=dict)

    def to_dict(self, max_violations: int = 50) -> dict[str, Any]:
        return {"ok": self.ok, "n_violations": len(self.violations),
                "violations": [v.to_dict() for v in self.violations[:max_violations]],
                "metrics": self.metrics, "stats": self.stats}

    def codes(self) -> set[str]:
        return {v.code for v in self.violations}


def _is_int(v: Any) -> bool:
    return isinstance(v, numbers.Integral) and not isinstance(v, bool)


def _is_num(v: Any) -> bool:
    return isinstance(v, numbers.Real) and not isinstance(v, bool)


def rigid_match(local: list[tuple[float, float]], placed: list[list[float]]) -> tuple[int, float, float, float] | None:
    """Best (angle, tx, ty, max_err) over angle 0 / 180 with the vertex order kept; None if counts differ."""
    if len(local) != len(placed) or not local:
        return None
    fit = rigid_fit(local, placed)
    ang = min(fit, key=lambda a: fit[a][2])          # a tie goes to 0
    return ang, fit[ang][0], fit[ang][1], fit[ang][2]


def _custom_angle(custom: Mapping[str, int] | None, size: str, piece_id: str) -> int | None:
    if not custom:
        return None
    for k in (f"{size}:{piece_id}", piece_id):
        if k in custom:
            return int(custom[k])
    return None


def _get(p: Any, key: str) -> Any:
    return p[key] if isinstance(p, Mapping) else getattr(p, key)


def _poly_area(verts: Any) -> float:
    v = np.asarray(verts, dtype=float)
    x, y = v[:, 0], v[:, 1]
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y)) / 2.0)


def compute_metrics(instance: Instance, doc: Mapping[str, Any], processing_time_s: float | None = None) -> dict[str, Any]:
    """The 8 KPIs of statement 3.2 from an output document (lengths in m, efficiencies in %).

    L_m = farthest x of marker m; F = sum_m H_m L_m; marker efficiency = piece area / (W L_m);
    DM_s = (1/D_s) sum_m H_m (L_m/1000) c_ms A_s / sum_s' c_ms' A_s' (c_ms = sets of size s on marker m, A_s = set
    area); average consumption = F / total products; waste = F/1000 - A_order/(1000 W); order efficiency =
    A_order / (W F).
    """
    W = instance.W
    spreads = {int(m["marker_id"]): [int(h) for h in m.get("spreads", [])] for m in doc.get("markers", [])}
    per_marker: dict[int, dict[str, Any]] = {}
    sets: dict[int, dict[int, str]] = defaultdict(dict)
    area: dict[int, float] = defaultdict(float)
    length: dict[int, float] = defaultdict(float)
    for pl in doc.get("placements", []):
        mid = int(pl["marker_id"])
        size, pid = str(pl["size"]), str(pl["piece_id"])
        sets[mid].setdefault(int(pl["set_id"]), size)
        try:
            area[mid] += instance.piece(size, pid).area
        except KeyError:
            area[mid] += _poly_area(pl["vertices"])
        length[mid] = max(length[mid], max(float(x) for x, _ in pl["vertices"]))
    fabric_mm = 0.0
    size_fabric: dict[str, float] = defaultdict(float)
    for mid, sp in spreads.items():
        H = sum(sp)
        L = length.get(mid, 0.0)
        ratio = Counter(sets[mid].values())
        kit_area = {s: instance.kit_area(s) for s in ratio}
        tot = sum(ratio[s] * kit_area[s] for s in ratio) or 1.0
        for s in ratio:
            size_fabric[s] += H * (L / 1000.0) * ratio[s] * kit_area[s] / tot
        fabric_mm += H * L
        per_marker[mid] = {
            "marker_id": mid, "ratio": dict(sorted(ratio.items())), "n_sets": sum(ratio.values()),
            "spreads": sp, "plies": H, "length_m": round(L / 1000.0, 6),
            "efficiency_pct": round(100.0 * area[mid] / (L * W), 4) if L > 0 else 0.0,
            "fabric_m": round(H * L / 1000.0, 6),
        }
    order_area = instance.order_area
    fabric_m = fabric_mm / 1000.0
    products = instance.total_products
    return {
        "n_markers": len(spreads),                                               # 1
        "n_spreads": sum(len(sp) for sp in spreads.values()),                    # 2
        "marker_length_m": {mid: v["length_m"] for mid, v in per_marker.items()},  # 3
        "marker_efficiency_pct": {mid: v["efficiency_pct"] for mid, v in per_marker.items()},  # 4
        "total_fabric_m": round(fabric_m, 6),                                    # 5
        "consumption_avg_m_per_product": round(fabric_m / products, 6) if products else 0.0,  # 6
        "consumption_per_size_m": {s: round(size_fabric[s] / instance.order[s], 6)
                                   for s in size_fabric if instance.order.get(s)},
        "waste_m": round(fabric_m - order_area / (1000.0 * W), 6),               # 7
        "processing_time_min": None if processing_time_s is None else round(processing_time_s / 60.0, 4),  # 8
        "order_efficiency_pct": round(100.0 * order_area / (W * fabric_mm), 4) if fabric_mm > 0 else 0.0,
        "order_area_mm2": order_area,
        "fabric_area_mm2": W * fabric_mm,
        "markers": [per_marker[k] for k in sorted(per_marker)],
    }


def check_bundle_completeness(instance: Instance, placements: Iterable[Any]) -> list[dict[str, Any]]:
    """Per (marker_id, set_id): missing / extra pieces against the size's kit (real-time check of partial layouts).

    `placements` holds output dicts or Placement objects. Empty list = every set complete. A problem entry is
    {"marker_id", "set_id", "size", "missing": {piece_id: n}, "extra": {piece_id: n}} or, for a set mixing sizes,
    {"marker_id", "set_id", "sizes": [...], "problem": "mixed_sizes"}.
    """
    groups: dict[tuple[int, int], list[tuple[str, str]]] = defaultdict(list)
    for pl in placements:
        groups[(int(_get(pl, "marker_id")), int(_get(pl, "set_id")))].append(
            (str(_get(pl, "size")), str(_get(pl, "piece_id"))))
    kits: dict[str, dict[str, int]] = {}
    out = []
    for (mid, sid), items in sorted(groups.items()):
        sizes = sorted({s for s, _ in items})
        if len(sizes) != 1:
            out.append({"marker_id": mid, "set_id": sid, "sizes": sizes, "problem": "mixed_sizes"})
            continue
        size = sizes[0]
        if size not in kits:
            kits[size] = {p.id: p.quantity for p in instance.pieces_of(size)}
        need = kits[size]
        have = Counter(pid for _, pid in items)
        missing = {k: q - have.get(k, 0) for k, q in need.items() if have.get(k, 0) < q}
        extra = {k: c - need.get(k, 0) for k, c in have.items() if c > need.get(k, 0)}
        if missing or extra:
            out.append({"marker_id": mid, "set_id": sid, "size": size, "missing": missing, "extra": extra})
    return out


def check_solution(instance: Instance, doc: Mapping[str, Any], mode: str, limits: Limits | None = None,
                   custom_piece_angles: Mapping[str, int] | None = None, *, strict: bool = True,
                   tol: float = TOL_MM, processing_time_s: float | None = None) -> CheckReport:
    """All validity conditions of statement section 6. `doc` is the output JSON (2 root keys).

    Never raises on a malformed `doc` (returns violations). Raises ValueError only for a bad `mode` or a custom
    angle other than 0 / 180 (a caller bug).
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    custom = {str(k): int(v) for k, v in (custom_piece_angles or {}).items()}
    if any(v not in (0, 180) for v in custom.values()):
        raise ValueError("custom_piece_angles values must be 0 or 180")
    limits = limits or Limits()
    V: list[Violation] = []
    stats: dict[str, Any] = {"strict": strict, "tol_mm": tol}
    t0 = time.perf_counter()
    try:
        _check(instance, doc, mode, limits, custom, strict, tol, V, stats)
    except Exception as exc:                                    # a checker bug must never look like a pass
        V.append(Violation("internal", f"checker error: {type(exc).__name__}: {exc}"))
    stats["check_time_s"] = round(time.perf_counter() - t0, 4)
    metrics: dict[str, Any] = {}
    if not any(v.code in ("format", "internal", "nan") for v in V):
        try:
            metrics = compute_metrics(instance, doc, processing_time_s)
        except Exception:
            metrics = {}
    return CheckReport(not V, V, metrics, stats)


def _check(instance: Instance, doc: Any, mode: str, limits: Limits, custom: dict[str, int], strict: bool,
           tol: float, V: list[Violation], stats: dict[str, Any]) -> None:
    edge_tol = STRICT_EDGE_MM if strict else tol
    vtx_tol = min(tol, STRICT_VERTEX_MM) if strict else tol
    W = instance.W
    if not isinstance(doc, Mapping):
        V.append(Violation("format", "the output must be a JSON object"))
        return
    if set(doc.keys()) != ROOT_KEYS:
        V.append(Violation("format", f"root keys must be exactly {sorted(ROOT_KEYS)}, got {sorted(map(str, doc))}"))
    if not isinstance(doc.get("markers"), list) or not isinstance(doc.get("placements"), list):
        V.append(Violation("format", "markers and placements must be lists"))
        return
    markers, placements = doc["markers"], doc["placements"]

    # --- markers -----------------------------------------------------------------------------------
    spreads: dict[int, list[int]] = {}
    for k, m in enumerate(markers):
        if not isinstance(m, Mapping):
            V.append(Violation("format", f"marker #{k} is not an object"))
            continue
        if set(m.keys()) != MARKER_KEYS:
            V.append(Violation("format", f"marker #{k} keys must be exactly {sorted(MARKER_KEYS)}"))
        mid, sp = m.get("marker_id"), m.get("spreads")
        if not _is_int(mid) or int(mid) <= 0:
            V.append(Violation("format", f"marker #{k}: marker_id must be a positive integer, got {mid!r}"))
            continue
        mid = int(mid)
        if mid in spreads:
            V.append(Violation("format", "duplicate marker_id", mid))
            continue
        if not isinstance(sp, list) or not sp or not all(_is_int(h) and h > 0 for h in sp):
            V.append(Violation("spreads", f"spreads must be a non-empty list of positive integers, got {sp!r}", mid))
            spreads[mid] = []
            continue
        sp = [int(h) for h in sp]
        if limits.max_plies is not None and any(h > limits.max_plies for h in sp):
            V.append(Violation("limit_plies", f"a spread exceeds max_plies={limits.max_plies}: {sp}", mid))
        spreads[mid] = sp

    # --- placements: parse, shape, transform, bounds -------------------------------------------------
    by_marker: dict[int, list[dict[str, Any]]] = defaultdict(list)
    allowed_angles: dict[tuple[int, int], set[int] | None] = {}   # bundle_one_way: common angles of a set
    worst_vertex_err = 0.0
    nan_seen = False
    piece_cache: dict[tuple[str, str], Any] = {}
    for i, pl in enumerate(placements):
        if not isinstance(pl, Mapping):
            V.append(Violation("format", f"placement #{i} is not an object"))
            continue
        if set(pl.keys()) != PLACEMENT_KEYS:
            V.append(Violation("format", f"placement #{i} keys must be exactly {sorted(PLACEMENT_KEYS)}"))
        mid, sid, size, pid, raw = (pl.get("marker_id"), pl.get("set_id"), pl.get("size"), pl.get("piece_id"),
                                    pl.get("vertices"))
        if not (_is_int(mid) and _is_int(sid) and isinstance(size, str) and isinstance(pid, str)):
            V.append(Violation("format", f"placement #{i}: marker_id/set_id must be integers, size/piece_id strings"))
            continue
        mid, sid = int(mid), int(sid)
        tag = f"{size}:{pid}"
        if not (isinstance(raw, list) and all(isinstance(p, (list, tuple)) and len(p) == 2
                                              and _is_num(p[0]) and _is_num(p[1]) for p in raw)):
            V.append(Violation("format", f"placement #{i}: vertices must be a list of [x, y] numbers", mid, sid, tag))
            continue
        if mid not in spreads:
            V.append(Violation("format", "placement refers to an unknown marker", mid, sid, tag))
            continue
        verts = np.asarray(raw, dtype=float).reshape(-1, 2)
        if not np.isfinite(verts).all():
            V.append(Violation("nan", "NaN or infinite coordinate", mid, sid, tag))
            nan_seen = True
            continue
        key = (size, pid)
        if key not in piece_cache:
            try:
                piece_cache[key] = instance.piece(size, pid)
            except KeyError:
                piece_cache[key] = None
        piece = piece_cache[key]
        if piece is None:
            V.append(Violation("piece", f"unknown piece {tag}", mid, sid, tag))
            continue
        if len(verts) != len(piece.vertices):
            V.append(Violation("shape", f"{len(verts)} vertices, the pattern has {len(piece.vertices)}", mid, sid, tag))
            continue
        fit = rigid_fit(piece.vertices, verts)
        ok_ang = {a for a, (_, _, e) in fit.items() if e <= vtx_tol}
        worst_vertex_err = max(worst_vertex_err, min(e for _, _, e in fit.values()))
        if not ok_ang:
            err = min(e for _, _, e in fit.values())
            V.append(Violation("transform", f"not a 0/180 rigid motion with the original vertex order "
                                            f"(best max error {err:.4g} mm)", mid, sid, tag))
            continue
        if mode == "one_way" and 0 not in ok_ang:
            V.append(Violation("orientation", "one_way requires 0 degrees", mid, sid, tag))
        req = _custom_angle(custom, size, pid)
        if req is not None and req not in ok_ang:
            V.append(Violation("orientation", f"custom angle {req} required", mid, sid, tag))
        if mode == "bundle_one_way":
            cur = allowed_angles.get((mid, sid), set(ok_ang))
            allowed_angles[(mid, sid)] = (cur if cur is not None else set(ok_ang)) & ok_ang
        if (verts[:, 0].min() < -edge_tol or verts[:, 1].min() < -edge_tol or verts[:, 1].max() > W + edge_tol):
            V.append(Violation("bounds", f"outside the fabric (x>=0, 0<=y<=W={W:g})", mid, sid, tag))
        by_marker[mid].append({"set_id": sid, "size": size, "piece_id": pid, "verts": verts, "raw": raw})
    if mode == "bundle_one_way":
        for (mid, sid), a in sorted(allowed_angles.items()):
            if not a:
                V.append(Violation("orientation", "bundle_one_way: the pieces of one set are at 0 and 180", mid, sid))

    # --- sets ---------------------------------------------------------------------------------------
    flat = [{"marker_id": mid, "set_id": p["set_id"], "size": p["size"], "piece_id": p["piece_id"]}
            for mid, pls in by_marker.items() for p in pls]
    for prob in check_bundle_completeness(instance, flat):
        if prob.get("problem") == "mixed_sizes":
            msg = f"a set mixes sizes {prob['sizes']}"
        else:
            msg = f"size {prob['size']}: missing {prob['missing']}, extra {prob['extra']}"
        V.append(Violation("bundle", msg, prob["marker_id"], prob["set_id"]))

    # --- per marker: limits, length, overlaps ------------------------------------------------------------
    produced: Counter[str] = Counter()
    lengths: dict[int, float] = {}
    max_overlap = 0.0
    n_pieces = 0
    t_ov = time.perf_counter()
    for mid in sorted(spreads):
        pls = by_marker.get(mid, [])
        if not pls:
            V.append(Violation("format", "marker without placements", mid))
            continue
        n_pieces += len(pls)
        set_size: dict[int, str] = {}
        for p in pls:
            set_size.setdefault(p["set_id"], p["size"])
        if limits.max_sets is not None and len(set_size) > limits.max_sets:
            V.append(Violation("limit_sets", f"{len(set_size)} sets > max_sets={limits.max_sets}", mid))
        for s in set_size.values():
            produced[s] += sum(spreads[mid])
        L = max(float(p["verts"][:, 0].max()) for p in pls)
        lengths[mid] = L
        if limits.max_table_len is not None and L > limits.max_table_len + edge_tol:
            V.append(Violation("limit_length", f"length {L:.3f} > max_table_len={limits.max_table_len}", mid))
        max_overlap = max(max_overlap, _check_overlaps(pls, mid, strict, tol, V))
    stats["overlap_time_s"] = round(time.perf_counter() - t_ov, 4)

    # --- exact order ------------------------------------------------------------------------------------
    for s in sorted(set(produced) | {s for s, q in instance.order.items() if q > 0}):
        got, want = produced.get(s, 0), instance.order.get(s, 0)
        if got != want:
            why = "not ordered" if want <= 0 else ("shortage" if got < want else "surplus")
            V.append(Violation("order", f"size {s}: cut {got} != ordered {want} ({why})"))
    stats.update({"max_vertex_err_mm": worst_vertex_err, "max_overlap_area_mm2": max_overlap,
                  "marker_lengths_mm": lengths, "n_pieces": n_pieces, "nan": nan_seen})


def _check_overlaps(pls: list[dict[str, Any]], mid: int, strict: bool, tol: float, V: list[Violation]) -> float:
    """Append overlap violations of one marker; return the largest intersection area seen."""
    polys = []
    for p in pls:
        g = Polygon(p["verts"])
        if not g.is_valid:
            g = shapely.make_valid(g)
        polys.append(g)
    arr = np.empty(len(polys), dtype=object)
    arr[:] = polys
    tree = STRtree(arr)
    pairs = tree.query(arr, predicate="intersects")
    mask = pairs[0] < pairs[1]
    ia, ib = pairs[0][mask], pairs[1][mask]
    if len(ia) == 0:
        return 0.0
    thr = STRICT_AREA_MM2 if strict else OFFICIAL_AREA_MM2
    shrunk: dict[int, Any] = {}
    n_bad, worst = 0, 0.0
    # chunked, and stop once the report is full: a hopeless marker (100k overlapping pairs) must not cost minutes
    for lo in range(0, len(ia), 4096):
        ca, cb = ia[lo:lo + 4096], ib[lo:lo + 4096]
        areas = shapely.area(shapely.intersection(arr[ca], arr[cb]))
        worst = max(worst, float(areas.max()))
        for c in np.nonzero(areas > thr)[0]:
            a, b = int(ca[c]), int(cb[c])
            if not strict:
                for k in (a, b):
                    if k not in shrunk:
                        shrunk[k] = polys[k].buffer(-tol / 2.0, join_style="mitre")
                if shrunk[a].intersection(shrunk[b]).area <= OFFICIAL_AREA_MM2:
                    continue
            n_bad += 1
            if n_bad <= MAX_OVERLAP_REPORTED:
                pa, pb = pls[a], pls[b]
                V.append(Violation("overlap", f"overlap {areas[c]:.6g} mm^2 between set {pa['set_id']} "
                                              f"{pa['size']}:{pa['piece_id']} and set {pb['set_id']} "
                                              f"{pb['size']}:{pb['piece_id']}", mid, int(pa["set_id"])))
        if n_bad > MAX_OVERLAP_REPORTED:
            V.append(Violation("overlap", f"more overlapping pairs exist (stopped after {n_bad})", mid))
            break
    return worst


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--mode", required=True, choices=MODES)
    ap.add_argument("--max-plies", type=int, default=None)
    ap.add_argument("--max-sets", type=int, default=None)
    ap.add_argument("--max-table-len", type=float, default=None)
    ap.add_argument("--theta", type=float, default=0.0, help="base angle the result was made with (statement: 0)")
    ap.add_argument("--official", action="store_true", help="apply the 0.01 mm tolerance instead of strict mode")
    a = ap.parse_args(argv)
    inst = rotate_instance(load_instance(a.input), a.theta)
    rep = check_solution(inst, read_json(a.output), a.mode, Limits(a.max_plies, a.max_sets, a.max_table_len),
                         strict=not a.official)
    print(json.dumps(rep.to_dict(), ensure_ascii=False, indent=1, default=str))
    return 0 if rep.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
