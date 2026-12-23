"""Adaptive periodic rigid-polygon packing and finite-sheet cropping.

Research branch only. Cells are containers for poses, not polygon boundaries:
individual pieces may cross either lattice face. All intersecting periodic images
are checked, including images beyond the immediate eight neighbors.
"""
import copy
import math
import random
import time
from collections import Counter

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

GAP = 1.027


class Budget(Exception):
    pass


def _check(end):
    if time.perf_counter() >= end:
        raise Budget()


def _item(i, angle, x, y):
    return dict(item_id=i, transformation=dict(rotation=float(angle), translation=[float(x), float(y)]))


def _geom(data, it, api):
    t = it['transformation']
    return Polygon(api.core.transform(data['pieces'][it['item_id']]['vertices'], t['rotation'], t['translation']))


def _near(a, b):
    x, y, X, Y = a.bounds
    u, v, U, V = b.bounds
    return not (X + GAP < u or U + GAP < x or Y + GAP < v or V + GAP < y)


def _images(a, b, lattice):
    """Integer image range from inverse-transformed expanded difference AABB."""
    x, y, X, Y = a.bounds
    u, v, U, V = b.bounds
    inv = np.linalg.inv(lattice)
    corners = np.array([[x-U-GAP, y-V-GAP], [x-U-GAP, Y-v+GAP],
                        [X-u+GAP, y-V-GAP], [X-u+GAP, Y-v+GAP]]) @ inv.T
    lo = np.ceil(corners.min(axis=0)-1e-9).astype(int)
    hi = np.floor(corners.max(axis=0)+1e-9).astype(int)
    for i in range(lo[0], hi[0]+1):
        for j in range(lo[1], hi[1]+1):
            yield i, j


def _valid(gs, lattice, end, log):
    if np.linalg.det(lattice) <= 1e-6:
        return False
    for i, a in enumerate(gs):
        for j in range(i, len(gs)):
            b = gs[j]
            for u, v in _images(a, b, lattice):
                _check(end)
                if i == j and (u == v == 0):
                    continue
                shift = lattice @ np.array([u, v])
                h = affinity.translate(b, *shift)
                if _near(a, h):
                    log['distance_tests'] = log.get('distance_tests', 0)+1
                    if a.distance(h) < GAP:
                        return False
    return True


def _seed(data, api, rng, mode, end, deficits):
    """Build complementary mixed groups by contact, without naming shapes.

    Unequal groups emerge from shuffled insertion order; a two-kit supercell
    permits groups with different type ratios and independent orientations.
    """
    mult = 2 if mode % 3 == 2 else 1
    order = [i for i,p in enumerate(data['pieces']) for _ in range(int(p['quantity'])*mult)]
    if mode:
        rng.shuffle(order)
    else:
        order.sort(key=lambda i: -deficits.get(i, deficits.get(str(i), 0)))
    out, gs = [], []
    for i in order:
        _check(end)
        best = None
        for angle in ([0.,180.,90.,270.] if mode < 2 else [rng.randrange(24)*15.,rng.randrange(24)*15.,0.,180.]):
            it = _item(i, angle, 0, 0)
            g = _geom(data, it, api)
            x,y,X,Y = g.bounds
            g = affinity.translate(g,-x,-y)
            if not gs:
                choices=[(0.,0.)]
            else:
                # Slides along existing geometry expose complementary pockets.
                right=max(h.bounds[2] for h in gs)+GAP+1e-4
                top=max(h.bounds[3] for h in gs)
                choices=[]
                for yy in np.linspace(0,max(top,Y-y),11):
                    safe=right
                    # First-contact branch; never assume distance monotonicity.
                    for xx in np.linspace(right,0,22):
                        _check(end)
                        h=affinity.translate(g,float(xx),float(yy))
                        if any(_near(h,q) and h.distance(q)<GAP+1e-4 for q in gs):
                            continue
                        safe=float(xx)
                    choices.append((safe,float(yy)))
                choices.append((0.,top+GAP+1e-4))
            for xx,yy in choices:
                h=affinity.translate(g,xx,yy)
                w=max([h.bounds[2]]+[q.bounds[2] for q in gs])
                ht=max([h.bounds[3]]+[q.bounds[3] for q in gs])
                score=w*ht*(1+.08*abs(math.log(max(w/ht,1e-9))))
                if best is None or score<best[0]:
                    best=(score,_item(i,angle,xx-x,yy-y),h)
        out.append(best[1]); gs.append(best[2])
    w=max(g.bounds[2] for g in gs)+GAP+1e-4
    h=max(g.bounds[3] for g in gs)+GAP+1e-4
    return out,gs,np.array([[w,0.],[0.,h]])


def _crop(data, poses, gs, lattice, length, phase, end):
    """Keep whole pieces on a finite sheet; no polygon clipping."""
    sheet=Polygon([(0,0),(length,0),(length,data['W']),(0,data['W'])])
    shift=lattice @ np.array(phase)
    out=[]
    for it,g in zip(poses,gs):
        moved=affinity.translate(g,*shift)
        for u,v in _images(sheet,moved,lattice):
            _check(end)
            delta=shift+lattice @ np.array([u,v])
            x,y,X,Y=g.bounds
            x+=delta[0]; X+=delta[0]; y+=delta[1]; Y+=delta[1]
            if x>=-1e-8 and y>=-1e-8 and X<=length+1e-8 and Y<=data['W']+1e-8:
                t=it['transformation']; tr=t['translation']
                out.append(_item(it['item_id'],t['rotation'],tr[0]+delta[0],tr[1]+delta[1]))
    return out


def _balance(data, out, cap):
    counts=Counter(it['item_id'] for it in out)
    n=min([cap]+[counts[i]//int(p['quantity']) for i,p in enumerate(data['pieces'])])
    need={i:n*int(p['quantity']) for i,p in enumerate(data['pieces'])}
    selected=[]
    for it in out:
        if need[it['item_id']]>0:
            selected.append(it); need[it['item_id']]-=1
    return n,selected,counts


def _periodic(g, lattice, end, log):
    """A fixed motif needs union/image tests rather than quadratic part tests."""
    if np.linalg.det(lattice) < g.area:
        return False
    for u,v in _images(g,g,lattice):
        _check(end)
        if u<0 or (u==0 and v<=0):
            continue
        dx,dy=lattice @ np.array([u,v])
        log['distance_tests']+=1
        if g.distance(affinity.translate(g,float(dx),float(dy)))<GAP:
            return False
    return True


def _native_seed(data, seq, api, end):
    """Retain proven heterogeneous C1 adjacency, including interleaved borders."""
    if not seq or len(seq)>80:
        return None
    poses=copy.deepcopy(seq); gs=[]
    for it in poses:
        _check(end)
        g=_geom(data,it,api)
        if any(_near(g,h) and g.distance(h)<1.025 for h in gs):
            return None
        gs.append(g)
    x=min(g.bounds[0] for g in gs); y=min(g.bounds[1] for g in gs)
    for it in poses:
        it['transformation']['translation'][0]-=x
        it['transformation']['translation'][1]-=y
    gs=[affinity.translate(g,-x,-y) for g in gs]
    return poses,gs


def _rotate_seed(poses,gs,angle):
    a=math.radians(angle); c,s=math.cos(a),math.sin(a)
    pp=copy.deepcopy(poses)
    for it in pp:
        t=it['transformation']; x,y=t['translation']
        t['translation']=[c*x-s*y,s*x+c*y]; t['rotation']+=angle
    return pp,[affinity.rotate(g,angle,origin=(0,0)) for g in gs]


def _phase_events(gs,lattice):
    """Include exact whole-piece boundary alignments, not only quarter phases."""
    inv=np.linalg.inv(lattice); events=[(0.,0.),(.5,.5),(.25,.75),(.75,.25)]
    for g in gs[:10]:
        x,y,_,_=g.bounds
        phase=inv @ np.array([-x+1e-6,-y+1e-6])
        events.append(tuple(phase % 1.))
    return list(dict.fromkeys(events))


def _complement_pair(poses,gs,end):
    """Opposite orientations with freely interleaved borders in a supercell."""
    a=unary_union(gs); x,y,X,Y=a.bounds
    w=X-x+GAP; h=Y-y+GAP
    pp,gg=_rotate_seed(poses,gs,180.); b=unary_union(gg)
    bx,by,_,_=b.bounds; best=None
    for fx in (.25,.5,.75,0.,1.,-.25):
        for fy in (.25,.5,.75,0.,1.,-.25):
            _check(end)
            dx=x-bx+fx*w; dy=y-by+fy*h
            moved=affinity.translate(b,dx,dy)
            if a.distance(moved)<GAP:
                continue
            xx,yy,XX,YY=moved.bounds
            box=(max(X,XX)-min(x,xx)+GAP)*(max(Y,YY)-min(y,yy)+GAP)
            if best is None or box<best[0]:
                best=(box,dx,dy)
    if best is None:
        return None
    _,dx,dy=best
    for it in pp:
        t=it['transformation']['translation']; t[0]+=dx; t[1]+=dy
    return poses+pp,gs+[affinity.translate(g,dx,dy) for g in gg]


def search(data,blocks,items,target,deadline,seed,api,log,extras=None):
    start=time.perf_counter(); end=min(deadline,start+24.)
    log.update(ran=False,kits=0,length=float('inf'),distance_tests=0,cells=0,
               max_finite_kits=0,seed_sources=0,lattice_samples=0)
    pieces=data['pieces']; rng=random.Random(seed)
    if not pieces or target<1 or any('radius' in p or int(p['quantity'])<=0 for p in pieces):
        return None
    shapes=[Polygon(p['vertices']) for p in pieces]
    if any(not g.is_valid or g.area<=0 for g in shapes):
        return None
    extras=extras if isinstance(extras,dict) else {}
    feedback=extras.setdefault('feedback',{}); pool=extras.setdefault('pool',[])
    upper=int(extras.get('upper',1000000))
    if upper<target:
        return None
    best=None; best_score=(-1,0,-float('inf')); best_evidence=(-1,-1.)
    ranked_pool=[]; seeds=[]; log['ran']=True

    def retain(poses,gs,lattice):
        nonlocal best,best_score,best_evidence
        for phase in _phase_events(gs,lattice):
            _check(end)
            out=_crop(data,poses,gs,lattice,data['L'],phase,end)
            n,balanced,counts=_balance(data,out,upper)
            density=sum(shapes[i].area*counts[i] for i in range(len(pieces)))/(data['L']*data['W'])
            log['max_finite_kits']=max(log['max_finite_kits'],n)
            feedback['capacity']=max(feedback.get('capacity',0),n)
            evidence=(n,density)
            if evidence>best_evidence:
                best_evidence=evidence
                feedback.update(deficits={i:max(0,target*int(p['quantity'])-counts[i]) for i,p in enumerate(pieces)},
                                density=density,boundary_losses={i:counts[i]-n*int(p['quantity']) for i,p in enumerate(pieces)})
                log['boundary_losses']=dict(feedback['boundary_losses'])
            # Keep improving finite crops, replacing stale early pools.
            if out and (len(ranked_pool)<8 or evidence>ranked_pool[-1][0]):
                ranked_pool.append((evidence,out)); ranked_pool.sort(key=lambda a:a[0],reverse=True)
                del ranked_pool[8:]
                incoming=[seq for seq in pool if all(seq is not candidate for _,candidate in ranked_pool)]
                pool[:]=[candidate for _,candidate in ranked_pool]+incoming[:8]
            if n>=target:
                length=max(_geom(data,it,api).bounds[2] for it in balanced)
                score=(1,n,-length)
                if score>best_score:
                    best,best_score=balanced,score; log.update(kits=n,length=length)
        if best_score[0]<1:
            out=_crop(data,poses,gs,lattice,data['L']*1.12,(0.,0.),end)
            n,balanced,_=_balance(data,out,target)
            if n==target:
                length=max(_geom(data,it,api).bounds[2] for it in balanced)
                score=(int(length<=data['L']+1e-8),n if length<=data['L']+1e-8 else 0,-length)
                if score>best_score:
                    best,best_score=balanced,score; log.update(kits=n,length=length)

    try:
        # C1 motifs first: sorting by material density avoids wasting the entire
        # budget generating a loose rectangular seed from scratch.
        sequences=[b.get('items',[]) for b in blocks]
        for seq in (items,extras.get('incumbent')):
            if seq:
                need={i:int(p['quantity']) for i,p in enumerate(pieces)}; subset=[]
                for it in seq:
                    i=it['item_id']
                    if need.get(i,0)>0:
                        subset.append(it); need[i]-=1
                if not any(need.values()):
                    sequences.append(subset)
        for seq in sequences:
            native=_native_seed(data,seq,api,end)
            if native:
                pp,gg=native; g=unary_union(gg); x,y,X,Y=g.bounds
                seeds.append((g.area/((X-x+GAP)*(Y-y+GAP)),pp,gg))
        seeds.sort(key=lambda a:a[0],reverse=True); seeds=seeds[:5]
        if not seeds and sum(int(p['quantity']) for p in pieces)<=12:
            pp,gg,_=_seed(data,api,rng,0,end,feedback.get('deficits',{}))
            seeds.append((0.,pp,gg))
        if seeds and len(seeds[0][1])<=18:
            paired=_complement_pair(seeds[0][1],seeds[0][2],end)
            if paired:
                pp,gg=paired; g=unary_union(gg); x,y,X,Y=g.bounds
                density=g.area/((X-x+GAP)*(Y-y+GAP))
                if density>seeds[0][0]+1e-5:
                    seeds.append((density,pp,gg)); seeds.sort(key=lambda a:a[0],reverse=True)
        log['seed_sources']=len(seeds)
        for _,pp,gg in seeds:
            for angle in (0.,90.,45.,135.):
                _check(end)
                poses,gs=_rotate_seed(pp,gg,angle); g=unary_union(gs)
                x,y,X,Y=g.bounds; w=X-x+GAP+.001; h=Y-y+GAP+.001
                local_end=min(end,time.perf_counter()+max(.25,(end-start)/max(4,len(seeds)*4)))
                winners=[]
                try:
                    for fy in (1.,.75,.5,.9,.6,.4,.3):
                        for shear in (0.,.5,.25,.75,1/3,2/3):
                            # Sample the entire interval despite collisions: a
                            # farther feasible pocket can interlock concave cells.
                            for fx in (1.,.85,.7,.55,.4,.25,.925,.775,.625,.475):
                                _check(local_end)
                                lattice=np.array([[w*fx,w*shear],[0.,h*fy]])
                                log['lattice_samples']+=1
                                if _periodic(g,lattice,local_end,log):
                                    score=float(np.linalg.det(lattice))
                                    winners.append((score,lattice)); winners.sort(key=lambda a:a[0]); winners=winners[:8]
                except Budget:
                    _check(end)
                for _,candidate_lattice in winners[:3]:
                    log['cells']+=1
                    retain(poses,gs,candidate_lattice)
                # Independent poses may change topology before the next lattice
                # contraction, with large discrete rotations as well as slides.
                if winners and len(poses)<=18:
                    lattice=winners[0][1]; area=float(np.linalg.det(lattice))
                    for step in range(12):
                        _check(end)
                        p2=copy.deepcopy(poses); j=rng.randrange(len(poses)); t=p2[j]['transformation']
                        t['translation'][0]+=rng.uniform(-.15,.15)*w
                        t['translation'][1]+=rng.uniform(-.15,.15)*h
                        if step%3==0:
                            t['rotation']+=rng.choice([180.,90.,-15.,15.])
                        g2=list(gs); g2[j]=_geom(data,p2[j],api)
                        l2=lattice.copy(); axis=step%2; l2[:,axis]*=rng.choice([.7,.85,.95,1.])
                        l2[0,1]+=rng.uniform(-.12,.12)*w
                        if np.linalg.det(l2)<=area and _valid(g2,l2,end,log):
                            poses,gs,lattice=p2,g2,l2; area=float(np.linalg.det(l2)); retain(poses,gs,lattice)
    except Budget:
        pass
    log.update(seconds=time.perf_counter()-start,reason=('periodic_fit' if best_score[0]==1 else 'periodic_near') if best else 'no_complete_target')
    return best
