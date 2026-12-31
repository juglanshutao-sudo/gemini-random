import unittest
from src.linkage import make_dataset, agglomerative_cluster, adjusted_rand_index


class TestLinkage(unittest.TestCase):
    def test_ward_on_blobs_and_single_on_rings(self):
        Xb, yb = make_dataset(60, kind="blobs", seed=1)
        pred_w = agglomerative_cluster(Xb, n_clusters=3, linkage="ward")
        self.assertGreater(adjusted_rand_index(yb, pred_w), 0.85)
        Xr, yr = make_dataset(80, kind="rings", seed=1)
        pred_s = agglomerative_cluster(Xr, n_clusters=2, linkage="single")
        self.assertGreater(adjusted_rand_index(yr, pred_s), 0.95)


if __name__ == "__main__":
    unittest.main()
