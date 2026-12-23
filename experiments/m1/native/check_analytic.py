"""Small synthetic contract tests; run on Actions after building libfast.so."""
import math
import unittest
import numpy as np
from shapely.geometry import Polygon
from shapely import affinity
from analytic import load_kernel, kernel_evaluate


class KernelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library, cls.function = load_kernel()

    def check_case(self, polygons, state, length=10., width=8., wall=7.):
        radii = np.array([max(1., np.linalg.norm(p, axis=1).max()) for p in polygons])
        offsets = np.asarray([0] + list(np.cumsum([len(p) for p in polygons])), dtype=np.int32)
        vertices = np.ascontiguousarray(np.concatenate(polygons), dtype=np.float64)
        state = np.ascontiguousarray(state, dtype=np.float64)

        def reference(x):
            shapes = [affinity.translate(affinity.rotate(Polygon(p), x[i, 2] / radii[i],
                      origin=(0, 0), use_radians=True), *x[i, :2]) for i, p in enumerate(polygons)]
            bounds = np.asarray([p.bounds for p in shapes])
            penalty = np.square(np.minimum(bounds[:, :2], 0.)).sum()
            penalty += np.square(np.maximum(bounds[:, 2:] - [length, width], 0.)).sum()
            return sum(shapes[i].intersection(shapes[j]).area for i in range(len(shapes))
                       for j in range(i)) + wall * penalty

        value, gradient = kernel_evaluate(self.function, offsets, vertices, radii,
                                          state, length, width, wall)
        self.assertAlmostEqual(value, reference(state), places=8)
        expected = np.zeros_like(state)
        for i in range(state.shape[0]):
            for j in range(3):
                plus, minus = state.copy(), state.copy()
                plus[i, j] += 1e-6
                minus[i, j] -= 1e-6
                expected[i, j] = (reference(plus) - reference(minus)) / 2e-6
        np.testing.assert_allclose(gradient, expected, atol=2e-5, rtol=2e-5)

    def test_rotated_overlap(self):
        square = np.array([[-1., -1.], [1., -1.], [1., 1.], [-1., 1.]])
        self.check_case([square, square], [[3., 3., .31], [4.1, 3.37, -.17]])

    def test_concave_overlap_and_walls(self):
        concave = np.array([[0., 0.], [3., 0.], [3., 1.], [1., 1.], [1., 3.], [0., 3.]])
        triangle = np.array([[0., 0.], [2.1, 0.], [.3, 2.]])
        self.check_case([concave, triangle], [[-.3, -.2, .27], [.6, .4, -.35]])

    def test_containment(self):
        big = np.array([[-3., -3.], [3., -3.], [3., 3.], [-3., 3.]])
        small = np.array([[-.4, -.5], [.5, -.5], [.5, .6], [-.4, .6]])
        self.check_case([big, small], [[4., 4., .2], [4.2, 4.3, -.1]])

    def test_disjoint(self):
        triangle = np.array([[0., 0.], [1., 0.], [0., 1.]])
        self.check_case([triangle, triangle], [[1., 1., .1], [6., 5., -.2]])


if __name__ == '__main__':
    unittest.main()
