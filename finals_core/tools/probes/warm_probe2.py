"""Warm start straight through spyrrow: solve T1 s, then solve(initial_solution=previous) T2 s (scratch).

usage: warm_probe2.py CASE MODE RATIO_JSON T1 T2 [seed] [workers] [chain]
  chain = number of warm continuations of T2 s each (default 1). Prints the strip width after every stage and a cold
  nest of T1 + chain * T2 s with the same seed for comparison.
"""
import json
import sys
import time

sys.path.insert(0, r"D:\.Code\ITHack-wt-finals")
import spyrrow as sp  # noqa: E402
from finals_core.nesting.spyrrow_engine import Y_SAFETY_MM, build_specs  # noqa: E402
from finals_core.nesting import bundle_split  # noqa: E402
from finals_core.schema import load_instance  # noqa: E402

case, mode, ratio = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
t1, t2 = int(sys.argv[4]), int(sys.argv[5])
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0
workers = int(sys.argv[7]) if len(sys.argv) > 7 else 4
chain = int(sys.argv[8]) if len(sys.argv) > 8 else 1
inst = load_instance(rf"D:\.Code\ITHack-wt-finals\finals_data\{case}.json")
k = bundle_split.phase_variants(ratio, 1)[0] if mode == "bundle_one_way" else None
specs = build_specs(inst, ratio, mode, None, k)
area = inst.ratio_area(ratio)


def mk():
    items = [sp.Item(s.item_id, [tuple(v) for v in inst.piece(s.size, s.piece_id).vertices], s.demand,
                     [float(a) for a in s.angles]) for s in specs]
    return sp.StripPackingInstance("probe", float(inst.W) - 2.0 * Y_SAFETY_MM, items)


def cfg(t, s):
    return sp.StripPackingConfig(min_items_separation=0.02, total_computation_time=t, num_workers=workers, seed=s)


def eff(sol):
    return round(100.0 * area / (sol.width * inst.W), 2)


out = {"case": case, "mode": mode, "ratio": ratio, "t1": t1, "t2": t2, "chain": chain, "workers": workers}
pi = mk()
t0 = time.perf_counter()
sol = pi.solve(cfg(t1, seed))
out["stages"] = [(round(time.perf_counter() - t0, 2), round(sol.width, 1), eff(sol))]
for i in range(chain):
    pi2 = mk()                          # a fresh instance object with the same items
    t0 = time.perf_counter()
    try:
        sol = pi2.solve(cfg(t2, seed + 1 + i), None, sol)
        out["stages"].append((round(time.perf_counter() - t0, 2), round(sol.width, 1), eff(sol)))
    except Exception as exc:  # noqa: BLE001
        out["warm_error"] = f"{type(exc).__name__}: {exc}"
        break
t0 = time.perf_counter()
cold = mk().solve(cfg(t1 + chain * t2, seed))
out["cold"] = (round(time.perf_counter() - t0, 2), round(cold.width, 1), eff(cold))
print(json.dumps(out))
