"""Free per-piece periodic cells, with native replicated-cell gradients."""
import copy
import math
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import minimize
from shapely.geometry import Polygon
from shapely import affinity
from threadpoolctl import threadpool_limits


class _End(Exception):
    pass


def improve(data, placed, target, blocks, deadline, seed, diag):
    import pj_host as host
    import analytic
    started = time.perf_counter()
    diag.update(strategy='individual XY and rotation periodic cell', runs=[])
    if not placed or target < 2 or started >= deadline:
        return None
    shape_polygon = host.sb.core.shape_polygon
    # Host variants expose the same source geometry through core or directly.
    library, kernel = analytic.load_kernel()
    counts = Counter(it['item_id'] for it in placed)
    if any(n % int(target) for n in counts.values()):
        diag['error'] = 'nonintegral kit multiplicities'
        return None
    unit = {i: n // int(target) for i, n in counts.items()}
    L, W = float(data['L']), float(data['W'])

    def run(worker):
        rng = np.random.default_rng((int(seed) + 104729 * worker) & 0xffffffff)
        rec = dict(worker=worker, evaluations=0, phases=0)
        best, best_length = None, float('inf')
        k = 2 if worker == 2 and sum(unit.values()) <= 12 and target >= 4 else 1
        need = {i: n*k for i,n in unit.items()}
        selected, used = [], Counter()
        # Extract individual representatives from the actual strip. No rigid
        # block survives: all three coordinates of every item are optimized.
        for item in sorted(placed, key=lambda z: z['transformation']['translation'][0]):
            i = item['item_id']
            if used[i] < need[i]:
                selected.append(copy.deepcopy(item)); used[i] += 1
        m = len(selected)
        if not m or m > 48:
            rec['skipped'] = 'cell size'
            return None, rec
        centers, raw, padded, radii, initial = [], [], [], [], []
        for item in selected:
            points = np.asarray(shape_polygon(data['pieces'][item['item_id']]), dtype=float)
            center = (points.min(0) + points.max(0))/2
            local = points-center
            poly = Polygon(local)
            if not poly.is_valid:
                rec['error'] = 'invalid source polygon'; return None, rec
            expanded = poly.buffer(.515/np.cos(np.pi/16), resolution=4)
            verts = np.asarray(expanded.exterior.coords[:-1])
            if np.sum(verts[:,0]*np.roll(verts[:,1],-1)-verts[:,1]*np.roll(verts[:,0],-1)) < 0:
                verts = verts[::-1]
            angle = np.deg2rad(item['transformation']['rotation'])
            c,s = np.cos(angle), np.sin(angle)
            radius = max(1., np.linalg.norm(local,axis=1).max())
            xy = center @ np.array([[c,s],[-s,c]]) + item['transformation']['translation']
            centers.append(center); raw.append(poly); padded.append(verts); radii.append(radius)
            initial.append([*xy, angle*radius])
        radii = np.asarray(radii)
        state = np.asarray(initial)
        pitch = L*k/target
        state[:,0] = np.mod(state[:,0], pitch)
        if worker:
            state[:,:2] += rng.normal(0, min(5.,pitch*.035), (m,2))
            state[:,2] += rng.normal(0, .04, m)*radii
        state[:,0] = np.clip(state[:,0],0,pitch)
        # Include all images that can collide even for pieces spanning cells.
        q = max(1,int(math.ceil(2*max(radii)/(.70*pitch)))+1)
        if q > 12:
            rec['skipped']='too many periodic images'; return None,rec
        images = np.arange(-q,q+1)
        rr = np.ascontiguousarray(np.tile(radii,len(images)))
        verts = np.ascontiguousarray(np.concatenate(padded*len(images)))
        offsets = np.asarray([0]+list(np.cumsum([len(p) for p in padded]*len(images))), dtype=np.int32)
        half=.515

        def materialize(current, p):
            nonlocal best,best_length
            geometries=[]
            for i in range(m):
                geometries.append(affinity.translate(affinity.rotate(raw[i],current[i,2]/radii[i],origin=(0,0),use_radians=True),*current[i,:2]))
            boxes=np.asarray([g.bounds for g in geometries])
            phases=[0.]+list(np.mod(boxes[:,0],p)+1e-7)
            for phase in phases:
                if time.perf_counter() >= deadline-.02: raise _End()
                rec['phases']+=1
                shifts=-np.floor((boxes[:,0]-phase)/p)*p
                out=[]; taken=Counter(); extent=[]
                for cycle in range(int(math.ceil(target/k))):
                    for i,item in enumerate(selected):
                        iid=item['item_id']
                        if taken[iid]>=counts[iid]: continue
                        taken[iid]+=1
                        angle=current[i,2]/radii[i]; c,s=np.cos(angle),np.sin(angle)
                        trans=current[i,:2]-centers[i] @ np.array([[c,s],[-s,c]])
                        trans[0]+=shifts[i]+cycle*p
                        new=copy.deepcopy(item)
                        new['transformation']=dict(rotation=float(np.rad2deg(angle)),translation=trans.tolist())
                        out.append(new); extent.append((boxes[i,0]+shifts[i]+cycle*p,boxes[i,2]+shifts[i]+cycle*p))
                left=min(a for a,b in extent); length=max(b for a,b in extent)-left
                if len(out)==len(placed) and length<best_length:
                    for item in out: item['transformation']['translation'][0]-=left
                    best,best_length=out,float(length)
        try:
            for stage in range(7):
                if time.perf_counter()>=deadline-.08: break
                best_penalty=float('inf'); feasible=None
                def evaluate(flat):
                    nonlocal best_penalty,feasible
                    if time.perf_counter()>=deadline-.35: raise _End()
                    cur=flat.reshape(m,3)
                    copies=np.tile(cur,(len(images),1))
                    copies[:,0]+=np.repeat(images*pitch,m)+(q+2)*pitch
                    copies[:,:2]+=half
                    value,gradient=analytic.kernel_evaluate(kernel,offsets,verts,rr,np.ascontiguousarray(copies),(2*q+5)*pitch,W+2*half,10.)
                    rec['evaluations']+=1
                    if value<best_penalty:
                        best_penalty=float(value)
                        if value<1e-12: feasible=cur.copy()
                    return value,gradient.reshape(len(images),m,3).sum(0).ravel()
                bounds=[b for i in range(m) for b in ((0.,pitch),(-max(radii),W+max(radii)),(None,None))]
                timed_out=False
                try:
                    result=minimize(evaluate,state.ravel(),jac=True,method='L-BFGS-B',bounds=bounds,options=dict(maxiter=180,maxls=20,ftol=1e-13,gtol=1e-7,maxcor=10))
                    state=result.x.reshape(m,3)
                except _End:
                    timed_out=True
                    rec['deadline']=True
                rec['penalty']=best_penalty
                if feasible is not None:
                    state=feasible; materialize(state,pitch)
                    if best_length<=L+1e-8: break
                if timed_out: break
                # Continuation; a failed aggressive restart relaxes its pitch.
                factor=.985 if feasible is not None else (1.012 if stage<2 else .995)
                state[:,0]*=factor; pitch*=factor
        except _End:
            rec['deadline']=True
        except Exception as exc:
            rec['error']=type(exc).__name__+': '+str(exc)[:180]
        rec['finite_length']=best_length if math.isfinite(best_length) else None
        return best,rec
    with threadpool_limits(limits=1):
        with ThreadPoolExecutor(max_workers=3) as pool:
            results=list(pool.map(run,range(3)))
    best=None; length=float('inf')
    for candidate,rec in results:
        diag['runs'].append(rec)
        span=rec.get('finite_length')
        if candidate is not None and span is not None and span<length:
            best,length=candidate,span
    diag.update(elapsed_s=time.perf_counter()-started,finite_length=length if best else None)
    # Full finite sheet, exact inventory and unchanged checker remain caller gates.
    return best
