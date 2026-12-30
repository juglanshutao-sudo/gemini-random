import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from interp_methods import (
    equispaced_nodes,
    chebyshev_second_kind_nodes,
    barycentric_weights_general,
    barycentric_eval,
    lagrange_equispaced,
    chebyshev_barycentric,
    cubic_spline_not_a_knot,
    pchip_monotone,
)


class TestInterpMethods(unittest.TestCase):
    def test_exact_node_interpolation_and_scalar(self):
        x = equispaced_nodes(9)
        y = np.sin(2.0 * x)
        w = barycentric_weights_general(x)
        np.testing.assert_allclose(barycentric_eval(x, y, w, x), y, atol=1e-12)
        np.testing.assert_allclose(cubic_spline_not_a_knot(x, y, x), y, atol=1e-12)
        np.testing.assert_allclose(pchip_monotone(x, y, x), y, atol=1e-12)
        self.assertAlmostEqual(float(barycentric_eval(x, y, w, 0.0)[0]), 0.0, places=12)

    def test_log_scaled_barycentric_narrow_domain_and_duplicates(self):
        x_narrow = np.linspace(0.0, 1e-3, 120)
        w = barycentric_weights_general(x_narrow)
        self.assertTrue(np.all(np.isfinite(w)))
        with self.assertRaises(ValueError):
            barycentric_weights_general(np.array([0.0, 0.5, 0.5, 1.0]))

    def test_small_n_edge_cases(self):
        self.assertEqual(len(chebyshev_second_kind_nodes(1)), 1)
        x2 = np.array([0.0, 1.0])
        y2 = np.array([1.0, 3.0])
        np.testing.assert_allclose(pchip_monotone(x2, y2, np.array([0.5])), [2.0], atol=1e-12)
        np.testing.assert_allclose(cubic_spline_not_a_knot(x2, y2, np.array([0.5])), [2.0], atol=1e-12)
        x3 = np.array([0.0, 1.0, 2.0])
        y3 = x3**2
        np.testing.assert_allclose(cubic_spline_not_a_knot(x3, y3, np.array([0.5, 1.5])), [0.25, 2.25], atol=1e-12)

    def test_runge_chebyshev_beats_equispaced(self):
        f = lambda x: 1.0 / (1.0 + 25.0 * x**2)
        xe = np.linspace(-1.0, 1.0, 401)
        err_eq = np.max(np.abs(lagrange_equispaced(f, 28, xe) - f(xe)))
        err_ch = np.max(np.abs(chebyshev_barycentric(f, 28, xe) - f(xe)))
        self.assertGreater(err_eq, 1.0)
        self.assertLess(err_ch, 0.02)

    def test_pchip_monotonicity_no_overshoot(self):
        x = equispaced_nodes(20)
        y = 1.0 / (1.0 + np.exp(-20.0 * (x - 0.1)))
        xe = np.linspace(-1.0, 1.0, 501)
        yp = pchip_monotone(x, y, xe)
        self.assertGreaterEqual(float(np.min(yp)), float(np.min(y)) - 1e-12)
        self.assertLessEqual(float(np.max(yp)), float(np.max(y)) + 1e-12)


if __name__ == "__main__":
    unittest.main()
