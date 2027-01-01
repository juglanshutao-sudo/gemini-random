import math, os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from hull_algos import andrew_monotone_chain, graham_scan, jarvis_march, quickhull


class TestConvexHull(unittest.TestCase):
    def test_collinear_and_square(self):
        pts = [(0, 0), (1, 0), (2, 0), (2, 2), (0, 2), (1, 1), (0, 0)]
        expected = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            self.assertEqual(fn(pts), expected)

    def test_random_and_circle_agreement(self):
        rng = random.Random(49)
        pts = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(120)]
        ref = andrew_monotone_chain(pts)
        for fn in (graham_scan, jarvis_march, quickhull):
            self.assertEqual(fn(pts), ref)
        circ = [(math.cos(2 * math.pi * i / 30), math.sin(2 * math.pi * i / 30)) for i in range(30)]
        ref_c = andrew_monotone_chain(circ)
        self.assertEqual(len(ref_c), 30)
        for fn in (graham_scan, jarvis_march, quickhull):
            self.assertEqual(len(fn(circ)), 30)

    def test_validation(self):
        for fn in (andrew_monotone_chain, graham_scan, jarvis_march, quickhull):
            with self.assertRaises(ValueError):
                fn([(0.0, float("nan"))])
            self.assertEqual(fn([]), [])


if __name__ == "__main__":
    unittest.main()
