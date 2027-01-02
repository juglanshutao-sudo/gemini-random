import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from kde_selectors import bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv, evaluate_kde


class TestKDE(unittest.TestCase):
    def test_selectors_positive_and_integrate_to_one(self):
        rng = np.random.default_rng(7)
        x = np.concatenate([rng.normal(-2.0, 0.4, 80), rng.normal(2.0, 0.4, 80)])
        grid = np.linspace(-6, 6, 400)
        for fn in (bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv):
            h = fn(x)
            self.assertGreater(h, 0.0)
            y = evaluate_kde(x, grid, h)
            self.assertAlmostEqual(float(np.trapezoid(y, grid)), 1.0, places=2)

    def test_scale_equivariance_and_degenerate_inputs(self):
        rng = np.random.default_rng(11)
        x = rng.normal(0.0, 1.0, 120)
        for fn in (bw_silverman, bw_scott, bw_sheather_jones):
            h1 = fn(x)
            h10 = fn(10.0 * x)
            self.assertAlmostEqual(h10 / h1, 10.0, places=2)
        for fn in (bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv):
            self.assertAlmostEqual(fn(np.ones(20)), 1e-6, places=9)
        with self.assertRaises(ValueError):
            bw_sheather_jones([1.0, 2.0])
        with self.assertRaises(ValueError):
            bw_silverman([1.0, 2.0, np.nan, 4.0])


if __name__ == "__main__":
    unittest.main()
