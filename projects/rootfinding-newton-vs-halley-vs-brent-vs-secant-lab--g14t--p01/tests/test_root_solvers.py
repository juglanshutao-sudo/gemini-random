import math
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from root_solvers import bisection, brent, estimate_convergence_order, halley, newton, secant


class TestRootSolvers(unittest.TestCase):
    def test_all_solvers_cos_minus_x(self):
        f = lambda x: math.cos(x) - x
        df = lambda x: -math.sin(x) - 1.0
        d2f = lambda x: -math.cos(x)
        exact = 0.7390851332151607
        for res in [
            bisection(f, 0.0, 2.0),
            secant(f, 0.5, 1.0),
            brent(f, 0.0, 2.0),
            newton(f, df, 1.5),
            halley(f, df, d2f, 1.5),
        ]:
            self.assertTrue(res.converged)
            self.assertAlmostEqual(res.root, exact, places=10)

    def test_triple_root_accurate_not_premature(self):
        f = lambda x: (x - 1.0) ** 3
        df = lambda x: 3.0 * (x - 1.0) ** 2
        d2f = lambda x: 6.0 * (x - 1.0)
        for res in [
            bisection(f, 0.0, 2.5, tol=1e-12),
            brent(f, 0.0, 2.5, tol=1e-12),
            newton(f, df, 1.7, tol=1e-12),
            halley(f, df, d2f, 1.7, tol=1e-12),
        ]:
            self.assertTrue(res.converged)
            self.assertAlmostEqual(res.root, 1.0, places=9)

    def test_large_root_ulp_scaling(self):
        target = 1e7
        f = lambda x: x - target
        df = lambda x: 1.0
        d2f = lambda x: 0.0
        for res in [
            bisection(f, 0.0, 2e7, tol=1e-12),
            brent(f, 0.0, 2e7, tol=1e-12),
            newton(f, df, 5e6, tol=1e-12),
            halley(f, df, d2f, 5e6, tol=1e-12),
        ]:
            self.assertTrue(res.converged)
            self.assertLess(abs(res.root - target), 1e-6)

    def test_halley_beats_newton_iterations_smooth(self):
        f = lambda x: x ** 3 - 2.0
        df = lambda x: 3.0 * x * x
        d2f = lambda x: 6.0 * x
        rn = newton(f, df, 2.0, tol=1e-13)
        rh = halley(f, df, d2f, 2.0, tol=1e-13)
        self.assertTrue(rn.converged and rh.converged)
        self.assertLessEqual(rh.iterations, rn.iterations)

    def test_brent_handles_inflection_trap(self):
        f = lambda x: math.atan(5.0 * (x - 0.3))
        rb = brent(f, -1.5, 2.0, tol=1e-12)
        self.assertTrue(rb.converged)
        self.assertAlmostEqual(rb.root, 0.3, places=10)

    def test_order_estimation(self):
        f = lambda x: x * x - 2.0
        df = lambda x: 2.0 * x
        rn = newton(f, df, 3.0, tol=1e-14)
        p = estimate_convergence_order(rn.history, math.sqrt(2.0))
        self.assertIsNotNone(p)
        self.assertGreater(p, 1.7)


if __name__ == "__main__":
    unittest.main()
