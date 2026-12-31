import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from linkage import adjusted_rand_index, agglomerative_cluster, make_blobs, make_concentric_rings


class TestLinkage(unittest.TestCase):
    def test_all_four_linkages(self):
        X, y = make_blobs(60, seed=1, std=0.6)
        for m in ("single", "complete", "average", "ward"):
            pred = agglomerative_cluster(X, 3, method=m)
            self.assertGreater(adjusted_rand_index(y, pred), 0.85)
        Xr, yr = make_concentric_rings(120, seed=2, noise=0.12)
        self.assertGreater(adjusted_rand_index(yr, agglomerative_cluster(Xr, 2, method="single")), 0.95)

    def test_edge_cases_and_ari_validation(self):
        # n_clusters=1 and n_clusters=n, duplicate points
        X = np.array([[0.0, 0.0], [0.0, 0.0], [5.0, 5.0], [5.0, 5.0]])
        self.assertEqual(len(set(agglomerative_cluster(X, 1, method="ward"))), 1)
        self.assertEqual(len(set(agglomerative_cluster(X, 4, method="complete"))), 4)
        self.assertEqual(adjusted_rand_index([0, 0, 1, 1], agglomerative_cluster(X, 2, method="ward")), 1.0)
        # NaN rejection
        with self.assertRaises(ValueError):
            agglomerative_cluster(np.array([[0.0, np.nan], [1.0, 2.0]]), 1)
        # ARI length mismatch rejection
        with self.assertRaises(ValueError):
            adjusted_rand_index([0, 0, 1], [0, 0, 1, 2])
        self.assertEqual(adjusted_rand_index([0, 0, 1, 1], [1, 1, 0, 0]), 1.0)


if __name__ == "__main__":
    unittest.main()
