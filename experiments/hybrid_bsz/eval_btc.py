"""Stratified BTC-1000 & NestBench evaluator implementing Section 6 of the 300s R&D README.

Suites:
  - `dev130`:     50 BTC (n <= 15) + 50 BTC (n > 15) + 30 NestBench (3 x 10 families)
  - `holdout100`: 100 BTC cases strictly DISJOINT from `dev130`, stratified across BTC-1000
  - `dev50`:      50 stratified BTC cases (fast smoke/ablation)
  - `dev100`:     100 stratified BTC cases
  - `btc1000`:    all 1,000 BTC cases

Subcommands:
  - `splits`: Inspect or export all deterministic suites and verify zero Dev/Holdout overlap.
  - `run`:    Execute a suite (with `--shard i/N`, `--resume`, `--paired-ab` alternating AB/BA
              order vs `120s` profile on the exact same machine & budget).
  - `report`: Compute paired stats against `guard1000` / `full5100` (or paired AB/BA baseline)
              with 95% bootstrap CI, group breakdown (`BTC n<=15`, `BTC n>15`, `NestBench-30`),
              6-bucket piece breakdown, Phase 2 stage attribution, and automated Mục 6 Gate.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
BTC_DIR = REPO_ROOT / "bench" / "data" / "btc"
DEV_DIR = REPO_ROOT / "bench" / "data" / "dev"
VAL_DIR = REPO_ROOT / "bench" / "data" / "val"
GUARD1000_ROWS = REPO_ROOT / "results" / "hybrid" / "guard1000" / "rows.jsonl"
V1_300S_ROWS = REPO_ROOT / "docs" / "research" / "bolt300" / "data" / "rows.jsonl"
FULL5100_ROWS = REPO_ROOT / "results" / "hybrid" / "full5100" / "rows.jsonl"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PIECES_BUCKETS = [
    ("0-250", 0, 250),
    ("251-350", 251, 350),
    ("351-450", 351, 450),
    ("451-550", 451, 550),
    ("551-700", 551, 700),
    ("701+", 701, 10**9),
]


def _kit_stats(path: Path) -> tuple[float, float, int, float, int]:
    d = json.loads(path.read_text(encoding="utf-8-sig"))
    L, W = float(d["L"]), float(d["W"])
    npk = sum(int(x["quantity"]) for x in d["pieces"])
    ka = sum(
        int(x["quantity"]) * (math.pi * float(x["radius"]) ** 2 if "radius" in x else Polygon(x["vertices"]).area)
        for x in d["pieces"]
    )
    ub = math.floor(L * W / ka) if ka > 0 else 0
    return L, W, npk, ka, ub


def load_guard1000_index(baseline_ref: str = "v1_300s") -> dict[str, dict[str, Any]]:
    """Load BTC-1000 metadata anchored to true `v1_300s` (83.6138%) or `guard1000` (83.0177%)."""
    rows_120 = {
        str(r["case_id"]): r
        for r in (
            json.loads(line)
            for line in GUARD1000_ROWS.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    rows_300 = {}
    if V1_300S_ROWS.is_file():
        rows_300 = {
            str(r["case_id"]): r
            for r in (
                json.loads(line)
                for line in V1_300S_ROWS.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
        }
    use_300 = (baseline_ref == "v1_300s") and (len(rows_300) == len(rows_120))
    primary_rows = rows_300 if use_300 else rows_120

    index: dict[str, dict[str, Any]] = {}
    for cid, r in primary_rows.items():
        p = BTC_DIR / f"{cid}.json"
        L, W, npk, ka, ub = _kit_stats(p)
        n = int(r["n"])
        util = 100.0 * n * ka / (L * W)
        dk = 100.0 * ka / (L * W)
        r120 = rows_120[cid]
        n120 = int(r120["n"])
        util120 = 100.0 * n120 * ka / (L * W)
        index[cid] = {
            "case_id": cid,
            "path": p,
            "domain": "BTC",
            "group": "BTC_n<=15" if n <= 15 else "BTC_n>15",
            "family": "BTC",
            "baseline_ref": "v1_300s" if use_300 else "guard1000",
            "base_n": n,
            "base_util": util,
            "base120_n": n120,
            "base120_util": util120,
            "dk": dk,
            "ub": ub,
            "npk": npk,
            "pieces_n1": (n + 1) * npk,
            "base_winner": (r.get("details") or {}).get("winner", "?"),
            "base_gap": r.get("min_gap_lb_mm"),
        }
    return index


def load_nestbench_control_index() -> dict[str, dict[str, Any]]:
    """Load non-BTC NestBench cases present in `bench/data/dev` & `val` + `full5100` baselines."""
    nb_paths: dict[str, Path] = {}
    for folder in (DEV_DIR, VAL_DIR):
        if folder.is_dir():
            for p in folder.glob("*.json"):
                if not p.stem.startswith("set_"):
                    nb_paths[p.stem] = p

    rows_5100: dict[str, dict[str, Any]] = {}
    if FULL5100_ROWS.is_file():
        for line in FULL5100_ROWS.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            cid = str(r["case_id"])
            if cid in nb_paths:
                rows_5100[cid] = r

    index: dict[str, dict[str, Any]] = {}
    for cid, p in sorted(nb_paths.items()):
        r = rows_5100.get(cid)
        if r is None:
            continue
        L, W, npk, ka, ub = _kit_stats(p)
        n = int(r["n"])
        util = 100.0 * n * ka / (L * W)
        dk = 100.0 * ka / (L * W)
        index[cid] = {
            "case_id": cid,
            "path": p,
            "domain": "NestBench",
            "group": "NestBench",
            "family": str(r.get("group", "NestBench")),
            "base_n": n,
            "base_util": util,
            "dk": dk,
            "ub": ub,
            "npk": npk,
            "pieces_n1": (n + 1) * npk,
            "base_winner": (r.get("details") or {}).get("winner", "?"),
            "base_gap": r.get("min_gap_lb_mm"),
        }
    return index


def load_full_index(baseline_ref: str = "v1_300s") -> dict[str, dict[str, Any]]:
    idx = load_guard1000_index(baseline_ref=baseline_ref)
    idx.update(load_nestbench_control_index())
    return idx


def _bucket_name(pieces_n1: int) -> str:
    for name, lo, hi in PIECES_BUCKETS:
        if lo <= pieces_n1 <= hi:
            return name
    return "701+"


def _pick_evenly(items: list[dict[str, Any]], q: int, *, offset_half: float = 0.5) -> list[str]:
    if q <= 0 or not items:
        return []
    ordered = sorted(items, key=lambda m: (m["base_util"], m["case_id"]))
    picked: list[str] = []
    used: set[int] = set()
    for i in range(q):
        idx = min(len(ordered) - 1, max(0, int(round((i + offset_half) * len(ordered) / q - 0.5))))
        while idx in used and idx + 1 < len(ordered):
            idx += 1
        while idx in used and idx - 1 >= 0:
            idx -= 1
        used.add(idx)
        picked.append(ordered[idx]["case_id"])
    return picked


def _stratified_btc_pick(btc_items: list[dict[str, Any]], target_n: int) -> list[str]:
    by_bucket: dict[str, list[dict[str, Any]]] = {name: [] for name, _, _ in PIECES_BUCKETS}
    for meta in btc_items:
        by_bucket[_bucket_name(meta["pieces_n1"])].append(meta)

    total = len(btc_items)
    quotas: dict[str, int] = {}
    remainders: list[tuple[float, str]] = []
    for name, _, _ in PIECES_BUCKETS:
        exact = target_n * len(by_bucket[name]) / max(1, total)
        q = int(math.floor(exact))
        quotas[name] = q
        remainders.append((exact - q, name))
    remainders.sort(reverse=True)
    for _, name in remainders[: target_n - sum(quotas.values())]:
        quotas[name] += 1

    picked: list[str] = []
    for name, _, _ in PIECES_BUCKETS:
        picked.extend(_pick_evenly(by_bucket[name], quotas[name]))
    return sorted(picked)


def build_stratified_split(index: dict[str, dict[str, Any]], suite: str) -> list[str]:
    """Deterministic stratified splits for 'dev130', 'holdout100', 'dev50', 'dev100', 'btc1000'."""
    btc_items = [m for m in index.values() if m["domain"] == "BTC"]
    nb_items = [m for m in index.values() if m["domain"] == "NestBench"]

    if suite == "btc1000":
        return sorted(m["case_id"] for m in btc_items)
    if suite == "dev50":
        return _stratified_btc_pick(btc_items, 50)
    if suite == "dev100":
        return _stratified_btc_pick(btc_items, 100)

    # README Section 6: Dev-130 = 50 BTC (n<=15) + 50 BTC (n>15) + 30 NestBench (3 per family)
    low_n = [m for m in btc_items if m["base_n"] <= 15]
    high_n = [m for m in btc_items if m["base_n"] > 15]
    dev_btc_low = _pick_evenly(low_n, 50, offset_half=0.5)
    dev_btc_high = _pick_evenly(high_n, 50, offset_half=0.5)

    # 30 NestBench control cases: 3 evenly spaced cases from each of the 10 families
    by_fam: dict[str, list[dict[str, Any]]] = {}
    for m in nb_items:
        by_fam.setdefault(m["family"], []).append(m)
    dev_nb: list[str] = []
    for fam in sorted(by_fam):
        dev_nb.extend(_pick_evenly(by_fam[fam], min(3, len(by_fam[fam]))))
    dev130_cids = sorted(dev_btc_low + dev_btc_high) + sorted(dev_nb[:30])

    if suite == "dev130":
        return dev130_cids

    if suite == "holdout100":
        # Strictly disjoint from Dev-130's 100 BTC cases, stratified to mirror BTC-1000
        dev_btc_set = set(dev_btc_low + dev_btc_high)
        remaining_btc = [m for m in btc_items if m["case_id"] not in dev_btc_set]
        return _stratified_btc_pick(remaining_btc, 100)

    raise ValueError(f"Unknown suite {suite!r}; expected 'dev130', 'holdout100', 'dev50', 'dev100', or 'btc1000'")


def slice_shard(cids: list[str], shard_spec: str | None) -> list[str]:
    if not shard_spec:
        return cids
    parts = shard_spec.split("/")
    if len(parts) != 2:
        raise ValueError(f"Invalid --shard {shard_spec!r}; expected 'i/N' (1-indexed, e.g. 1/10)")
    idx, total = int(parts[0]), int(parts[1])
    if not (1 <= idx <= total):
        raise ValueError(f"Shard index {idx} out of range 1..{total}")
    return [cid for k, cid in enumerate(cids) if (k % total) == (idx - 1)]


def bootstrap_mean_ci(diffs: np.ndarray, n_resamples: int = 2000, seed: int = 2026) -> tuple[float, float]:
    if diffs.size == 0:
        return (0.0, 0.0)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, diffs.size, size=(n_resamples, diffs.size))
    means = diffs[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def generate_report(
    row_files: list[Path],
    index: dict[str, dict[str, Any]],
    *,
    compare_files: list[Path] | None = None,
    budget_s: float = 300.0,
) -> tuple[dict[str, Any], str]:
    """Compute paired summary + automated Section 6 Acceptance Gate Markdown report."""
    rows_by_cid: dict[str, dict[str, Any]] = {}
    for rf in row_files:
        for line in rf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            rows_by_cid[str(r["case_id"])] = r

    cmp_by_cid: dict[str, dict[str, Any]] = {}
    if compare_files:
        for cf in compare_files:
            for line in cf.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                cmp_by_cid[str(r["case_id"])] = r

    cids = sorted(cid for cid in rows_by_cid if cid in index)
    if not cids:
        raise ValueError("No matching case_ids found in provided rows.jsonl files")

    paired = []
    for cid in cids:
        r = rows_by_cid[cid]
        b = index[cid]
        # Prefer paired AB/BA baseline embedded in row or explicit --compare-to, else guard1000/full5100
        if cid in cmp_by_cid:
            base_n = int(cmp_by_cid[cid]["n"])
            base_util = float(cmp_by_cid[cid]["utilization_pct"])
        elif "paired_base_n" in r and "paired_base_util_pct" in r:
            base_n = int(r["paired_base_n"])
            base_util = float(r["paired_base_util_pct"])
        else:
            base_n = b["base_n"]
            base_util = b["base_util"]

        new_n = int(r["n"]) if r.get("valid") else 0
        new_util = float(r.get("utilization_pct", 0.0)) if r.get("valid") else 0.0
        elapsed = float(r.get("elapsed_s", 0.0))
        paired.append(
            {
                "case_id": cid,
                "domain": b["domain"],
                "group": b["group"],
                "valid": bool(r.get("valid")),
                "margin_ok": bool(r.get("margin_ok")),
                "timeout": elapsed > float(budget_s) + 0.5,
                "base_n": base_n,
                "new_n": new_n,
                "delta_n": new_n - base_n,
                "base_util": base_util,
                "new_util": new_util,
                "delta_util": new_util - base_util,
                "pieces_n1": b["pieces_n1"],
                "bucket": _bucket_name(b["pieces_n1"]),
                "winner": str(r.get("winner", "?")),
                "phase2_gain": int(r.get("phase2_gain", 0)),
                "elapsed_s": elapsed,
                "min_gap": r.get("min_gap_lb_mm"),
            }
        )

    du = np.array([p["delta_util"] for p in paired], dtype=float)
    ci_lo, ci_hi = bootstrap_mean_ci(du)
    valid_cnt = sum(p["valid"] for p in paired)
    margin_cnt = sum(p["margin_ok"] for p in paired)
    timeout_cnt = sum(p["timeout"] for p in paired)
    sum_base_n = sum(p["base_n"] for p in paired)
    sum_new_n = sum(p["new_n"] for p in paired)
    mean_base_u = float(np.mean([p["base_util"] for p in paired]))
    mean_new_u = float(np.mean([p["new_util"] for p in paired]))
    wins = sum(p["delta_n"] > 0 for p in paired)
    ties = sum(p["delta_n"] == 0 for p in paired)
    losses = sum(p["delta_n"] < 0 for p in paired)
    plus2 = sum(p["delta_n"] >= 2 for p in paired)
    p2_gains = sum(max(0, p["phase2_gain"]) for p in paired)
    gaps = [float(p["min_gap"]) for p in paired if p["min_gap"] is not None]

    # Section 6 group breakdown: BTC_n<=15, BTC_n>15, NestBench
    group_rows = []
    for grp in ("BTC_n<=15", "BTC_n>15", "NestBench"):
        sub = [p for p in paired if p["group"] == grp]
        if not sub:
            continue
        g_du = np.array([p["delta_util"] for p in sub], dtype=float)
        g_lo, g_hi = bootstrap_mean_ci(g_du)
        group_rows.append(
            {
                "group": grp,
                "cases": len(sub),
                "base_util": round(float(np.mean([p["base_util"] for p in sub])), 4),
                "new_util": round(float(np.mean([p["new_util"] for p in sub])), 4),
                "delta_util": round(float(np.mean(g_du)), 4),
                "ci95": [round(g_lo, 4), round(g_hi, 4)],
                "delta_n": sum(p["delta_n"] for p in sub),
                "wins": sum(p["delta_n"] > 0 for p in sub),
                "losses": sum(p["delta_n"] < 0 for p in sub),
            }
        )

    bucket_rows = []
    for name, _, _ in PIECES_BUCKETS:
        sub = [p for p in paired if p["domain"] == "BTC" and p["bucket"] == name]
        if not sub:
            continue
        bucket_rows.append(
            {
                "bucket": name,
                "cases": len(sub),
                "base_util": round(float(np.mean([p["base_util"] for p in sub])), 4),
                "new_util": round(float(np.mean([p["new_util"] for p in sub])), 4),
                "delta_util": round(float(np.mean([p["delta_util"] for p in sub])), 4),
                "delta_n": sum(p["delta_n"] for p in sub),
                "wins": sum(p["delta_n"] > 0 for p in sub),
                "losses": sum(p["delta_n"] < 0 for p in sub),
            }
        )

    # Automated Section 6 Acceptance Gate
    gate_1_valid_and_budget = (valid_cnt == len(paired)) and (margin_cnt == len(paired)) and (timeout_cnt == 0)
    gate_2_positive_ci95 = ci_lo > 0.0
    gate_3_no_group_regression = all(g["delta_util"] >= -0.15 for g in group_rows)
    gate_pass = bool(gate_1_valid_and_budget and gate_2_positive_ci95 and gate_3_no_group_regression)

    winner_counts = dict(Counter(p["winner"] for p in paired).most_common())
    summary = {
        "cases": len(paired),
        "valid": valid_cnt,
        "margin_ok": margin_cnt,
        "timeouts": timeout_cnt,
        "sum_base_n": sum_base_n,
        "sum_new_n": sum_new_n,
        "delta_n": sum_new_n - sum_base_n,
        "mean_base_util_pct": round(mean_base_u, 4),
        "mean_new_util_pct": round(mean_new_u, 4),
        "delta_util_pct": round(mean_new_u - mean_base_u, 4),
        "delta_util_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "plus2_or_more": plus2,
        "phase2_total_kit_gains": p2_gains,
        "max_elapsed_s": round(max(p["elapsed_s"] for p in paired), 2),
        "min_gap_mm": round(min(gaps), 5) if gaps else None,
        "p50_gap_mm": round(float(np.median(gaps)), 5) if gaps else None,
        "winners": winner_counts,
        "groups": group_rows,
        "buckets": bucket_rows,
        "acceptance_gate": {
            "pass": gate_pass,
            "gate_1_valid_margin_no_timeout": gate_1_valid_and_budget,
            "gate_2_positive_ci95": gate_2_positive_ci95,
            "gate_3_no_group_regression": gate_3_no_group_regression,
        },
        "top_regressions": sorted([p for p in paired if p["delta_n"] < 0], key=lambda x: x["delta_util"])[:10],
    }

    gate_badge = "PASS" if gate_pass else "FAIL"
    lines = [
        f"# Hybrid-BSZ 300s Evaluation Report ({len(paired)} cases) — Gate: **{gate_badge}**",
        "",
        "| Metric | Baseline | New Run | Delta |",
        "| :--- | ---: | ---: | ---: |",
        f"| Valid & margin >= 1.0001 mm | {len(paired)}/{len(paired)} | {valid_cnt}/{len(paired)} (margin {margin_cnt}, timeouts {timeout_cnt}) | - |",
        f"| Total kits (`sum n`) | {sum_base_n:,} | {sum_new_n:,} | {sum_new_n - sum_base_n:+,} |",
        f"| Mean utilization (%) | {mean_base_u:.4f}% | **{mean_new_u:.4f}%** | **{mean_new_u - mean_base_u:+.4f}%** (95% CI [{ci_lo:+.4f}%, {ci_hi:+.4f}%]) |",
        f"| W / T / L (cases) | - | {wins} W / {ties} T / {losses} L | >= +2 kits: {plus2} cases |",
        f"| Phase 2 kit gains | - | +{p2_gains} kits | max wall: {summary['max_elapsed_s']}s |",
        f"| Gap lower bound (min / P50) | - | {summary['min_gap_mm']} / {summary['p50_gap_mm']} mm | - |",
        "",
        "## Section 6 Acceptance Gate",
        "",
        f"- Gate 1 (`100%` valid, `gap >= 1.0001 mm`, `0` timeouts): **{'PASS' if gate_1_valid_and_budget else 'FAIL'}**",
        f"- Gate 2 (95% bootstrap CI strictly > 0): **{'PASS' if gate_2_positive_ci95 else 'FAIL'}**",
        f"- Gate 3 (no regression on `BTC_n<=15`, `BTC_n>15`, `NestBench`): **{'PASS' if gate_3_no_group_regression else 'FAIL'}**",
        "",
        "## Breakdown by Control Group (`BTC_n<=15`, `BTC_n>15`, `NestBench`)",
        "",
        "| Group | Cases | Base util | New util | Delta util | 95% CI | Delta kits | W / L |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for g in group_rows:
        lines.append(
            f"| `{g['group']}` | {g['cases']} | {g['base_util']:.2f}% | {g['new_util']:.2f}% | "
            f"{g['delta_util']:+.2f}% | [{g['ci95'][0]:+.2f}%, {g['ci95'][1]:+.2f}%] | "
            f"{g['delta_n']:+d} | {g['wins']} / {g['losses']} |"
        )
    if bucket_rows:
        lines.extend(
            [
                "",
                "## BTC Breakdown by `(n+1) * pieces_per_kit`",
                "",
                "| Pieces bucket | Cases | Base util | New util | Delta util | Delta kits | W / L |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for b in bucket_rows:
            lines.append(
                f"| `{b['bucket']}` | {b['cases']} | {b['base_util']:.2f}% | {b['new_util']:.2f}% | "
                f"{b['delta_util']:+.2f}% | {b['delta_n']:+d} | {b['wins']} / {b['losses']} |"
            )
    lines.extend(["", "## Winner stage distribution", ""])
    for stage, cnt in winner_counts.items():
        lines.append(f"- `{stage}`: **{cnt}** cases")
    return summary, "\n".join(lines) + "\n"


def cmd_splits(args: argparse.Namespace) -> int:
    index = load_full_index(baseline_ref=args.baseline_ref)
    out: dict[str, Any] = {"baseline_ref": args.baseline_ref}
    splits_map: dict[str, list[str]] = {}
    for suite in ("dev130", "holdout100", "dev50", "dev100", "btc1000"):
        cids = build_stratified_split(index, suite)
        splits_map[suite] = cids
        mean_u = float(np.mean([index[c]["base_util"] for c in cids]))
        sum_n = sum(index[c]["base_n"] for c in cids)
        grp_counts = dict(Counter(index[c]["group"] for c in cids))
        out[suite] = {
            "cases": len(cids),
            "base_sum_n": sum_n,
            "base_mean_util_pct": round(mean_u, 4),
            "groups": grp_counts,
        }
        if args.export_dir is not None:
            args.export_dir.mkdir(parents=True, exist_ok=True)
            (args.export_dir / f"{suite}.json").write_text(json.dumps(cids, indent=2), encoding="utf-8")
    out["dev130_holdout100_overlap"] = len(set(splits_map["dev130"]) & set(splits_map["holdout100"]))
    print(json.dumps(out, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    import run_bsz  # noqa: E402

    ref = ("v1_300s" if args.budget >= 180.0 else "guard1000") if args.baseline_ref == "auto" else args.baseline_ref
    index = load_full_index(baseline_ref=ref)
    cids = slice_shard(build_stratified_split(index, args.suite), args.shard)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    rows_path = args.out_dir / "rows.jsonl"
    layouts_dir = args.out_dir / "layouts"
    layouts_dir.mkdir(exist_ok=True)

    done_cids: set[str] = set()
    if args.resume and rows_path.is_file():
        for line in rows_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done_cids.add(str(json.loads(line)["case_id"]))

    remaining = [c for c in cids if c not in done_cids]
    print(
        f"[eval_btc] suite={args.suite} shard={args.shard or 'all'} mode={args.mode} "
        f"budget={args.budget}s profile={args.profile} paired_ab={args.paired_ab} "
        f"total={len(cids)} remaining={len(remaining)}",
        flush=True,
    )

    with rows_path.open("a", encoding="utf-8") as fh:
        for i, cid in enumerate(remaining, start=1):
            b = index[cid]
            inp = b["path"]
            out_json = layouts_dir / f"{cid}.json"
            t0 = time.monotonic()

            paired_extra: dict[str, Any] = {}
            if args.paired_ab:
                # Alternate AB / BA order on the same machine & 3 CPUs to remove thermal drift
                base_json = layouts_dir / f"{cid}.base.json"
                order = ("A_then_B", "B_then_A")[i % 2]
                if order == "A_then_B":
                    base_sum = run_bsz.solve_bsz(
                        inp, base_json, cli_mode=args.mode, budget=args.budget,
                        profile="120s", seed=args.seed, cpus=args.cpus, arm=args.arm,
                    )
                    summary = run_bsz.solve_bsz(
                        inp, out_json, cli_mode=args.mode, budget=args.budget,
                        profile=args.profile, seed=args.seed, cpus=args.cpus, arm=args.arm,
                    )
                else:
                    summary = run_bsz.solve_bsz(
                        inp, out_json, cli_mode=args.mode, budget=args.budget,
                        profile=args.profile, seed=args.seed, cpus=args.cpus, arm=args.arm,
                    )
                    base_sum = run_bsz.solve_bsz(
                        inp, base_json, cli_mode=args.mode, budget=args.budget,
                        profile="120s", seed=args.seed, cpus=args.cpus, arm=args.arm,
                    )
                paired_extra = {
                    "paired_order": order,
                    "paired_base_n": int(base_sum["n"]),
                    "paired_base_util_pct": float(base_sum["utilization_pct"]),
                    "paired_base_valid": bool(base_sum["valid"]),
                }
            else:
                summary = run_bsz.solve_bsz(
                    inp,
                    out_json,
                    cli_mode=args.mode,
                    budget=args.budget,
                    profile=args.profile,
                    seed=args.seed,
                    cpus=args.cpus,
                    arm=args.arm,
                )

            ref_n = paired_extra.get("paired_base_n", b["base_n"])
            ref_u = paired_extra.get("paired_base_util_pct", b["base_util"])
            row = {
                "case_id": cid,
                "group": b["group"],
                "base_n": b["base_n"],
                "base_util_pct": round(b["base_util"], 4),
                "delta_n": int(summary["n"]) - int(ref_n),
                "delta_util_pct": round(float(summary["utilization_pct"]) - float(ref_u), 4),
                **paired_extra,
                **summary,
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            print(
                f"[{i}/{len(remaining)}] {cid} ({b['group']}): n={row['n']} (ref {ref_n}, {row['delta_n']:+d}) "
                f"util={row['utilization_pct']:.2f}% ({row['delta_util_pct']:+.2f}%) "
                f"winner={row['winner']} valid={row['valid']} {time.monotonic() - t0:.1f}s",
                flush=True,
            )
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    ref = ("v1_300s" if args.budget >= 180.0 else "guard1000") if args.baseline_ref == "auto" else args.baseline_ref
    index = load_full_index(baseline_ref=ref)
    summary, md = generate_report(args.rows, index, compare_files=args.compare_to, budget_s=args.budget)
    summary["baseline_ref"] = ref
    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(md, encoding="utf-8")
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(md)
    return 0 if (not args.enforce_gate or summary["acceptance_gate"]["pass"]) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sp = sub.add_parser("splits", help="Show/export stratified suites (dev130, holdout100, dev50, dev100, btc1000)")
    p_sp.add_argument("--export-dir", type=Path, default=None)
    p_sp.add_argument("--baseline-ref", choices=["v1_300s", "guard1000"], default="v1_300s")

    p_run = sub.add_parser("run", help="Run Hybrid-BSZ benchmark shard")
    p_run.add_argument("--suite", choices=["dev130", "holdout100", "dev50", "dev100", "btc1000"], default="dev130")
    p_run.add_argument("--shard", default=None, help="1-indexed shard, e.g. 1/10")
    p_run.add_argument("--mode", choices=["B", "S", "Z"], default="Z")
    p_run.add_argument("--budget", type=float, default=300.0)
    p_run.add_argument("--profile", choices=["auto", "120s", "300s"], default="300s")
    p_run.add_argument("--baseline-ref", choices=["auto", "v1_300s", "guard1000"], default="auto")
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--cpus", type=int, default=3)
    p_run.add_argument("--arm", choices=["H", "U", "V"], default="H")
    p_run.add_argument("--paired-ab", action="store_true", help="Run alternating AB/BA paired comparison vs 120s profile")
    p_run.add_argument("--out-dir", type=Path, required=True)
    p_run.add_argument("--resume", action="store_true")

    p_rep = sub.add_parser("report", help="Aggregate rows.jsonl and print paired report + Section 6 Gate")
    p_rep.add_argument("rows", type=Path, nargs="+")
    p_rep.add_argument("--compare-to", type=Path, nargs="*", default=None)
    p_rep.add_argument("--budget", type=float, default=300.0)
    p_rep.add_argument("--baseline-ref", choices=["auto", "v1_300s", "guard1000"], default="auto")
    p_rep.add_argument("--out-md", type=Path, default=None)
    p_rep.add_argument("--out-json", type=Path, default=None)
    p_rep.add_argument("--enforce-gate", action="store_true", help="Exit non-zero if Section 6 Acceptance Gate fails")

    args = parser.parse_args()
    if args.cmd == "splits":
        return cmd_splits(args)
    if args.cmd == "run":
        return cmd_run(args)
    return cmd_report(args)


if __name__ == "__main__":
    raise SystemExit(main())
