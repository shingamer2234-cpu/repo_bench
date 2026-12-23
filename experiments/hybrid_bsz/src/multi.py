"""Affinity-matched cooperative multi-start for analytic.optimize (Wave 4).

Improvements over frozen `solver/parity_i1/multi.py`:
  1. Matches worker count to real CPU affinity (`len(cores)`) — eliminates thread contention
     on 2-vCPU runners while scaling cleanly to 3 CPUs on 3-CPU contest machines.
  2. Supports up to 6 diverse Homotopy starts (0 = unperturbed + 5 seeded starts) so fast
     `libfast_v2.so` (sweep-and-prune) explores multiple basins and stops immediately on first
     feasible layout!
"""
import copy
import importlib
import inspect
import math
import os
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from threadpoolctl import threadpool_limits


def _seeds(seed, count=6):
    base = int(seed) & 0x7FFFFFFF
    salts = (0x13579B, 0x2468AC, 0x3579BD, 0x468ACE, 0x579BDF)
    out = [0]
    for s in salts[: max(0, int(count) - 1)]:
        out.append(((base ^ s) % 2147483646) + 1)
    return out


def optimize(data, placed, target, deadline, seed, shape_polygon, *, max_starts=6):
    started = time.perf_counter()
    try:
        cores = sorted(os.sched_getaffinity(0))[:3]
    except AttributeError:
        cores = []
    n_workers = max(1, min(3, len(cores) if cores else (os.cpu_count() or 1)))
    prof = (os.environ.get("BOLT_PROFILE") or "120s").strip().lower()
    n_starts = max(n_workers, min(int(max_starts), 6 if prof in ("300s", "300", "finals", "aggressive") else 3))

    diag = dict(
        attempts=0,
        evaluations=0,
        rotations=0,
        minimum_penalty=None,
        elapsed_s=0.0,
        feasible=False,
        workers=n_workers,
        starts_planned=n_starts,
        runs=[],
        strategy="affinity-matched homotopy multistart",
    )
    if not placed or started >= deadline:
        diag["elapsed_s"] = time.perf_counter() - started
        diag["deadline"] = started >= deadline
        return None, diag

    backend = importlib.import_module("analytic")
    accepts_stop = "stop_event" in inspect.signature(backend.optimize).parameters
    worker_deadline = deadline - min(0.15, (deadline - started) * 0.03)
    stop = threading.Event()
    seeds = _seeds(seed, count=n_starts)

    def run(index, run_seed):
        if stop.is_set() or time.perf_counter() >= worker_deadline:
            return None, {"skipped": True}
        old_affinity = None
        try:
            if cores:
                old_affinity = os.sched_getaffinity(0)
                os.sched_setaffinity(0, {cores[index % len(cores)]})
            # Cap each individual start so remaining starts get a chance if one stalls
            rem = worker_deadline - time.perf_counter()
            wave_slots = max(1, math.ceil((n_starts - index) / n_workers))
            per_start_cap = max(4.0, rem / wave_slots) if index < n_starts - n_workers else rem
            start_dl = min(worker_deadline, time.perf_counter() + per_start_cap)
            kwargs = dict(stop_event=stop) if accepts_stop else {}
            return backend.optimize(
                data, copy.deepcopy(placed), target, start_dl, run_seed, shape_polygon, **kwargs
            )
        finally:
            if old_affinity is not None:
                os.sched_setaffinity(0, old_affinity)

    results = []
    with threadpool_limits(limits=1):
        pool = ThreadPoolExecutor(max_workers=n_workers, thread_name_prefix="packing")
        futures = {pool.submit(run, i, s): (i, s) for i, s in enumerate(seeds)}
        pending = set(futures)
        try:
            while pending and time.perf_counter() < deadline:
                done, pending = wait(
                    pending,
                    timeout=max(0.0, deadline - time.perf_counter()),
                    return_when=FIRST_COMPLETED,
                )
                for future in sorted(done, key=lambda f: futures[f][0]):
                    index, run_seed = futures[future]
                    try:
                        candidate, info = future.result()
                        info = dict(info)
                    except Exception as exc:
                        candidate, info = None, {"error": type(exc).__name__ + ": " + str(exc)}
                    info.update(start=index, seed=run_seed)
                    results.append((index, candidate, info))
                    if candidate is not None and len(candidate) == len(placed) and info.get("feasible") is True:
                        stop.set()
            stop.set()
        finally:
            pool.shutdown(wait=True, cancel_futures=True)

        recorded = {r[0] for r in results}
        for future, (index, run_seed) in futures.items():
            if index not in recorded and future.done() and not future.cancelled():
                try:
                    candidate, info = future.result()
                    results.append((index, candidate, dict(info, start=index, seed=run_seed)))
                except Exception as exc:
                    results.append((index, None, dict(start=index, seed=run_seed, error=str(exc))))

    best = None
    best_key = (float("inf"), float("inf"), 999)
    for index, candidate, info in sorted(results):
        if info.get("skipped"):
            continue
        diag["runs"].append(info)
        for name in ("attempts", "evaluations", "rotations"):
            diag[name] += int(info.get(name, 0))
        penalty = info.get("minimum_penalty")
        if isinstance(penalty, (int, float)) and math.isfinite(penalty):
            diag["minimum_penalty"] = (
                penalty if diag["minimum_penalty"] is None else min(diag["minimum_penalty"], penalty)
            )
        if candidate is not None and len(candidate) == len(placed) and info.get("feasible") is True:
            lengths = [float(x) for x in info.get("finite_lengths", []) if math.isfinite(float(x))]
            extent = info.get("final_length", lengths[-1] if lengths else float("inf"))
            key = (float(extent), float(penalty) if penalty is not None else float("inf"), index)
            if len(candidate) == len(placed) and key < best_key:
                best, best_key = candidate, key
                diag["selected_start"] = index

    diag.update(
        feasible=best is not None,
        elapsed_s=time.perf_counter() - started,
        deadline=time.perf_counter() >= deadline,
        cooperative_stop=accepts_stop,
    )
    return best, diag
