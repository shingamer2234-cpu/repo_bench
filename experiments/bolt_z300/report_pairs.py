"""Aggregate paired benchmark results, check invariants, and run family-bootstrap 95% CI."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import random
from typing import Any

CHECKER_SHA256 = "532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def compute_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    if n == 0:
        return {"pairs": 0}
    dns = [r["dn"] for r in rows]
    dps = [r["dp"] for r in rows]
    v1_u = [100.0 * r["v1"]["u"] for r in rows]
    tr_u = [100.0 * r["trial"]["u"] for r in rows]
    gaps = [
        r["trial"]["min_gap_lb_mm"]
        for r in rows
        if r["trial"].get("min_gap_lb_mm") is not None
    ]
    return {
        "pairs": n,
        "wins": sum(d > 0 for d in dns),
        "ties": sum(d == 0 for d in dns),
        "losses": sum(d < 0 for d in dns),
        "heavy_losses_ge2": sum(d <= -2 for d in dns),
        "delta_kits": int(sum(dns)),
        "mean_v1_cov_pct": round(sum(v1_u) / n, 4),
        "mean_trial_cov_pct": round(sum(tr_u) / n, 4),
        "delta_coverage_pp": round(sum(dps) / n, 4),
        "saved_mm2": round(sum(r["saved_mm2"] for r in rows), 2),
        "best_gain_kits": max(dns),
        "worst_loss_kits": min(dns),
        "invalid": {
            "v1": sum(not r["v1"]["valid"] for r in rows),
            "trial": sum(not r["trial"]["valid"] for r in rows),
        },
        "timeouts": {
            "v1": sum(bool(r["v1"]["timeout"]) for r in rows),
            "trial": sum(bool(r["trial"]["timeout"]) for r in rows),
        },
        "mean_wall_s": {
            "v1": round(sum(r["v1"]["wall"] for r in rows) / n, 2),
            "trial": round(sum(r["trial"]["wall"] for r in rows) / n, 2),
        },
        "max_wall_s": {
            "v1": round(max(r["v1"]["wall"] for r in rows), 2),
            "trial": round(max(r["trial"]["wall"] for r in rows), 2),
        },
        "trial_min_gap_lb_mm": round(min(gaps), 6) if gaps else None,
    }


def family_bootstrap_ci(
    rows: list[dict[str, Any]], *, iters: int = 10000, seed: int = 20261222
) -> dict[str, Any]:
    """10,000-iteration cluster bootstrap over distinct case families."""
    by_fam: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_fam[r["spec"]["family"]].append(r)
    fams = sorted(by_fam.keys())
    k = len(fams)
    if k < 2:
        return {"families": k, "iters": 0}

    fam_dp = [sum(r["dp"] for r in by_fam[f]) / len(by_fam[f]) for f in fams]
    fam_dn = [sum(r["dn"] for r in by_fam[f]) / len(by_fam[f]) for f in fams]

    rng = random.Random(seed)
    boot_dp = []
    boot_dn = []
    for _ in range(iters):
        idxs = [rng.randrange(k) for _ in range(k)]
        boot_dp.append(sum(fam_dp[i] for i in idxs) / k)
        boot_dn.append(sum(fam_dn[i] for i in idxs) / k)

    boot_dp.sort()
    boot_dn.sort()
    lo_idx = int(0.025 * iters)
    hi_idx = int(0.975 * iters) - 1
    p_gt0 = sum(x > 0 for x in boot_dp) / iters
    return {
        "families": k,
        "iters": iters,
        "delta_coverage_pp_ci95": [round(boot_dp[lo_idx], 4), round(boot_dp[hi_idx], 4)],
        "mean_delta_kits_per_case_ci95": [round(boot_dn[lo_idx], 4), round(boot_dn[hi_idx], 4)],
        "p_positive": round(p_gt0, 5),
    }


def parse_trial_diagnostics(batch_dir: Path) -> dict[str, Any]:
    ev_file = batch_dir / "trial" / "events.jsonl"
    if not ev_file.is_file():
        return {}
    events = []
    for ln in ev_file.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                events.append(json.loads(ln))
            except ValueError:
                pass
    inc_events = [e for e in events if e.get("event") == "incumbent"]
    done_ev = next((e for e in reversed(events) if e.get("event") == "done"), {})
    dp_evals = [e for e in events if e.get("event") == "dp_eval"]
    p4_ev = [e for e in events if str(e.get("event", "")).startswith("phase4_")]
    p3_sq = [e for e in events if e.get("event") == "phase3_seam_squeeze"]
    last_dp = dp_evals[-1] if dp_evals else {}
    return {
        "final_source": inc_events[-1].get("source") if inc_events else "none",
        "t_final_n": inc_events[-1].get("t") if inc_events else None,
        "n_incumbents": len(inc_events),
        "last_next_len": done_ev.get("best_next_len") or last_dp.get("next_len"),
        "last_next_excess": last_dp.get("next_excess"),
        "p3_seam_runs": len(p3_sq),
        "p4_runs": len(p4_ev),
        "p4_out_len": done_ev.get("best_next_len") or (p4_ev[-1].get("out_len") if p4_ev else None),
        "done_reason": done_ev.get("reason"),
    }


def parse_v1_diagnostics(batch_dir: Path) -> dict[str, Any]:
    ev_file = batch_dir / "v1" / "events.jsonl"
    if not ev_file.is_file():
        return {}
    lines = [ln for ln in ev_file.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    if not lines:
        return {}
    try:
        ev = json.loads(lines[-1])
        det = ev.get("details") or {}
        return {
            "v1_winner": det.get("winner"),
            "v1_u_n": det.get("u_n"),
            "v1_tile_n": det.get("tile_n"),
            "v1_u_cpu": det.get("u_cpu"),
        }
    except ValueError:
        return {}


def aggregate_run(plan_path: Path, batches_dir: Path, *, allow_partial: bool = False) -> dict[str, Any]:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan_sha = sha256_file(plan_path)
    index = {j["job"]: j for j in plan["jobs"]}
    require(len(index) == len(plan["jobs"]) and bool(index), "Invalid plan")

    pair_files = sorted(batches_dir.glob("*/pair.json"))
    rows = []
    for pf in pair_files:
        r = json.loads(pf.read_text(encoding="utf-8"))
        job = r["job"]
        spec = index.pop(job, None)
        require(spec is not None and spec == r["spec"], f"Unexpected/duplicate job: {job}")
        require(r["budget"] == plan["budget"] and r["checker"] == CHECKER_SHA256, f"Header mismatch: {job}")
        require(r["plan_sha"] == plan_sha, f"Plan SHA mismatch: {job}")
        for m in spec["order"]:
            z = r[m]
            require(
                type(z["valid"]) is bool
                and type(z["n"]) is int
                and z["n"] >= 0
                and math.isfinite(z["wall"])
                and z["wall"] >= 0
                and 0.0 <= z["u"] <= 1.0,
                f"Bad row for {job}/{m}",
            )
            require(
                (z["valid"] and z["wall"] <= plan["budget"] and z["rc"] == 0 and not z["timeout"])
                or (not z["valid"] and z["n"] == 0 and z["u"] == 0.0),
                f"Inconsistent status for {job}/{m}",
            )
            expected_u = z["n"] * spec["features"]["kit_area_mm2"] / 9000000.0
            require(abs(expected_u - z["u"]) < 1e-6, f"Wrong utilization for {job}/{m}")

        bdir = pf.parent
        row = dict(r)
        row["dn"] = int(r["trial"]["n"] - r["v1"]["n"])
        row["dp"] = round(100.0 * (r["trial"]["u"] - r["v1"]["u"]), 6)
        row["saved_mm2"] = round(9000000.0 * (r["trial"]["u"] - r["v1"]["u"]), 3)
        row["trial_diag"] = parse_trial_diagnostics(bdir)
        row["v1_diag"] = parse_v1_diagnostics(bdir)
        rows.append(row)

    if not allow_partial:
        require(not index, f"Missing pairs: {sorted(index)}")
    # Verify all collected batches belong to the exact same frozen manifest_sha256 (from done.json or pair.json).
    manifest_shas = set()
    for pf in pair_files:
        done_f = pf.parent / "done.json"
        if done_f.is_file():
            d = json.loads(done_f.read_text(encoding="utf-8"))
            if d.get("manifest_sha256"):
                manifest_shas.add(d["manifest_sha256"])
    if manifest_shas:
        require(len(manifest_shas) == 1, f"Mixed manifest_sha256 across batches: {manifest_shas}")
    # Within each repo/shard, freeze (payload_hashes.json) must also be unique.
    by_repo = defaultdict(set)
    for r in rows:
        by_repo[r.get("repo")].add(r["freeze"])
    for repo, fset in by_repo.items():
        require(len(fset) <= 1, f"Mixed payload freeze within shard {repo}: {fset}")

    seeds = sorted({r["spec"]["seed"] for r in rows})
    groups = sorted({r["spec"]["group"] for r in rows})
    src_counts = Counter(r["trial_diag"].get("final_source", "unknown") for r in rows)

    return {
        "stage": plan["stage"],
        "budget": plan["budget"],
        "plan_sha256": plan_sha,
        "freeze_sha256": rows[0]["freeze"] if rows else None,
        "missing_jobs": sorted(index),
        "total": compute_metrics(rows),
        "bootstrap": family_bootstrap_ci(rows),
        "by_seed": {str(s): compute_metrics([r for r in rows if r["spec"]["seed"] == s]) for s in seeds},
        "by_group": {str(g): compute_metrics([r for r in rows if r["spec"]["group"] == g]) for g in groups},
        "trial_final_sources": dict(src_counts.most_common()),
        "pairs": sorted(rows, key=lambda r: (r["dn"], r["dp"], r["job"])),
    }


def print_table(rep: dict[str, Any]) -> None:
    tot = rep["total"]
    boot = rep["bootstrap"]
    print(
        f"=== {rep['stage']} (budget={rep['budget']}s, pairs={tot['pairs']}) ===\n"
        f"W/T/L = {tot['wins']}/{tot['ties']}/{tot['losses']} (heavy losses >=2: {tot['heavy_losses_ge2']})\n"
        f"delta_kits = {tot['delta_kits']:+d} | "
        f"V1={tot['mean_v1_cov_pct']:.4f}% -> Trial={tot['mean_trial_cov_pct']:.4f}% "
        f"(delta={tot['delta_coverage_pp']:+.4f} pp)\n"
        f"saved_mm2 = {tot['saved_mm2']:+,.1f} | best={tot['best_gain_kits']:+d}, worst={tot['worst_loss_kits']:+d}\n"
        f"invalid={tot['invalid']} | timeouts={tot['timeouts']} | "
        f"wall_mean={tot['mean_wall_s']} | wall_max={tot['max_wall_s']} | gap_lb={tot['trial_min_gap_lb_mm']}"
    )
    if boot.get("iters"):
        print(
            f"Bootstrap ({boot['families']} fams, {boot['iters']} iters): "
            f"delta_cov 95% CI = {boot['delta_coverage_pp_ci95']} pp, "
            f"delta_kits/case 95% CI = {boot['mean_delta_kits_per_case_ci95']}, "
            f"P(>0) = {boot['p_positive']}"
        )
    print("\nBy group:")
    for g, m in rep["by_group"].items():
        print(
            f"  G{g}: W/T/L={m['wins']}/{m['ties']}/{m['losses']} "
            f"dn={m['delta_kits']:+d} dp={m['delta_coverage_pp']:+.4f}pp "
            f"(V1={m['mean_v1_cov_pct']:.2f}% -> Tr={m['mean_trial_cov_pct']:.2f}%)"
        )
    print("\nPer-pair details (sorted worst -> best):")
    print(f"{'Job':<16} {'G':>1} {'Pcs':>3} {'UB':>2} {'V1':>3} {'Tr':>3} {'dN':>3} {'dP(pp)':>8} {'V1w':>5} {'TrW':>5} {'V1win':<8} {'TrSrc':<18} {'NxtEx':>7} {'P4Len':>7}")
    for r in rep["pairs"]:
        f = r["spec"]["features"]
        vd = r["v1_diag"]
        td = r["trial_diag"]
        ex = td.get("last_next_excess")
        ex_s = f"{ex*100:+.2f}%" if ex is not None else "-"
        p4 = td.get("p4_out_len")
        p4_s = f"{p4:.1f}" if p4 is not None else "-"
        print(
            f"{r['job']:<16} {r['spec']['group']:>1} {f['pieces_per_kit']:>3} {f['area_upper_bound']:>2} "
            f"{r['v1']['n']:>3} {r['trial']['n']:>3} {r['dn']:>+3} {r['dp']:>+8.3f} "
            f"{r['v1']['wall']:>5.1f} {r['trial']['wall']:>5.1f} "
            f"{str(vd.get('v1_winner', '-')):<8} {str(td.get('final_source', '-')):<18} {ex_s:>7} {p4_s:>7}"
        )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("batches_dir", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--allow-partial", action="store_true")
    args = ap.parse_args()

    rep = aggregate_run(args.plan, args.batches_dir, allow_partial=args.allow_partial)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(rep, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print_table(rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
