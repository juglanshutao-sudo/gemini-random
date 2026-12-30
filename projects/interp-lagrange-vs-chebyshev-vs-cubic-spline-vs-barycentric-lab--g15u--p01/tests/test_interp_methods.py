import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from interp_methods import chebyshev_barycentric, cubic_spline_not_a_knot, equispaced_nodes, lagrange_equispaced, pchip_monotone


class TestInterpMethods(unittest.TestCase):
    def test_exact_cubic_recovery(self):
        f = lambda x: 2.0 * x**3 - 0.5 * x**2 + 3.0 * x - 1.0
        xe = np.linspace(-1.0, 1.0, 101)
        x = equispaced_nodes(10)
        self.assertLess(np.max(np.abs(lagrange_equispaced(f, 10, xe) - f(xe))), 1e-11)
        self.assertLess(np.max(np.abs(chebyshev_barycentric(f, 10, xe) - f(xe))), 1e-12)
        self.assertLess(np.max(np.abs(cubic_spline_not_a_knot(x, f(x), xe) - f(xe))), 1e-12)

    def test_chebyshev_beats_equispaced_on_runge(self):
        f = lambda x: 1.0 / (1.0 + 25.0 * x * x)
        xe = np.linspace(-1.0, 1.0, 201)
        err_eq = np.max(np.abs(lagrange_equispaced(f, 24, xe) - f(xe)))
        err_ch = np.max(np.abs(chebyshev_barycentric(f, 28, xe) - f(xe)))
        self.assertGreater(err_eq, 10.0)
        self.assertLess(err_ch, 0.02)

    def test_pchip_zero_overshoot_monotone(self):
        x = equispaced_nodes(16)
        y = 1.0 / (1.0 + np.exp(-25.0 * x))
        xe = np.linspace(-1.0, 1.0, 401)
        yp = pchip_monotone(x, y, xe)
        self.assertGreaterEqual(np.min(yp), np.min(y) - 1e-12)
        self.assertLessEqual(np.max(yp), np.max(y) + 1e-12)


if __name__ == "__main__":
    unittest.main()
