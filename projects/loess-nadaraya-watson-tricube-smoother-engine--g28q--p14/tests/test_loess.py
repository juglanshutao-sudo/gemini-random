import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from loess import loess_smooth, nadaraya_watson

class TestLoess(unittest.TestCase):
    def test_robust_outlier_rejection_and_scale_invariance(self):
        xs = [i * 1e-4 for i in range(20)]
        ys = [2.0 * (x * 1e4) + 1.0 for x in xs]
        ys[10] += 50.0  # outlier
        sm = loess_smooth(xs, ys, frac=0.45, iters=3)
        self.assertLess(abs(sm[10] - 21.0), 1.5)

    def test_input_guards(self):
        with self.assertRaises(ValueError):
            nadaraya_watson([0.0, float("nan")], [1.0, 2.0], [0.5], 1.0)
        with self.assertRaises(ValueError):
            loess_smooth([0.0, 1.0, 2.0], [0.0, 1.0, 2.0], iters=-1)

if __name__ == "__main__":
    unittest.main()
