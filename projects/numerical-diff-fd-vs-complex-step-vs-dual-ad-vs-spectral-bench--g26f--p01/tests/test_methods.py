import math
import unittest
from src.methods import (
    TEST_FUNCTIONS,
    chebyshev_spectral_deriv_max_err,
    complex_step,
    dual_ad,
    fd_central,
    fd_forward,
)


class TestDifferentiationMethods(unittest.TestCase):
    def test_complex_step_and_dual_match_exact_to_machine_eps(self):
        for name, spec in TEST_FUNCTIONS.items():
            x0 = spec["x0"]
            exact = spec["exact"](x0)
            cs = complex_step(spec["complex"], x0, 1e-20)
            du = dual_ad(spec["dual"], x0)
            self.assertAlmostEqual(cs, exact, places=14, msg=f"complex_step failed on {name}")
            self.assertAlmostEqual(du, exact, places=14, msg=f"dual_ad failed on {name}")

    def test_central_beats_forward_fd_at_optimal_h(self):
        spec = TEST_FUNCTIONS["squire_trapp"]
        x0 = spec["x0"]
        exact = spec["exact"](x0)
        err_fwd = abs(fd_forward(spec["real"], x0, 1e-8) - exact)
        err_cen = abs(fd_central(spec["real"], x0, 1e-5) - exact)
        self.assertLess(err_cen, err_fwd * 0.05)

    def test_chebyshev_spectral_exponential_convergence(self):
        spec = TEST_FUNCTIONS["gaussian_osc"]
        err_12 = chebyshev_spectral_deriv_max_err(spec["real"], spec["exact"], 12, spec["domain"])
        err_32 = chebyshev_spectral_deriv_max_err(spec["real"], spec["exact"], 32, spec["domain"])
        self.assertLess(err_32, 1e-12)
        self.assertLess(err_32, err_12 * 1e-6)


if __name__ == "__main__":
    unittest.main()
