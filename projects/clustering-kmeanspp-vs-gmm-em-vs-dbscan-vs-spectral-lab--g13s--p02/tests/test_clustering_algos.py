import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from clustering_algos import kmeans_pp, gmm_em, dbscan, spectral_clustering, adjusted_rand_index, generate_regime


class TestClusteringAlgos(unittest.TestCase):
    def test_blobs_and_nonconvex_separation(self):
        X, y, k = generate_regime("isotropic_blobs", 240, seed=1)
        self.assertGreater(adjusted_rand_index(y, kmeans_pp(X, k, seed=1)), 0.9)
        self.assertGreater(adjusted_rand_index(y, gmm_em(X, k, seed=1)), 0.9)

        Xr, yr, kr = generate_regime("concentric_rings", 240, seed=1)
        self.assertGreater(adjusted_rand_index(yr, spectral_clustering(Xr, kr, seed=1)), 0.9)
        self.assertGreater(adjusted_rand_index(yr, dbscan(Xr, eps=1.0, min_samples=4)), 0.9)
        self.assertLess(adjusted_rand_index(yr, kmeans_pp(Xr, kr, seed=1)), 0.2)


if __name__ == "__main__":
    unittest.main()
