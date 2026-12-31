import unittest
import numpy as np
from src.spatial_interp import SOLVERS, interp_idw, interp_ordinary_kriging, interp_delaunay_linear, make_terrain_field


class TestSpatialInterp(unittest.TestCase):
    def test_accuracy_ordering(self):
        pts, vals, query, q_true = make_terrain_field(160, seed=17, grid_n=21)
        rmses = {}
        for name, fn in SOLVERS.items():
            pred = fn(pts, vals, query)
            self.assertEqual(pred.shape, q_true.shape)
            self.assertTrue(np.all(np.isfinite(pred)))
            rmses[name] = float(np.sqrt(np.mean((pred - q_true) ** 2)))
        self.assertLess(rmses["Ordinary Kriging"], rmses["IDW (p=2)"])
        self.assertLess(rmses["Thin-Plate Spline (TPS)"], rmses["IDW (p=2)"])

    def test_edge_cases_and_validation(self):
        # Exact point coincidence with eps=0 in IDW
        pts = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
        vals = np.array([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(float(interp_idw(pts, vals, np.array([[1.0, 0.0]]), eps=0.0)[0]), 2.0)
        # Collinear points rejected cleanly by Delaunay
        col = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0], [3.0, 3.0]])
        with self.assertRaises(ValueError):
            interp_delaunay_linear(col, vals, np.array([[0.5, 0.5]]))
        with self.assertRaises(ValueError):
            interp_ordinary_kriging(pts, vals, np.array([[0.5, 0.5]]), ell=0.0)
