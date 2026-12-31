import unittest
import numpy as np
from src.medoid_fuzzy import kmedoids_pam, clara_kmedoids, fuzzy_cmeans


class TestMedoidFuzzy(unittest.TestCase):
    def test_three_clusters(self):
        rng = np.random.default_rng(12)
        X = np.vstack([
            rng.normal([0, 0], 0.3, (20, 2)),
            rng.normal([6, 0], 0.3, (20, 2)),
            rng.normal([3, 5], 0.3, (20, 2)),
        ])
        l1, m1, c1 = kmedoids_pam(X, k=3, seed=1)
        l2, m2, c2 = clara_kmedoids(X, k=3, sample_size=24, seed=1)
        l3, ctr, U = fuzzy_cmeans(X, k=3, m=2.0, seed=1)
        self.assertEqual(len(set(l1)), 3)
        self.assertEqual(len(set(l2)), 3)
        self.assertEqual(len(set(l3)), 3)
        self.assertTrue(np.allclose(np.sum(U, axis=1), 1.0))
