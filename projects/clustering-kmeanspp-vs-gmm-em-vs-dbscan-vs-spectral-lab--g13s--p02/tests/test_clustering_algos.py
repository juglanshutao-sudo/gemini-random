import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from clustering_algos import kmeans_pp, gmm_em, dbscan, auto_dbscan_eps, spectral_clustering, adjusted_rand_index, generate_regime


class TestClusteringAlgos(unittest.TestCase):
    def test_four_regimes(self):
        X, y, k = generate_regime("isotropic_blobs", 240, seed=1)
        self.assertGreater(adjusted_rand_index(y, kmeans_pp(X, k, seed=1)), 0.9)
        self.assertGreater(adjusted_rand_index(y, gmm_em(X, k, seed=1)), 0.9)

        Xe, ye, ke = generate_regime("anisotropic_ellipses", 240, seed=2)
        self.assertGreater(adjusted_rand_index(ye, gmm_em(Xe, ke, n_init=5, seed=2)), 0.85)

        Xr, yr, kr = generate_regime("concentric_rings", 240, seed=1)
        self.assertGreater(adjusted_rand_index(yr, spectral_clustering(Xr, kr, seed=1)), 0.9)
        self.assertGreater(adjusted_rand_index(yr, dbscan(Xr, eps=1.0, min_samples=4)), 0.9)
        self.assertLess(adjusted_rand_index(yr, kmeans_pp(Xr, kr, seed=1)), 0.2)

        Xm, ym, km = generate_regime("two_moons", 240, seed=3)
        self.assertGreater(adjusted_rand_index(ym, spectral_clustering(Xm, km, seed=3)), 0.9)

    def test_degenerate_duplicates_noise_and_1d(self):
        # Coincident points must not crash kmeans_pp / gmm_em / spectral
        X_dup = np.zeros((20, 2))
        self.assertEqual(len(kmeans_pp(X_dup, 3, seed=0)), 20)
        self.assertEqual(len(gmm_em(X_dup, 2, n_init=2, seed=0)), 20)
        self.assertEqual(len(spectral_clustering(X_dup, 2, seed=0)), 20)

        # DBSCAN noise detection (-1)
        X_noise = np.vstack([np.zeros((10, 2)), np.array([[50.0, 50.0]])])
        lbl = dbscan(X_noise, eps=0.5, min_samples=3)
        self.assertEqual(lbl[-1], -1)

        # 1D input and ARI permutation invariance
        X1 = np.array([-5.0, -4.8, -5.1, 5.0, 5.2, 4.9])
        y1 = np.array([0, 0, 0, 1, 1, 1])
        self.assertEqual(adjusted_rand_index(y1, 1 - y1), 1.0)
        self.assertGreater(adjusted_rand_index(y1, gmm_em(X1, 2, n_init=3, seed=0)), 0.95)
        self.assertGreater(auto_dbscan_eps(X1, min_samples=3), 0.0)


if __name__ == "__main__":
    unittest.main()
