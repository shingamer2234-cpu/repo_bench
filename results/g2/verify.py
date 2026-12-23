"""Validate the two published MULTI17 DEV comparisons with the standard library."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
DIGEST = json.loads((BASE / "hashes.json").read_bytes())


def read(name):
    with (BASE / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(stage, reference, totals):
    for file, key in [("experiments/g2/G2.py", "G2.py"),
                      ("experiments/g2/world2.py", "pkg/solver/parity_i1/world2.py"),
                      ("checker/checker.py", "pkg/checker/checker.py")]:
        assert hashlib.sha256((ROOT / file).read_bytes()).hexdigest() == DIGEST[stage][key]
    runs = read(stage + "_runs.csv")
    assert len({r["owner"] for r in runs}) == 6
    pairs = defaultdict(dict)
    families = {}
    for r in read(stage + "_pairs.csv"):
        key = r["case_id"], int(r["seed"])
        v = r["variant"]
        assert v in totals and v not in pairs[key]
        assert families.setdefault(key[0], r["family"]) == r["family"]
        assert r["valid"] == "True" and 0 < float(r["wall_s"]) <= 120
        if r["min_gap_lb_mm"]:
            assert float(r["min_gap_lb_mm"]) >= 1.0001
        assert 0 <= float(r["WA"]) <= 9e6 and int(r["n"]) >= 0
        pairs[key][v] = r
    assert len(families) == 880 and len(set(families.values())) == 492
    assert set(pairs) == set(product(families, (42, 43, 44)))
    jobs = Counter()
    for p in pairs.values():
        assert p.keys() == totals.keys()
        assert len({(r["run_id"], r["batch"]) for r in p.values()}) == 1
        assert len({r["run_order"] for r in p.values()}) == len(p)
        jobs[p[reference]["run_id"], p[reference]["batch"]] += 1
    expected = {r["run"]: int(r["jobs"]) for r in runs}
    if stage == "cg3":
        # q474 was replaced after an upload failure. Count only the five replacement pairs.
        assert jobs.get(("50248141473", "q474")) == 5
        expected["50230609005"] -= 1
    assert {j for _, j in jobs} == {f"q{i:03d}" for i in range(480)}
    assert Counter(run for run, _ in jobs) == expected
    table = {r["variant"]: r for r in read(stage + "_summary.csv")
             if r["scope"] == "all" and r["vs"] == reference}
    for v, total in totals.items():
        rows = [p[v] for p in pairs.values()]
        d = [int(p[v]["n"]) - int(p[reference]["n"]) for p in pairs.values()]
        summary = table[v]
        assert sum(int(r["n"]) for r in rows) == total == int(summary["kits"])
        assert sum(d) == int(summary["delta"])
        assert [sum(x > 0 for x in d), d.count(0), sum(x < 0 for x in d)] == [
            int(summary[k]) for k in ("win", "tie", "loss")]
        cov = 100 * (1 - sum(float(r["WA"]) for r in rows) / (9e6 * len(rows)))
        assert math.isclose(cov, float(summary["coverage"]), abs_tol=0.00006)
        print(f"{stage} {v}: {len(rows)} valid, {total} sets, coverage {cov:.4f}%")
    return set(pairs)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    first = verify("cg3", "F4", {"F4": 199704, "G2": 199776})
    second = verify("abc2", "G2", {"G2": 199766, "A": 199779, "B": 199769, "C": 199795})
    assert first == second
    print("Both comparisons verified.")
