import os, sys, random, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from hdbscan import dbscan, hdbscan

class TestHDBSCAN(unittest.TestCase):
    def test_varying_density_clusters_and_guards(self):
        rng = random.Random(42)
        c1 = [(rng.gauss(0, 0.15), rng.gauss(0, 0.15)) for _ in range(12)]
        c2 = [(rng.gauss(10, 0.9), rng.gauss(10, 0.9)) for _ in range(12)]
        pts = c1 + c2 + [(25.0, -20.0), (-18.0, 22.0)]
        labels, _ = hdbscan(pts, min_cluster_size=5, min_samples=4)
        self.assertEqual(len(set(labels[:12])), 1)
        self.assertEqual(len(set(labels[12:24])), 1)
        self.assertNotEqual(labels[0], labels[12])
        self.assertEqual(labels[-1], -1)
        # Small N < min_cluster_size returns all noise
        lbl_small, _ = hdbscan([(0,0), (1,1)], min_cluster_size=4)
        self.assertEqual(lbl_small, [-1, -1])
        with self.assertRaises(ValueError):
            hdbscan([(float("nan"), 0.0), (1.0, 0.0)], min_cluster_size=2)
        with self.assertRaises(ValueError):
            dbscan([(0,0), (0,0,1)], eps=0.5, min_samples=2)

if __name__ == "__main__":
    unittest.main()
