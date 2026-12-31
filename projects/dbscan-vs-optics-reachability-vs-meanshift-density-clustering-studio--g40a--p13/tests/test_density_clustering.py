import unittest
import numpy as np
from src.density_clustering import dbscan, optics_ordering, mean_shift


class TestDensityClustering(unittest.TestCase):
    def test_two_blobs(self):
        rng = np.random.default_rng(0)
        X = np.vstack([rng.normal([0, 0], 0.2, (20, 2)), rng.normal([5, 5], 0.2, (20, 2))])
        labs = dbscan(X, eps=0.8, min_pts=4)
        self.assertEqual(len(set(labs) - {-1}), 2)
        order, reach = optics_ordering(X, eps=3.0, min_pts=4)
        self.assertEqual(len(order), len(X))
        modes, mlabs = mean_shift(X, bandwidth=1.2)
        self.assertEqual(len(modes), 2)


if __name__ == "__main__":
    unittest.main()
