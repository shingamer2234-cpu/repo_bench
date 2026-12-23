"""Synthetic geometry only; no benchmark/solver execution."""
import importlib.util
import math
from pathlib import Path
import time
import types
import unittest
from collections import Counter

spec = importlib.util.spec_from_file_location('pose_module', Path(__file__).with_name('poses.py'))
poses = importlib.util.module_from_spec(spec)
spec.loader.exec_module(poses)


def transform(vertices, angle, translation):
    a = math.radians(angle); c,s = math.cos(a),math.sin(a)
    return [[c*x-s*y+translation[0],s*x+c*y+translation[1]] for x,y in vertices]


API = types.SimpleNamespace(core=types.SimpleNamespace(transform=transform))


def item(i,x,y=0):
    return dict(item_id=i,transformation=dict(rotation=0.,translation=[x,y]))


class PoseTest(unittest.TestCase):
    def data(self, quantities=(1,), length=10):
        return dict(L=length,W=2,pieces=[dict(quantity=q,vertices=[[0,0],[2,0],[2,2],[0,2]]) for q in quantities])

    def run_search(self,data,items,target,extras=None,budget=.3):
        log = {}
        out = poses.search(data,[],items,target,time.perf_counter()+budget,3,API,log,extras)
        return out,log

    def test_complete_simultaneous_quotas(self):
        out,log = self.run_search(self.data((1,1)),None,1,{'pool':[[item(0,0),item(1,3.1)]]})
        self.assertIsNotNone(out)
        self.assertEqual(Counter(it['item_id'] for it in out),{0:1,1:1})
        self.assertLessEqual(log['length'],10)

    def test_incumbent_and_added_pose(self):
        out,log = self.run_search(self.data(),None,2,{'incumbent':[item(0,0)],'pool':[[item(0,3.1)]]})
        self.assertEqual(len(out),2)
        self.assertEqual(log['kits'],2)

    def test_conflicting_quotas_impossible(self):
        out,log = self.run_search(self.data((1,1),2),None,1,{'pool':[[item(0,0),item(1,0)]]})
        self.assertIsNone(out)
        self.assertGreater(log['edges'],0)

    def test_shortened_near_strip(self):
        out,log = self.run_search(self.data(length=4.98),[item(0,0),item(0,3.1)],2,budget=.7)
        self.assertIsNotNone(out)
        self.assertEqual(log['reason'],'target_oversize')
        self.assertLess(log['length'],5.03)
        self.assertTrue(log['shortened'])

    def test_original_oversize_not_returned(self):
        out,log = self.run_search(self.data(length=4.9),[item(0,0),item(0,3.1)],2)
        self.assertIsNone(out)

    def test_contact_slides_into_sheet(self):
        out,log = self.run_search(self.data(length=5.05),[item(0,0),item(0,3.08)],2,budget=.6)
        self.assertIsNotNone(out)
        self.assertLess(log['length'],5.05)
        self.assertTrue(log['shortened'])
        self.assertGreater(log['contact_slides'],0)

    def test_baseline_gap_retained(self):
        out,log = self.run_search(self.data(length=5.021),[item(0,0),item(0,3.021)],2)
        self.assertIsNotNone(out)
        self.assertEqual(log['dangling_edges'],0)

    def test_unavailable_higher_targets_do_not_stop_base(self):
        out,log = self.run_search(self.data(length=5.05),None,2,
                                  {'upper':50,'pool':[[item(0,0),item(0,3.01)]]},budget=.4)
        self.assertIsNotNone(out)
        self.assertEqual(log['kits'],2)
        self.assertGreater(log.get('attempts',0),4)

    def test_expired_budget(self):
        start=time.perf_counter()
        out,_ = self.run_search(self.data(),None,1,budget=-1)
        self.assertIsNone(out)
        self.assertLess(time.perf_counter()-start,.1)


if __name__ == '__main__':
    unittest.main()
