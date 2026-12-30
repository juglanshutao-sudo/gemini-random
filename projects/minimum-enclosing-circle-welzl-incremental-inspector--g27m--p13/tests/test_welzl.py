import os, sys, random, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from welzl import welzl_mec, brute_force_mec, in_circle

class TestWelzl(unittest.TestCase):
    def test_matches_brute_force_oracle(self):
        rng = random.Random(123)
        for _ in range(10):
            pts = [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(18)]
            c_w, sup = welzl_mec(pts, seed=7)
            c_b = brute_force_mec(pts)
            self.assertAlmostEqual(c_w[2], c_b[2], places=6)
            self.assertTrue(all(in_circle(c_w, p) for p in pts))
            self.assertIn(len(sup), (1, 2, 3))

    def test_rejects_nan_and_handles_shifted_large_coords(self):
        with self.assertRaises(ValueError):
            welzl_mec([(float("nan"), 0.0), (1.0, 0.0)])
        base = 1e7
        pts = [(base, base), (base + 2.0, base), (base + 1.0, base + 1.0)]
        c, _ = welzl_mec(pts)
        self.assertAlmostEqual(c[2], 1.0, places=5)

if __name__ == "__main__":
    unittest.main()
