import importlib.util
from pathlib import Path
from types import SimpleNamespace
import time
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('hybrid2_test',Path(__file__).with_name('hybrid.py'))
h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

def layout(n,spacing=2.1):
    return [dict(item_id=0,transformation=dict(rotation=0.,translation=[i*spacing,0.])) for i in range(n)]

class Tests(unittest.TestCase):
    def setUp(self):
        self.data=dict(L=5.,W=2.,pieces=[dict(quantity=1,vertices=[[0,0],[1,0],[1,1],[0,1]])])
        self.api=SimpleNamespace(core=SimpleNamespace(transform=lambda v,r,t:[[x+t[0],y+t[1]] for x,y in v]))
    def test_compact_exact_geometry(self):
        original=layout(3,2.12)
        out=h._compact(self.data,original,self.api,time.perf_counter()+1,{})
        measured=h._measure(self.data,out,self.api,time.perf_counter()+1)
        self.assertIsNotNone(measured)
        self.assertLess(measured[1],5.01)
        self.assertEqual(original,layout(3,2.12))
    def test_two_substantial_calls_and_feedback(self):
        calls=[]
        def run(data,blocks,items,target,deadline,seed,api,log,extras):
            calls.append((extras['feedback'].get('last'),deadline-time.perf_counter(),target))
            extras['feedback'].update(last=1,capacity=4,deficits={0:1})
            return layout(3,2.12) if len(calls)==1 else None
        extras=dict(incumbent=layout(1),upper=8,pool=[])
        with patch.object(h,'_module',return_value=SimpleNamespace(search=run)):
            log={};out=h.search(self.data,[],None,3,time.perf_counter()+1,2,self.api,log,extras)
        self.assertEqual(len(calls),2)
        self.assertEqual(calls[1][0],1)
        self.assertGreater(calls[1][1],.4)
        self.assertEqual(calls[1][2],4)
        self.assertLess(h._measure(self.data,out,self.api,time.perf_counter()+1)[1],5.01)
    def test_best_retained(self):
        engine=SimpleNamespace(search=lambda *args:layout(3,.5))
        with patch.object(h,'_module',return_value=engine):
            out=h.search(self.data,[],layout(2),2,time.perf_counter()+1,0,self.api,{},dict(upper=8))
        self.assertEqual(len(out),2)
        self.assertLessEqual(h._measure(self.data,out,self.api,time.perf_counter()+1)[1],3.1)
    def test_expired_deadline(self):
        with patch.object(h,'_module',side_effect=AssertionError):
            self.assertIsNone(h.search(self.data,[],None,3,time.perf_counter()-1,0,self.api,{}))
    def test_target_revisit(self):
        self.assertEqual(h._next_target(10,11,30,dict(capacity=18),0),18)
        self.assertEqual(h._next_target(10,11,30,dict(capacity=18),2),11)
    def test_scarcity_backs_off(self):
        targets=[]
        def run(*args):
            targets.append(args[3]);args[-1]['feedback'].update(capacity=8,deficits={0:5}); return None
        with patch.object(h,'_module',return_value=SimpleNamespace(search=run)):
            h.search(self.data,[],None,3,time.perf_counter()+1,0,self.api,{},dict(upper=8))
        self.assertEqual(targets,[3,3])

if __name__=='__main__': unittest.main()
