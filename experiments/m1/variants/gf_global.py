"""Global sheet feasibility: polygon overlap relaxation with movable XY/angles.

No simulator/checker changes. Native evaluation releases the GIL; three threads
explore different continuation paths, sharing only an early-success event.
"""
import copy
import importlib.util
from pathlib import Path
import threading
import time
from concurrent.futures import ThreadPoolExecutor


def improve(data, placed, target, blocks, deadline, seed, diag):
    import numpy as np
    from scipy.optimize import minimize
    from shapely.geometry import Polygon
    from shapely import affinity
    from shapely.strtree import STRtree
    from threadpoolctl import threadpool_limits
    import pj_host as host

    start = time.perf_counter()
    diag.update(strategy='global all-piece XY-angle continuation and basin escape',
                workers=3, pieces=len(placed), target=target, feasible=False)
    if not placed or start >= deadline - .1:
        return None
    stop = threading.Event()
    class Halt(Exception):
        pass
    def check():
        if stop.is_set() or time.perf_counter() >= deadline - .08:
            raise Halt()
    try:
        # Load this frozen kernel wrapper by path; do not alter sys.path or host.
        path = Path(__file__).resolve().parents[2] / 'm790' / 'frozen' / 'analytic.py'
        if not path.exists():
            path = Path(__file__).resolve().parent / 'analytic.py'
        spec = importlib.util.spec_from_file_location('_gf_global_analytic', path)
        backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backend)
        library, function = backend.load_kernel()
        shape_polygon = host.sb.core.shape_polygon
        L, W = float(data['L']), float(data['W'])
        raw, padded, centers, radii, initial = [], [], [], [], []
        allowance = .515
        pad = (allowance + 1e-7) / np.cos(np.pi / 16)
        for item in placed:
            check()
            pts = np.asarray(shape_polygon(data['pieces'][item['item_id']]), dtype=float)
            center = (pts.min(axis=0) + pts.max(axis=0)) / 2
            poly = Polygon(pts - center)
            if not poly.is_valid or poly.is_empty or poly.area <= 0:
                raise ValueError('invalid polygon')
            expanded = poly.buffer(pad, resolution=4)
            if expanded.geom_type != 'Polygon' or expanded.interiors:
                raise ValueError('unsupported buffered polygon')
            coords = np.asarray(expanded.exterior.coords[:-1], dtype=float)
            if np.sum(coords[:, 0]*np.roll(coords[:, 1], -1)-coords[:, 1]*np.roll(coords[:, 0], -1)) < 0:
                coords = coords[::-1]
            radius = max(1., float(np.linalg.norm(pts-center, axis=1).max()))
            a = np.deg2rad(float(item['transformation']['rotation']))
            rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
            xy = center @ rot + np.asarray(item['transformation']['translation'])
            raw.append(poly); padded.append(coords); centers.append(center)
            radii.append(radius); initial.append([*xy, a*radius])
        initial = np.asarray(initial)
        radii = np.ascontiguousarray(radii, dtype=np.float64)
        centers = np.asarray(centers)
        offsets = np.asarray([0]+list(np.cumsum([len(p) for p in padded])), dtype=np.int32)
        vertices = np.ascontiguousarray(np.concatenate(padded), dtype=np.float64)
        n = len(placed)
        def geometries(state):
            return [affinity.translate(affinity.rotate(raw[i], state[i, 2]/radii[i],
                    origin=(0, 0), use_radians=True), *state[i, :2]) for i in range(n)]
        bounds = np.asarray([p.bounds for p in geometries(initial)])
        extent = max(L, float(bounds[:, 2].max()))
    except Halt:
        return None
    except Exception as exc:
        diag['error'] = type(exc).__name__ + ': ' + str(exc)
        return None

    def run(worker):
        rng = np.random.default_rng((int(seed)+104729*(worker+1)) & 0xffffffff)
        info = dict(worker=worker, evaluations=0, attempts=0, minimum_penalty=None)
        best, best_score = None, float('inf')
        state = initial.copy()
        # Starts span direct compression, gradual squeeze, and a mirrored layout.
        if worker == 2:
            state[:, 0] = extent - state[:, 0]
            state[:, 1] = W - state[:, 1]
            state[:, 2] += np.pi*radii
        if worker != 1:
            state[:, 0] *= L/extent
        if worker:
            state[:, :2] += rng.normal(0, .75, (n, 2))
            state[:, 2] += rng.normal(0, 1., n)
        def evaluate(current, length, weight):
            check()
            shifted = np.ascontiguousarray(current.reshape(n, 3)).copy()
            shifted[:, :2] += allowance
            value, gradient = backend.kernel_evaluate(function, offsets, vertices,
                radii, shifted, length+2*allowance, W+2*allowance, weight)
            info['evaluations'] += 1
            if not np.isfinite(value) or not np.all(np.isfinite(gradient)):
                raise ValueError('nonfinite global objective')
            return value, gradient
        def valid(candidate):
            check()
            polys = geometries(candidate)
            bb = np.asarray([p.bounds for p in polys])
            if not (np.all(bb[:, :2] >= -1e-8) and np.all(bb[:, 2:] <= [L+1e-8, W+1e-8])):
                return False
            pairs = STRtree(polys).query(polys, predicate='dwithin', distance=1.0001)
            left, right = pairs[:, pairs[0] < pairs[1]]
            return all(polys[i].distance(polys[j]) >= 1.0001 for i, j in zip(left, right))
        try:
            cycle = 0
            while True:
                check()
                # Only the gradual start spends time in the relaxed container.
                lengths = [extent-(extent-L)*f for f in (.4, .75, 1.)] if worker == 1 and cycle == 0 else [L]
                for length in lengths:
                    for weight in ((2., 20.) if cycle % 2 == 0 else (40., 5., 20.)):
                        check()
                        info['attempts'] += 1
                        def objective(flat):
                            nonlocal best, best_score
                            v, g = evaluate(flat, length, weight)
                            # Keep a common weight for comparable incumbent scores.
                            if length == L and weight == 20. and v < best_score:
                                best_score, best = v, flat.reshape(n, 3).copy()
                            return v, g.ravel()
                        result = minimize(objective, state.ravel(), jac=True, method='L-BFGS-B',
                            options=dict(maxiter=180, maxls=20, maxcor=12, ftol=1e-13, gtol=2e-7))
                        state = result.x.reshape(n, 3).copy()
                        if length == L:
                            score, gradient = evaluate(state, L, 20.)
                            if score < best_score:
                                best_score, best = score, state.copy()
                            if score < 1e-9 and valid(state):
                                stop.set()
                                info.update(feasible=True, minimum_penalty=float(score))
                                return state, info
                cycle += 1
                # Reset near the best basin, then move its highest-stress contacts.
                state = best.copy() if best is not None else state
                _, gradient = evaluate(state, L, 20.)
                stress = np.linalg.norm(gradient, axis=1)
                k = max(2, min(n, n//8+1))
                ids = np.argsort(stress)[-k:]
                amplitude = (.6, 1.8, 4., 8.)[(cycle+worker)%4]
                state[ids, :2] += rng.normal(0, amplitude, (len(ids), 2))
                state[ids, 2] += rng.normal(0, amplitude*1.5, len(ids))
                if cycle % 3 == 0:
                    # Coherent spatial-band shear breaks jammed strip seams.
                    cut = rng.uniform(.15*L, .85*L)
                    band = np.abs(state[:, 0]-cut) < max(2*radii.mean(), .08*L)
                    state[band, 1] += rng.choice([-1., 1.])*amplitude
                if cycle % 5 == 0:
                    # A full-layout continuation escape can cross a tight jam.
                    state[:, 0] *= 1. + min(.04, (extent/L-1)*.5)
                    state[:, 1] += rng.normal(0, amplitude*.25, n)
        except Halt:
            pass
        except Exception as exc:
            info['error'] = type(exc).__name__ + ': ' + str(exc)
        info['minimum_penalty'] = float(best_score) if np.isfinite(best_score) else None
        return None, info

    results = []
    with threadpool_limits(limits=1):
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(run, w) for w in range(3)]
            for future in futures:
                results.append(future.result())
    diag['runs'] = [info for _, info in results]
    diag['elapsed_s'] = time.perf_counter()-start
    for state, info in results:
        if state is None:
            continue
        out = copy.deepcopy(placed)
        for i, item in enumerate(out):
            a = state[i, 2]/radii[i]
            rotation = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
            item['transformation'] = dict(rotation=float(np.rad2deg(a)),
                translation=(state[i, :2]-centers[i]@rotation).tolist())
        diag.update(feasible=True, selected_worker=info['worker'])
        return out
    return None
