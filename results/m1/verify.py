"""Audit paired development rows without accessing any contest input."""
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent
groups = json.loads((root/'groups.json').read_bytes())
prior = set(groups['prior'])
btc = prior | set(groups['other'])
assert len(prior)==160 and len(btc)==790 and len(groups['ref33'])==33
assert set(groups['ref33']) <= btc


def interval(d):
    by_case = d.reshape(-1,3).sum(1)
    rng = np.random.default_rng(42)
    samples = rng.choice(by_case,(10000,len(by_case))).sum(1)
    return tuple(round(float(x),2) for x in np.percentile(samples,[2.5,97.5]))


def summarize(label, rows, control):
    keys = sorted(rows)
    assert keys == [(i,s) for i in sorted({i for i,_ in keys}) for s in (42,43,44)]
    arms = set(rows[keys[0]])
    assert all(set(r)==arms for r in rows.values())
    for v in sorted(arms):
        rr = [rows[k][v] for k in keys]
        score = np.array([int(r['n']) for r in rr])
        d = score - np.array([int(rows[k][control]['n']) for k in keys])
        wall = np.array([float(r['wall_s']) for r in rr])
        coverage = np.mean([float(r['utilization']) for r in rr])*100
        print(label,v,len(rr),score.sum(),int(d.sum()),interval(d),
              d.reshape(-1,3).sum(0).tolist(),f'{coverage:.4f}%',f'{wall.mean():.3f}s',
              f'max {wall.max():.3f}s')


count = 0
for name, meta in json.loads((root/'manifest.json').read_bytes()).items():
    path = root/(name+'.csv')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['csv_sha256']
    groups_by_name = defaultdict(lambda: defaultdict(dict))
    with path.open(encoding='utf8',newline='') as stream:
        records = list(csv.DictReader(stream))
    assert len(records)==meta['rows']
    count += len(records)
    for r in records:
        pair = groups_by_name[r['cohort']][r['case_id'],int(r['seed'])]
        assert r['case_id'] in btc and r['variant'] not in pair
        assert all(r[k]=='True' for k in ['valid','checker_valid','margin_ok'])
        assert float(r['wall_s'])<=120
        pair[r['variant']] = r
    for cohort, rows in groups_by_name.items():
        expected = {'btc790':790,'strat156':156,'loss4':4,'ref33':33,'prior160':160}
        assert len(rows)==3*expected[cohort]
        if name=='bfast':
            for pair in rows.values():
                assert len({(r['state_sha'],r['strip_sha']) for r in pair.values()})==1
        control = {'cw823':'C','bfast':'C','m790':'W'}.get(name,'M1')
        summarize(name+'/'+cohort,rows,control)
        if name=='m790':
            for subset in ['other','ref33']:
                ids=set(groups[subset])
                summarize(name+'/'+subset,{k:r for k,r in rows.items() if k[0] in ids},control)
print('Verified',count,'rows')
