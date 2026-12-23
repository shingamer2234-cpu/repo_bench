"""Recompute published totals from saved rows. Does not read benchmark inputs."""
import csv
import json
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(s) for s in (HERE / "full5010/rows.jsonl").read_text(encoding="utf8").splitlines()]
    assert len(rows) == len({r["case_id"] for r in rows}) == 5010
    assert all(r["seed"] == 42 and r["budget"] == 120 and len(r["cpus"]) == 3 for r in rows)
    assert sum(r["valid"] for r in rows) == 5009
    assert sum(r["n"] for r in rows) == 108533
    assert abs(mean(r["utilization"] for r in rows) * 100 - 72.45043) < 0.00001
    btc = [r for r in rows if r["part"] == "BTC1000"]
    other = [r for r in rows if r["part"] != "BTC1000"]
    assert len(btc) == 1000 and sum(r["n"] for r in btc) == 19217
    assert len(other) == 4010 and sum(r["n"] for r in other) == 89316
    assert all(r["checker_valid"] and r["margin_ok"] and r["wall_s"] <= 120 for r in rows if r["valid"])
    invalid = [r for r in rows if not r["valid"]]
    assert len(invalid) == 1 and invalid[0]["case_id"] == "set_000125"
    assert invalid[0]["n"] == 0 and invalid[0]["raw_n"] == 23 and invalid[0]["timeout"]
    with (HERE / "full5010/historical_G2.csv").open(encoding="utf-8-sig") as f:
        pairs = list(csv.DictReader(f))
    assert len(pairs) == len({r["case_id"] for r in pairs}) == 4010
    assert sum(int(r["G2"]) for r in pairs) == 85286
    assert sum(int(r["HYBRID"]) for r in pairs) == 89316
    assert [sum(int(r["delta"]) * sign > 0 for r in pairs) for sign in [1, -1]] == [1554, 204]
    assert sum(int(r["delta"]) == 0 for r in pairs) == 2252
    by_id = {r["case_id"]: r for r in other}
    assert all(int(r["HYBRID"]) == by_id[r["case_id"]]["n"] for r in pairs)
    with (HERE / "adaptive_partial/summary.csv").open(encoding="utf-8-sig") as f:
        partial = next(csv.DictReader(f))
    assert (int(partial["ids"]), int(partial["pairs"]), int(partial["delta"])) == (83, 249, -3)
    print("PASS full5010, BTC1000, extra4010, G2 pairs, timeout and partial-run summary")


if __name__ == "__main__":
    main()
