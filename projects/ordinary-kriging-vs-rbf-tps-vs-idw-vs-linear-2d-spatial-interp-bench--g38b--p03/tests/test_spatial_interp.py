import unittest
import numpy as np
from src.spatial_interp import SOLVERS, make_terrain_field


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

    def test_validation(self):
        with self.assertRaises(ValueError):
            SOLVERS["IDW (p=2)"](np.zeros((2, 2)), np.zeros(2), np.zeros((3, 2)))
