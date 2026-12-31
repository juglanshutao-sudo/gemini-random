import unittest
from src.spectral_engine import clustering_accuracy, kmeans_pp, make_two_moons, spectral_clustering

class TestSpectralClustering(unittest.TestCase):
    def test_spectral_beats_kmeans_on_moons(self):
        X, y = make_two_moons(140, noise=0.05, seed=7)
        acc_spec = clustering_accuracy(y, spectral_clustering(X, k=2, n_neighbors=10, seed=1))
        acc_km = clustering_accuracy(y, kmeans_pp(X, k=2, seed=1))
        self.assertGreater(acc_spec, 0.95)
        self.assertGreater(acc_spec, acc_km)

if __name__ == "__main__":
    unittest.main()
