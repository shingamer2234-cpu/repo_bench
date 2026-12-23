from pathlib import Path
import json,statistics,hashlib,sys,importlib.util
R=Path(__file__).resolve().parents[3];D=Path(__file__).parent
rows=[json.loads(x) for x in (D/'rows.jsonl').read_text().splitlines()]
old=[json.loads(x) for x in (R/'results/hybrid/full5010/rows.jsonl').read_text().splitlines()]
btc={r['case_id']:r for r in old if r['group']=='BTC'}
assert len(rows)==1000 and len({r['case_id'] for r in rows})==1000
assert all(r['seed']==42 and len(r['cpus'])==3 and r['budget']==120 and r['status']=='OK' and r['valid'] and r['checker_valid'] and r['margin_ok'] and r['wall_s']<=120 and r['sha256']==btc[r['case_id']]['sha256'] for r in rows)
spec=importlib.util.spec_from_file_location('guard',R/'experiments/hybrid_v1/time_guard.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
driver=m.patch((R/'experiments/hybrid_v1/frozen/compare.py').read_text(encoding='utf-8-sig')).encode()
hashes=json.loads((D/'hashes.json').read_bytes())
assert hashlib.sha256(driver).hexdigest()==hashes['compare.py']
assert hashes['checker/checker.py']=='532d81a27883ace0de6dfa7bacf23809ef32b1f6211a7ba75dbbecee38270f2b'
sup=[r for r in old if r['group']!='BTC'];combined=sup+rows
summary={'method':'BOLT HYBRID V1 time-guard','entrypoint':'experiments/hybrid_v1/run.py','arguments':['--variant','time-guard'],'seed':42,'cpus':3,'budget_s':120,'driver_sha256':hashes['compare.py'],'checker_sha256':hashes['checker/checker.py'],'btc':{'cases':1000,'valid':1000,'kits':sum(r['n'] for r in rows),'coverage_pct':statistics.mean(r['utilization'] for r in rows)*100,'wall_mean_s':statistics.mean(r['wall_s'] for r in rows),'wall_max_s':max(r['wall_s'] for r in rows),'min_gap_lb_mm':min(r['min_gap_lb_mm'] for r in rows if r['min_gap_lb_mm'] is not None),'wins':sum(r['n']>btc[r['case_id']]['n'] for r in rows),'ties':sum(r['n']==btc[r['case_id']]['n'] for r in rows),'losses':sum(r['n']<btc[r['case_id']]['n'] for r in rows)},'combined':{'cases':5010,'valid':sum(r['valid'] for r in combined),'kits':sum(r['n'] for r in combined),'coverage_pct':statistics.mean(r['utilization'] for r in combined)*100,'sources':{'BTC':'guard1000/rows.jsonl','supplemental':'full5010/rows.jsonl (non-BTC only)'}},'set_000125':next(r for r in rows if r['case_id']=='set_000125')}
assert summary['btc']['kits']==19236 and summary['combined']['kits']==108552
if '--write' in sys.argv:(D/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
else:assert json.loads((D/'summary.json').read_text())==summary
print('PASS: 1000 unique inputs, checker/margin/time, frozen driver, summary and combined provenance')

