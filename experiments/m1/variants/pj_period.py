"""Deadline bounded periodic seam optimisation of complete C1 kit motifs."""
import copy
import math
import time

import numpy as np
import shapely
from shapely import affinity
from scipy.optimize import minimize

SEP = 1.0002


class _Expired(Exception):
    pass


def _motif(data, block, deadline, record):
    import sblocks as sb
    base = [sb.shape_at(data, it) for it in block['items']]
    boxes = np.asarray([g.bounds for g in base])
    span = float(boxes[:, 2].max() - boxes[:, 0].min())
    initial = span + SEP
    # Seam pieces and interior representatives move together. Small motifs expose
    # every piece, letting an inner bottleneck yield as the repeat pitch shrinks.
    order = np.argsort(boxes[:, 0] + boxes[:, 2])
    active = (list(range(len(base))) if len(base) <= 12 else
              sorted(set(order[:3].tolist() + order[-3:].tolist() +
                         [int(order[len(order)//3]), int(order[2*len(order)//3])])))
    pos = {i: j for j, i in enumerate(active)}
    travel = np.asarray([.18 * initial if i in pos else 0. for i in range(len(base))])
    lower = .60 * initial
    images = int(math.ceil((span + 2 * travel.max() + SEP) / lower))
    masks = []
    for image in range(images + 1):
        mask = (boxes[None, :, 0] - travel[None, :] + image * lower <=
                boxes[:, None, 2] + travel[:, None] + SEP)
        if image == 0:
            mask = np.triu(mask & mask.T, 1)
        masks.append(np.where(mask))
    x0 = np.r_[initial, np.zeros(2 * len(active))]
    best = x0.copy()
    calls = 0
    cache = [None, None]

    def constraints(v):
        nonlocal best, calls
        if time.perf_counter() >= deadline:
            raise _Expired()
        if cache[0] is not None and np.array_equal(v, cache[0]):
            return cache[1]
        calls += 1
        shapes = [affinity.translate(g, v[1+2*pos[i]], v[2+2*pos[i]])
                  if i in pos else g for i, g in enumerate(base)]
        bounds = np.asarray([g.bounds for g in shapes])
        arr = np.asarray(shapes, dtype=object)
        out = [bounds[:, 1], float(data['W']) - bounds[:, 3]]
        for image, (ii, jj) in enumerate(masks):
            if not len(ii):
                continue
            shift = image * float(v[0])
            # Bounding box distances avoid GEOS calls for distant pairs.
            gaps = np.maximum.reduce((bounds[jj, 0]+shift-bounds[ii, 2],
                                      bounds[ii, 0]-bounds[jj, 2]-shift,
                                      bounds[jj, 1]-bounds[ii, 3],
                                      bounds[ii, 1]-bounds[jj, 3]))
            near = np.where(gaps < SEP)[0]
            if len(near):
                left = arr[ii[near]]
                right = np.asarray([affinity.translate(shapes[j], shift, 0)
                                    for j in jj[near]], dtype=object) if image else arr[jj[near]]
                dist = shapely.distance(left, right)
                overlap = dist <= 0
                if overlap.any():
                    dist[overlap] = -np.sqrt(shapely.area(shapely.intersection(
                        left[overlap], right[overlap])))
                gaps[near] = dist
            out.append(gaps - SEP)
        c = np.concatenate(out)
        if c.min(initial=0.) >= -1e-8 and v[0] < best[0]:
            best = v.copy()
        cache[:] = [v.copy(), c]
        return c

    try:
        # Probe rigid interlocking first: cheap and useful even under tiny budgets.
        for fraction in (.99, .97, .94, .90, .85, .80, .70, .60):
            trial = x0.copy()
            trial[0] *= fraction
            constraints(trial)
        start = best.copy()
        bounds = [(lower, initial)]
        for i in active:
            bounds.extend([(-travel[i], travel[i]),
                           (-boxes[i, 1], float(data['W'])-boxes[i, 3])])
        minimize(lambda v: v[0], start, method='SLSQP', bounds=bounds,
                 constraints=[dict(type='ineq', fun=constraints)],
                 options=dict(maxiter=45, ftol=1e-7, eps=.002))
    except _Expired:
        record['deadline'] = True
    record.update(evaluations=calls, initial_pitch=initial, pitch=float(best[0]))
    motif = copy.deepcopy(block['items'])
    for i, j in pos.items():
        tr = motif[i]['transformation']['translation']
        motif[i]['transformation']['translation'] = [float(tr[0]+best[1+2*j]),
                                                     float(tr[1]+best[2+2*j])]
    return motif, float(best[0])


def improve(data, blocks, deadline, seed, diag):
    """Return geometry-ready blocks; caller retains the original checker gate.

    seed is accepted for a common caller API; this deterministic search uses no RNG.
    Whole motifs always contain complete kits, including when pieces cross cells.
    """
    import sblocks as sb
    diag.update(attempts=[], emitted=0)
    result = []
    ranked = sorted((b for b in blocks if b.get('items') and len(b['items']) <= 160),
                    key=lambda b: (not b.get('_joint'),float(b['length']) / int(b['k'])))[:3]
    for index, block in enumerate(ranked):
        remaining = deadline - time.perf_counter()
        if remaining <= .04:
            break
        end = time.perf_counter() + remaining / (len(ranked)-index)
        record = dict(k=int(block['k']), joint=bool(block.get('_joint')))
        diag['attempts'].append(record)
        try:
            motif, pitch = _motif(data, block, end-.015, record)
            if time.perf_counter() >= deadline:
                break
            boxes = [sb.shape_at(data, it).bounds for it in motif]
            # A cyclic cut can shorten the finite end cap without clipping pieces.
            best = None
            for phase in [0.] + [b[0] % pitch + 1e-7 for b in boxes]:
                shifts = [-math.floor((b[0]-phase)/pitch)*pitch for b in boxes]
                left = min(b[0]+s for b, s in zip(boxes, shifts))
                width = max(b[2]+s for b, s in zip(boxes, shifts))-left
                if best is None or width < best[0]:
                    best = width, left, shifts
            width, left, shifts = best
            # Keep a usable repeated supercell even if a single finite cell grows.
            for repeats in (1, 2, 3, 4, 8):
                if repeats*len(motif) > 1200 or time.perf_counter() >= deadline:
                    break
                length = width + (repeats-1)*pitch
                if length/repeats >= float(block['length'])-1e-5:
                    continue
                items = []
                for cycle in range(repeats):
                    for it, shift in zip(motif, shifts):
                        new = copy.deepcopy(it)
                        tr = new['transformation']['translation']
                        new['transformation']['translation'] = [float(tr[0]+shift-left+cycle*pitch), float(tr[1])]
                        items.append(new)
                result.append(dict(k=int(block['k'])*repeats, items=items,
                                   length=float(length), raw_solution=None))
            record['finite_span'] = float(width)
        except Exception as exc:
            record['error'] = type(exc).__name__ + ': ' + str(exc)[:180]
    diag['emitted'] = len(result)
    return result
