import unittest
import numpy as np
from src.benchmark import (
    exact_taylor_coeffs,
    eval_barycentric_fh,
    eval_chebyshev,
    eval_pade,
    eval_taylor,
    fit_chebyshev,
    fit_pade,
    floater_hormann_weights,
)


class TestApproxBenchmarkV2(unittest.TestCase):
    def test_robust_pade_exact_on_runge_without_degradation(self):
        x = np.linspace(-1.0, 1.0, 201)
        truth = 1.0 / (1.0 + 16.0 * x * x)
        for deg in (4, 8, 12):
            c = exact_taylor_coeffs("runge_pole", deg)
            p, q = fit_pade(c, deg // 2, deg - deg // 2)
            err_pade = float(np.max(np.abs(truth - eval_pade(p, q, x))))
            self.assertLess(err_pade, 1e-13, f"Pade degraded at deg={deg}")

    def test_eval_pade_negative_tiny_denominator_no_nan(self):
        p = np.array([1.0])
        q = np.array([-1e-15])
        val = eval_pade(p, q, np.array([0.0]))
        self.assertTrue(np.all(np.isfinite(val)))
        self.assertLess(val[0], 0.0)

    def test_chebyshev_and_fh_exact_nodes_and_branch_sqrt(self):
        fn = lambda x: np.sqrt(1.05 + x)
        nodes = np.linspace(-1.0, 1.0, 11)
        vals = fn(nodes)
        w = floater_hormann_weights(nodes, d=4)
        # Exact node hits must match to machine precision
        self.assertLess(float(np.max(np.abs(eval_barycentric_fh(nodes, vals, w, nodes) - vals))), 1e-14)
        x = np.linspace(-1.0, 1.0, 201)
        cheb_err = float(np.max(np.abs(fn(x) - eval_chebyshev(fit_chebyshev(fn, 10), x))))
        self.assertLess(cheb_err, 5e-3)


if __name__ == "__main__":
    unittest.main()
