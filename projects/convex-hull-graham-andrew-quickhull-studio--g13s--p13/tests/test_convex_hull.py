import math
import random
import unittest
from src.convex_hull import andrew_monotone_chain, graham_scan, jarvis_march, quickhull, rotating_calipers_diameter


class TestConvexHullV2(unittest.TestCase):
    def test_four_algorithms_identical_ccw_order_and_calipers(self):
        for seed in (7, 42, 99):
            rng = random.Random(seed)
            pts = [(rng.uniform(-10, 10), rng.uniform(-10, 10)) for _ in range(70)]
            pts += [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
            ha = andrew_monotone_chain(pts)
            self.assertEqual(ha, graham_scan(pts))
            self.assertEqual(ha, jarvis_march(pts))
            self.assertEqual(ha, quickhull(pts))
            d_cal, p1, p2 = rotating_calipers_diameter(ha)
            d_bf = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in ha for b in ha)
            self.assertAlmostEqual(d_cal, d_bf, places=6)

    def test_degenerate_cases(self):
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            self.assertEqual(fn([]), [])
            self.assertEqual(fn([(1.0, 2.0), (1.0, 2.0)]), [(1.0, 2.0)])
            self.assertEqual(fn([(0.0, 0.0), (2.0, 0.0), (1.0, 0.0)]), [(0.0, 0.0), (2.0, 0.0)])


if __name__ == "__main__":
    unittest.main()
