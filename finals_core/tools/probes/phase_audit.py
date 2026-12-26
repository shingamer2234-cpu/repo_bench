"""Audit where the time goes and what each phase buys, over the per-case REPORT.json files of one sweep (scratch)."""
import glob
import json
import os
import sys

work = sys.argv[1]
rows = []
for fp in sorted(glob.glob(os.path.join(work, "*.report.json"))):
    r = json.load(open(fp, encoding="utf-8"))
    name = os.path.basename(fp).replace(".report.json", "")
    ph = r.get("phases", {})
    t = r.get("timings", {})
    m = r.get("metrics", {})
    sc = ph.get("scout", {})
    times = sc.get("times", []) or []
    pol = ph.get("polish", {})
    tg = pol.get("targets", []) or []
    plies = {x["ratio"]: x["plies"] for x in tg}
    pol_saved = sum(plies.get(k, 0) * v for k, v in (pol.get("gains_mm", {}) or {}).items())
    branch_s = []
    for e in pol.get("log", []) or []:
        for b in e.get("branches", []) or []:
            branch_s.append(b.get("budget_s", 0))
    slp = ph.get("slp", {})
    # plies of the final markers by ratio string
    fin = {}
    for mk in m.get("markers", []):
        rs = "-".join(f"{s}{c}" for s, c in mk.get("ratio", {}).items())
        fin[rs] = fin.get(rs, 0) + mk.get("plies", 0)
    slp_saved = 0.0
    for k, g in (slp.get("gains_mm", {}) or {}).items():
        slp_saved += g * max([v for kk, v in fin.items() if sorted(kk.split("-")) == sorted(k.split("-"))] or [0])
    mk = m.get("markers", [])
    tot = sum(x.get("plies", 0) * x.get("length_m", 0) for x in mk) or 1
    top = max(mk, key=lambda x: x.get("plies", 0) * x.get("length_m", 0)) if mk else {}
    rows.append({
        "case": name, "eff": m.get("order_efficiency_pct"), "best": r.get("best_strategy"),
        "ncol": sc.get("columns"), "scout_t": "".join(str(x) if x < 10 else "+" for x in times)[:30],
        "skip": len(sc.get("skipped", []) or []),
        "pol_win": round((pol.get("end_s") or 0) - (pol.get("start_s") or 0), 1) if pol.get("end_s") else 0,
        "br_s": branch_s, "pol_saved_m": round(pol_saved / 1000, 2),
        "slp_s": round(t.get("slp_s", 0), 1), "slp_saved_m": round(slp_saved / 1000, 3),
        "top_share": round(top.get("plies", 0) * top.get("length_m", 0) / tot, 2),
        "top_eff": top.get("efficiency_pct"), "total_s": round(t.get("total_s", 0), 1),
        "plan_s": round(t.get("plan_s", 0), 1), "scout_s": round(t.get("scout_s", 0), 1),
        "fb_s": round(t.get("feedback_s", 0), 1), "pol_s": round(t.get("polish_s", 0), 1),
        "chk_s": round(t.get("check_s", 0), 1),
    })
keys = list(rows[0].keys())
print("| " + " | ".join(keys) + " |")
print("|" + "---|" * len(keys))
for x in rows:
    print("| " + " | ".join(str(x[k]) for k in keys) + " |")
print("sum pol_saved_m", round(sum(x["pol_saved_m"] for x in rows), 2), "sum slp_saved_m",
      round(sum(x["slp_saved_m"] for x in rows), 3), "sum slp_s", round(sum(x["slp_s"] for x in rows), 1))
