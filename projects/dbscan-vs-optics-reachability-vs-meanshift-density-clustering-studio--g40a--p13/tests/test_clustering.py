import unittest
import numpy as np
from src.density_clustering import dbscan, optics_ordering, mean_shift


class TestDensityClustering(unittest.TestCase):
    def test_two_clusters_detected(self):
        rng = np.random.default_rng(0)
        c1 = rng.normal([0.0, 0.0], 0.15, size=(15, 2))
        c2 = rng.normal([4.0, 4.0], 0.15, size=(15, 2))
        X = np.vstack([c1, c2])
        self.assertEqual(len(set(dbscan(X, eps=0.6, min_pts=3)) - {-1}), 2)
        order, reach = optics_ordering(X, eps=2.0, min_pts=3)
        self.assertEqual(len(order), len(X))
        self.assertEqual(len(reach), len(X))
        labels, modes = mean_shift(X, bandwidth=1.0)
        self.assertEqual(len(modes), 2)

    def test_parameter_validation(self):
        X = np.array([[0.0, 0.0], [1.0, 1.0]])
        for bad_mp in (-2, 0, 1.5, True):
            with self.assertRaises(ValueError):
                optics_ordering(X, min_pts=bad_mp)
            with self.assertRaises(ValueError):
                dbscan(X, min_pts=bad_mp)
        for bad_eps in (-1.0, 0.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                optics_ordering(X, eps=bad_eps)
            with self.assertRaises(ValueError):
                dbscan(X, eps=bad_eps)
            with self.assertRaises(ValueError):
                mean_shift(X, bandwidth=bad_eps)
        with self.assertRaises(ValueError):
            mean_shift(X, max_iter=0)
        with self.assertRaises(ValueError):
            dbscan(np.zeros((2, 0)))
        with self.assertRaises(ValueError):
            dbscan(np.array([[True, False]]))


if __name__ == "__main__":
    unittest.main()
