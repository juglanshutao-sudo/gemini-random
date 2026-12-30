import unittest
import numpy as np
from src.benchmark import taylor_coeffs_fd, fit_pade, eval_pade, fit_chebyshev, eval_chebyshev, floater_hormann_weights, eval_barycentric_fh


class TestApproxBenchmark(unittest.TestCase):
    def test_pade_beats_taylor_on_runge_function(self):
        fn = lambda z: 1.0 / (1.0 + 16.0 * z * z)
        x = np.linspace(-1.0, 1.0, 201)
        truth = fn(x)
        c = taylor_coeffs_fd(fn, 8)
        p, q = fit_pade(c, 4, 4)
        err_pade = float(np.max(np.abs(truth - eval_pade(p, q, x))))
        self.assertLess(err_pade, 1e-8)

    def test_chebyshev_and_fh_converge_on_exp(self):
        fn = lambda z: np.exp(z)
        x = np.linspace(-1.0, 1.0, 201)
        truth = fn(x)
        cheb_err = float(np.max(np.abs(truth - eval_chebyshev(fit_chebyshev(fn, 10), x))))
        nodes = np.linspace(-1.0, 1.0, 11)
        fh_err = float(np.max(np.abs(truth - eval_barycentric_fh(nodes, fn(nodes), floater_hormann_weights(nodes, 4), x))))
        self.assertLess(cheb_err, 1e-8)
        self.assertLess(fh_err, 5e-5)


if __name__ == "__main__":
    unittest.main()
