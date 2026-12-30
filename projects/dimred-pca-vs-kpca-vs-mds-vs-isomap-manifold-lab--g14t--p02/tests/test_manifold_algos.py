import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from manifold_algos import (
    classical_mds,
    generate_manifold,
    isomap,
    kernel_pca_rbf,
    pairwise_sq_dists,
    pca_svd,
    trustworthiness_continuity,
)


class TestManifoldAlgos(unittest.TestCase):
    def test_linear_subspace_exact(self):
        X, _ = generate_manifold("linear_subspace", n=120, seed=0)
        for fn in [pca_svd, classical_mds, kernel_pca_rbf, isomap]:
            Z = fn(X, 2)
            self.assertEqual(Z.shape, (120, 2))
            T, C = trustworthiness_continuity(X, Z, k=8)
            self.assertGreater(T, 0.90)
            self.assertGreater(C, 0.90)

    def test_isomap_beats_pca_on_swiss_roll(self):
        X, _ = generate_manifold("swiss_roll", n=420, seed=1)
        Z_pca = pca_svd(X, 2)
        Z_iso = isomap(X, 2, n_neighbors=7)
        T_pca, _ = trustworthiness_continuity(X, Z_pca, k=15)
        T_iso, _ = trustworthiness_continuity(X, Z_iso, k=15)
        self.assertGreater(T_iso, T_pca + 0.05)
        self.assertGreater(T_iso, 0.94)

    def test_isomap_n_neighbors_ge_n_minus_1(self):
        X, _ = generate_manifold("linear_subspace", n=6, seed=0)
        Z = isomap(X, 2, n_neighbors=7)
        self.assertEqual(Z.shape, (6, 2))
        self.assertTrue(np.all(np.isfinite(Z)))

    def test_pairwise_sq_dists_shift_invariance(self):
        X = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 2.0]])
        D0 = pairwise_sq_dists(X)
        D_shift = pairwise_sq_dists(X + 1e7)
        np.testing.assert_allclose(D0, D_shift, atol=1e-6)

    def test_trustworthiness_small_and_duplicate_points(self):
        X2 = np.array([[0.0, 0.0], [1.0, 1.0]])
        T, C = trustworthiness_continuity(X2, X2, k=5)
        self.assertEqual((T, C), (1.0, 1.0))
        Xdup = np.vstack([np.zeros((5, 3)), np.ones((5, 3))])
        T2, C2 = trustworthiness_continuity(Xdup, Xdup[:, :2], k=3)
        self.assertGreaterEqual(T2, 0.0)
        self.assertLessEqual(T2, 1.0)


if __name__ == "__main__":
    unittest.main()
