import random
import unittest
from src.convex_hull import andrew_monotone_chain, graham_scan, jarvis_march, quickhull


class TestConvexHull(unittest.TestCase):
    def test_four_algorithms_agree_on_random_and_collinear(self):
        rng = random.Random(42)
        pts = [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(80)]
        # Add collinear points on boundary
        pts += [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        h_andrew = set(andrew_monotone_chain(pts))
        h_graham = set(graham_scan(pts))
        h_jarvis = set(jarvis_march(pts))
        h_quick = set(quickhull(pts))
        self.assertEqual(h_andrew, h_graham)
        self.assertEqual(h_andrew, h_jarvis)
        self.assertEqual(h_andrew, h_quick)


if __name__ == "__main__":
    unittest.main()
