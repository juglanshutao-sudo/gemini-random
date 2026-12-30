import math, os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from loess import loess_smooth, nadaraya_watson

class TestLoess(unittest.TestCase):
    def test_robust_loess_resists_outlier(self):
        xs = [i * 0.2 for i in range(30)]
        ys = [math.sin(x) for x in xs]
        ys_out = list(ys)
        ys_out[15] += 15.0  # extreme spike outlier
        fit = loess_smooth(xs, ys_out, frac=0.35, iters=3)
        self.assertLess(abs(fit[15] - ys[15]), 0.25)
        nw = nadaraya_watson(xs, ys, [1.0, 2.0], bandwidth=0.3)
        self.assertEqual(len(nw), 2)

if __name__ == "__main__":
    unittest.main()
