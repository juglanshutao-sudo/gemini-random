import unittest
from src.mds_engine import classical_mds, kruskal_stress1, make_swiss_roll_3d, pairwise_distances, smacof_mds


class TestMDS(unittest.TestCase):
    def test_smacof_monotone_descent(self):
        X = make_swiss_roll_3d(32)
        D = pairwise_distances(X)
        Zc = classical_mds(D)
        Zs, hist = smacof_mds(D, max_iter=80)
        self.assertLessEqual(hist[-1], hist[0])
        self.assertLess(kruskal_stress1(D, Zs), 0.35)
        self.assertEqual(Zc.shape, (32, 2))


if __name__ == "__main__":
    unittest.main()
