"""Recompute published metrics from G2 rows, without invoking the solver."""
import json, math, csv, statistics as st
from pathlib import Path
from collections import Counter
base = Path(__file__).resolve().parent
parts = ['Syn-Morph-1000', 'Syn-Adv-2000', 'Syn-Disk-100', 'BoundStress-1000']
def read():
    rows = [json.loads(x) for x in (base/'rows.jsonl').read_text('utf8').splitlines()]
    assert len(rows) == len({r['case_id'] for r in rows}) == len({r['sha256'] for r in rows}) == 4010
    assert Counter(r['part'] for r in rows) == dict(zip(parts, [1000,2000,100,910]))
    for p, ng, per in zip(parts,[8,8,5,10],[125,250,20,91]):
        assert sorted(Counter(r['group'] for r in rows if r['part']==p).values()) == [per]*ng
    for r in rows:
        assert (r['seed'],r['cpus'],r['budget']) == (42,3,120)
        assert r['valid'] == (r['status']=='OK' and r['checker_valid'] and r['margin_ok'])
        assert r['n']==(r['raw_n'] if r['valid'] else 0)
        assert 0 <= r['n'] <= r['U'] and r['U']==int(9e6/r['area'])
        assert abs(r['WA'] - (9e6-r['n']*r['area'])) < 1e-6
        assert abs(r['utilization'] - (1-r['WA']/9e6)) < 1.1e-6
    return rows

def summary(a):
    times=sorted(r['wall_s'] for r in a)
    gaps=[r['min_gap_lb_mm'] for r in a if r['min_gap_lb_mm'] is not None]
    cov=sorted(100*(1-r['WA']/9e6) for r in a)
    return dict(cases=len(a),valid=sum(r['valid'] for r in a),
        fail_check=sum(not r['checker_valid'] for r in a),
        fail_margin=sum(r['checker_valid'] and not r['margin_ok'] for r in a),
        timeouts=sum(r['timeout'] for r in a),crashes=sum(r['crashed'] for r in a),
        kits=sum(r['n'] for r in a),wa_m2=round(sum(r['WA'] for r in a)/1e6,5),
        coverage_pct=round(st.mean(cov),5),p10_pct=round(cov[math.ceil(.10*len(a))-1],4),
        median_pct=round(st.median(cov),4),below50=sum(c<50 for c in cov),
        zero=sum(r['n']==0 for r in a),at_bound=sum(r['n']==r['U'] and r['valid'] for r in a),
        mean_s=round(st.mean(times),3),median_s=round(st.median(times),3),
        p95_s=times[math.ceil(.95*len(a))-1],max_s=max(times),gap_lb_mm=min(gaps,default=None))

def grouped(rows):
    yield dict(part='ALL',group='ALL',**summary(rows))
    for p in parts:
        a=[r for r in rows if r['part']==p]
        yield dict(part=p,group='ALL',**summary(a))
        for g in sorted({r['group'] for r in a}):
            yield dict(part=p,group=g,**summary([r for r in a if r['group']==g]))

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Use Python without -O')
    totals=list(grouped(read()))
    with (base/'summary.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(totals[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(totals)
    print(totals[0])
