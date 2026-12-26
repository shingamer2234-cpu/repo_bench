"""How should 12 logical cores be split between parallel nests of one marker? (scratch)

usage: conc_probe.py CASE MODE RATIO_JSON T N_PARALLEL WORKERS_EACH [seed0]
  runs N_PARALLEL cold nests of T s side by side (threads, seeds seed0 + 17 i), WORKERS_EACH spyrrow workers each.
"""
import json
import sys
import threading
import time

sys.path.insert(0, r"D:\.Code\ITHack-wt-finals")
import spyrrow as sp  # noqa: E402
from finals_core.nesting.spyrrow_engine import Y_SAFETY_MM, build_specs  # noqa: E402
from finals_core.nesting import bundle_split  # noqa: E402
from finals_core.schema import load_instance  # noqa: E402

case, mode, ratio = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
T, n_par, wk = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
seed0 = int(sys.argv[7]) if len(sys.argv) > 7 else 0
inst = load_instance(rf"D:\.Code\ITHack-wt-finals\finals_data\{case}.json")
k = bundle_split.phase_variants(ratio, 1)[0] if mode == "bundle_one_way" else None
specs = build_specs(inst, ratio, mode, None, k)
area = inst.ratio_area(ratio)
res = [None] * n_par


def one(i):
    items = [sp.Item(s.item_id, [tuple(v) for v in inst.piece(s.size, s.piece_id).vertices], s.demand,
                     [float(a) for a in s.angles]) for s in specs]
    pi = sp.StripPackingInstance("probe", float(inst.W) - 2.0 * Y_SAFETY_MM, items)
    cfg = sp.StripPackingConfig(min_items_separation=0.02, total_computation_time=T, num_workers=wk,
                                seed=seed0 + 17 * i)
    t0 = time.perf_counter()
    sol = pi.solve(cfg)
    res[i] = (round(time.perf_counter() - t0, 2), round(sol.width, 1), round(100.0 * area / (sol.width * inst.W), 2))


t0 = time.perf_counter()
ths = [threading.Thread(target=one, args=(i,)) for i in range(n_par)]
for t in ths:
    t.start()
for t in ths:
    t.join()
wall = time.perf_counter() - t0
effs = [r[2] for r in res]
print(json.dumps({"case": case, "mode": mode, "T": T, "n_par": n_par, "workers": wk, "wall": round(wall, 2),
                  "best_eff": max(effs), "mean_eff": round(sum(effs) / len(effs), 2), "runs": res}))
