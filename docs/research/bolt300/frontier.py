import json,statistics as st,collections as co,math
from pathlib import Path
p=Path(__file__).resolve().parent
d=p.parent/'hv1btc300full1'
a=list(map(json.loads,(d/'rows.jsonl').read_text().splitlines()))
for r in a:
 r['u']=100*r['utilization'];r['w']=r['u']/r['n'];m=json.loads((d/r['batch']/r['layout'].replace('_H.json','_H_base.log')).read_text().splitlines()[-1]);r['e']=m.get('excess_n1_after_c2r1');r['c']=m.get('n_after_c2r1');r['s']=m.get('source')
import csv,itertools
assert len(a)==len({x['case_id'] for x in a})==1000
assert all(x['valid'] and x['margin_ok'] and x['budget']==300 and x['details']['tile_ok'] and x['details']['u_ok'] for x in a)
assert all(x['n']>=x['c'] and x['e']>0 for x in a)
mean=st.mean(x['u'] for x in a)
def lift(z):return sum(x['w'] for x in z)/1000
print('mean / +1 all',mean,mean+lift(a))
for k in ['u','tile']:
 print(k,sum(x['details'][k+'_n'] for x in a),sum(x['details'][k+'_n']*x['w'] for x in a)/1000)
for t in [85,88,89]:
 print('target, optimistic minimum flips, proportional count',t,next((i for i,v in enumerate(itertools.accumulate(sorted([x['w'] for x in a],reverse=True)),1) if v>=(t-mean)*1000),None),math.ceil((t-mean)*1000/lift(a)))
for t in [87,88,89,90,91,92,100]:
 z=[x for x in a if x['u']+x['w']<=t]
 print(t,len(z),lift(z),[(len(b),round(lift(b),5)) for b in [[x for x in z if x['n']==x['c'] and x['e']<=.04],[x for x in z if x['n']==x['c'] and x['e']>.04],[x for x in z if x['n']>x['c']]]])
for l,h in [(0,1),(1,2),(2,4),(4,1000)]:
 z=[x for x in a if l<x['e']*100<=h]
 y=[x for x in z if x['n']==x['c']]
 print('excess',l,h,len(z),len(y),lift(y))
with (p/'FRONTIER.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['id','split','n','coverage_pct','block_n','tile_n','one_kit_pp','next_required_pct','after_C2','excess_for_C2_plus_one_pct','target_still_missing','branch'])
 for x in sorted(a,key=lambda x:x['case_id']):
  w.writerow([x['case_id'],x['split'],x['n'],round(x['u'],5),x['details']['u_n'],x['details']['tile_n'],round(x['w'],6),round(x['w']+x['u'],6),x['c'],round(x['e']*100,6),x['n']==x['c'],x['details']['winner']])
