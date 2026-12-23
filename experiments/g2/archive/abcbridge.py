"""Deadline-isolated candidate generation. No checker or admission in child."""
import sys,time,math,subprocess,json,importlib,contextlib
from pathlib import Path

def native(data,best):
    index={p['id']:i for i,p in enumerate(data['pieces'])}
    result=[]
    for q in best.get('placements',[]):
        i=index[q['piece_id']];p=data['pieces'][i]
        if 'radius' in p:
            angle=0.;origin=q['center']
        else:
            v=p['vertices'];u=q['vertices']
            x,y=v[0];a,b=u[0]
            j=max(range(1,len(v)),key=lambda k:(v[k][0]-x)**2+(v[k][1]-y)**2)
            theta=math.atan2(u[j][1]-b,u[j][0]-a)-math.atan2(v[j][1]-y,v[j][0]-x)
            angle=math.degrees(theta)%360.
            c,s=math.cos(theta),math.sin(theta)
            origin=[a-c*x+s*y,b-s*x-c*y]
        result.append(dict(item_id=i,transformation=dict(rotation=angle,translation=origin)))
    return result

def run(v,data,blocks,items,target,deadline,seed,best,ub,log):
    log.update(entered=True,target=target)
    args=dict(data=data,blocks=[dict(k=b['k'],length=b['length'],items=b['items']) for b in blocks],
              items=items,target=target,seed=seed,deadline=deadline-.65,
              extras=dict(incumbent=native(data,best),upper=ub,pool=[]))
    raw=json.dumps(args,allow_nan=False).encode()
    try:
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),v],input=raw,capture_output=True,timeout=max(.02,deadline-time.perf_counter()+.1))
        if p.returncode:
            log.update(error=p.stderr.decode(errors='replace')[-420:],reason='child_error')
            return None
        obj=json.loads(p.stdout)
        log['detail']=obj['log'];return obj['items']
    except subprocess.TimeoutExpired:
        log.update(reason='child_timeout')
        return None

def compact(x):
    if isinstance(x,dict):return {str(k):compact(v) for k,v in x.items() if k not in ('selected','blockers','partial','pool','placements','items','selected_partial')}
    if isinstance(x,(tuple,list)):return [compact(v) for v in x[:8]] if len(x)<=16 else len(x)
    if isinstance(x,float) and not math.isfinite(x):return None
    return x

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    sys.path[:0]=[str(root),str(root.parent),str(root.parent.parent/'checker')]
    with contextlib.redirect_stdout(sys.stderr):
        import parity_i1 as api
        engine=importlib.import_module(dict(A='poses',B='cellpack',C='hybrid')[sys.argv[1]])
        args=json.load(sys.stdin);log={}
        alt=engine.search(**args,api=api,log=log)
    print(json.dumps(dict(items=alt,log=compact(log)),allow_nan=False,default=lambda x:x.item() if hasattr(x,'item') else str(x)))
