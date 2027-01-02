import unittest
import numpy as np
from src.medoid_fuzzy import kmedoids_pam, clara_kmedoids, fuzzy_cmeans


class TestMedoidFuzzy(unittest.TestCase):
    def test_three_clusters(self):
        rng = np.random.default_rng(0)
        X = np.vstack([
            rng.normal([0, 0], 0.3, (25, 2)),
            rng.normal([4, 0], 0.3, (25, 2)),
            rng.normal([2, 3.5], 0.3, (25, 2)),
        ])
        m1, l1, c1 = kmedoids_pam(X, k=3, seed=0)
        m2, l2, c2 = clara_kmedoids(X, k=3, sample_size=30, n_draws=5, seed=0)
        ctr, U = fuzzy_cmeans(X, k=3, m=2.0, seed=0)
        self.assertEqual(len(m1), 3)
        self.assertLess(c1, 40.0)
        self.assertLess(c2, 45.0)
        self.assertTrue(np.allclose(U.sum(axis=1), 1.0))

    def test_r5_p0_p1_regressions(self):
        X = np.array([[0.0, 0.0], [1.0, 1.0], [5.0, 5.0], [6.0, 6.0]])
        with self.assertRaises(ValueError):
            clara_kmedoids(X, k=2, n_draws=0)
        X_nan = X.copy(); X_nan[0, 0] = float("nan")
        with self.assertRaises(ValueError):
            kmedoids_pam(X_nan, k=2)
        with self.assertRaises(ValueError):
            fuzzy_cmeans(X, k=2, m=float("nan"))
        # Log-sum-exp stability for m very close to 1.0
        ctr, U = fuzzy_cmeans(X, k=2, m=1.0001, seed=0)
        self.assertTrue(np.all(np.isfinite(ctr)))
        self.assertTrue(np.all(np.isfinite(U)))


if __name__ == "__main__":
    unittest.main()
