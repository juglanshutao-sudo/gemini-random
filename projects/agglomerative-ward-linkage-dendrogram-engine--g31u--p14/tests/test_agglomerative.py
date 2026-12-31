import sys
import unittest
from pathlib import Path
import numpy as np
from scipy.cluster.hierarchy import linkage as scipy_linkage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from agglomerative import agglomerative_linkage, cut_tree


class TestAgglomerative(unittest.TestCase):
    def test_matches_scipy_ward_and_single(self):
        rng = np.random.default_rng(123)
        X = np.vstack([rng.normal(0, 0.4, (8, 3)), rng.normal(4, 0.4, (8, 3))])
        for m in ("single", "complete", "average", "ward"):
            Z_ours = agglomerative_linkage(X, method=m)
            Z_ref = scipy_linkage(X, method=m)
            np.testing.assert_allclose(Z_ours[:, 2], Z_ref[:, 2], rtol=1e-6, atol=1e-8)
        labels = cut_tree(agglomerative_linkage(X, "ward"), k=2)
        self.assertEqual(len(set(labels[:8])), 1)
        self.assertEqual(len(set(labels[8:])), 1)
        self.assertNotEqual(labels[0], labels[8])

    def test_1d_and_non_finite_rejected(self):
        with self.assertRaises(ValueError):
            agglomerative_linkage(np.array([1.0, 2.0, 3.0]))
        with self.assertRaises(ValueError):
            agglomerative_linkage(np.array([[0.0, 0.0], [float("nan"), 1.0], [2.0, 2.0]]))
        with self.assertRaises(ValueError):
            agglomerative_linkage(np.array([[0.0, 0.0], [float("inf"), 1.0], [2.0, 2.0]]))


if __name__ == "__main__":
    unittest.main()
