import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from interpolators import natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate

class TestInterpolators(unittest.TestCase):
    def test_exact_at_knots_and_pchip_monotonicity(self):
        x = np.linspace(-1, 1, 11)
        y = np.where(x < 0, 0.0, 1.0)
        xq = np.linspace(-1, 1, 401)
        for fn in (natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate):
            self.assertTrue(np.allclose(fn(x, y, x), y, atol=1e-12))
        yp = pchip_interpolate(x, y, xq)
        self.assertGreaterEqual(float(np.min(yp)), -1e-12)
        self.assertLessEqual(float(np.max(yp)), 1.0 + 1e-12)

if __name__ == "__main__":
    unittest.main()
