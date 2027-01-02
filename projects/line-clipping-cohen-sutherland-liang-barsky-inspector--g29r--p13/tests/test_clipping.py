import os, random, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from clipping import cohen_sutherland, liang_barsky


class TestClipping(unittest.TestCase):
    def test_agreement_degenerate_and_guards(self):
        rng = random.Random(42)
        rect = (0.0, 0.0, 100.0, 100.0)
        for _ in range(200):
            p0 = (rng.uniform(-60, 160), rng.uniform(-60, 160))
            p1 = (rng.uniform(-60, 160), rng.uniform(-60, 160))
            a = cohen_sutherland(p0, p1, rect)
            b = liang_barsky(p0, p1, rect)
            self.assertEqual(a is None, b is None)
            if a is not None:
                for u, v in zip(a, b):
                    self.assertAlmostEqual(u[0], v[0], places=6)
                    self.assertAlmostEqual(u[1], v[1], places=6)
        # Degenerate point inside & outside, edge-collinear, corner touch
        self.assertEqual(cohen_sutherland((50, 50), (50, 50), rect), ((50.0, 50.0), (50.0, 50.0)))
        self.assertIsNone(liang_barsky((-10, -10), (-10, -10), rect))
        self.assertEqual(cohen_sutherland((-20, 0), (120, 0), rect), ((0.0, 0.0), (100.0, 0.0)))
        with self.assertRaises(ValueError):
            liang_barsky((0, 0), (10, 10), (True, 0, 10, 10))
        with self.assertRaises(ValueError):
            cohen_sutherland((0, 0), (10, 10), (10, 0, 10, 10))


if __name__ == "__main__":
    unittest.main()
