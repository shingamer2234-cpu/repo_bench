from pathlib import Path
import json,csv,statistics
p=Path(__file__).resolve().parent
r=[json.loads(l) for l in (p/'rows.jsonl').read_text(encoding='utf8').splitlines()]
assert len(r)==len({x['case_id'] for x in r})==5100
assert all(x['valid'] and x['checker_valid'] and x['margin_ok'] and x['wall_s']<=120 and x['seed']==42 and x['budget']==120 for x in r)
assert sum(x['n'] for x in r)==111786
assert abs(statistics.mean(x['utilization'] for x in r)*100-72.56771335294118)<1e-9
c=list(csv.DictReader((p/'historical_G2.csv').open(encoding='utf-8-sig')))
assert len(c)==4100 and sum(int(x['G2']) for x in c)==88264 and sum(int(x['HYBRID']) for x in c)==92550
q=[json.loads(l) for l in (p/'paired90.jsonl').read_text().splitlines()]
assert len(q)==180 and len({x['case_id'] for x in q})==90
assert all(x['valid'] and x['seed']==42 and x['budget']==120 for x in q)
print('PASS: 5100 rows, all valid; 180 paired rows; comparison totals verified')
