"""Synthetic-only tests. Run: python -B abc2/test_cellpack.py."""
import importlib.util
import math
from pathlib import Path
import time
import unittest
from collections import Counter
from types import SimpleNamespace

import numpy as np
from shapely.geometry import Polygon

spec=importlib.util.spec_from_file_location('cellpack',Path(__file__).with_name('cellplus.py'))
cp=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def transform(vertices, angle, translation):
    a=math.radians(angle); c,s=math.cos(a),math.sin(a)
    return [(c*x-s*y+translation[0],s*x+c*y+translation[1]) for x,y in vertices]


API=SimpleNamespace(core=SimpleNamespace(transform=transform))


class PeriodicTests(unittest.TestCase):
    def test_far_images_of_sheared_lattice(self):
        a=Polygon([(0,0),(2,0),(2,2),(0,2)])
        lattice=np.array([[10.,29.],[0.,2.]])
        # (3,-1) lies only sqrt(5) away; neighbors within one step miss it.
        self.assertIn((3,-1),list(cp._images(a,a,lattice)))
        self.assertFalse(cp._valid([a],lattice,time.perf_counter()+1,{}))

    def test_piece_can_cross_cell_faces(self):
        a=Polygon([(-4,-4),(4,-4),(4,4),(-4,4)])
        self.assertTrue(cp._valid([a],np.diag([10.,10.]),time.perf_counter()+1,{}))

    def test_native_output_and_balanced_finite_crop(self):
        data=dict(L=80.,W=40.,pieces=[dict(vertices=[(0,0),(10,0),(10,10),(0,10)],quantity=1)])
        extras={'pool':[],'upper':12}; log={}
        out=cp.search(data,[],None,4,time.perf_counter()+1.,17,API,log,extras)
        self.assertIsNotNone(out)
        self.assertEqual(Counter(i['item_id'] for i in out),{0:log['kits']})
        self.assertGreaterEqual(log['kits'],4)
        self.assertLessEqual(log['kits'],12)
        gs=[cp._geom(data,it,API) for it in out]
        for i,g in enumerate(gs):
            x,y,X,Y=g.bounds
            self.assertGreaterEqual(x,-1e-8); self.assertGreaterEqual(y,-1e-8)
            self.assertLessEqual(X,data['L']+1e-8); self.assertLessEqual(Y,data['W']+1e-8)
            for h in gs[:i]:
                self.assertGreaterEqual(g.distance(h),cp.GAP-1e-8)
        self.assertTrue(extras['pool'])
        self.assertIn('deficits',extras['feedback'])

    def test_complementary_mixed_supercell(self):
        # Two concave types, unequal multiplicities, no benchmark fixture.
        data=dict(L=100.,W=60.,pieces=[
            dict(vertices=[(0,0),(8,0),(8,2),(2,2),(2,8),(0,8)],quantity=2),
            dict(vertices=[(0,0),(8,0),(8,8),(6,8),(6,2),(2,2),(2,8),(0,8)],quantity=1)])
        poses,gs,lattice=cp._seed(data,API,cp.random.Random(3),2,time.perf_counter()+3,{})
        self.assertEqual(Counter(it['item_id'] for it in poses),{0:4,1:2})
        self.assertTrue(cp._valid(gs,lattice,time.perf_counter()+2,{}))

    def test_expired_deadline(self):
        data=dict(L=80.,W=40.,pieces=[dict(vertices=[(0,0),(10,0),(10,10),(0,10)],quantity=1)])
        self.assertIsNone(cp.search(data,[],None,4,time.perf_counter()-1,17,API,{},{}))

    def test_c1_seed_capacity_below_target_and_pool_replacement(self):
        data=dict(L=80.,W=40.,pieces=[dict(vertices=[(0,0),(10,0),(10,10),(0,10)],quantity=1)])
        native=[cp._item(0,0,150.,250.)]
        stale=[cp._item(0,0,0.,0.)]
        extras={'pool':[stale]*24,'upper':100}; log={}
        out=cp.search(data,[{'items':native,'k':1}],None,50,time.perf_counter()+1.2,4,API,log,extras)
        self.assertIsNone(out)
        self.assertGreater(log['max_finite_kits'],0)
        self.assertEqual(log['max_finite_kits'],extras['feedback']['capacity'])
        self.assertEqual(log['seed_sources'],1)
        self.assertLessEqual(len(extras['pool']),16)
        self.assertIsNot(extras['pool'][0],stale)
        self.assertIn('boundary_losses',log)

    def test_invalid_seed_rejected_before_union_image_checks(self):
        data=dict(pieces=[dict(vertices=[(0,0),(10,0),(10,10),(0,10)],quantity=1)])
        self.assertIsNone(cp._native_seed(data,[cp._item(0,0,0,0),cp._item(0,0,3,3)],API,time.perf_counter()+1))

    def test_exact_boundary_phase_event(self):
        g=Polygon([(3,7),(7,7),(7,9),(3,9)])
        phases=cp._phase_events([g],np.diag([20.,20.]))
        self.assertTrue(any(abs(a-.85)<1e-6 and abs(b-.65)<1e-6 for a,b in phases))

    def test_opposite_concave_groups_interleave_borders(self):
        g=Polygon([(0,0),(10,0),(10,2),(2,2),(2,10),(0,10)])
        poses,gs=cp._complement_pair([cp._item(0,0,0,0)],[g],time.perf_counter()+1)
        self.assertEqual(len(poses),2)
        self.assertGreaterEqual(gs[0].distance(gs[1]),cp.GAP)
        union=cp.unary_union(gs); x,y,X,Y=union.bounds
        self.assertLess((X-x+cp.GAP)*(Y-y+cp.GAP),2*(10+cp.GAP)**2)


if __name__=='__main__':
    unittest.main()
