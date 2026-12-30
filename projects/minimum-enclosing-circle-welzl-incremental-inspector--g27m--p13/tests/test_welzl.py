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

    def test_collinear_points(self):
        pts = [(0.0, 0.0), (1.0, 1.0), (3.0, 3.0), (2.0, 2.0)]
        c_w, _ = welzl_mec(pts)
        self.assertAlmostEqual(c_w[0], 1.5, places=6)
        self.assertAlmostEqual(c_w[1], 1.5, places=6)

if __name__ == "__main__":
    unittest.main()
