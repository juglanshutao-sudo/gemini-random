import unittest
import numpy as np
from src.mode_clustering import make_multimodal_blobs, mean_shift, birch_cf_cluster, affinity_propagation


class TestModeClustering(unittest.TestCase):
    def test_three_engines(self):
        X, y = make_multimodal_blobs(25, seed=7)
        for fn in (mean_shift, birch_cf_cluster, affinity_propagation):
            pred = fn(X)
            self.assertEqual(pred.shape, y.shape)
            self.assertGreaterEqual(len(np.unique(pred)), 2)
