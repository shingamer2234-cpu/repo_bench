"""Paired-seed test of spyrrow StripPackingConfig knobs on real dominant markers (scratch, round 3).

usage: knob_probe.py OUT.jsonl T SEEDS [PAR] [WORKERS]
  Every (marker, seed) is nested once per arm with the same seed, PAR nests side by side (threads), WORKERS spyrrow
  workers each (the pipeline polish regime is PAR=3, WORKERS=4). Results are appended to OUT.jsonl (one line per nest,
  strict-checked by nest_marker); a summary per arm (mean paired delta of efficiency vs arm "A0", wins) is printed.
"""
import json
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, r"D:\.Code\ITHack-wt-finals")
from finals_core.nesting import bundle_split  # noqa: E402
from finals_core.nesting.spyrrow_engine import NestRequest, nest_marker  # noqa: E402
from finals_core.schema import load_instance  # noqa: E402

MARKERS = [  # heaviest markers of the V2 runs (case, mode, ratio)
    ("54304", "free_180", {"S": 2, "M": 2, "L": 1, "XL": 1}),
    ("228", "one_way", {"S": 2, "M": 2, "L": 2, "XL": 1}),
    ("9968", "bundle_one_way", {"S": 1, "M": 1, "L": 1, "XL": 1}),
    ("IN51", "free_180", {"S": 2, "M": 2, "L": 1, "XL": 1}),
    ("V3207-BLUE", "bundle_one_way", {"S": 1, "M": 2, "L": 3, "XL": 2}),
    ("PPJ-QJM-002-100CT", "one_way", {"S": 2, "M": 3, "L": 1, "XL": 2}),
]
ARMS = {
    "A0": {},
    "A1": {"early_termination": False, "compression_failure_decay_ratio": 0.9},
    "A2": {"early_termination": False},
    "A3": {"early_termination": False, "iter_no_imprv_limit": 60, "strike_limit": 3},
    "A4": {"early_termination": False, "narrow_concavity_cutoff": (0.01, 0.01)},
    "A5": {"early_termination": False, "n_container_samples": 20, "n_focussed_samples": 40},
}

out_path, T, n_seeds = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
par = int(sys.argv[4]) if len(sys.argv) > 4 else 3
workers = int(sys.argv[5]) if len(sys.argv) > 5 else 4
insts = {c: load_instance(rf"D:\.Code\ITHack-wt-finals\finals_data\{c}.json") for c, _, _ in MARKERS}
lock = threading.Lock()
jobs = [(mi, arm, s) for s in range(n_seeds) for mi in range(len(MARKERS)) for arm in ARMS]


def run(job):
    mi, arm, s = job
    case, mode, ratio = MARKERS[mi]
    inst = insts[case]
    k = bundle_split.phase_variants(ratio, 1)[0] if mode == "bundle_one_way" else None
    t0 = time.perf_counter()
    row = {"case": case, "mode": mode, "ratio": ratio, "arm": arm, "seed": 100 + s, "T": T}
    try:
        res = nest_marker(inst, NestRequest(dict(ratio), mode, float(T), seed=100 + s, workers=workers, bundle_k=k,
                                            spyrrow_kwargs=dict(ARMS[arm]) or None))
        row.update(length=round(res.length, 2), eff=round(100.0 * res.efficiency, 3))
    except Exception as exc:  # noqa: BLE001
        row["error"] = f"{type(exc).__name__}: {exc}"
    row["wall"] = round(time.perf_counter() - t0, 2)
    with lock:
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    return row


t_all = time.perf_counter()
with ThreadPoolExecutor(max_workers=par) as ex:
    rows = list(ex.map(run, jobs))
base = {(r["case"], r["mode"], r["seed"]): r for r in rows if r["arm"] == "A0" and "eff" in r}
print(f"{len(rows)} nests in {time.perf_counter() - t_all:.0f} s; T={T} par={par} workers={workers}")
for arm in ARMS:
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
    if d:
        se = statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else 0.0
        print(f"{arm} {json.dumps(ARMS[arm])}: n={len(d)} mean_delta={statistics.mean(d):+.3f} pp (se {se:.3f}) "
              f"wins={wins}/{len(d)} wall={statistics.mean(walls):.2f}s")
for mi, (case, mode, ratio) in enumerate(MARKERS):
    line = []
    for arm in ARMS:
        e = [r["eff"] for r in rows if r["case"] == case and r["mode"] == mode and r["arm"] == arm and "eff" in r]
        line.append(f"{arm} {statistics.mean(e):.2f}" if e else f"{arm} -")
    print(f"  {case} {mode}: " + " | ".join(line))
