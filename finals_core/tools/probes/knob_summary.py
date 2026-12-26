"""Paired summary of a knob_probe.py JSONL file (scratch): mean delta eff vs the control arm per arm and per marker."""
import json
import statistics
import sys
from collections import defaultdict

rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8") if x.strip()]
ctrl = sys.argv[2] if len(sys.argv) > 2 else "A0"
base = {(r["case"], r["mode"], r["seed"]): r for r in rows if r["arm"] == ctrl and "eff" in r}
arms = sorted({r["arm"] for r in rows})
print(f"{len(rows)} nests; control {ctrl}")
per_marker = defaultdict(dict)
for arm in arms:
    d, wins, walls = [], 0, []
    for r in rows:
        if r["arm"] != arm or "eff" not in r:
            continue
        b = base.get((r["case"], r["mode"], r["seed"]))
        if b is None:
            continue
        d.append(r["eff"] - b["eff"])
        wins += r["eff"] > b["eff"] + 1e-9
        walls.append(r["wall"])
        per_marker[(r["case"], r["mode"])].setdefault(arm, []).append(r["eff"] - b["eff"])
    if d:
        se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
        print(f"{arm}: n={len(d)} mean_delta={statistics.mean(d):+.3f} pp (se {se:.3f}) wins={wins}/{len(d)} "
              f"wall={statistics.mean(walls):.2f}s")
for (case, mode), by_arm in sorted(per_marker.items()):
    print(f"  {case:18s} {mode:15s} " + " ".join(f"{a} {statistics.mean(v):+.2f}" for a, v in sorted(by_arm.items())))
errs = [r for r in rows if "error" in r]
print("errors:", len(errs), errs[:2])
