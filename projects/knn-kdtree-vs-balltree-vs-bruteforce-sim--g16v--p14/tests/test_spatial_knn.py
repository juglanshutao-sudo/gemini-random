import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from spatial_knn import brute_force_knn, KDTreeIndex, BallTreeIndex


class TestSpatialKNN(unittest.TestCase):
    def test_exact_parity_and_low_dim_pruning(self):
        rng = np.random.default_rng(123)
        X = rng.normal(0.0, 1.0, size=(600, 3))
        q = rng.normal(0.0, 1.0, size=3)
        kd, bt = KDTreeIndex(X, leaf_size=12), BallTreeIndex(X, leaf_size=12)
        bf_i, _, bf_e = brute_force_knn(X, q, 5)
        kd_i, _, kd_e = kd.query(q, 5)
        bt_i, _, bt_e = bt.query(q, 5)
        self.assertEqual(bf_i, kd_i)
        self.assertEqual(bf_i, bt_i)
        self.assertLess(kd_e, bf_e * 0.4)
        self.assertLess(bt_e, bf_e * 0.5)

    def test_edge_cases_k0_empty_and_high_dim(self):
        empty = np.empty((0, 4))
        kd_e, bt_e = KDTreeIndex(empty), BallTreeIndex(empty)
        self.assertEqual(kd_e.query(np.zeros(4), 3), ([], [], 0))
        self.assertEqual(bt_e.query(np.zeros(4), 3), ([], [], 0))
        rng = np.random.default_rng(7)
        X = rng.normal(0.0, 1.0, size=(50, 16))
        q = rng.normal(0.0, 1.0, size=16)
        self.assertEqual(KDTreeIndex(X).query(q, 0), ([], [], 0))
        self.assertEqual(BallTreeIndex(X).query(q, 0), ([], [], 0))
        self.assertEqual(KDTreeIndex(X).query(q, 5)[0], brute_force_knn(X, q, 5)[0])
        self.assertEqual(BallTreeIndex(X).query(q, 5)[0], brute_force_knn(X, q, 5)[0])


if __name__ == "__main__":
    unittest.main()
