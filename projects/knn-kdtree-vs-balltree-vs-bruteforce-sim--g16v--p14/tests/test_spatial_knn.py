import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from spatial_knn import KDTreeIndex, BallTreeIndex, brute_force_knn


class TestSpatialKNN(unittest.TestCase):
    def test_exact_parity_and_low_dim_pruning(self):
        rng = np.random.default_rng(42)
        X = rng.normal(0.0, 1.0, size=(500, 3))
        kd = KDTreeIndex(X, leaf_size=16)
        bt = BallTreeIndex(X, leaf_size=16)
        kd_evals, bt_evals = 0, 0
        for _ in range(15):
            q = rng.normal(0.0, 1.0, size=(3,))
            i_bf, d_bf, _ = brute_force_knn(X, q, k=5)
            i_kd, d_kd, e_kd = kd.query(q, k=5)
            i_bt, d_bt, e_bt = bt.query(q, k=5)
            self.assertEqual(i_kd, i_bf)
            self.assertEqual(i_bt, i_bf)
            np.testing.assert_allclose(d_kd, d_bf, atol=1e-10)
            np.testing.assert_allclose(d_bt, d_bf, atol=1e-10)
            kd_evals += e_kd; bt_evals += e_bt
        self.assertLess(kd_evals / 15.0, 250.0)
        self.assertLess(bt_evals / 15.0, 350.0)


if __name__ == "__main__":
    unittest.main()
