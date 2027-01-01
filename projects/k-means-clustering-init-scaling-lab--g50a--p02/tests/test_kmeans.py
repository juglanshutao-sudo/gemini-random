import random
import unittest
from src.kmeans_algos import lloyd_random, kmeans_pp, elkan_kmeans_pp, minibatch_kmeans


class TestKMeansAlgos(unittest.TestCase):
    def _make_blobs(self, seed=42):
        rng = random.Random(seed)
        pts = []
        for cx, cy in [(0.0, 0.0), (10.0, 0.0), (0.0, 10.0), (10.0, 10.0)]:
            for _ in range(30):
                pts.append((cx + rng.gauss(0, 0.4), cy + rng.gauss(0, 0.4)))
        return pts

    def test_elkan_matches_kmeans_pp_exact(self):
        pts = self._make_blobs(7)
        c1, l1, in1, _ = kmeans_pp(pts, k=4, max_iter=30, seed=11)
        c2, l2, in2, _ = elkan_kmeans_pp(pts, k=4, max_iter=30, seed=11)
        self.assertEqual(l1, l2)
        self.assertAlmostEqual(in1, in2, places=6)

    def test_all_four_valid(self):
        pts = self._make_blobs(99)
        for fn in (lloyd_random, kmeans_pp, elkan_kmeans_pp, minibatch_kmeans):
            centers, labels, inertia, iters = fn(pts, k=4, max_iter=25, seed=3)
            self.assertEqual(len(centers), 4)
            self.assertEqual(len(labels), len(pts))
            self.assertGreaterEqual(inertia, 0.0)
            if fn is not lloyd_random:
                self.assertLess(inertia, 200.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            kmeans_pp([(0, 0)], k=2)
        with self.assertRaises(ValueError):
            kmeans_pp([(float("nan"), 0.0), (1.0, 1.0)], k=2)
        with self.assertRaises(ValueError):
            kmeans_pp([(0, 0), (1, 1)], k=True)


    def test_v2_max_iter_and_large_coords(self):
        with self.assertRaises(ValueError):
            lloyd_random([(0, 0), (1, 1)], k=2, max_iter=0)
        with self.assertRaises(ValueError):
            minibatch_kmeans([(0, 0), (1, 1)], k=2, batch_size=-5)
        pts = [(1e200, 0.0), (1e200 + 1e195, 0.0), (-1e200, 0.0), (-1e200 - 1e195, 0.0)]
        for fn in (lloyd_random, kmeans_pp, elkan_kmeans_pp, minibatch_kmeans):
            centers, labels, _, _ = fn(pts, k=2, max_iter=5, seed=0)
            self.assertEqual(len(centers), 2)
            self.assertEqual(len(labels), 4)


if __name__ == "__main__":
    unittest.main()
