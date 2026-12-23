"""Read only the saved final layouts. No solving, no input instances."""
from pathlib import Path
import os,sys,json,math,csv,collections
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import shapely as g
p=Path(__file__).resolve().parent
d=p.parent/'hv1btc300full1'
L,W=6000.,1500.
def blocked(poly,r):
    # A necessary condition for a new piece containing a disk of radius r.
    # The center is in the inset sheet. Distance to the old union is 1-Lipschitz.
    t=g.STRtree(poly)
    x,y=np.meshgrid(np.arange(62.5,L,125.),np.arange(62.5,W,125.))
    x,y=x.ravel(),y.ravel()
    h=62.5
    for level in range(6):
        ok=(x+h>=r)&(L-x+h>=r)&(y+h>=r)&(W-y+h>=r)
        x,y=x[ok],y[ok]
        if not len(x):return 1
        pts=g.points(x,y)
        i=t.nearest(pts)
        di=g.distance(pts,poly[i])
        alive=di+h*math.sqrt(2)>=r
        if not np.any(alive):return 1
        if np.any((di>r+1)&(x>=r)&(L-x>=r)&(y>=r)&(W-y>=r)):return 0
        h*=.5
        x=(x[alive,None]+np.array([-h,h,-h,h])).ravel()
        y=(y[alive,None]+np.array([h,h,-h,-h])).ravel()
    return 0
def row(b):
    places=json.loads((d/b['batch']/b['layout']).read_bytes())['placements']
    n=b['n']
    a=np.array([g.Polygon(v['vertices']) for v in places])
    ids=[v['piece_id'] for v in places]
    counts=collections.Counter(ids)
    assert all(k%n==0 for k in counts.values())
    ix=[ids.index(k) for k in counts]
    unique=a[ix]
    areas=g.area(a)
    assert abs(sum(areas)/(L*W)-b['utilization'])<.000001
    kit=sum(areas)/n
    bounds=g.bounds(a)
    assert bounds[:,2].max()<=L+.00001 and bounds[:,3].max()<=W+.00001
    span=bounds[:,2].max()-bounds[:,0].min()
    # Verify the actual radius at each proposed center, then shrink by 0.1 mm.
    centers=g.get_point(g.maximum_inscribed_circle(unique,tolerance=.5),0)
    assert g.contains(unique,centers).all()
    r=max(g.distance(g.boundary(unique),centers))-.1
    q=np.array([counts[k]/n for k in counts])
    hull=g.area(g.convex_hull(unique))
    expanded=g.area(g.buffer(unique,.5,quad_segs=4))
    u=kit*n/(L*W)*100
    res=dict(case=b['case_id'],split=b['split'],n=n,types=len(ix),pieces=len(ids)//n,coverage=u,
        w=u/n,next=u+u/n,span=span,end_pp=100*(L-span)/L,inside_pp=100*span/L-u,
        disk_r=r,blocked=blocked(a,r),effective_density=u*L/span,
        largest_share=max(g.area(unique))/kit,
        concavity=1-kit/(q@hull),expanded_kit=q@expanded,
        cap=int(((W+1)*(L+1)+1)/(q@expanded)),source=b['details']['winner'])
    # Optimistic area test for a suffix. Outer parts remain unchanged.
    for pct in (10,20,25,33,50,67,75):
        start=L*(1-pct/100)
        cut=(bounds[:,0]<start)&(bounds[:,2]>start)
        taken=areas[bounds[:,0]>=start].sum()+g.area(g.clip_by_rect(a[cut],start,-1,L+1,W+1)).sum()
        res['tail'+str(pct)]=(W*(L-start)-taken)/kit
        res['req'+str(pct)]=100*(taken+kit)/(W*(L-start))
    return res
if __name__=='__main__':
    with open(p/'GEOMETRY.csv','w',newline='') as f:
        for j,b in enumerate(map(json.loads,(d/'rows.jsonl').read_text().splitlines())):
            z=row(b)
            if not j:
                w=csv.DictWriter(f,fieldnames=list(z));w.writeheader()
            w.writerow(z)
            if j%200==0:print(j,flush=True)
    assert j==999
