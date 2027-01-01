import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from cassini_engine import classify_cassini, sample_cassini_polar, lemniscate_area


class TestCassini(unittest.TestCase):
    def test_topology_regimes(self):
        self.assertEqual(classify_cassini(1.0, 0.8), "two_disjoint_loops")
        self.assertEqual(classify_cassini(1.0, 1.0), "lemniscate_of_bernoulli")
        self.assertEqual(classify_cassini(1.0, 1.2), "peanut_nonconvex_oval")
        self.assertEqual(classify_cassini(1.0, 1.5), "convex_oval")

    def test_bipolar_product_and_r5_large_scale_overflow_safe(self):
        a, b = 2.0, 2.3
        pts = sample_cassini_polar(a, b, steps=180)
        for x, y in pts:
            self.assertAlmostEqual(math.hypot(x - a, y) * math.hypot(x + a, y), b * b, places=6)
        # Must not OverflowError at 1e200
        big = sample_cassini_polar(1e200, 1.5e200, steps=16)
        self.assertGreater(len(big), 0)
        self.assertAlmostEqual(lemniscate_area(2.5), 12.5)

    def test_invalid_inputs_rejected(self):
        for bad in (0, -1.0, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                classify_cassini(bad, 1.0)


if __name__ == "__main__":
    unittest.main()
