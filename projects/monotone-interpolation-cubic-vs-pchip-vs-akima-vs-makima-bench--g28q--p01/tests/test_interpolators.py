import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from interpolators import natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate

class TestInterpolators(unittest.TestCase):
    def test_exact_at_knots_and_nonuniform_and_pchip_monotonicity(self):
        x = np.array([-1.0, -0.7, -0.2, 0.0, 0.15, 0.6, 1.0])
        y = np.array([0.0, 0.0, 0.0, 0.5, 1.0, 1.0, 1.0])
        xq = np.linspace(-1.0, 1.0, 401)
        for fn in (natural_cubic_spline, pchip_interpolate, akima_interpolate, makima_interpolate):
            self.assertTrue(np.allclose(fn(x, y, x), y, atol=1e-12))
            self.assertTrue(np.allclose(fn([0.0, 2.0], [1.0, 5.0], [1.0]), [3.0], atol=1e-12))
        yp = pchip_interpolate(x, y, xq)
        self.assertTrue(np.all(np.diff(yp) >= -1e-12))
        with self.assertRaises(ValueError):
            pchip_interpolate([0.0, 0.0, 1.0], [1.0, 2.0, 3.0], [0.5])

if __name__ == "__main__":
    unittest.main()
