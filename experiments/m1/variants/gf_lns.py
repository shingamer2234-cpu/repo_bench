"""Spatial destroy/repair LNS; feasibility remains subject to the caller's checker."""
import copy
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from threadpoolctl import threadpool_limits


def improve(data, placed, target, blocks, deadline, seed, diag):
    """Rearrange multiple C1-scale regions, preserving every input item identity.

    Each of three chains repairs substantially changed positions/orientations
    using the existing analytic polygon kernel. No C1/checker settings change.
    Absolute deadlines and cooperative cancellation are checked by that backend.
    """
    started = time.perf_counter()
    diag.update(strategy='multi-region destroy/analytic repair', workers=3,
                attempts=0, feasible=False, runs=[])
    if not placed or deadline - started < .3:
        diag['elapsed_s'] = time.perf_counter() - started
        return None
    import analytic
    import pj_host

    shape_polygon = pj_host.sb.core.shape_polygon
    L, W = float(data['L']), float(data['W'])
    centers = []
    for item in placed:
        pts = np.asarray(shape_polygon(data['pieces'][item['item_id']]), dtype=float)
        centers.append((pts.min(axis=0) + pts.max(axis=0)) / 2)
    centers = np.asarray(centers)
    widths = [float(b['length']) for b in (blocks or [])
              if isinstance(b, dict) and float(b.get('length', 0)) > 0]
    region_width = min(L, max(.18 * L, 2 * float(np.median(widths)))) if widths else .4 * L
    stop = threading.Event()
    end = deadline - min(.12, .02 * (deadline - started))

    def unpack(items):
        angles = np.deg2rad([float(i['transformation']['rotation']) for i in items])
        c, s = np.cos(angles), np.sin(angles)
        xy = np.asarray([i['transformation']['translation'] for i in items], dtype=float)
        xy = xy + np.column_stack((c * centers[:, 0] - s * centers[:, 1],
                                   s * centers[:, 0] + c * centers[:, 1]))
        return xy, angles

    def pack(items, xy, angles):
        result = copy.deepcopy(items)
        c, s = np.cos(angles), np.sin(angles)
        trans = xy - np.column_stack((c * centers[:, 0] - s * centers[:, 1],
                                      s * centers[:, 0] + c * centers[:, 1]))
        for i, item in enumerate(result):
            item['transformation'] = dict(rotation=float(np.rad2deg(angles[i])),
                                          translation=trans[i].tolist())
        return result

    def destroy(items, rng, mode):
        xy, angles = unpack(items)
        # Compress centres into the target box before changing the contact graph.
        span = max(L, float(xy[:, 0].max()))
        xy[:, 0] *= L / span
        anchor = float(rng.uniform(0, max(0., L - region_width)))
        selected = np.flatnonzero((xy[:, 0] >= anchor) &
                                  (xy[:, 0] <= anchor + region_width))
        # A thin region can miss items: include nearest neighbours and pieces
        # from a second spatial region to make this a multi-block move.
        nsel = min(len(items), max(4, int(.22 * len(items))))
        if len(selected) < nsel:
            selected = np.argsort(np.abs(xy[:, 0] - (anchor + region_width / 2)))[:nsel]
        if mode == 0:
            # Permute entire item poses between two distant regions. Rotation
            # belongs to the receiving item, not its old source-shape origin.
            far = np.argsort(np.abs(xy[:, 0] - (anchor + region_width / 2)))[-max(2, nsel // 2):]
            selected = np.unique(np.concatenate((selected, far)))
            slots = xy[selected].copy()
            xy[selected] = slots[rng.permutation(len(selected))]
            angles[selected] += rng.choice([-math.pi / 2, math.pi / 2, math.pi], len(selected))
        elif mode == 1:
            # Reverse the selected band in x and rotate its individual pieces;
            # unlike rigid block translation this changes neighbour relations.
            low, high = xy[selected, 0].min(), xy[selected, 0].max()
            xy[selected, 0] = low + high - xy[selected, 0]
            angles[selected] += math.pi
            order = rng.permutation(selected)
            xy[selected, 1] = xy[order, 1].copy()
        else:
            # Rebuild a destroyed patch on staggered rows, with randomized
            # orientation. Global repair can exchange space with adjacent blocks.
            count = len(selected)
            cols = max(1, int(math.ceil(math.sqrt(count * region_width / max(W, 1.)))))
            rows = max(1, int(math.ceil(count / cols)))
            order = rng.permutation(selected)
            for k, i in enumerate(order):
                row, col = divmod(k, cols)
                xy[i] = [anchor + region_width * ((col + .5 + .2 * (row % 2)) / cols),
                         W * ((row + .5) / rows)]
            angles[selected] += rng.choice([0., math.pi / 2, math.pi, -math.pi / 2], count)
        return pack(items, xy, angles), len(selected)

    def chain(index):
        rng = np.random.default_rng((int(seed) + 104729 * (index + 1)) & 0xffffffff)
        current, best_score, attempts = placed, math.inf, []
        candidate = None
        iteration = 0
        while time.perf_counter() < end - .15 and not stop.is_set():
            mode = (index + iteration) % 3
            # Keep one less disruptive restart after each large patch rebuild.
            base = current if iteration % 4 != 3 else placed
            warm, destroyed = destroy(base, rng, mode)
            remaining = end - time.perf_counter()
            run_end = min(end, time.perf_counter() + min(7., max(1., remaining / 2)))
            moved, info = analytic.optimize(data, warm, target, run_end,
                int(rng.integers(1, 2**30)), shape_polygon, stop_event=stop)
            penalty = info.get('minimum_penalty')
            finite = isinstance(penalty, (int, float)) and math.isfinite(penalty)
            feasible = moved is not None and len(moved) == len(placed) and info.get('feasible') is True
            attempts.append(dict(iteration=iteration, mode=mode, destroyed=destroyed,
                penalty=float(penalty) if finite else None, feasible=feasible,
                evaluations=int(info.get('evaluations', 0)), error=info.get('error')))
            if feasible:
                candidate = moved
                stop.set()
                break
            if moved is not None and finite and penalty < best_score:
                current, best_score = moved, float(penalty)
            iteration += 1
        return index, candidate, attempts

    results = []
    # Limit native BLAS once process-wide; every kernel call uses just one CPU.
    with threadpool_limits(limits=1):
        with ThreadPoolExecutor(max_workers=3, thread_name_prefix='gf-lns') as pool:
            futures = [pool.submit(chain, i) for i in range(3)]
            for i, future in enumerate(futures):
                try:
                    results.append(future.result())
                except Exception as exc:
                    diag['runs'].append(dict(worker=i, error=type(exc).__name__ + ': ' + str(exc)))
    answer = None
    for i, candidate, attempts in sorted(results):
        diag['runs'].append(dict(worker=i, attempts=attempts))
        diag['attempts'] += len(attempts)
        if answer is None and candidate is not None:
            answer = candidate
            diag['selected_worker'] = i
    diag.update(feasible=answer is not None, elapsed_s=time.perf_counter() - started,
                deadline=time.perf_counter() >= deadline, region_width=float(region_width))
    return answer
