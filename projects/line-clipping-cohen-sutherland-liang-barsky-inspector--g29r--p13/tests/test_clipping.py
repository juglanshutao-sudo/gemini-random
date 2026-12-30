import os, random, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from clipping import cohen_sutherland, liang_barsky

class TestClipping(unittest.TestCase):
    def test_agreement_between_algorithms(self):
        rng = random.Random(42)
        for _ in range(100):
            x0, y0, x1, y1 = [rng.uniform(-50, 150) for _ in range(4)]
            r1 = cohen_sutherland(x0, y0, x1, y1, 0, 0, 100, 100)
            r2 = liang_barsky(x0, y0, x1, y1, 0, 0, 100, 100)
            if r1 is None:
                self.assertIsNone(r2)
            else:
                self.assertIsNotNone(r2)
                for a, b in zip(r1, r2):
                    self.assertAlmostEqual(a, b, places=7)

if __name__ == "__main__":
    unittest.main()
