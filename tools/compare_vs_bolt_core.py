#!/usr/bin/env python3
"""Head-to-head benchmark comparison: BOLT-5 vs finals/bolt-core baseline.

Usage:
    python tools/compare_vs_bolt_core.py \\
        --new bench_bolt5_results.json \\
        --baseline finals_core/results/bench_max_gha_10x3x2.json \\
        --out-md summary.md
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
from typing import Any

MODES = ("one_way", "bundle_one_way", "free_180")
MODE_INDEX = {m: i for i, m in enumerate(MODES)}
DEFAULT_BASELINE = "finals_core/results/bench_max_gha_10x3x2.json"
DEFAULT_TIE_M = 0.01


def _load_records(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(raw, list):
        return [dict(r) for r in raw if isinstance(r, dict)]
    if isinstance(raw, dict):
        for key in ("records", "rows", "results"):
            if isinstance(raw.get(key), list):
                return [dict(r) for r in raw[key] if isinstance(r, dict)]
    raise ValueError(f"{path}: expected a JSON list of records (or object with records/rows/results)")


def _filter_records(
    records: list[dict[str, Any]],
    *,
    arm: str | None = None,
    seed: int | None = None,
    seeds: tuple[int, ...] | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in records:
        if arm is not None and "arm" in r and str(r.get("arm")) != arm:
            continue
        if seed is not None and int(r.get("seed", 0)) != seed:
            continue
        if seeds is not None and int(r.get("seed", 0)) not in seeds:
            continue
        out.append(r)
    return out


def _aggregate_by_key(records: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """Collapse records by (case, mode).

    For a single seed this is 1-to-1. For multiple seeds (e.g. baseline seeds 0 & 1),
    fabric_m and wall_s are averaged across seeds, and eta_pct is computed exactly as
    100 * mean(order_area) / (mean(fabric_m) * 1000 * mean(W)), which equals the
    official area-weighted efficiency across all seeds in the group.
    """
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        case = str(r.get("case", ""))
        mode = str(r.get("mode", ""))
        if not case or not mode:
            continue
        grouped[(case, mode)].append(r)

    out: dict[tuple[str, str], dict[str, Any]] = {}
    for (case, mode), rows in grouped.items():
        n = len(rows)
        order_area = sum(float(r.get("order_area", 0.0) or 0.0) for r in rows) / n
        W = sum(float(r.get("W", 1500.0) or 1500.0) for r in rows) / n
        fabric_m = sum(float(r.get("fabric_m", 0.0) or 0.0) for r in rows) / n
        wall_s = sum(float(r.get("wall_s", 0.0) or 0.0) for r in rows) / n
        valid = all(bool(r.get("valid", False)) for r in rows)
        official_ok = all(bool(r.get("official_ok", False)) for r in rows)
        if order_area > 0.0 and fabric_m > 0.0 and W > 0.0:
            eta_pct = 100.0 * order_area / (fabric_m * 1000.0 * W)
        else:
            eta_pct = sum(float(r.get("eta_pct", 0.0) or 0.0) for r in rows) / n

        plan_vals = [int(r["n_plans"]) for r in rows if r.get("n_plans") is not None]
        n_plans_min = min(plan_vals) if plan_vals else None
        cpus_vals = [int(r["cpus"]) for r in rows if r.get("cpus") is not None]
        violations: list[str] = []
        for r in rows:
            for v in (r.get("violations") or []):
                violations.append(str(v))

        out[(case, mode)] = {
            "case": case,
            "mode": mode,
            "n_seeds": n,
            "seeds": sorted({int(r.get("seed", 0)) for r in rows}),
            "order_area": order_area,
            "W": W,
            "fabric_m": fabric_m,
            "eta_pct": eta_pct,
            "wall_s": wall_s,
            "cpus": cpus_vals[0] if cpus_vals else None,
            "valid": valid,
            "official_ok": official_ok,
            "n_plans": n_plans_min,
            "violations": violations,
            "timings": rows[0].get("timings") if n == 1 else None,
            "best_strategy": rows[0].get("best_strategy") if n == 1 else None,
        }
    return out


def _weighted_eta(rows: list[dict[str, Any]]) -> float:
    tot_area = sum(float(r["order_area"]) for r in rows if r.get("fabric_m", 0.0) > 0.0)
    tot_fab_area = sum(
        float(r["fabric_m"]) * 1000.0 * float(r["W"])
        for r in rows
        if r.get("fabric_m", 0.0) > 0.0
    )
    if tot_fab_area <= 0.0:
        return 0.0
    return 100.0 * tot_area / tot_fab_area


def _wtl_outcome(new_row: dict[str, Any], base_row: dict[str, Any], tie_m: float) -> str:
    if not new_row.get("valid", False) or new_row.get("fabric_m", 0.0) <= 0.0:
        return "L"
    if not base_row.get("valid", False) or base_row.get("fabric_m", 0.0) <= 0.0:
        return "W"
    df = float(new_row["fabric_m"]) - float(base_row["fabric_m"])
    if abs(df) <= tie_m:
        return "T"
    return "W" if df < 0.0 else "L"


def _compute_mode_summary(
    new_map: dict[tuple[str, str], dict[str, Any]],
    base_map: dict[tuple[str, str], dict[str, Any]],
    mode: str | None,
    tie_m: float,
) -> dict[str, Any]:
    keys = sorted(
        k for k in (set(new_map) & set(base_map))
        if (mode is None or k[1] == mode)
    )
    new_rows = [new_map[k] for k in keys]
    base_rows = [base_map[k] for k in keys]
    n = len(keys)
    n_valid = sum(1 for r in new_rows if r["valid"])
    n_official = sum(1 for r in new_rows if r["official_ok"])
    plan_known = [r for r in new_rows if r["n_plans"] is not None]
    n_plans_ge3 = sum(1 for r in plan_known if r["n_plans"] >= 3) if plan_known else None

    # Weighted eta over matched rows with valid positive fabric; if any new row is invalid,
    # exclude invalid rows from new_eta only when fabric_m <= 0 so missing runs don't NaN out.
    base_eta = _weighted_eta(base_rows)
    new_eta = _weighted_eta(new_rows)
    d_eta = new_eta - base_eta

    base_fab = sum(float(r["fabric_m"]) for r in base_rows)
    new_fab = sum(float(r["fabric_m"]) for r in new_rows)
    saved_m = base_fab - new_fab

    wins = ties = losses = 0
    for k in keys:
        res = _wtl_outcome(new_map[k], base_map[k], tie_m)
        if res == "W":
            wins += 1
        elif res == "T":
            ties += 1
        else:
            losses += 1

    avg_wall = (sum(float(r["wall_s"]) for r in new_rows) / n) if n else 0.0
    return {
        "mode": mode or "ALL",
        "n": n,
        "valid": n_valid,
        "official_ok": n_official,
        "plans_ge3": n_plans_ge3,
        "plans_known": len(plan_known),
        "base_eta_pct": base_eta,
        "new_eta_pct": new_eta,
        "delta_eta_pp": d_eta,
        "base_fabric_m": base_fab,
        "new_fabric_m": new_fab,
        "saved_m": saved_m,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "avg_wall_s": avg_wall,
    }


def _find_mode_inversions(
    row_map: dict[tuple[str, str], dict[str, Any]],
    eps_pp: float = 1e-4,
) -> list[dict[str, Any]]:
    """Detect freer-mode inversions: bundle_one_way < one_way or free_180 < bundle_one_way or free_180 < one_way."""
    cases = sorted({c for c, _ in row_map})
    checks = [
        ("one_way", "bundle_one_way"),
        ("bundle_one_way", "free_180"),
        ("one_way", "free_180"),
    ]
    inversions: list[dict[str, Any]] = []
    for case in cases:
        for stricter, freer in checks:
            rs = row_map.get((case, stricter))
            rf = row_map.get((case, freer))
            if not rs or not rf:
                continue
            if not (rs.get("valid") and rf.get("valid")):
                continue
            if rf["eta_pct"] < rs["eta_pct"] - eps_pp:
                inversions.append({
                    "case": case,
                    "stricter": stricter,
                    "freer": freer,
                    "stricter_eta": rs["eta_pct"],
                    "freer_eta": rf["eta_pct"],
                    "delta_eta_pp": rf["eta_pct"] - rs["eta_pct"],
                    "extra_fabric_m": rf["fabric_m"] - rs["fabric_m"],
                })
    return inversions


def _fmt_signed(val: float, digits: int = 2, suffix: str = "") -> str:
    if math.isnan(val):
        return "N/A"
    sign = "+" if val >= 0 else ""
    return f"{sign}{val:.{digits}f}{suffix}"


def _render_summary_table(rows: list[dict[str, Any]], label_base: str, label_new: str) -> list[str]:
    lines = [
        f"| Mode | n | Valid | Official | Plans >= 3 | {label_base} η (%) | {label_new} η (%) | Δ η (pp) | {label_base} Fabric (m) | {label_new} Fabric (m) | Saved (m) | W / T / L |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    for s in rows:
        bold = "**" if s["mode"] == "ALL" else ""
        plans_str = (
            f"{s['plans_ge3']}/{s['plans_known']}" if s["plans_ge3"] is not None else "N/A"
        )
        lines.append(
            f"| {bold}{s['mode']}{bold} | {s['n']} | {s['valid']}/{s['n']} | {s['official_ok']}/{s['n']} | "
            f"{plans_str} | {bold}{s['base_eta_pct']:.4f}%{bold} | {bold}{s['new_eta_pct']:.4f}%{bold} | "
            f"{bold}{_fmt_signed(s['delta_eta_pp'], 4)}{bold} | {s['base_fabric_m']:.3f} | "
            f"{s['new_fabric_m']:.3f} | {bold}{_fmt_signed(s['saved_m'], 3)}{bold} | "
            f"{s['wins']} / {s['ties']} / {s['losses']} |"
        )
    return lines


def compare(
    new_records: list[dict[str, Any]],
    base_records: list[dict[str, Any]],
    *,
    baseline_arm: str = "theta0",
    label_new: str = "BOLT-5",
    label_base: str = "bolt-core",
    tie_m: float = DEFAULT_TIE_M,
) -> tuple[str, dict[str, Any]]:
    new_map = _aggregate_by_key(new_records)
    base_arm_rows = _filter_records(base_records, arm=baseline_arm)
    base_s0_map = _aggregate_by_key(_filter_records(base_arm_rows, seed=0))
    base_avg_map = _aggregate_by_key(_filter_records(base_arm_rows, seeds=(0, 1)))

    all_modes_seq = list(MODES) + [None]
    summary_s0 = [_compute_mode_summary(new_map, base_s0_map, m, tie_m) for m in all_modes_seq]
    summary_avg = [_compute_mode_summary(new_map, base_avg_map, m, tie_m) for m in all_modes_seq]

    inversions_new = _find_mode_inversions(new_map)
    inversions_s0 = _find_mode_inversions(base_s0_map)

    expected_keys = set(base_s0_map.keys())
    missing_keys = sorted(expected_keys - set(new_map.keys()), key=lambda k: (k[0], MODE_INDEX.get(k[1], 99)))
    extra_keys = sorted(set(new_map.keys()) - expected_keys, key=lambda k: (k[0], MODE_INDEX.get(k[1], 99)))

    new_all = list(new_map.values())
    total_pairs = len(new_all)
    valid_pairs = sum(1 for r in new_all if r["valid"])
    official_pairs = sum(1 for r in new_all if r["official_ok"])
    plan_known = [r for r in new_all if r["n_plans"] is not None]
    plans_ge3 = sum(1 for r in plan_known if r["n_plans"] >= 3) if plan_known else None
    seeds_seen = sorted({s for r in new_all for s in r["seeds"]})
    cpus_seen = sorted({r["cpus"] for r in new_all if r["cpus"] is not None})
    walls = [float(r["wall_s"]) for r in new_all if r.get("wall_s") is not None]
    wall_mean = sum(walls) / len(walls) if walls else 0.0
    wall_max = max(walls) if walls else 0.0

    md: list[str] = []
    md.append(f"# {label_new} vs {label_base} (`{baseline_arm}`, 240s / 4-vCPU)")
    md.append("")
    plans_hdr = f"{plans_ge3}/{len(plan_known)}" if plans_ge3 is not None else "N/A"
    md.append(
        f"- **Matched pairs:** {summary_s0[-1]['n']}/{len(expected_keys)} "
        f"(new records: {total_pairs}, seeds: {seeds_seen}, CPUs: {cpus_seen or ['N/A']})"
    )
    md.append(
        f"- **Validity:** strict `{valid_pairs}/{total_pairs}`, official 0.01mm `{official_pairs}/{total_pairs}`, "
        f"plans >= 3: `{plans_hdr}`"
    )
    md.append(
        f"- **Wall time:** mean `{wall_mean:.1f}s`, max `{wall_max:.1f}s` | "
        f"**Tie threshold:** `|dF| <= {tie_m:.2f} m`"
    )
    all_s0 = summary_s0[-1]
    all_avg = summary_avg[-1]
    md.append(
        f"- **Headline vs `{baseline_arm}` avg(seed 0,1):** "
        f"`{all_avg['new_eta_pct']:.4f}%` vs `{all_avg['base_eta_pct']:.4f}%` "
        f"(**{_fmt_signed(all_avg['delta_eta_pp'], 4, ' pp')}**, "
        f"**{_fmt_signed(all_avg['saved_m'], 3, ' m')}** fabric saved, "
        f"W/T/L = `{all_avg['wins']}/{all_avg['ties']}/{all_avg['losses']}`)"
    )
    md.append(
        f"- **Headline vs `{baseline_arm}` seed 0 exact:** "
        f"`{all_s0['new_eta_pct']:.4f}%` vs `{all_s0['base_eta_pct']:.4f}%` "
        f"(**{_fmt_signed(all_s0['delta_eta_pp'], 4, ' pp')}**, "
        f"**{_fmt_signed(all_s0['saved_m'], 3, ' m')}** fabric saved, "
        f"W/T/L = `{all_s0['wins']}/{all_s0['ties']}/{all_s0['losses']}`)"
    )

    if missing_keys:
        miss_str = ", ".join(f"`{c}:{m}`" for c, m in missing_keys)
        md.append(f"- **WARNING — Missing baseline pairs ({len(missing_keys)}):** {miss_str}")
    if extra_keys:
        ext_str = ", ".join(f"`{c}:{m}`" for c, m in extra_keys)
        md.append(f"- **Note — Extra pairs not in baseline ({len(extra_keys)}):** {ext_str}")

    md.append("")
    md.append(f"## 1. Summary vs `{label_base}` (`{baseline_arm}`, avg of seeds 0 & 1)")
    md.append("")
    md.extend(_render_summary_table(summary_avg, f"{label_base} avg", label_new))

    md.append("")
    md.append(f"## 2. Summary vs `{label_base}` (`{baseline_arm}`, seed 0 exact match)")
    md.append("")
    md.extend(_render_summary_table(summary_s0, f"{label_base} s0", label_new))

    md.append("")
    md.append("## 3. Freer-Mode Monotonicity Check (`one_way <= bundle_one_way <= free_180`)")
    md.append("")
    if not inversions_new:
        md.append(
            f"No freer-mode inversions detected in `{label_new}` "
            f"(baseline `{baseline_arm}` seed 0 had {len(inversions_s0)})."
        )
    else:
        md.append(
            f"**WARNING: {len(inversions_new)} freer-mode inversion(s) detected in `{label_new}`** "
            f"(baseline `{baseline_arm}` seed 0 had {len(inversions_s0)}):"
        )
        md.append("")
        md.append("| Case | Stricter Mode | Stricter η (%) | Freer Mode | Freer η (%) | Δ η (pp) | Extra Fabric (m) |")
        md.append("| :--- | :--- | ---: | :--- | ---: | ---: | ---: |")
        for inv in inversions_new:
            md.append(
                f"| `{inv['case']}` | `{inv['stricter']}` | {inv['stricter_eta']:.4f}% | "
                f"`{inv['freer']}` | {inv['freer_eta']:.4f}% | {_fmt_signed(inv['delta_eta_pp'], 4)} | "
                f"{_fmt_signed(inv['extra_fabric_m'], 3)} |"
            )

    # Per-case weighted summary across all 3 modes
    cases = sorted(
        {c for c, _ in (set(new_map) | set(base_s0_map))},
    )
    md.append("")
    md.append("## 4. Per-Case Summary (weighted across matched modes)")
    md.append("")
    md.append(
        f"| Case | Modes | Valid | {label_base} s0 η% | {label_base} avg η% | {label_new} η% | "
        f"Δη vs s0 | Δη vs avg | Saved vs s0 (m) | Saved vs avg (m) |"
    )
    md.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    per_case_summary: list[dict[str, Any]] = []
    for case in cases:
        ckeys = [k for k in sorted(set(new_map) & set(base_s0_map)) if k[0] == case]
        if not ckeys:
            continue
        nr = [new_map[k] for k in ckeys]
        bs0 = [base_s0_map[k] for k in ckeys]
        bavg = [base_avg_map[k] for k in ckeys if k in base_avg_map]
        ne = _weighted_eta(nr)
        b0e = _weighted_eta(bs0)
        bae = _weighted_eta(bavg)
        nf = sum(r["fabric_m"] for r in nr)
        b0f = sum(r["fabric_m"] for r in bs0)
        baf = sum(r["fabric_m"] for r in bavg)
        nv = sum(1 for r in nr if r["valid"])
        per_case_summary.append({
            "case": case, "n_modes": len(ckeys), "valid": nv,
            "base_s0_eta": b0e, "base_avg_eta": bae, "new_eta": ne,
            "delta_eta_s0": ne - b0e, "delta_eta_avg": ne - bae,
            "saved_s0_m": b0f - nf, "saved_avg_m": baf - nf,
        })
        md.append(
            f"| `{case}` | {len(ckeys)} | {nv}/{len(ckeys)} | {b0e:.4f}% | {bae:.4f}% | {ne:.4f}% | "
            f"{_fmt_signed(ne - b0e, 4)} | {_fmt_signed(ne - bae, 4)} | "
            f"{_fmt_signed(b0f - nf, 3)} | {_fmt_signed(baf - nf, 3)} |"
        )

    # Full Per-Case x Mode Delta Table
    md.append("")
    md.append("## 5. Per-Case × Mode Delta Table")
    md.append("")
    md.append(
        f"| Case | Mode | Valid | Plans | Wall (s) | {label_base} s0 η% | {label_base} avg η% | "
        f"{label_new} η% | Δη vs s0 | Δη vs avg | ΔF vs s0 (m) | ΔF vs avg (m) | W/T/L (s0/avg) |"
    )
    md.append("| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |")

    all_keys = sorted(
        set(new_map) | set(base_s0_map),
        key=lambda k: (k[0], MODE_INDEX.get(k[1], 99)),
    )
    per_pair_rows: list[dict[str, Any]] = []
    for case, mode in all_keys:
        nr = new_map.get((case, mode))
        b0 = base_s0_map.get((case, mode))
        ba = base_avg_map.get((case, mode))
        if nr is None:
            b0_str = f"{b0['eta_pct']:.4f}%" if b0 else "N/A"
            ba_str = f"{ba['eta_pct']:.4f}%" if ba else "N/A"
            md.append(
                f"| `{case}` | `{mode}` | MISS | - | - | {b0_str} | {ba_str} | - | - | - | - | - | L/L |"
            )
            continue
        v_str = "OK" if (nr["valid"] and nr["official_ok"]) else ("OFF" if nr["official_ok"] else "FAIL")
        p_str = str(nr["n_plans"]) if nr["n_plans"] is not None else "-"
        w_str = f"{nr['wall_s']:.1f}"
        b0_eta = f"{b0['eta_pct']:.4f}%" if b0 else "N/A"
        ba_eta = f"{ba['eta_pct']:.4f}%" if ba else "N/A"
        d_eta_s0 = _fmt_signed(nr["eta_pct"] - b0["eta_pct"], 4) if b0 else "N/A"
        d_eta_avg = _fmt_signed(nr["eta_pct"] - ba["eta_pct"], 4) if ba else "N/A"
        df_s0 = _fmt_signed(nr["fabric_m"] - b0["fabric_m"], 3) if b0 else "N/A"
        df_avg = _fmt_signed(nr["fabric_m"] - ba["fabric_m"], 3) if ba else "N/A"
        res_s0 = _wtl_outcome(nr, b0, tie_m) if b0 else "-"
        res_avg = _wtl_outcome(nr, ba, tie_m) if ba else "-"
        per_pair_rows.append({
            "case": case, "mode": mode, "valid": nr["valid"], "official_ok": nr["official_ok"],
            "n_plans": nr["n_plans"], "wall_s": nr["wall_s"],
            "new_eta_pct": nr["eta_pct"], "new_fabric_m": nr["fabric_m"],
            "base_s0_eta_pct": b0["eta_pct"] if b0 else None,
            "base_avg_eta_pct": ba["eta_pct"] if ba else None,
            "delta_fabric_s0_m": (nr["fabric_m"] - b0["fabric_m"]) if b0 else None,
            "delta_fabric_avg_m": (nr["fabric_m"] - ba["fabric_m"]) if ba else None,
            "outcome_s0": res_s0, "outcome_avg": res_avg,
        })
        md.append(
            f"| `{case}` | `{mode}` | {v_str} | {p_str} | {w_str} | {b0_eta} | {ba_eta} | "
            f"{nr['eta_pct']:.4f}% | {d_eta_s0} | {d_eta_avg} | {df_s0} | {df_avg} | {res_s0}/{res_avg} |"
        )

    # Timing breakdown if available
    timing_keys: dict[str, list[float]] = defaultdict(list)
    for r in new_all:
        if isinstance(r.get("timings"), dict):
            for tk, tv in r["timings"].items():
                if isinstance(tv, (int, float)) and not isinstance(tv, bool):
                    timing_keys[str(tk)].append(float(tv))
    if timing_keys:
        md.append("")
        md.append("## 6. Timing Breakdown")
        md.append("")
        md.append("| Phase | Count | Mean (s) | Max (s) |")
        md.append("| :--- | ---: | ---: | ---: |")
        for tk in sorted(timing_keys):
            vals = timing_keys[tk]
            md.append(f"| `{tk}` | {len(vals)} | {sum(vals) / len(vals):.2f} | {max(vals):.2f} |")

    # Violations / warnings section
    bad_rows = [
        r for r in sorted(new_all, key=lambda x: (x["case"], MODE_INDEX.get(x["mode"], 99)))
        if (not r["valid"]) or (not r["official_ok"]) or r["violations"] or (r["n_plans"] is not None and r["n_plans"] < 3)
    ]
    if bad_rows:
        md.append("")
        md.append("## Violations & Compliance Warnings")
        md.append("")
        for r in bad_rows:
            reasons = []
            if not r["valid"]:
                reasons.append("strict=FAIL")
            if not r["official_ok"]:
                reasons.append("official=FAIL")
            if r["n_plans"] is not None and r["n_plans"] < 3:
                reasons.append(f"n_plans={r['n_plans']}<3")
            v_txt = "; ".join(r["violations"][:5]) if r["violations"] else ""
            detail = f" — {v_txt}" if v_txt else ""
            md.append(f"- `{r['case']}` / `{r['mode']}` ({', '.join(reasons)}){detail}")

    md_text = "\n".join(md) + "\n"
    payload = {
        "label_new": label_new,
        "label_base": label_base,
        "baseline_arm": baseline_arm,
        "tie_m": tie_m,
        "summary_vs_avg": summary_avg,
        "summary_vs_seed0": summary_s0,
        "inversions_new": inversions_new,
        "inversions_base_seed0": inversions_s0,
        "missing_keys": [f"{c}:{m}" for c, m in missing_keys],
        "extra_keys": [f"{c}:{m}" for c, m in extra_keys],
        "per_case": per_case_summary,
        "per_pair": per_pair_rows,
    }
    return md_text, payload


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compare BOLT-5 benchmark results against finals/bolt-core baseline.")
    ap.add_argument("--new", required=True, help="Path to merged BOLT-5 results JSON")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE, help="Path to baseline bench_max_gha_10x3x2.json")
    ap.add_argument("--out-md", default=None, help="Output Markdown summary path")
    ap.add_argument("--out-json", default=None, help="Optional output structured comparison JSON path")
    ap.add_argument("--baseline-arm", default="theta0", help="Baseline arm filter (default: theta0)")
    ap.add_argument("--new-arm", default=None, help="Optional arm filter for --new (useful for baseline self-tests)")
    ap.add_argument("--new-seed", type=int, default=None, help="Optional seed filter for --new")
    ap.add_argument("--label-new", default="BOLT-5", help="Display label for new solver")
    ap.add_argument("--label-base", default="bolt-core", help="Display label for baseline solver")
    ap.add_argument("--tie-m", type=float, default=DEFAULT_TIE_M, help="Fabric tie tolerance in metres (default: 0.01)")
    args = ap.parse_args(argv)

    new_records = _load_records(Path(args.new))
    if args.new_arm is not None or args.new_seed is not None:
        new_records = _filter_records(new_records, arm=args.new_arm, seed=args.new_seed)
    base_records = _load_records(Path(args.baseline))

    md_text, payload = compare(
        new_records,
        base_records,
        baseline_arm=args.baseline_arm,
        label_new=args.label_new,
        label_base=args.label_base,
        tie_m=args.tie_m,
    )

    if args.out_md:
        out_md = Path(args.out_md)
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(md_text, encoding="utf-8")
    if args.out_json:
        out_json = Path(args.out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Ensure UTF-8 printing even on Windows consoles
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print(md_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
