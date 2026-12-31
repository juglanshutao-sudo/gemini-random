import unittest
import numpy as np
from src.mds_engine import classical_mds, kruskal_stress1, make_swiss_roll_3d, pairwise_distances, smacof_mds


class TestMDS(unittest.TestCase):
    def test_smacof_and_zero_distance_guard(self):
        X = make_swiss_roll_3d(32)
        D = pairwise_distances(X)
        Zc = classical_mds(D)
        Zs, hist = smacof_mds(D, max_iter=80)
        self.assertLessEqual(hist[-1], hist[0])
        self.assertLess(kruskal_stress1(D, Zs), 0.35)
        self.assertEqual(Zc.shape, (32, 2))
        # Constant zero distance matrix must return 0.0 stress (not ~1e8)
        Z0, h0 = smacof_mds(np.zeros((5, 5)))
        self.assertEqual(h0, [0.0])
        self.assertEqual(kruskal_stress1(np.zeros((5, 5)), Z0), 0.0)
        with self.assertRaises(ValueError):
            classical_mds(np.zeros((3, 4)))


if __name__ == "__main__":
    unittest.main()
