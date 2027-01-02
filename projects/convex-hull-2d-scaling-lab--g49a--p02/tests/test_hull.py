import math, os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from hull_algos import andrew_monotone_chain, graham_scan, jarvis_march, quickhull


class TestConvexHull(unittest.TestCase):
    def test_collinear_and_square(self):
        pts = [(0, 0), (1, 0), (2, 0), (2, 2), (0, 2), (1, 1), (0, 0)]
        expected = [(0, 0), (2, 0), (2, 2), (0, 2)]
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            self.assertEqual(fn(pts), expected)

    def test_r1_huge_coords_and_near_collinear_agreement(self):
        huge = [(0.0, 0.0), (1e155, 0.0), (1e155, 1e155), (0.0, 1e155)]
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            self.assertEqual(len(fn(huge)), 4)
        rng = random.Random(49)
        for _ in range(25):
            base = [(rng.uniform(0, 1e12), rng.uniform(0, 1e12)) for _ in range(8)]
            p0, p1 = base[0], base[1]
            base.append(((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0))
            ref = andrew_monotone_chain(base)
            for fn in (graham_scan, jarvis_march, quickhull):
                self.assertEqual(fn(base), ref)

    def test_validation(self):
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            with self.assertRaises(ValueError):
                fn([(0.0, float("nan"))])
            self.assertEqual(fn([]), [])


if __name__ == "__main__":
    unittest.main()
