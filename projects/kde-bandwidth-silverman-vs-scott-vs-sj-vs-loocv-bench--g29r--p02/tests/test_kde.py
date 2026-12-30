import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from kde_selectors import bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv, kde_evaluate

class TestKDE(unittest.TestCase):
    def test_selectors_positive_and_integrate_to_one(self):
        rng = np.random.default_rng(0)
        x = np.concatenate([rng.normal(-2, 0.4, 80), rng.normal(2, 0.4, 80)])
        grid = np.linspace(-6, 6, 400)
        for fn in (bw_silverman, bw_scott, bw_sheather_jones, bw_loocv_lscv):
            h = fn(x)
            self.assertGreater(h, 0.0)
            area = float(np.trapezoid(kde_evaluate(x, grid, h), grid)) if hasattr(np, "trapezoid") else float(np.trapz(kde_evaluate(x, grid, h), grid))
            self.assertAlmostEqual(area, 1.0, places=2)

if __name__ == "__main__":
    unittest.main()
