"""Timed Vinh tile branch (2B+) with B/S/Z modes, 120s/300s profile, and Shared Bus."""
import json
import os
from pathlib import Path as P
import sys
import time

if len(sys.argv) < 4:
    raise SystemExit("Usage: hv_tile.py <input.json> <output.json> <deadline_monotonic> [B|S|Z] [120s|300s] [peer_nbest]")

inp, dst, limit = sys.argv[1:4]
cli_mode = sys.argv[4] if len(sys.argv) >= 5 else os.environ.get("BOLT_MODE")
profile = sys.argv[5] if len(sys.argv) >= 6 else os.environ.get("BOLT_PROFILE", "120s")
peer_nbest = P(sys.argv[6]) if len(sys.argv) >= 7 and sys.argv[6] else None
dst = P(dst)
cand_dst = dst.with_suffix(".n1_cand.json")
my_nbest = dst.with_suffix(".n_best")

root = P.cwd()
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "vinh"))

from algorithms.tile_layout import CAN_SQUEEZE, search_tiles  # noqa: E402
from orientation import resolve_cli_and_json_mode  # noqa: E402

assert CAN_SQUEEZE, "Patched spyrrow wheel (set_tuning) is required for Branch 2B"
data = json.loads(P(inp).read_bytes())
mode = resolve_cli_and_json_mode(data, cli_mode)


def known_peer_count():
    if peer_nbest is None or not peer_nbest.is_file():
        return 0
    try:
        return int(peer_nbest.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def keep(pair):
    doc, v = pair
    tmp = dst.with_suffix(".new")
    tmp.write_text(json.dumps(doc, allow_nan=False), encoding="utf-8")
    tmp.replace(dst)
    tmp_n = my_nbest.with_suffix(".n_tmp")
    tmp_n.write_text(str(int(v["n"])), encoding="utf-8")
    tmp_n.replace(my_nbest)
    print(time.monotonic(), v["n"], mode, profile, flush=True)


def emit_n1(cand):
    tmp = cand_dst.with_suffix(".tmp")
    tmp.write_text(json.dumps(cand, default=float, allow_nan=False), encoding="utf-8")
    tmp.replace(cand_dst)


workers = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
search_tiles(
    data,
    float(limit),
    keep,
    known_count=known_peer_count,
    workers=workers,
    mode=mode,
    profile=profile,
    on_n1_candidate=emit_n1,
)
