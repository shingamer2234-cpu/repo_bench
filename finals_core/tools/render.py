"""Render the markers of a solution as small PNGs (diagnostics only, matplotlib Agg).

    python -m finals_core.tools.render INPUT.json OUT.json --png-dir DIR [--marker N] [--set-ids] [--dpi 60]

One PNG per marker (`<stem>_m<id>.png`). Pieces are coloured by size, pieces rotated by 180 degrees are hatched,
set ids are optional, the title shows ratio, plies, length (m) and efficiency (%) of the marker.
Read-only: the solution is never changed and nothing is checked (use finals_core.checker for validity).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, Sequence

from finals_core.schema import Instance, Marker, Solution, load_instance, polygon_area, ratio_str, read_json

SIZE_COLORS = {"XS": "#9ecae1", "S": "#6baed6", "M": "#74c476", "L": "#fd8d3c", "XL": "#e377c2",
               "XXL": "#9467bd"}
FALLBACK_COLORS = ("#bcbd22", "#17becf", "#8c564b", "#7f7f7f")


def marker_stats(instance: Instance, marker: Marker) -> dict:
    """ratio, plies, length_m, efficiency_pct (set area / (W * L)), n_180 for one marker."""
    length = marker.length
    area = sum(abs(polygon_area(p.vertices)) for p in marker.placements)
    eff = 100.0 * area / (instance.W * length) if length > 0 else 0.0
    return {"marker_id": marker.marker_id, "ratio": dict(marker.ratio), "plies": marker.plies,
            "length_m": length / 1000.0, "efficiency_pct": eff,
            "n_180": sum(1 for p in marker.placements if p.angle % 360 == 180),
            "n_pieces": len(marker.placements)}


def marker_title(instance: Instance, marker: Marker, label: str = "") -> str:
    s = marker_stats(instance, marker)
    head = f"{label} " if label else ""
    return (f"{head}marker {s['marker_id']}  ratio {ratio_str(s['ratio'])}  plies {s['plies']}  "
            f"L {s['length_m']:.3f} m  eff {s['efficiency_pct']:.2f} %")


def _colors(sizes: Iterable[str]) -> dict[str, str]:
    out, extra = {}, iter(FALLBACK_COLORS)
    for s in sizes:
        out[s] = SIZE_COLORS.get(s) or next(extra, "#999999")
    return out


def render_marker(instance: Instance, marker: Marker, path: str | Path, *, set_ids: bool = False, dpi: int = 60,
                  label: str = "", width_in: float = 16.0) -> Path:
    """Draw one marker to `path` (PNG). The strip height W is drawn to the same scale as the length."""
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    length = max(marker.length, 1.0)
    height_in = min(max(width_in * instance.W / length, 1.2), 9.0) + 0.55
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=dpi)
    colors = _colors(sorted({p.size for p in marker.placements}))
    for pl in marker.placements:
        rot = pl.angle % 360 == 180
        ax.add_patch(Polygon(pl.vertices, closed=True, facecolor=colors[pl.size], edgecolor="black", linewidth=0.3,
                             hatch="////" if rot else None, alpha=0.9))
        if set_ids:
            cx = sum(v[0] for v in pl.vertices) / len(pl.vertices)
            cy = sum(v[1] for v in pl.vertices) / len(pl.vertices)
            ax.text(cx, cy, str(pl.set_id), fontsize=4, ha="center", va="center")
    ax.plot([0, length, length, 0, 0], [0, 0, instance.W, instance.W, 0], color="red", linewidth=0.6)
    ax.set_xlim(-0.01 * length, 1.01 * length)
    ax.set_ylim(-0.03 * instance.W, 1.03 * instance.W)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(marker_title(instance, marker, label), fontsize=9)
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="black", linewidth=0.3) for c in colors.values()]
    ax.legend(handles, list(colors), loc="upper right", fontsize=6, ncol=len(colors), framealpha=0.8)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return Path(path)


def render_solution(instance: Instance, doc: dict, png_dir: str | Path, *, marker: int | None = None,
                    set_ids: bool = False, dpi: int = 60, stem: str | None = None) -> list[Path]:
    """Render every marker (or only `marker`) of the output document `doc`; return the PNG paths."""
    sol = Solution.from_output_json(instance, doc)
    stem = stem or instance.name
    wanted: Sequence[Marker] = [m for m in sol.markers if marker is None or m.marker_id == marker]
    if marker is not None and not wanted:
        raise KeyError(f"no marker {marker} in the solution (have {[m.marker_id for m in sol.markers]})")
    return [render_marker(instance, m, Path(png_dir) / f"{stem}_m{m.marker_id}.png", set_ids=set_ids, dpi=dpi,
                          label=stem) for m in wanted]


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m finals_core.tools.render", description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--png-dir", required=True)
    ap.add_argument("--marker", type=int, default=None, help="render only this marker_id")
    ap.add_argument("--set-ids", action="store_true", help="print the set id on every piece")
    ap.add_argument("--dpi", type=int, default=60)
    ap.add_argument("--stem", default=None, help="file name prefix (default: input name)")
    a = ap.parse_args(argv)
    try:
        inst = load_instance(a.input)
        paths = render_solution(inst, read_json(a.output), a.png_dir, marker=a.marker, set_ids=a.set_ids,
                                dpi=a.dpi, stem=a.stem)
    except (KeyError, ValueError, OSError) as exc:
        print(f"render: {exc}", file=sys.stderr)
        return 2
    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
