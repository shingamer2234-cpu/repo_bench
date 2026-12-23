import csv,statistics as st, math,collections
from pathlib import Path
p=Path(__file__).resolve().parent
a=[{k:float(v) if k not in ['case','split','source'] else v for k,v in r.items()} for r in csv.DictReader(open(p/'GEOMETRY.csv')) if all(r.values())]
def mean(k,z=a):return st.mean(x[k] for x in z)
import itertools
for t in [88,89,90,91,92]:
 m=[math.floor(t/x['w'])*x['w'] for x in a]
 print(t,st.mean(m),[next((i for i,v in enumerate(itertools.accumulate(sorted([math.floor(100/x["w"])*x["w"]-u for u,x in zip(m,a)],reverse=True)),1) if v+sum(m)>=goal*1000),0) if goal>st.mean(m) else 0 for goal in [88,89]])
print('current90',sum(x['coverage']>90 for x in a))
for c in [88,89,90,91,92]:
 print('if',c,sum(math.floor(c/x['w'])-x['n']>=2 for x in a))
for t in [85,88,89]:
 for j in range(8400,9500):
  v=sum(max(x['n'],math.floor(j/100/x['w']))*x['w'] for x in a)/1000
  if v>=t:print('uniform density budget',t,j/100,v);break
for l,h in [(0,11),(11,16),(16,21),(21,31),(31,1000)]:
 b=[x for x in a if l<=x['n']<h]
 z=sorted(b,key=lambda x:x['concavity'])
 print(l,[(len(t),round(mean('effective_density',t),2),round(mean('next',t),2)) for t in [z[:len(b)//4],z[-(len(b)//4):]]])
print('distance to nearest integer for floors',min(abs(t/x['w']-round(t/x['w'])) for x in a for t in [90,100]))
def minimum_cases(base, gains, target):
    if base >= target*len(a):
        return 0
    return next((i for i,v in enumerate(itertools.accumulate(sorted(gains, reverse=True)),1)
                 if base+v>=target*len(a)),None)
for cap in (91,92,93,94,95,100):
    w=[x['w'] for x in a]
    limit=[math.floor(cap/v) for v in w]
    for label,starts in [('over90',[math.floor(90/v) for v in w]),
                         ('two_or_more',[min(n,x['n']+1) for n,x in zip(limit,a)])]:
        base=math.fsum(n*v for n,v in zip(starts,w))
        gains=[(hi-lo)*v for hi,lo,v in zip(limit,starts,w)]
        print(cap,label,base/len(a),[minimum_cases(base,gains,t) for t in (88,89)])
print('next <= 88',sum(x['next']<=88 for x in a),
      'of which 21-30',sum(x['next']<=88 and 21<=x['n']<=30 for x in a))
