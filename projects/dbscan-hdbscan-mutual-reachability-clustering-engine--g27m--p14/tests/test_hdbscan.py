import os, sys, random, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hdbscan import dbscan, hdbscan

class TestHDBSCAN(unittest.TestCase):
    def test_varying_density_clusters(self):
        rng = random.Random(42)
        # Tight cluster around (0,0), looser cluster around (10,10), plus 3 outliers
        c1 = [(rng.gauss(0, 0.15), rng.gauss(0, 0.15)) for _ in range(12)]
        c2 = [(rng.gauss(10, 0.9), rng.gauss(10, 0.9)) for _ in range(12)]
        outliers = [(25.0, -20.0), (-18.0, 22.0)]
        pts = c1 + c2 + outliers
        labels, core = hdbscan(pts, min_cluster_size=5, min_samples=4)
        self.assertEqual(len(labels), len(pts))
        # c1 points share a cluster, c2 points share a different cluster
        self.assertEqual(len(set(labels[:12])), 1)
        self.assertEqual(len(set(labels[12:24])), 1)
        self.assertNotEqual(labels[0], labels[12])
        self.assertEqual(labels[-1], -1)
        db_lbl = dbscan(pts, eps=0.5, min_samples=4)
        self.assertEqual(len(db_lbl), len(pts))

if __name__ == "__main__":
    unittest.main()
