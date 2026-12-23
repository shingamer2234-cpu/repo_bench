"""Budgeted boundary cavity relocation. Caller must apply the original checker.

Whole pieces and kit counts are preserved. A ghost-copy overlap objective at
97% of the original pitch breaks equal-span ties in favour of repeatable edges;
it is only a search objective, never a certificate of periodic feasibility.
"""
import copy
import time

from shapely import affinity
from shapely.ops import unary_union


def improve(data, blocks, deadline, seed, diag):
    import sblocks as sb

    start = time.perf_counter()
    end = min(float(deadline), start + 4.0)
    sep = max(1.001, float(getattr(sb, 'SEP', 1.021)))
    width = float(data['W'])
    diag.update(method='boundary_cavity', seed=int(seed), trials=0, moves=0,
                attempts=[], valid_certificate='caller_required')
    extra = []
    eligible = sorted((b for b in blocks if 1 < len(b['items']) <= 100),
                      key=lambda b: (b['length']/b['k'], len(b['items'])))[:3]
    for bi, block in enumerate(eligible):
        if time.perf_counter() >= end:
            break
        slot = min(end, time.perf_counter() +
                   (end-time.perf_counter())/(len(eligible)-bi))
        items = copy.deepcopy(block['items'])
        shapes = [sb.shape_at(data, it) for it in items]
        if any(g.is_empty or not g.is_valid for g in shapes):
            continue
        original = max(g.bounds[2] for g in shapes)-min(g.bounds[0] for g in shapes)
        pitch = original*.97 + sep

        def score(gs):
            lo = min(g.bounds[0] for g in gs)
            span = max(g.bounds[2] for g in gs)-lo
            # Buffered overlap measures contact obstruction at a fixed target
            # seam. Buffers are scoring-only; distance tests below are exact.
            left = [g for g in gs if g.bounds[0] < lo+original*.35]
            right = [g for g in gs if g.bounds[2] > lo+original*.65]
            a = unary_union(right).buffer(sep*.5)
            b = affinity.translate(unary_union(left).buffer(sep*.5), pitch, 0)
            obstruction = a.intersection(b).area/max(1., width)
            return (span + .1*obstruction, span, sum(g.bounds[0] for g in gs))

        current = score(shapes)
        initial_score = current[0]
        moved = 0
        # Prioritise the exposed boundary, then sweep the opposite side.
        order = sorted(range(len(shapes)), key=lambda i: shapes[i].bounds[2], reverse=True)[:12]
        for i in order:
            if time.perf_counter() >= slot:
                break
            g = shapes[i]
            x0,y0,x1,y1 = g.bounds
            others = [s for j,s in enumerate(shapes) if j != i]
            obstacle = unary_union(others)
            lo = min(s.bounds[0] for s in shapes)
            hi = max(s.bounds[2] for s in shapes)
            ys = {y0, 0., max(0., width-(y1-y0))}
            # Contacts above/below existing pieces provide cavity entrances,
            # rather than restricting search to infinitesimal local steps.
            for s in sorted(others, key=lambda s: abs(s.bounds[2]-x0))[:10]:
                ys.update((s.bounds[3]+sep, s.bounds[1]-sep-(y1-y0)))
            best = None
            for y in sorted(ys, key=lambda y: abs(y-y0)):
                if time.perf_counter() >= slot:
                    break
                if y < 0 or y+(y1-y0) > width+1e-8:
                    continue
                xs = {lo, x0}
                for s in others:
                    if s.bounds[3]+sep >= y and s.bounds[1]-sep <= y+y1-y0:
                        xs.update((s.bounds[2]+sep, s.bounds[0]-sep-(x1-x0)))
                for x in sorted(xs):
                    if time.perf_counter() >= slot:
                        break
                    if x < lo-1e-8 or x+x1-x0 > hi+1e-8:
                        continue
                    trial = affinity.translate(g, x-x0, y-y0)
                    diag['trials'] += 1
                    if trial.distance(obstacle) < sep:
                        continue
                    # A feasible cavity seed is slid left to exact contact.
                    a, b = lo, x
                    for _ in range(12):
                        if b-a < .002 or time.perf_counter() >= slot:
                            break
                        mid = (a+b)*.5
                        t = affinity.translate(g, mid-x0, y-y0)
                        if t.distance(obstacle) >= sep:
                            b = mid
                        else:
                            a = mid
                    trial = affinity.translate(g, b-x0, y-y0)
                    gs = shapes.copy()
                    gs[i] = trial
                    sc = score(gs)
                    if sc < current and (best is None or sc < best[0]):
                        best = (sc, trial, b-x0, y-y0)
            if best is not None:
                current, shapes[i], dx, dy = best
                tr = items[i]['transformation']['translation']
                tr[0] += dx
                tr[1] += dy
                moved += 1
        diag['moves'] += moved
        if moved:
            xmin = min(g.bounds[0] for g in shapes)
            length = max(g.bounds[2] for g in shapes)-xmin
            for it in items:
                it['transformation']['translation'][0] -= xmin
            # Discard stale Sparrow raw_solution: it describes the old layout.
            extra.append(dict(k=int(block['k']), items=items, length=float(length)))
        diag['attempts'].append(dict(k=int(block['k']), before=original,
                                     after=current[1], moves=moved,
                                     objective_before=initial_score,
                                     objective_after=current[0]))
    diag['elapsed'] = time.perf_counter()-start
    diag['reason'] = 'candidates' if extra else 'no_improvement'
    return extra
