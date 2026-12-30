import sys, os, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dimred import fit_pca, fit_kernel_pca_rbf, fit_classical_mds, fit_isomap, trustworthiness, make_swiss_roll

class TestDimRed(unittest.TestCase):
    def test_shapes_and_isomap_beats_pca_on_swiss_roll(self):
        X, _ = make_swiss_roll(240, noise=0.02, seed=3)
        Z_pca = fit_pca(X, 2)
        Z_iso = fit_isomap(X, 2, k_neighbors=10)
        Z_kpca = fit_kernel_pca_rbf(X, 2)
        Z_mds = fit_classical_mds(X, 2)
        for Z in (Z_pca, Z_iso, Z_kpca, Z_mds):
            self.assertEqual(Z.shape, (240, 2))
            self.assertTrue(np.all(np.isfinite(Z)))
        self.assertGreater(trustworthiness(X, Z_iso, k=8), trustworthiness(X, Z_pca, k=8))

if __name__ == "__main__":
    unittest.main()
