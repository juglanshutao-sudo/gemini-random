import sys, unittest
from pathlib import Path
import numpy as np
from scipy.cluster.hierarchy import linkage as sp_linkage
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from agglomerative import agglomerative_linkage, cut_tree, cophenetic_correlation


class TestAgglomerative(unittest.TestCase):
    def test_matches_scipy_ward_and_average(self):
        rng = np.random.default_rng(21)
        X = np.vstack([rng.normal(0, 0.3, (6, 2)), rng.normal(5, 0.3, (6, 2))])
        for m in ("single", "complete", "average", "ward"):
            Z_my = agglomerative_linkage(X, method=m)
            Z_sp = sp_linkage(X, method=m)
            np.testing.assert_allclose(Z_my[:, 2], Z_sp[:, 2], atol=1e-10)

    def test_cut_tree_and_cophenetic(self):
        rng = np.random.default_rng(22)
        X = np.vstack([rng.normal(0, 0.2, (8, 2)), rng.normal(10, 0.2, (8, 2))])
        Z = agglomerative_linkage(X, method="ward")
        labels = cut_tree(Z, 2)
        self.assertEqual(len(set(labels[:8])), 1)
        self.assertEqual(len(set(labels[8:])), 1)
        self.assertNotEqual(labels[0], labels[8])
        self.assertGreater(cophenetic_correlation(X, Z), 0.95)


if __name__ == "__main__":
    unittest.main()
