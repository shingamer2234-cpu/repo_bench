"""Tests of the benchmark harness (owner: SA-6). The solver is a fake that nests bounding boxes in columns, so the
whole harness (subprocess isolation, timeout, re-grading, aggregates, ablation deltas, report) runs without the real
pipeline. The fake runs through `--solver` in a subprocess, exactly like the real pipeline would."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import pytest

from finals_core import benchmark as bm
from finals_core.schema import Limits, make_placement, read_json

FAKE = "finals_core.tests.test_benchmark:shelf_solver"


# ----------------------------------------------------------------------------------------------------------------
# fake solver (runs inside the harness subprocess)
# ----------------------------------------------------------------------------------------------------------------

def _shelf(instance, size, marker_id, x0):
    """One set of `size`: bounding boxes stacked in columns across W, 1 mm apart. Always valid, angle 0."""
    pls, x, y, colw = [], x0, 0.0, 0.0
    for piece in instance.pieces_of(size):
        for _ in range(piece.quantity):
            bx0, by0, bx1, by1 = piece.bbox
            w, h = bx1 - bx0, by1 - by0
            if y > 0 and y + h > instance.W:
                x, y, colw = x + colw + 1.0, 0.0, 0.0
            pls.append(make_placement(piece, 0, x - bx0, y - by0, marker_id=marker_id, set_id=1))
            y += h + 1.0
            colw = max(colw, w)
    return pls


def shelf_solver(instance, mode, limits, profile, seed, options):
    fake = options.get("fake")
    if fake == "sleep":
        time.sleep(float(options.get("sleep_s", 120)))
    if fake == "crash":
        raise RuntimeError("boom")
    if fake == "garbage":
        return {"markers": []}, {}
    if fake in ("infeasible", "unknown"):       # like the pipeline: no OUT.json, exit 2 / 3
        return None, {"status": fake.upper(), "status_reason": "piece taller than W", "plans": []}
    markers, placements, longest, plymax = [], [], 0.0, 0
    for mid, size in enumerate(instance.sizes(), start=1):
        D = instance.order[size]
        cap = D if fake == "ignore_limits" else (limits.max_plies or D)
        spreads, left = [], D
        while left > 0:
            spreads.append(min(cap, left))
            left -= spreads[-1]
        pls = _shelf(instance, size, mid, float(options.get("waste", 0.0)))
        if fake == "overlap" and mid == 1 and len(pls) > 1:
            pls[1] = make_placement(instance.piece(size, pls[1].piece_id), 0, pls[0].tx, pls[0].ty,
                                    marker_id=mid, set_id=1)
        markers.append({"marker_id": mid, "spreads": spreads})
        placements += [p.to_output() for p in pls]
        longest = max(longest, max(x for p in pls for x, _ in p.vertices))
        plymax = max(plymax, max(spreads))
    doc = {"markers": markers, "placements": placements}
    eff = {"max_plies": plymax, "max_sets": 1, "max_table_len": math.ceil(longest)}
    if fake == "lie_limits":
        eff["max_table_len"] = 1.0
    report = {"best_strategy": "fake_shelf",
              "plans": [{"s": "a", "valid": True}, {"s": "b", "valid": True}, {"s": "c", "valid": False}],
              "proposed_limits": eff, "effective_limits": eff,
              "timings": {"total_s": float(options.get("proc_s", 0.5)), "plan_s": 0.25, "slp_s": 0.125}}
    return doc, report


# ----------------------------------------------------------------------------------------------------------------
# small cases
# ----------------------------------------------------------------------------------------------------------------

def _rect(w, h):
    return [[0, 0], [w, 0], [w, h], [0, h]]


def _case(name, W, order, dims):
    pieces = []
    for size, k in dims.items():
        for j, (w, h) in enumerate(k, start=1):
            pieces.append({"id": f"R{j}", "size": size, "quantity": 1, "vertices": _rect(w, h)})
    return {"W": W, "order": order, "pieces": pieces}, name


CASES = [
    _case("caseA", 500, {"S": 60, "M": 30}, {"S": [(60, 80), (40, 40)], "M": [(64, 84), (44, 44)]}),
    _case("caseB", 400, {"S": 20, "M": 20, "L": 10}, {"S": [(50, 70), (30, 30)], "M": [(54, 74), (34, 34)],
                                                       "L": [(58, 78), (38, 38)]}),
    _case("caseC", 600, {"M": 40}, {"M": [(100, 100), (80, 60), (30, 30)]}),
]


@pytest.fixture(scope="module")
def case_paths(tmp_path_factory):
    d = tmp_path_factory.mktemp("cases")
    out = []
    for doc, name in CASES:
        p = d / f"{name}.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        out.append(p)
    return out


def sweep(paths, tmp, preset="base", modes=bm.MODES, tag="t", jobs=3, **kw):
    kw.setdefault("solver", FAKE)
    kw.setdefault("timeout_s", 120)
    return bm.run_sweep(paths, modes, profile="demo_fast", preset=preset, tag=tag, jobs=jobs,
                        out_path=tmp / f"bench_{tag}{'' if preset == 'base' else '__' + preset}.json",
                        workdir=tmp / f"work_{tag}_{preset}", settle_s=0.0, free_fn=lambda: 99.0, log=None, **kw)


@pytest.fixture(scope="module")
def base_result(case_paths, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("bench")
    res = sweep(case_paths, tmp, options={"proc_s": 2.0})
    return res, tmp


# ----------------------------------------------------------------------------------------------------------------
# harness
# ----------------------------------------------------------------------------------------------------------------

def test_sweep_3_cases_3_modes_all_valid(base_result, case_paths):
    res, tmp = base_result
    rows = res["rows"]
    assert len(rows) == 9 and {r["mode"] for r in rows} == set(bm.MODES)
    assert all(r["valid"] and r["strict_ok"] and r["official_ok"] for r in rows), [r["violations"] for r in rows]
    r = next(r for r in rows if r["case"] == "caseA" and r["mode"] == "one_way")
    # caseA: 2 markers (S, M); hand-computed fabric: S marker length x 60 plies + M marker length x 30 plies
    assert r["n_markers"] == 2 and r["n_spreads"] == 2
    assert r["best_strategy"] == "fake_shelf" and r["n_plans"] == 3 and r["processing_s"] == 2.0
    assert r["proposed_limits"]["max_plies"] == 60
    assert r["wall_s"] > 0 and r["fabric_m"] > 0 and 0 < r["eta_pct"] < 100
    order_area = 60 * (60 * 80 + 40 * 40) + 30 * (64 * 84 + 44 * 44)
    assert r["order_area_mm2"] == order_area
    assert r["eta_pct"] == pytest.approx(100 * order_area / (500 * r["fabric_m"] * 1000), rel=1e-4)
    # files: JSON (incremental, complete) + markdown table
    on_disk = read_json(tmp / "bench_t.json")
    assert on_disk["meta"]["complete"] is True and len(on_disk["rows"]) == 9
    assert (tmp / "bench_t.md").read_text(encoding="utf-8").count("caseA") >= 3


def test_aggregates_by_hand():
    def row(case, mode, order, fabric, valid=True, t=1.0):
        return {"case": case, "mode": mode, "valid": valid, "order_area_mm2": order, "fabric_area_mm2": fabric,
                "fabric_m": fabric / 1000.0, "eta_pct": 100.0 * order / fabric, "processing_s": t, "wall_s": t + 1,
                "timeout": False}

    rows = [row("a", "one_way", 100.0, 200.0, t=2.0), row("b", "one_way", 300.0, 400.0, t=3.0),
            row("c", "free_180", 50.0, 60.0, valid=False, t=5.0), row("d", "free_180", 90.0, 100.0, t=1.0)]
    agg = bm.aggregate(rows)
    ow = agg["by_mode"]["one_way"]
    assert ow["eta_all_pct"] == pytest.approx(100 * 400 / 600, abs=1e-3)       # sum order / sum W*F
    assert ow["mean_eta_pct"] == pytest.approx((50 + 75) / 2) and ow["min_eta_pct"] == pytest.approx(50)
    assert ow["min_eta_at"] == "a/one_way" and ow["total_processing_s"] == 5.0
    fr = agg["by_mode"]["free_180"]
    assert fr["n_invalid"] == 1 and fr["eta_all_pct"] == pytest.approx(90.0)  # the invalid row is excluded
    al = agg["overall"]
    assert al["eta_all_pct"] == pytest.approx(100 * (100 + 300 + 90) / (200 + 400 + 100), abs=1e-3)
    assert al["n"] == 4 and al["n_invalid"] == 1 and al["total_processing_s"] == 11.0 and al["max_processing_s"] == 5.0


def test_compare_deltas_by_hand():
    def res(preset, fabrics):
        rows = [{"case": c, "mode": "one_way", "valid": True, "order_area_mm2": 100.0, "fabric_area_mm2": f,
                 "fabric_m": f / 10.0, "eta_pct": 100 * 100.0 / f, "processing_s": 1.0, "timeout": False}
                for c, f in fabrics.items()]
        return {"meta": {"preset": preset}, "rows": rows}

    c = bm.compare(res("base", {"a": 125.0, "b": 200.0}), res("x", {"a": 250.0, "b": 200.0}))
    assert c["n_shared"] == 2 and c["eta_all_base_pct"] == pytest.approx(200 / 325 * 100, abs=1e-3)
    assert c["eta_all_other_pct"] == pytest.approx(200 / 450 * 100, abs=1e-3)
    assert c["d_eta_all_pp"] == pytest.approx(c["eta_all_other_pct"] - c["eta_all_base_pct"], abs=1e-3)
    assert c["d_fabric_m"] == pytest.approx(12.5) and c["rows"][0]["d_eta_pp"] == pytest.approx(-40.0)


def test_overlap_output_is_reported_invalid(case_paths, tmp_path):
    res = sweep(case_paths[:1], tmp_path, modes=["one_way"], options={"fake": "overlap"}, jobs=1)
    r = res["rows"][0]
    assert r["valid"] is False and r["strict_ok"] is False and r["n_violations"] >= 1
    assert any("overlap" in v for v in r["violations"]), r["violations"]
    assert res["aggregates"]["overall"]["n_invalid"] == 1 and res["aggregates"]["overall"]["eta_all_pct"] is None


def test_limits_lie_and_ignored_limits_are_invalid(case_paths, tmp_path):
    lie = sweep(case_paths[:1], tmp_path, tag="lie", modes=["free_180"], options={"fake": "lie_limits"}, jobs=1)
    assert lie["rows"][0]["valid"] is False and any("effective_limits" in v for v in lie["rows"][0]["violations"])
    ign = sweep(case_paths[:1], tmp_path, tag="ign", preset="stress", modes=["free_180"],
                options={"fake": "ignore_limits"}, jobs=1)
    assert ign["meta"]["limits"]["max_plies"] == 50
    assert ign["rows"][0]["valid"] is False and any("limit_plies" in v for v in ign["rows"][0]["violations"])
    ok = sweep(case_paths[:1], tmp_path, tag="stress", preset="stress", modes=["free_180"], jobs=1)
    assert ok["rows"][0]["valid"] and ok["rows"][0]["n_spreads"] == 3      # 60 plies of S split 50 + 10, M 30


def test_timeout_is_enforced_and_sweep_continues(case_paths, tmp_path):
    t0 = time.perf_counter()
    res = sweep(case_paths[:1], tmp_path, tag="to", modes=["one_way"], timeout_s=6, jobs=1,
                options={"fake": "sleep", "sleep_s": 120})
    assert time.perf_counter() - t0 < 60
    r = res["rows"][0]
    assert r["timeout"] is True and r["valid"] is False and r["violations"][0].startswith("timeout")
    assert res["aggregates"]["overall"]["n_timeout"] == 1


def test_crash_and_garbage_output_are_invalid(case_paths, tmp_path):
    crash = sweep(case_paths[:1], tmp_path, tag="crash", modes=["one_way"], options={"fake": "crash"}, jobs=1)
    assert crash["rows"][0]["valid"] is False and crash["rows"][0]["violations"][0].startswith("no_output")
    assert "boom" in crash["rows"][0]["violations"][0]
    bad = sweep(case_paths[:1], tmp_path, tag="garbage", modes=["one_way"], options={"fake": "garbage"}, jobs=1)
    assert bad["rows"][0]["valid"] is False and bad["rows"][0]["n_violations"] >= 1


def test_real_dataset_file_with_fake_solver(tmp_path):
    cases = bm.resolve_cases(["dev3-105-pcs"])
    res = sweep(cases, tmp_path, tag="dev3", modes=["free_180"], jobs=1)
    r = res["rows"][0]
    assert r["valid"] and r["case"] == "dev3-105-pcs" and r["W"] == 1500 and r["n_markers"] == 1


def test_resume_keeps_finished_rows(case_paths, tmp_path):
    sweep(case_paths[:1], tmp_path, tag="rs", modes=["one_way"], jobs=1)
    res = sweep(case_paths[:1], tmp_path, tag="rs", modes=["one_way", "free_180"], jobs=1, resume=True,
                options={"fake": "crash"})
    by = {r["mode"]: r for r in res["rows"]}
    assert by["one_way"]["valid"] is True and by["free_180"]["valid"] is False   # kept row not re-run


# ----------------------------------------------------------------------------------------------------------------
# command line, guard, presets
# ----------------------------------------------------------------------------------------------------------------

def test_build_command_contract():
    lim = Limits(50, 6, 8000.0)
    cmd = bm.build_command("in.json", "free_180", "deep", "o.json", "r.json", lim, 7, {"sep_mm": 0.005},
                           time_budget_s=30.0, python="PY")
    assert cmd[:3] == ["PY", "-m", "finals_core.pipeline"] and cmd[3] == "in.json"
    for flag, val in [("--mode", "free_180"), ("--profile", "deep"), ("--out", "o.json"), ("--report", "r.json"),
                      ("--max-plies", "50"), ("--max-sets", "6"), ("--max-table-len", "8000.0"), ("--seed", "7"),
                      ("--time-budget", "30.0")]:
        assert cmd[cmd.index(flag) + 1] == val
    assert json.loads(cmd[cmd.index("--options") + 1]) == {"sep_mm": 0.005}
    assert "--options" not in bm.build_command("i", "one_way", "demo_fast", "o", "r", Limits(), 0, {})
    assert bm.build_command("i", "one_way", "p", "o", "r", Limits(), 0, {}, solver="m:f")[1:5] == \
        ["-m", "finals_core.benchmark", "_run_solver", "--solver"]


def test_presets_cover_the_ablations():
    assert bm.PRESETS["sep005"]["options"] == {"sep_mm": 0.005}
    assert bm.PRESETS["bundle_balanced"]["options"] == {"bundle_split": "balanced"}
    assert bm.PRESETS["bundle_phase"]["options"] == {"bundle_split": "phase"}
    assert bm.PRESETS["single_size"]["options"] == {"single_size_only": True}
    assert bm.PRESETS["no_feedback"]["options"] == {"feedback": False}
    assert bm.PRESETS["no_slp"]["options"] == {"slp": False}
    assert bm.PRESETS["stress"]["limits"] == {"max_plies": 50, "max_sets": 6, "max_table_len": 8000.0}
    assert bm.PRESETS["bundle_balanced"]["modes"] == ["bundle_one_way"]


def test_guard_waits_for_ram_but_never_starves():
    free = {"v": 1.0}
    g = bm.Guard(4, min_free_gb=3.0, settle_s=0.0, poll_s=0.01, free_fn=lambda: free["v"])
    g.jobs = 4
    g.acquire()                                   # first job always starts, whatever the RAM
    assert g.running == 1
    import threading
    started = threading.Event()

    def second():
        g.acquire()
        started.set()

    t = threading.Thread(target=second, daemon=True)
    t.start()
    assert not started.wait(0.3) and g.waits > 0  # blocked: free RAM 1 GB < 3 GB
    free["v"] = 8.0
    assert started.wait(2.0) and g.running == 2 and g.max_running == 2
    g.release()
    g.release()
    assert g.running == 0


def test_guard_caps_jobs_at_running_limit():
    g = bm.Guard(2, min_free_gb=0.0, settle_s=0.0, poll_s=0.01, free_fn=lambda: 99.0)
    g.jobs = 2
    g.acquire()
    g.acquire()
    import threading
    third = threading.Event()
    threading.Thread(target=lambda: (g.acquire(), third.set()), daemon=True).start()
    assert not third.wait(0.3)
    g.release()
    assert third.wait(2.0)


# ----------------------------------------------------------------------------------------------------------------
# report
# ----------------------------------------------------------------------------------------------------------------

def test_report_generation_and_header_kept(base_result, case_paths, tmp_path):
    res, tmp = base_result
    sweep(case_paths, tmp, preset="sep005", options={"waste": 100.0, "proc_s": 3.0})          # longer markers: worse
    sweep(case_paths[:1], tmp, preset="stress", modes=["one_way"])
    md = tmp_path / "REPORT_BENCH.md"
    bm.write_report([str(tmp / "bench_t*.json")], md)
    text = md.read_text(encoding="utf-8")
    for needle in ["## Gate 1:", "Order efficiency per case", "eta_all per mode and overall", "Total processing time",
                   "Limit stress", "Ablations vs base", "Top bottlenecks", "Lowest-eta cases", "Longest runs",
                   "Markers wasting the most fabric", "sep005", "caseB", "9/9 runs valid", bm.HEADER_BEGIN, bm.GEN_BEGIN]:
        assert needle in text, needle
    cmp_sep = bm.compare(base_result[0], read_json(tmp / "bench_t__sep005.json"))
    assert cmp_sep["n_shared"] == 9 and cmp_sep["d_eta_all_pp"] < 0 and cmp_sep["d_fabric_m"] > 0
    assert f"{cmp_sep['d_eta_all_pp']:.2f}" in text
    # a hand edit of the header survives the next generation, the generated part is replaced
    md.write_text(text.replace("Hand-written part", "MY INTEGRATOR NOTE"), encoding="utf-8")
    bm.write_report([str(tmp / "bench_t.json")], md)
    again = md.read_text(encoding="utf-8")
    assert "MY INTEGRATOR NOTE" in again and "Ablations vs base" not in again and "Gate 1:" in again


def test_main_cli_end_to_end(case_paths, tmp_path):
    out = tmp_path / "bench_cli.json"
    rc = bm.main(["--profile", "demo_fast", "--cases", str(case_paths[2]), "--modes", "one_way", "--solver", FAKE,
                  "--timeout", "120", "--out", str(out), "--tag", "cli", "--no-report"])
    assert rc == 0
    d = read_json(out)
    assert d["meta"]["solver"] == FAKE and d["aggregates"]["overall"]["n_valid"] == 1


# ----------------------------------------------------------------------------------------------------------------
# round 2: pipeline status, V1 vs V2 compare
# ----------------------------------------------------------------------------------------------------------------

def test_status_ok_row_records_plans_and_timings(base_result):
    r = base_result[0]["rows"][0]
    assert r["status"] == "OK" and r["n_plans"] == 3 and r["n_valid_plans"] == 2
    assert r["timings"] == {"total_s": 2.0, "plan_s": 0.25, "slp_s": 0.125}
    assert base_result[0]["aggregates"]["overall"]["n_infeasible"] == 0


@pytest.mark.parametrize("fake,status,rc", [("infeasible", "INFEASIBLE", 2), ("unknown", "UNKNOWN", 3)])
def test_missing_out_with_exit_2_or_3_is_invalid_with_status(case_paths, tmp_path, fake, status, rc):
    res = sweep(case_paths[:1], tmp_path, tag=fake, modes=["one_way"], options={"fake": fake}, jobs=1)
    r = res["rows"][0]
    assert r["valid"] is False and r["returncode"] == rc and r["status"] == status and r["timeout"] is False
    assert r["violations"][0].startswith("no_output") and status in r["violations"][0]
    assert "piece taller than W" in r["violations"][0]
    agg = res["aggregates"]["overall"]
    assert agg["n_invalid"] == 1 and agg[{"INFEASIBLE": "n_infeasible", "UNKNOWN": "n_unknown"}[status]] == 1
    assert status in bm.rows_table(res["rows"])


def test_pipeline_status_rules():
    st = bm.pipeline_status
    assert st({"status": "INFEASIBLE"}, 2, False, False) == "INFEASIBLE"
    assert st({}, 2, False, False) == "INFEASIBLE" and st({}, 3, False, False) == "UNKNOWN"
    assert st({}, 0, False, True) == "OK" and st({}, 1, False, False) == "UNKNOWN"
    assert st({}, None, True, False) == "UNKNOWN"                       # timeout
    assert st({"status": "OK"}, 0, False, False) == "UNKNOWN"           # never OK for an invalid output
    assert st({"status": "weird"}, 0, False, True) == "OK"              # unknown word: fall back to the exit code


def test_crash_and_timeout_rows_are_unknown(case_paths, tmp_path):
    crash = sweep(case_paths[:1], tmp_path, tag="c2", modes=["one_way"], options={"fake": "crash"}, jobs=1)
    assert crash["rows"][0]["status"] == "UNKNOWN"
    to = sweep(case_paths[:1], tmp_path, tag="t2", modes=["one_way"], timeout_s=6, jobs=1,
               options={"fake": "sleep", "sleep_s": 120})
    assert to["rows"][0]["status"] == "UNKNOWN" and to["aggregates"]["overall"]["n_unknown"] == 1


def _syn(case, mode, fabric_m, valid=True, proc=1.0, status="OK", nv=None, n=None, tim=None):
    """Synthetic row, W = 1000 mm, order area 7e8 mm2 (fabric area = fabric_m * 1e6)."""
    r = {"case": case, "mode": mode, "valid": valid, "order_area_mm2": 7.0e8, "processing_s": proc, "timeout": False,
         "status": status, "violations": [] if valid else ["no_output: exit code 3, status UNKNOWN"]}
    if valid:
        r.update({"fabric_m": fabric_m, "fabric_area_mm2": fabric_m * 1e6, "eta_pct": 7.0e8 / (fabric_m * 1e6) * 100})
    if nv is not None:
        r.update({"n_valid_plans": nv, "n_plans": n})
    if tim is not None:
        r["timings"] = tim
    return r


def _syn_doc(rows, preset="base", git="abc"):
    return {"meta": {"tag": "t", "profile": "demo_fast", "preset": preset, "git_sha": git, "started": "x"},
            "rows": rows}


def test_compare_runs_exact_math():
    base = _syn_doc([
        _syn("9968", "one_way", 1000.0, proc=10, nv=5, n=5, tim={"plan_s": 1.0, "total_s": 10.0, "nest_initial_s": 4}),
        _syn("9968", "bundle_one_way", 900.0, proc=10),
        _syn("9968", "free_180", 880.0, proc=10),
        _syn("A", "one_way", 700.0, proc=20),
        _syn("A", "free_180", 650.0, proc=20),
        _syn("B", "one_way", 800.0, proc=5),
    ])
    new = _syn_doc([
        _syn("9968", "one_way", 990.0, proc=12, nv=8, n=9, tim={"plan_s": 2.0, "slp_s": 3.0, "total_s": 12.0}),   # W -10 m
        _syn("9968", "bundle_one_way", 900.005, proc=12),                                    # tie (5 mm)
        _syn("9968", "free_180", 880.011, proc=12),                                          # L by 11 mm
        _syn("A", "one_way", 0, valid=False, proc=30, status="UNKNOWN"),                      # L: new invalid
        _syn("A", "free_180", 660.0, proc=30),                                               # L +10 m, worst
        _syn("B", "one_way", 800.010, proc=5),                                               # tie at exactly 10 mm
    ], preset="x")
    c = bm.compare_runs(base, new)
    a = c["scopes"]["ALL"]
    assert (a["wins"], a["ties"], a["losses"]) == (1, 2, 3)
    assert a["n_base"] == 6 and a["n_new"] == 6 and a["invalid_base"] == 0 and a["invalid_new"] == 1
    assert a["n_shared"] == 5
    assert a["fabric_saved_m"] == pytest.approx(10.0 - 0.005 - 0.011 - 10.0 - 0.010, abs=1e-6)
    sh_b, sh_n = [1000, 900, 880, 650, 800], [990, 900.005, 880.011, 660, 800.010]
    assert a["eta_all_shared_base_pct"] == pytest.approx(5 * 7e8 / (sum(sh_b) * 1e6) * 100, abs=1e-4)
    assert a["d_eta_all_shared_pp"] == pytest.approx(5 * 7e8 / (sum(sh_n) * 1e6) * 100 -
                                                     5 * 7e8 / (sum(sh_b) * 1e6) * 100, abs=1e-4)
    assert a["eta_all_new_pct"] == pytest.approx(5 * 7e8 / ((990 + 900.005 + 880.011 + 660 + 800.010) * 1e6) * 100, abs=1e-4)
    assert a["proc_s_base"] == 75 and a["proc_s_new"] == 101
    ow = c["scopes"]["one_way"]
    assert (ow["wins"], ow["ties"], ow["losses"]) == (1, 1, 1) and ow["invalid_new"] == 1
    w = c["worst_regression"]
    assert (w["case"], w["mode"], w["d_fabric_m"]) == ("A", "free_180", 10.0)
    assert w["d_eta_pp"] == pytest.approx(7e8 / 660e6 * 100 - 7e8 / 650e6 * 100, abs=1e-3)
    by = {(p["case"], p["mode"]): p for p in c["pairs"]}
    assert by[("9968", "one_way")]["outcome"] == "W" and by[("9968", "bundle_one_way")]["outcome"] == "T"
    assert by[("B", "one_way")]["outcome"] == "T" and by[("A", "one_way")]["outcome"] == "L"
    assert by[("A", "one_way")]["d_fabric_m"] is None
    assert (by[("9968", "one_way")]["plans_valid_base"], by[("9968", "one_way")]["plans_valid_new"]) == (5, 8)
    assert c["invalid_new"] == [{"case": "A", "mode": "one_way", "status": "UNKNOWN", "timeout": False,
                                 "violation": "no_output: exit code 3, status UNKNOWN"}] and c["invalid_base"] == []
    ph = c["phases"]                      # tolerant: absent keys stay at 0 runs, extra keys are kept
    assert ph["plan_s"] == {"base_s": 1.0, "new_s": 2.0, "n_base": 1, "n_new": 1}
    assert ph["slp_s"]["n_base"] == 0 and ph["slp_s"]["new_s"] == 3.0 and ph["init_s"]["n_new"] == 0
    assert ph["nest_initial_s"]["base_s"] == 4 and ph["total_s"]["new_s"] == 12.0
    assert len(c["focus"]) == 3 and all(p["case"] == "9968" for p in c["focus"])
    md = bm.render_compare_markdown(c)
    for needle in ["## V1 vs V2", "Worst regression: `A` / free_180: +10.00 m", "W/T/L per case", "Valid plans per case",
                   "Time per phase", "LOWER than a stricter", "Focus cases", "Invalid runs", "5/5", "8/9"]:
        assert needle in md, needle


def test_outcome_tie_is_10_mm_inclusive():
    r = lambda f, v=True: {"valid": v, "fabric_m": f}                          # noqa: E731
    assert bm.outcome(r(100.0), r(100.010))[0] == "T" and bm.outcome(r(100.0), r(99.990))[0] == "T"
    assert bm.outcome(r(100.0), r(100.0101))[0] == "L" and bm.outcome(r(100.0), r(99.9899))[0] == "W"
    assert bm.outcome(r(100.0, False), r(90.0))[0] == "W" and bm.outcome(r(100.0), r(0, False))[0] == "L"
    assert bm.outcome(r(0, False), r(0, False)) == ("-", None)


def test_non_monotone_modes():
    rows = [_syn("a", "one_way", 100.0), _syn("a", "bundle_one_way", 101.0), _syn("a", "free_180", 99.0),
            _syn("b", "one_way", 100.0), _syn("b", "bundle_one_way", 99.0), _syn("b", "free_180", 99.5),
            _syn("c", "one_way", 100.0), _syn("c", "free_180", 90.0, valid=False)]
    got = {(x["case"], x["stricter"], x["freer"]): x for x in bm.non_monotone(rows)}
    assert set(got) == {("a", "one_way", "bundle_one_way"), ("b", "bundle_one_way", "free_180")}
    x = got[("a", "one_way", "bundle_one_way")]
    assert x["gap_fabric_m"] == 1.0 and x["gap_pp"] == pytest.approx(7e8 / 101e6 * 100 - 7e8 / 100e6 * 100, abs=1e-3)


V1_DIR = Path(r"D:\.Code\ITHack-wt-finals\finals_core\results")


@pytest.mark.skipif(not (V1_DIR / "bench_demo_fast.json").exists(), reason="V1 result files not on this machine")
def test_compare_cli_on_real_v1_files(tmp_path, capsys):
    out, md = tmp_path / "compare.json", tmp_path / "compare.md"
    rc = bm.main(["compare", "--base", str(V1_DIR / "bench_demo_fast.json"),
                  "--new", str(V1_DIR / "bench_demo_fast__stress.json"), "--out", str(out), "--md", str(md)])
    assert rc == 0
    c = read_json(out)
    a = c["scopes"]["ALL"]
    assert a["n_base"] == a["n_new"] == 33 and a["invalid_base"] == a["invalid_new"] == 0
    assert a["eta_all_base_pct"] == pytest.approx(80.6653, abs=1e-3)           # V1 demo_fast
    assert a["eta_all_new_pct"] == pytest.approx(81.4228, abs=1e-3)            # V1 stress as a stand-in
    assert a["wins"] + a["ties"] + a["losses"] == 33 and a["fabric_saved_m"] > 0
    assert c["worst_regression"] is not None and c["worst_regression"]["d_fabric_m"] > 0
    ph = c["phases"]                                                            # V1 keys come from the REPORT.json files
    assert ph["total_s"]["n_base"] == 33 and ph["init_s"]["n_base"] == 0 and ph["nest_initial_s"]["n_base"] == 33
    assert {p["case"] for p in c["focus"]} == {"9968", "228", "V3207-BLUE"}
    assert all(p["plans_valid_base"] == p["plans_base"] for p in c["pairs"])
    text = md.read_text(encoding="utf-8")
    assert text.startswith("## V1 vs V2") and "Focus cases" in text
    assert "V1 vs V2" in capsys.readouterr().out


def test_report_gets_the_v1_vs_v2_section(tmp_path):
    base, new = tmp_path / "b.json", tmp_path / "n.json"
    base.write_text(json.dumps(_syn_doc([_syn("228", "one_way", 100.0)])), encoding="utf-8")
    new.write_text(json.dumps(_syn_doc([_syn("228", "one_way", 90.0)], git="def")), encoding="utf-8")
    md = tmp_path / "REPORT_BENCH.md"
    bm.write_report([], md, compare_base=base, compare_new=new, label_base="V1", label_new="V2")
    text = md.read_text(encoding="utf-8")
    assert "## V1 vs V2" in text and "fabric saved m" in text and "+10.0" in text and "Worst regression: none" in text
    rc = bm.main(["report", "--inputs", str(tmp_path / "none*.json"), "--out", str(tmp_path / "R2.md"),
                  "--compare-base", str(base), "--compare-new", str(new), "--label-new", "V2b"])
    assert rc == 0 and "## V1 vs V2b" in (tmp_path / "R2.md").read_text(encoding="utf-8")
