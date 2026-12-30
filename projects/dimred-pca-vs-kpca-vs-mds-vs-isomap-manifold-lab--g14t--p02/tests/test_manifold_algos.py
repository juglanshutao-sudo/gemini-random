import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from manifold_algos import classical_mds, generate_manifold, isomap, kernel_pca_rbf, pca_svd, trustworthiness_continuity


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
        X, _ = generate_manifold("swiss_roll", n=200, seed=1)
        Z_pca = pca_svd(X, 2)
        Z_iso = isomap(X, 2, n_neighbors=10)
        T_pca, _ = trustworthiness_continuity(X, Z_pca, k=10)
        T_iso, _ = trustworthiness_continuity(X, Z_iso, k=10)
        self.assertGreater(T_iso, 0.95)


if __name__ == "__main__":
    unittest.main()
