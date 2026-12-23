"""Evidence-driven joint finite-cell / conflict-pose controller.

The mutable candidate pool and bottleneck feedback cross both directions on
 every round. No search failure is treated as an infeasibility certificate.
"""
import copy
import importlib.util
import math
from pathlib import Path
import time
from collections import Counter

from shapely.geometry import Polygon


def _module(name):
    try:
        return __import__(__package__ + '.' + name, fromlist=[name])
    except (ImportError, TypeError):
        spec = importlib.util.spec_from_file_location('_joint_' + name, Path(__file__).with_name(name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


def _measure(data, items, api, deadline):
    """Check balanced complete kits and rigid geometry, including oversize strips."""
    if not items:
        return None
    q = [int(p['quantity']) for p in data['pieces']]
    if not q or min(q) <= 0:
        return None
    counts = Counter(it['item_id'] for it in items)
    n = counts[0] // q[0]
    if n < 1 or counts != Counter({i:n*v for i,v in enumerate(q)}):
        return None
    shapes = []
    for it in items:
        if time.perf_counter() >= deadline:
            return None
        tr = it['transformation']
        g = Polygon(api.core.transform(data['pieces'][it['item_id']]['vertices'], tr['rotation'], tr['translation']))
        if not g.is_valid or g.is_empty or not all(math.isfinite(v) for v in g.bounds):
            return None
        x0,y0,x1,y1 = g.bounds
        if x0 < -1e-7 or y0 < -1e-7 or y1 > data['W']+1e-7:
            return None
        shapes.append((g.bounds,g))
    shapes.sort(key=lambda pair:pair[0][0])
    active = []
    for bounds,g in shapes:
        if time.perf_counter() >= deadline:
            return None
        active = [(b,h) for b,h in active if b[2]+1.0003 >= bounds[0]]
        for b,h in active:
            if b[3]+1.0003 < bounds[1] or bounds[3]+1.0003 < b[1]:
                continue
            if g.distance(h) < 1.0003:
                return None
        active.append((bounds,g))
    return n,max(b[2] for b,g in shapes)


def _next_target(best_n, first, upper, feedback, round_no):
    """Geometric finite-sheet evidence encourages jumps; scarcity backs off."""
    base = max(first,best_n+1)
    deficits = feedback.get('deficits', {})
    missing = sum(max(0,float(v)) for v in deficits.values()) if isinstance(deficits,dict) else 0
    capacity = feedback.get('capacity',feedback.get('kits',0))
    try:
        capacity = int(capacity)
    except (ValueError,TypeError,OverflowError):
        capacity = 0
    if round_no % 3 == 2:
        jump = 1  # Revisit n+1 even after a distant failed target.
    elif capacity > best_n:
        jump = min(8,max(1,capacity-best_n))
    elif missing:
        jump = 1 if round_no % 2 else 2
    else:
        jump = (1,2,4,8)[round_no % 4]
    return min(upper,max(base,best_n+jump))


def _compact(data,items,api,deadline,log):
    """Rigid contact slides with exact pair distances; retain every safe move."""
    from shapely import affinity
    out = copy.deepcopy(items)
    gs = [Polygon(api.core.transform(data['pieces'][it['item_id']]['vertices'],
                  it['transformation']['rotation'],it['transformation']['translation'])) for it in out]
    bounds = [g.bounds for g in gs]
    checks = 0
    for sweep in range(3):
        for axis in (0,1,0):
            for j in sorted(range(len(gs)),key=lambda j:bounds[j][axis]):
                if time.perf_counter() >= deadline:
                    log['slide_checks'] = checks
                    return out
                g = gs[j]; b = bounds[j]; room = b[axis]
                if room <= 1e-5:
                    continue
                # Only neighbors whose perpendicular intervals can interact.
                other = 1-axis
                neighbors = [(h,hb) for k,(h,hb) in enumerate(zip(gs,bounds)) if k != j and
                             hb[other+2]+1.0003 >= b[other] and
                             b[other+2]+1.0003 >= hb[other]]
                def valid(shift):
                    nonlocal checks
                    moved = affinity.translate(g,**({'xoff':-shift} if axis == 0 else {'yoff':-shift}))
                    mb = moved.bounds
                    for h,hb in neighbors:
                        if time.perf_counter() >= deadline:
                            return False
                        if hb[axis+2]+1.0003 < mb[axis] or mb[axis+2]+1.0003 < hb[axis]:
                            continue
                        checks += 1
                        if moved.distance(h) < 1.0003:
                            return False
                    return True
                # Probe disconnected contact intervals, then refine a safe one.
                shift = 0.
                for factor in (1.,.75,.5,.25,.125,.0625):
                    trial = room*factor
                    if valid(trial):
                        shift = trial
                        break
                lo,hi = shift,min(room,shift+room*.125)
                for _ in range(12):
                    if time.perf_counter() >= deadline:
                        break
                    mid = (lo+hi)/2
                    if valid(mid):
                        lo = mid
                    else:
                        hi = mid
                shift = lo
                if shift > 1e-6:
                    gs[j] = affinity.translate(g,**({'xoff':-shift} if axis == 0 else {'yoff':-shift}))
                    bounds[j] = gs[j].bounds
                    out[j]['transformation']['translation'][axis] -= shift
    log['slide_checks'] = checks
    return out


def search(data,blocks,items,target,deadline,seed,api,log,extras=None):
    start = time.perf_counter()
    shared = extras if isinstance(extras,dict) else {}
    shared.setdefault('pool',[]); shared.setdefault('feedback',{})
    upper = max(target,int(shared.get('upper',target))); shared['upper'] = upper
    log.update(ran=False,reason='no_candidate',rounds=[],kits=0,length=math.inf)
    if start >= deadline or not data.get('pieces') or any('radius' in p for p in data['pieces']):
        return None
    best = None; best_n = 0; best_length = math.inf
    near = None; near_length = math.inf
    candidates = []
    def retain(candidate):
        nonlocal best,best_n,best_length,near,near_length
        measured = _measure(data,candidate,api,deadline)
        if measured is None:
            return
        n,length = measured
        if n > target and length > data['L']+1e-7:
            # A distant target can still yield a useful n+1 handoff. Keep the
            # leftmost required copies of every type; removal stays collision safe.
            quotas = {i:target*int(p['quantity']) for i,p in enumerate(data['pieces'])}
            reduced = []
            for it in sorted(candidate,key=lambda it:it['transformation']['translation'][0]):
                i = it['item_id']
                if quotas[i] > 0:
                    reduced.append(it); quotas[i] -= 1
            retain(reduced)
        if length <= data['L']+1e-7 and (n,-length) > (best_n,-best_length):
            best,best_n,best_length = copy.deepcopy(candidate),n,length
            shared['incumbent'] = best
        if n == target and length < near_length:
            near,near_length = copy.deepcopy(candidate),length
        if n >= target and length <= data['L']*1.12:
            candidates.append((length/n,copy.deepcopy(candidate)))
    for candidate in (shared.get('incumbent'),items):
        retain(candidate)
    available = max(0,deadline-time.perf_counter())
    # Substantial calls replace fragmented restarts. A receives all B evidence.
    for turn,(name,fraction) in enumerate((('cellpack',.28),('poses',.51))):
        now = time.perf_counter()
        if deadline-now <= .025 or best_n >= upper:
            break
        wanted = _next_target(best_n,target,upper,shared['feedback'],turn)
        # Scarcity means price n+1 first; finite capacity supports a larger jump.
        deficits = shared['feedback'].get('deficits',{})
        if deficits and sum(max(0,v) for v in deficits.values()) > len(data['pieces']):
            wanted = min(upper,max(target,best_n+1))
        sublog = {}; shared['feedback']['requested_target'] = wanted
        candidate = _module(name).search(data,blocks,near or items,wanted,
                         min(deadline-.02,now+available*fraction),seed+104729*turn,api,sublog,shared)
        retain(candidate)
        if candidate:
            shared['pool'].append(copy.deepcopy(candidate))
        log['rounds'].append(dict(engine=name,target=wanted,detail=sublog,
                                  evidence=copy.deepcopy(shared['feedback'])))
        log['ran'] = True
    # Complete partial pools can hold a graph solution not returned by a jump.
    for candidate in shared['pool'][-16:]:
        if time.perf_counter() >= deadline-.03:
            break
        retain(candidate)
    seen = set()
    for _,candidate in sorted(candidates,key=lambda c:c[0]):
        if time.perf_counter() >= deadline-.025:
            break
        key = tuple((it['item_id'],it['transformation']['rotation'],
                     tuple(it['transformation']['translation'])) for it in candidate)
        if key in seen:
            continue
        seen.add(key)
        compacted = _compact(data,candidate,api,deadline-.015,log)
        retain(compacted)
        if best_n >= target:
            break
    if best_n >= target:
        result = best; log.update(kits=best_n,length=best_length,reason='joint_complete')
    else:
        # Handoff the improved exact-target strip, including <1% excess for C3.
        result = near; log.update(kits=target if near else 0,length=near_length,
                                  reason='near_strip' if near else 'incumbent_preserved')
    log.update(incumbent_kits=best_n,seconds=time.perf_counter()-start,
               tight_strip=near is not None and data['L'] < near_length <= 1.01*data['L'])
    return result
