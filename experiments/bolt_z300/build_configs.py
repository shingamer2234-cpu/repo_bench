"""Generate bench_rap-compatible 300s paired plans and gha_orchestrator configs.

Strictly uses ONLY `bench/splits/manifest.jsonl` entries with:
  split == "dev", group == "BTC", kind == "canonical", input_path == "data/dev/set_XXXXXX.json".
NEVER reads or touches `locked` / `test_locked`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

CHECKER_SHA256 = "532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b"

SIX_REPOS = [
    {"owner": "lenamkhanhh", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
    {"owner": "KenGieth", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
    {"owner": "lenamkhanh070820072-cloud", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
    {"owner": "thegayaic-cpu", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
    {"owner": "user07080403-lab", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
    {"owner": "wibulord2k7", "repo": "geo-sweeps", "max_parallel": 20, "weight": 1.0, "auth": {"mode": "gh_default"}},
]

PIP_PACKAGES = [
    "numpy==2.3.5",
    "shapely==2.1.2",
    "psutil==7.2.2",
    "spyrrow==0.10.0",
    "scipy==1.16.3",
    "threadpoolctl==3.6.0",
]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_dev_plan(repo_root: Path, *, seeds: list[int], budget: int = 300, smoke: bool = False) -> dict:
    checker_path = repo_root / "experiments" / "hybrid_v1" / "frozen" / "checker" / "checker.py"
    if sha256_file(checker_path) != CHECKER_SHA256:
        raise RuntimeError("Frozen checker SHA-256 mismatch")

    pool = []
    manifest_path = repo_root / "bench" / "splits" / "manifest.jsonl"
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if "data/dev/set_" not in line:
            continue
        r = json.loads(line)
        cid = r["id"]
        if r["split"] != "dev" or r["group"] != "BTC" or r["kind"] != "canonical":
            continue
        if not re.fullmatch(r"set_\d{6}", cid) or r["input_path"] != f"data/dev/{cid}.json":
            raise ValueError(f"Unexpected dev entry: {cid}")
        inp_file = repo_root / "bench" / r["input_path"]
        if sha256_file(inp_file) != r["input_sha256"]:
            raise RuntimeError(f"Input SHA-256 drift for {cid}")
        pool.append(r)

    pool.sort(key=lambda r: (r["features"]["pieces_per_kit"], r["id"]))
    if len(pool) < 30 or len({r["family"] for r in pool}) != len(pool):
        raise RuntimeError("Insufficient or duplicate families in dev manifest")

    cases = []
    for i in range(5):
        part = pool[i * len(pool) // 5 : (i + 1) * len(pool) // 5]
        part.sort(key=lambda r: (r["features"]["convexity_min"], r["id"]))
        for j in range(6):
            r = part[(2 * j + 1) * len(part) // 12]
            cases.append(
                {
                    "case": r["id"],
                    "group": i,
                    "family": r["family"],
                    "sha256": r["input_sha256"],
                    "features": r["features"],
                }
            )
    if len({c["case"] for c in cases}) != 30:
        raise RuntimeError("Duplicate case selected")
    if smoke:
        cases = [cases[i] for i in (0, 14, 29)]

    jobs = []
    for i, c in enumerate(cases):
        for k, seed in enumerate(seeds):
            order = ["v1", "trial"][:: (-1 if (i + k) % 2 else 1)]
            jobs.append(
                {
                    **c,
                    "seed": int(seed),
                    "job": f"{c['case']}_{seed}",
                    "slot": len(jobs) % 6,
                    "order": order,
                }
            )
    return {
        "stage": "smoke" if smoke else "dev30",
        "budget": int(budget),
        "cpus": 3,
        "checker": CHECKER_SHA256,
        "jobs": jobs,
    }


def build_orchestrator_config(
    *,
    run_tag: str,
    plan_filename: str,
    plan_doc: dict,
    state_dir: str,
    num_accounts: int = 6,
    orientation_mode: str = "Z",
) -> dict:
    budget = int(plan_doc["budget"])
    repos = SIX_REPOS[:num_accounts]
    orch_jobs = []
    for j in plan_doc["jobs"]:
        orch_jobs.append(
            {
                "batch_id": j["job"],
                "estimated_s": budget * 2 + 30,
                "runs_per_job": 2,
                "solver_budget_s": budget,
                "inputs": [f"{j['case']}.json"],
                "params": {
                    "case": j["case"],
                    "group": j["group"],
                    "seed": j["seed"],
                    "order": j["order"],
                },
            }
        )

    cmd = (
        "python -m pip install -q --no-deps --target patched "
        "frozen/spyrrow-0.10.0-cp312-cp312-manylinux_2_34_x86_64.whl && "
        "PYTHONPATH=patched python -c \"import spyrrow; assert hasattr(spyrrow, 'set_tuning')\" && "
        "python -B -u pair_runner.py plan.json ${{ matrix.batch }} out > out/process.log 2>&1"
    )

    payload_files = [
        {"source": "../hybrid_v1/frozen", "target": "frozen"},
        {"source": "pair_runner.py", "target": "pair_runner.py"},
        {"source": "v1_300.py", "target": "v1_300.py"},
        {"source": "grade.py", "target": "grade.py"},
        {"source": "orientation.py", "target": "orientation.py"},
        {"source": "super_piece.py", "target": "super_piece.py"},
        {"source": "slp_compact.py", "target": "slp_compact.py"},
        {"source": "tile_v2.py", "target": "tile_v2.py"},
        {"source": "comp_branch.py", "target": "comp_branch.py"},
        {"source": "trial.py", "target": "trial.py"},
        {"source": plan_filename, "target": "plan.json"},
    ]

    return {
        "run_tag": run_tag,
        "branch_prefix": "codex/",
        "state_dir": state_dir,
        "artifact_prefix": "multi-",
        "artifact_retention_days": 7,
        "command": cmd,
        "compute": {
            "cpus": 3,
            "solver_budget_s": budget,
            "runs_per_job": 2,
            "overhead_minutes": 18,
            "workflow_timeout_minutes": 28 if budget == 300 else 18,
            "runs_on": "ubuntu-24.04",
            "python_version": "3.12",
            "pip_packages": PIP_PACKAGES,
            "env": {"BOLT_ORIENTATION_MODE": orientation_mode},
        },
        "encryption": {
            "secret_name": "MVP_ARTIFACT_KEY",
            "key_env": "MVP_ARTIFACT_KEY",
            "key_file_env": "MVP_ARTIFACT_KEY_FILE",
            "auto_discover_git_key": True,
            "cipher": "aes-256-cbc",
            "pbkdf2_iter": 200000,
        },
        "repos": repos,
        "payload_files": payload_files,
        "input_dir": "../../bench/data/dev",
        "input_target_prefix": "in",
        "jobs": orch_jobs,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag-prefix", default="bolt-z300-v1")
    ap.add_argument("--budget", type=int, default=300, choices=[120, 300])
    ap.add_argument("--mode", default="Z", choices=["Z", "B", "S"])
    ap.add_argument("--state-dir", default="../../bench/work/bolt_z300")
    args = ap.parse_args()

    exp_dir = Path(__file__).resolve().parent
    repo_root = exp_dir.parent.parent

    specs = [
        ("smoke3", [42], True, 1),
        ("dev30", [42], False, 6),
        ("dev30_3seed", [42, 314159, 271828], False, 6),
    ]
    for name, seeds, is_smoke, n_acc in specs:
        plan_doc = build_dev_plan(repo_root, seeds=seeds, budget=args.budget, smoke=is_smoke)
        plan_file = f"plan_{name}.json"
        (exp_dir / plan_file).write_text(json.dumps(plan_doc, indent=2) + "\n", encoding="utf-8")

        cfg = build_orchestrator_config(
            run_tag=f"{args.tag_prefix}-{name.replace('_', '-')}",
            plan_filename=plan_file,
            plan_doc=plan_doc,
            state_dir=args.state_dir,
            num_accounts=n_acc,
            orientation_mode=args.mode,
        )
        cfg_file = f"config_{name}.json"
        (exp_dir / cfg_file).write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {plan_file} ({len(plan_doc['jobs'])} pairs) and {cfg_file} ({n_acc} acct(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
