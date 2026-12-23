"""Synthetic orchestration checks; no solver, library, input data or network."""
import importlib.util
import json
from pathlib import Path
import sys
import threading
import time
import types
import unittest

spec = importlib.util.spec_from_file_location('multi', Path(__file__).with_name('multi.py'))
multi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(multi)


class MultiTest(unittest.TestCase):
    def setUp(self):
        self.old = sys.modules.get('analytic')

    def tearDown(self):
        if self.old is None:
            sys.modules.pop('analytic', None)
        else:
            sys.modules['analytic'] = self.old

    def call(self, fn, budget=.3):
        sys.modules['analytic'] = types.SimpleNamespace(optimize=fn)
        return multi.optimize({}, [{'item_id': 0}], 1, time.perf_counter()+budget, 42, None)

    def test_three_diverse_seeds_and_aggregate(self):
        barrier = threading.Barrier(3)
        def backend(data, placed, target, deadline, seed, shape_polygon, stop_event=None):
            barrier.wait(timeout=1)
            return placed, dict(feasible=True, attempts=1, evaluations=3,
                                rotations=2, minimum_penalty=0., final_length=20 if seed == 0 else 10)
        out, diag = self.call(backend)
        self.assertIsNotNone(out)
        self.assertEqual(len({r['seed'] for r in diag['runs']}), 3)
        self.assertEqual(diag['evaluations'], 9)
        self.assertNotEqual(diag['selected_start'], 0)
        json.dumps(diag, allow_nan=False)

    def test_infeasible_not_returned(self):
        def backend(*args):
            return args[1], dict(feasible=False, minimum_penalty=1)
        out, diag = self.call(backend)
        self.assertIsNone(out)
        self.assertFalse(diag['feasible'])

    def test_exception_isolated(self):
        def backend(data, placed, target, deadline, seed, shape_polygon):
            if seed == 0:
                raise RuntimeError('mock failure')
            return placed, dict(feasible=True, minimum_penalty=0.)
        out, diag = self.call(backend)
        self.assertIsNotNone(out)
        self.assertTrue(any('error' in r for r in diag['runs']))

    def test_cooperative_early_exit(self):
        barrier = threading.Barrier(3)
        def backend(data, placed, target, deadline, seed, shape_polygon, stop_event=None):
            barrier.wait(timeout=1)
            if seed == 0:
                return placed, dict(feasible=True, minimum_penalty=0.)
            while not stop_event.is_set() and time.perf_counter() < deadline:
                time.sleep(.001)
            return None, dict(feasible=False)
        out, diag = self.call(backend, 1.)
        self.assertIsNotNone(out)
        self.assertLess(diag['elapsed_s'], .5)

    def test_expired_no_backend(self):
        def backend(*args):
            self.fail('expired request invoked backend')
        out, diag = self.call(backend, -.01)
        self.assertIsNone(out)
        self.assertEqual(diag['attempts'], 0)

    def test_deadline(self):
        def backend(data, placed, target, deadline, seed, shape_polygon, stop_event=None):
            while time.perf_counter() < deadline and not stop_event.is_set():
                time.sleep(.001)
            return None, dict(feasible=False)
        _, diag = self.call(backend, .05)
        self.assertLess(diag['elapsed_s'], .3)


if __name__ == '__main__':
    unittest.main()
