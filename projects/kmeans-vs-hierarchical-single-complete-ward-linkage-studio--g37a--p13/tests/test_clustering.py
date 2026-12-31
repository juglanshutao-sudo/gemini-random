import unittest
import numpy as np
from src.clustering import make_anisotropic_blobs, agglomerative_cluster, kmeans_pp, clustering_accuracy


class TestClustering(unittest.TestCase):
    def test_single_linkage_beats_kmeans_on_stripes(self):
        X, y = make_anisotropic_blobs(25, seed=7)
        self.assertGreaterEqual(clustering_accuracy(y, agglomerative_cluster(X, 3, "single")), 0.95)
        self.assertGreaterEqual(clustering_accuracy(y, agglomerative_cluster(X, 3, "ward")), 0.5)
        self.assertGreaterEqual(clustering_accuracy(y, kmeans_pp(X, 3, seed=7)), 0.4)

    def test_arbitrary_labels_and_large_k(self):
        self.assertEqual(clustering_accuracy(np.array([10, 10, 20, 20, 30, 30]), np.array([2, 2, 0, 0, 1, 1])), 1.0)
        self.assertEqual(clustering_accuracy(np.array([]), np.array([])), 0.0)
        y12 = np.arange(12)
        self.assertEqual(clustering_accuracy(y12, (y12 + 5) % 12), 1.0)
