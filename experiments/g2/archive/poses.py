"""Bounded pose conflict graph with exact per-type kit quotas.

All edges use original rigid geometry distance. Failure on this finite pool
does not certify infeasibility. No external solver or subprocess is used.
"""
import copy
import math
import random
import time
from collections import Counter, defaultdict

from shapely.geometry import Polygon
from shapely import affinity

GAP = 1.0003


class Budget(Exception):
    pass


def _search(data, blocks, items, target, deadline, seed, api, log, extras=None):
    start = time.perf_counter()
    if extras is None:
        extras = {}
    rng = random.Random(seed)
    poses, geoms, edges, types = [], [], [], []
    seen, cells = {}, defaultdict(list)
    bytype = defaultdict(list)
    sources = [extras.get('incumbent') or [], items or []]
    sources += list(extras.get('pool') or [])
    sources += [b.get('items', []) for b in blocks]
    q = [int(p['quantity']) for p in data['pieces']]
    L, W = float(data['L']), float(data['W'])
    extent = float(extras.get('_extent', L))
    # Spatial hash broad phase; expanded boxes never miss a violating pair.
    cell = max(1., math.sqrt(L * W / max(1, sum(q) * target)))
    build_end = min(deadline - .02, start + max(0., deadline-start) * .55)
    limit = max(1800, len(sources[0]) + len(items or []) + 100)
    limit = min(limit, 7000)
    checks = 0
    feedback = extras.setdefault('feedback', {})
    fallback = None
    fallback_length = math.inf
    # Preserve a verified near strip for the continuous C3 repair stage.
    if items and Counter(int(it['item_id']) for it in items) == Counter({i:target*v for i,v in enumerate(q) if v}):
        gg = []
        valid = True
        for it in items:
            if time.perf_counter() >= build_end or 'radius' in data['pieces'][it['item_id']]:
                valid = False; break
            tr = it['transformation']
            g = Polygon(api.core.transform(data['pieces'][it['item_id']]['vertices'], tr['rotation'], tr['translation']))
            if g.is_empty or not g.is_valid:
                valid = False; break
            a,b,c,d = g.bounds
            if a < -1e-7 or b < -1e-7 or d > W+1e-7 or c > L+1e-7:
                valid = False; break
            for old in gg:
                if time.perf_counter() >= build_end or g.distance(old) < GAP:
                    valid = False; break
            if not valid:
                break
            gg.append(g)
        if valid:
            fallback = copy.deepcopy(items)
            fallback_length = max(g.bounds[2] for g in gg)

    def check(end=deadline):
        if time.perf_counter() >= end:
            raise Budget()

    def keys(bounds):
        a,b,c,d = bounds
        return ((x,y) for x in range(math.floor(a/cell), math.floor(c/cell)+1)
                for y in range(math.floor(b/cell), math.floor(d/cell)+1))

    def add(it):
        nonlocal checks
        check(build_end)
        i = int(it['item_id'])
        tr = it['transformation']; angle = float(tr['rotation'])
        xy = tuple(map(float, tr['translation']))
        key = (i, round(angle % 360, 7), round(xy[0], 6), round(xy[1], 6))
        if key in seen:
            return seen[key]
        if len(poses) >= limit:
            return None
        p = data['pieces'][i]
        if 'radius' in p:
            return None  # Polygon-only branch; other branches retain circles.
        g = Polygon(api.core.transform(p['vertices'], angle, list(xy)))
        if g.is_empty or not g.is_valid or g.area <= 0:
            return None
        a,b,c,d = g.bounds
        if a < -1e-7 or b < -1e-7 or c > extent+1e-7 or d > W+1e-7:
            return None
        near = set()
        for k in keys((a-GAP,b-GAP,c+GAP,d+GAP)):
            near.update(cells.get(k, ()))
        mask = 0
        index = len(poses)
        for j in near:
            check(build_end)
            checks += 1
            if g.distance(geoms[j]) < GAP:
                mask |= 1 << j
        # Commit reverse edges only once every exact test completed. A deadline
        # during construction cannot leave edges to a nonexistent graph node.
        rem = mask
        while rem:
            bit = rem & -rem; j = bit.bit_length()-1
            edges[j] |= 1 << index
            rem ^= bit
        poses.append(copy.deepcopy(it)); geoms.append(g); edges.append(mask)
        types.append(i); bytype[i].append(index); seen[key] = index
        for k in keys(g.bounds):
            cells[k].append(index)
        return index

    source_ids = []
    try:
        # Preserve whole incumbent before adding alternative native layouts.
        for seq in sources:
            ids = []
            for it in seq:
                idx = add(it)
                if idx is not None:
                    ids.append(idx)
            source_ids.append(list(dict.fromkeys(ids)))
        # Observed rotations plus quarter-turns; corner, edge and vertex anchors
        # change neighborhoods rather than repeating complete-kit blocks.
        observed = defaultdict(set)
        for it in poses:
            observed[it['item_id']].add(it['transformation']['rotation'])
        anchors = [(0.,0.,L,W)] + [g.bounds for g in geoms]
        rng.shuffle(anchors)
        for sweep in range(3):
            for i, p in enumerate(data['pieces']):
                if 'radius' in p:
                    continue
                angles = list(observed[i])[:8] + [0.,90.,180.,270.]
                for angle in dict.fromkeys(angles):
                    check(build_end)
                    g = Polygon(api.core.transform(p['vertices'], angle, [0.,0.]))
                    a,b,c,d = g.bounds; w,h = c-a,d-b
                    candidates = [(0.,0.),(L-w,0.),(0.,W-h),(L-w,W-h)]
                    for x0,y0,x1,y1 in anchors[:100]:
                        for x in (x0-w-GAP,x1+GAP,x0,x1-w):
                            for y in (y0,y1-h,y0-h-GAP,y1+GAP):
                                candidates.append((x,y))
                    # Concavity anchors use actual vertices at several safe
                    # directional offsets; the graph resolves all collisions.
                    for old in geoms[:40]:
                        for x,y in list(old.exterior.coords)[::max(1,len(old.exterior.coords)//6)]:
                            for vx,vy in list(g.exterior.coords)[:4]:
                                candidates.append((x-vx+a+GAP,y-vy+b))
                    rng.shuffle(candidates)
                    # Reserve capacity for every type and observed angle.
                    added = 0
                    for x,y in candidates:
                        before = len(poses)
                        add(dict(item_id=i, transformation=dict(rotation=angle, translation=[x-a,y-b])))
                        added += len(poses)-before
                        if len(poses) >= limit or added >= max(12,limit//max(1,len(q)*len(angles)*3)):
                            break
                if len(poses) >= limit:
                    break
            if len(poses) >= limit:
                break
    except Budget:
        pass
    graph_done = time.perf_counter()
    log.update(ran=True, poses=len(poses), edges=sum(e.bit_count() for e in edges)//2,
               graph_seconds=graph_done-start, distance_tests=checks,
               dangling_edges=sum((e >> len(poses)).bit_count() for e in edges))
    best = fallback; best_n = target if fallback else 0; best_length = fallback_length
    feedback_best = min(sum(q)*target, sum(feedback.get('deficits', {}).values()) if feedback.get('selected') else sum(q)*target)
    feedback['capacity'] = {i:len(bytype[i]) for i in range(len(q))}

    def accept(selected, n):
        nonlocal best,best_n,best_length,feedback_best
        counts = Counter(types[j] for j in selected)
        if any(counts[i] != q[i]*n for i in range(len(q))):
            return False
        mask = 0
        for j in selected:
            if edges[j] & mask:
                return False
            mask |= 1 << j
        length = max((geoms[j].bounds[2] for j in selected), default=0.)
        if n > target and length > L+1e-7:
            return False
        if n > best_n or (n == best_n and length < best_length):
            best = [copy.deepcopy(poses[j]) for j in selected]
            best_n,best_length = n,length
        if n == target:
            feedback_best = 0
            feedback.update(deficits={},selected=[copy.deepcopy(poses[j]) for j in sorted(selected)],
                            blockers=[],length=length,density=sum(geoms[j].area for j in selected)/(L*W))
        return True

    attempt = 0
    try:
        kit_area = sum(Polygon(p['vertices']).area*v for p,v in zip(data['pieces'],q) if 'radius' not in p)
        upper = max(target, min(int(extras.get('upper', target)),int(extent*W/max(kit_area,1e-9))))
        targets = list(dict.fromkeys([target] + [min(upper,target+k) for k in (1,3,7)]))
        attempt = 0
        while time.perf_counter() < deadline-.01 and poses:
            n = targets[attempt % len(targets)]
            quotas = [n*v for v in q]
            if any(len(bytype[i]) < quotas[i] for i in range(len(q))):
                attempt += 1
                if not any(all(len(bytype[i]) >= nn*q[i] for i in range(len(q))) for nn in targets):
                    break
                continue
            chosen = set(); mask = 0; count = [0]*len(q)
            # Multiple native layouts seed alternative exact independent sets.
            initial = source_ids[attempt % len(source_ids)] if source_ids else []
            initial = initial[:]
            if attempt:
                rng.shuffle(initial)
            for j in initial:
                if count[types[j]] < quotas[types[j]] and not (mask & edges[j]):
                    chosen.add(j); mask |= 1 << j; count[types[j]] += 1
            tabu = {}; best_missing = sum(quotas)-len(chosen); stale = 0
            for step in range(1400):
                check()
                missing = [i for i in range(len(q)) if count[i] < quotas[i]]
                if not missing:
                    accept(chosen,n)
                    break
                t = max(missing,key=lambda i: (quotas[i]-count[i])/max(1,len(bytype[i])))
                pool = bytype[t]
                sample = pool if len(pool) <= 160 else rng.sample(pool,160)
                scored = []
                for j in sample:
                    if j in chosen or tabu.get(j,-1) > step:
                        continue
                    conflicts = edges[j] & mask
                    cost = conflicts.bit_count()
                    # Simultaneous quotas: discourage ejecting a scarce type.
                    # Deficit-weighted pricing: ejecting the last scarce pose
                    # is expensive; dense placements toward the left are cheap.
                    scarcity = 0.
                    rem = conflicts
                    while rem:
                        bit = rem & -rem; k = bit.bit_length()-1
                        scarcity += 1./max(1,len(bytype[types[k]])-quotas[types[k]]+1)
                        rem ^= bit
                    a,b,c,d = geoms[j].bounds
                    density = geoms[j].area/max(1e-9,(c-a)*(d-b))
                    score = cost + .35*scarcity + .12*c/extent - .1*density + rng.random()*.3
                    scored.append((score,j,conflicts))
                if not scored:
                    break
                _,j,conflicts = min(scored)
                if conflicts.bit_count() > 4:
                    break
                while conflicts:
                    bit = conflicts & -conflicts; k = bit.bit_length()-1
                    chosen.remove(k); mask ^= bit; count[types[k]] -= 1
                    tabu[k] = step+rng.randint(2,8); conflicts ^= bit
                chosen.add(j); mask |= 1 << j; count[t] += 1
                deficit = sum(quotas)-len(chosen)
                if n == target and deficit < feedback_best:
                    feedback_best = deficit
                    blocker_mask = 0
                    for missing_type in range(len(q)):
                        if quotas[missing_type] > count[missing_type]:
                            for candidate in bytype[missing_type][:160]:
                                blocker_mask |= edges[candidate] & mask
                    feedback.update(deficits={i:quotas[i]-count[i] for i in range(len(q)) if quotas[i]>count[i]},
                                    blockers=[copy.deepcopy(poses[k]) for k in sorted(chosen) if (blocker_mask >> k)&1][:64],
                                    density=sum(geoms[k].area for k in chosen)/(L*W),
                                    selected=[copy.deepcopy(poses[k]) for k in sorted(chosen)])
                if deficit < best_missing:
                    best_missing = deficit; stale = 0
                else:
                    stale += 1
                if stale > 90:
                    # Eject across disconnected regions, retaining quotas as
                    # the shared objective rather than repairing one block.
                    for k in rng.sample(sorted(chosen),min(len(chosen),max(2,len(chosen)//12))):
                        chosen.remove(k); mask ^= 1 << k; count[types[k]] -= 1
                    stale = 0
            attempt += 1
        log['attempts'] = attempt
    except Budget:
        pass
    log['attempts'] = attempt
    log.update(kits=best_n,length=best_length,solve_seconds=time.perf_counter()-graph_done,
               best_deficit=feedback_best,
               seconds=time.perf_counter()-start,reason=('complete' if best_length <= L+1e-7 else 'target_oversize') if best else 'finite_pool_no_solution')
    return best


def _aligned(data, sequences, extent, api, end, log):
    """Native rigid poses aligned on both strip ends and recombined at seams.

    Contact sliding is constructive and checks every previously placed original
    polygon. These compacted layouts also seed the finite graph's independent
    sets, rather than forcing a difficult quota repair from random poses.
    """
    result = []
    slid = 0
    for seq in sequences:
        if time.perf_counter() >= end or not seq:
            break
        gs = []
        for it in seq:
            if time.perf_counter() >= end:
                return result
            p = data['pieces'][it['item_id']]
            if 'radius' in p:
                break
            tr = it['transformation']
            gs.append(Polygon(api.core.transform(p['vertices'],tr['rotation'],tr['translation'])))
        if len(gs) != len(seq):
            continue
        lo = min(g.bounds[0] for g in gs); hi = max(g.bounds[2] for g in gs)
        shifts = [-lo,extent-hi]
        variants = []
        for dx in shifts:
            out = copy.deepcopy(seq)
            for it in out:
                it['transformation']['translation'][0] += dx
            variants.append(out)
        result.extend(variants)
        # A seam's left and right parts keep their own neighbors, while graph
        # edges identify exactly which cross-seam poses require replacement.
        for fraction in (.25,.5,.75):
            seam = lo+(hi-lo)*fraction
            result.append([copy.deepcopy(variants[0 if (g.bounds[0]+g.bounds[2])/2 < seam else 1][j]) for j,g in enumerate(gs)])
        orders = [sorted(range(len(gs)),key=lambda j:gs[j].bounds[0]),
                  sorted(range(len(gs)),key=lambda j:(-gs[j].area/max(1e-9,(gs[j].bounds[2]-gs[j].bounds[0])*(gs[j].bounds[3]-gs[j].bounds[1])),gs[j].bounds[0]))]
        for order in orders:
            placed = []; out = []
            for j in order:
                if time.perf_counter() >= end:
                    log['contact_slides'] = slid
                    return result
                g = gs[j]; a,b,c,d = g.bounds
                # Preserve observed y/orientation; place against exact nearby
                # contours by a leftward scan then local contact refinement.
                relevant = [old for old in placed if not (old.bounds[3]+GAP <= b or d+GAP <= old.bounds[1])]
                high = max([0.]+[old.bounds[2]+GAP for old in relevant])
                safe = high
                def valid(x):
                    moved = affinity.translate(g,x-a,0.)
                    for old in relevant:
                        if time.perf_counter() >= end:
                            raise Budget()
                        if moved.distance(old) < GAP:
                            return False
                    return True
                try:
                    if valid(0.):
                        safe = 0.
                    else:
                        # Scan maintains a safe branch; refine the first
                        # collision without assuming monotonic concave geometry.
                        for k in range(1,17):
                            x = high*(1-k/16)
                            if valid(x):
                                safe = x
                            else:
                                bad = x
                                for _ in range(13):
                                    mid = (bad+safe)/2
                                    if valid(mid): safe = mid
                                    else: bad = mid
                                break
                except Budget:
                    log['contact_slides'] = slid
                    return result
                dx = safe-a+1e-7
                moved = affinity.translate(g,dx,0.)
                it = copy.deepcopy(seq[j]); it['transformation']['translation'][0] += dx
                placed.append(moved); out.append(it); slid += 1
            result.insert(0,out)
    log['contact_slides'] = slid
    return result


def search(data, blocks, items, target, deadline, seed, api, log, extras=None):
    start = time.perf_counter()
    if extras is None:
        extras = {}
    L = float(data['L'])
    budget = max(0.,deadline-start)
    source = [items or [],extras.get('incumbent') or []]+list(extras.get('pool') or [])[:6]
    aligned_log = {}
    aligned = _aligned(data,source,L,api,min(deadline,start+budget*.23),aligned_log)
    shared = dict(extras)
    shared['feedback'] = extras.setdefault('feedback',{})
    shared['pool'] = aligned+list(extras.get('pool') or [])
    first = {}
    split = start+budget*.78
    out = _search(data,blocks,items,target,min(deadline,split),seed,api,first,shared)
    log.update(first)
    log.update(aligned_log)
    log['aligned_layouts'] = len(aligned)
    original_length = math.inf
    if items:
        gg=[]
        for it in items:
            p=data['pieces'][it['item_id']]
            if 'radius' in p: break
            tr=it['transformation']; gg.append(Polygon(api.core.transform(p['vertices'],tr['rotation'],tr['translation'])))
        if len(gg)==len(items): original_length=max(g.bounds[2] for g in gg)
    log['input_length'] = original_length
    # Separate relaxed graph: only a genuinely shortened <=1% strip is exposed
    # to C3, never the unchanged oversized input.
    if out is None and time.perf_counter() < deadline-.03:
        relaxed = dict(shared); relaxed['_extent'] = L*1.01
        near_log = {}
        near = _search(data,blocks,items,target,deadline,seed+7919,api,near_log,relaxed)
        log['near_pass'] = near_log
        if near is not None and near_log['length'] < original_length-1e-5:
            out = near
            log.update(kits=near_log['kits'],length=near_log['length'],reason=near_log['reason'])
    log.update(seconds=time.perf_counter()-start,output_length=log.get('length',math.inf),
               shortened=bool(out and log.get('length',math.inf)<original_length-1e-5))
    return out
