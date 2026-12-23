"""Run final_solver on one shard of the holdout plan under the hard 120 s harness and the unchanged checker.

python gha_bench.py --data <dir with set_*.json> --shard K --shards N --out rows_K.jsonl
Each row: case_id, stratum, n, WA, utilization, accepted, wall_seconds, execution_status, cpus, platform.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time

import psutil
import subprocess

ROOT = Path(__file__).resolve().parent
RES = ROOT.parent
sys.path.insert(0, str(RES/'checker'))
from benchmark_fair import run_process, scored_verdict  # noqa: E402
from checker import check_files, parse_instance, load_json_text  # noqa: E402

SOLVER = RES/'solver'/'SPARROW'/'final_solver.py'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', required=True)
    p.add_argument('--dry-run', action='store_true', help='Validate one unlocked input and CLI only; never solve')
    p.add_argument('--shard', type=int, required=True)
    p.add_argument('--shards', type=int, required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--work', default='work')
    p.add_argument('--variant', default='final', help='label stored in each row')
    p.add_argument('--solver-args', default='', help='extra args; switches the solver to final_tuned.py when given')
    p.add_argument('--plan', default='PLAN.json')
    p.add_argument('--vinh', default='', help='path to a VinhTg/xep-rap-song-song checkout; used when --solver-args is VINH')
    p.add_argument('--per-stratum', type=int, default=0, help='use only the first K cases (by id) of each stratum')
    a = p.parse_args()
    os.environ.setdefault('PS_NATIVE_EXE', str(RES/'solver'/'PS_WARM'/'bin'/'rebuilt_irregular'))
    plan = json.loads((ROOT/'plans'/a.plan).read_text())
    pool = plan['cases']
    if a.per_stratum:
        pool = [c for s in sorted({c['stratum'] for c in pool}) for c in sorted([c for c in pool if c['stratum'] == s], key=lambda c: c['id'])[:a.per_stratum]]
    locked=set(json.loads((ROOT/'cleanup_plan.json').read_text())['locked_ids'])
    if a.dry_run:
        pool=[c for c in pool if c['id'] not in locked][:1]
    cases = [c for i, c in enumerate(pool) if i % a.shards == a.shard]
    if a.dry_run and not cases: raise ValueError('Dry-run shard has no unlocked case')
    solver = RES/'experiments/tuning/final_tuned.py' if a.solver_args and a.solver_args != 'VINH' else SOLVER
    cpus = sorted(psutil.Process().cpu_affinity())
    out = Path(a.out)
    for case in cases:
        if case['id'] in locked: raise ValueError('Locked input is not authorized')
        path = Path(a.data)/f"{case['id']}.json"
        if hashlib.sha256(path.read_bytes()).hexdigest() != case['sha256']:
            raise ValueError(f'input drift {case["id"]}')
        target = Path(a.work)/case['id']
        target.mkdir(parents=True, exist_ok=True)
        output = target/'output.json'
        if a.solver_args == 'VINH':
            output.unlink(missing_ok=True)  # Vinh's solver refuses to overwrite
            cmd = [sys.executable, str(Path(a.vinh)/'solve_layout.py'), '--timed', str(path), str(output)]
        else:
            cmd = [sys.executable, str(solver), '--input', str(path), '--output', str(output),
                   '--budget', '120', '--seed', str(plan['seed'])]+a.solver_args.split()
        if a.dry_run:
            parse_instance(load_json_text(path.read_text()))
            help_command=[sys.executable, str(Path(a.vinh)/'solve_layout.py' if a.solver_args=='VINH' else solver), '--help']
            subprocess.run(help_command, check=True, stdout=subprocess.DEVNULL, timeout=30)
            out.write_text(json.dumps(dict(dry_run=True, case_id=case['id'], input_valid=True, cli_import_ok=True, solver_executions=0, planned_command=cmd))+'\n')
            print('One unlocked shard input and solver CLI validated; no solve.'); continue
        execution = run_process(cmd, 120, cpus, target/'process.log')
        t = time.perf_counter()
        verdict = check_files(str(path), output)
        judge_seconds = time.perf_counter()-t
        instance = parse_instance(load_json_text(path.read_text()))
        row = dict(case_id=case['id'], stratum=case['stratum'], variant=a.variant, **scored_verdict(instance, verdict, execution),
                   wall_seconds=execution['wall_seconds'], execution_status=execution['status'], judge_seconds=judge_seconds,
                   cpus=cpus, platform=platform.platform(), checker_errors=verdict['errors'][:3])
        with out.open('a', encoding='utf8') as f:
            f.write(json.dumps(row)+'\n')
        print(json.dumps({k: row[k] for k in ('case_id', 'n', 'accepted', 'wall_seconds')}), flush=True)


if __name__ == '__main__':
    main()
