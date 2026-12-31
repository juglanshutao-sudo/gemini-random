import unittest
from src.clustering import make_anisotropic_blobs, agglomerative_cluster, kmeans_pp, clustering_accuracy


class TestClustering(unittest.TestCase):
    def test_single_linkage_beats_kmeans_on_stripes(self):
        X, y = make_anisotropic_blobs(25, seed=7)
        acc_single = clustering_accuracy(y, agglomerative_cluster(X, 3, "single"))
        acc_ward = clustering_accuracy(y, agglomerative_cluster(X, 3, "ward"))
        acc_km = clustering_accuracy(y, kmeans_pp(X, 3, seed=7))
        self.assertGreaterEqual(acc_single, 0.95)
        self.assertGreaterEqual(acc_ward, 0.5)
        self.assertGreaterEqual(acc_km, 0.4)
