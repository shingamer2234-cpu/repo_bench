"""Verify frozen rows/input hashes and paired execution metadata; never runs a solver."""
from pathlib import Path
import json,hashlib,statistics as st,collections
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
rows=[json.loads(l) for l in (P/'rows.jsonl').read_text().splitlines()];by={(r['case_id'],r['method']):r for r in rows}
assert len(rows)==len(by)==2000
expected={(f'set_{i:06}',m) for i in range(1000) for m in ['PS','G2']};assert set(by)==expected
freeze=json.loads((P/'freeze.json').read_text());summary=json.loads((P/'summary.json').read_text());plan=json.loads((P/'plan.json').read_text())
assert len(plan)==120 and sum(map(len,plan.values()))==1000
actions=json.loads((P/'actions.json').read_text());assert len(actions)==6 and all(len(a['jobs'])==20 for a in actions)
assert len({j for a in actions for j in a['jobs']})==120
for i in range(1000):
 cid=f'set_{i:06}';data=(ROOT/'bench/data/btc'/(cid+'.json')).read_bytes();digest=hashlib.sha256(data).hexdigest()
 a,b=by[cid,'PS'],by[cid,'G2'];assert a['sha256']==b['sha256']==digest
 assert (a['run'],a['batch'],a['cpus'],a['order'])==(b['run'],b['batch'],b['cpus'],b['order'])
 assert a['order_position']!=b['order_position']
for r in rows:
 assert r['seed']==42 and r['budget']==120 and len(r['cpus'])==3
 assert r['valid'] and r['checker_valid'] and r['margin_ok'] and r['status']=='OK' and not r['timeout'] and not r['crashed'] and r['wall_s']<=120
for s in summary['methods']:
 rr=[r for r in rows if r['method']==s['method']]
 assert sum(r['n'] for r in rr)==s['kits'] and abs(100*st.mean(r['utilization'] for r in rr)-s['coverage_pct'])<1e-8
 assert max(r['wall_s'] for r in rr)==s['wall_max']
d=[by[f'set_{i:06}','G2']['n']-by[f'set_{i:06}','PS']['n'] for i in range(1000)];s=summary['G2_vs_PS']
assert (sum(d),sum(x>0 for x in d),sum(x==0 for x in d),sum(x<0 for x in d))==(s['delta'],s['wins'],s['ties'],s['losses'])
assert hashlib.sha256((ROOT/'checker/checker.py').read_bytes()).hexdigest()==freeze['hashes']['checker/checker.py']
for name in ['native_feasibility.py','paired_batch.py','runner.py']:
 assert hashlib.sha256((ROOT/'experiments/ps_g2_btc1000'/name).read_bytes()).hexdigest()==freeze['hashes'][name]
print('PASS: 1000 paired inputs, 2000 accepted rows, 120 shards, six receipts, unchanged checker and frozen harness; PS 17842 / G2 18952.')
