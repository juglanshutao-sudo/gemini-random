import math
import unittest
from src.engine import OPTICS


class TestOPTICS(unittest.TestCase):
    def test_two_well_separated_clusters_dbscan_cut(self):
        pts = [
            (0.0, 0.0), (0.1, 0.0), (0.0, 0.1), (0.1, 0.1), (0.05, 0.05),
            (10.0, 10.0), (10.1, 10.0), (10.0, 10.1), (10.1, 10.1), (10.05, 10.05),
            (50.0, 50.0),  # outlier
        ]
        res = OPTICS(min_samples=3).fit(pts)
        self.assertEqual(len(res.ordering), len(pts))
        self.assertEqual(set(res.ordering), set(range(len(pts))))
        labels = OPTICS.extract_dbscan(res, eps=0.5)
        self.assertEqual(len(set(labels[:5])), 1)
        self.assertEqual(len(set(labels[5:10])), 1)
        self.assertNotEqual(labels[0], labels[5])
        self.assertEqual(labels[10], -1)

    def test_variable_density_xi_valleys(self):
        # Tight cluster (spacing 0.05) + loose cluster (spacing 1.0)
        tight = [(i * 0.05, j * 0.05) for i in range(3) for j in range(3)]
        loose = [(20.0 + i * 1.0, j * 1.0) for i in range(3) for j in range(3)]
        pts = tight + loose
        res = OPTICS(min_samples=3).fit(pts)
        valleys = OPTICS.extract_xi_valleys(res, xi=0.15, min_cluster_size=4)
        self.assertEqual(len(valleys), 2)
        for s, e in valleys:
            self.assertTrue(all(not math.isinf(res.reachability[res.ordering[k]]) for k in range(s + 1, e + 1)))
        self.assertTrue(all(not math.isnan(r) for r in res.reachability))

    def test_invalid_min_samples(self):
        with self.assertRaises(ValueError):
            OPTICS(min_samples=1)


if __name__ == "__main__":
    unittest.main()
