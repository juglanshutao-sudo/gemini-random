import math
import unittest

from src.algorithms import root_bisection, root_brent, root_newton, root_secant


class TestRootFinding(unittest.TestCase):
    def test_cubic_agreement(self) -> None:
        f = lambda x: x * x * x - 2.0 * x - 5.0
        df = lambda x: 3.0 * x * x - 2.0
        r1, _ = root_bisection(f, 1.0, 3.0, 1e-12)
        r2, _ = root_secant(f, 2.8, 2.6, 1e-12)
        r3, _ = root_newton(f, df, 2.8, 1e-12)
        r4, _ = root_brent(f, 1.0, 3.0, 1e-12)
        for r in (r1, r2, r3, r4):
            self.assertAlmostEqual(r, 2.0945514815423265, places=10)

    def test_triple_root_strict_xtol_accuracy(self) -> None:
        f = lambda x: (x - 1.25) ** 3
        df = lambda x: 3.0 * (x - 1.25) ** 2
        r_bis, _ = root_bisection(f, 0.0, 3.0, tol=1e-10, ftol=0.0)
        r_new, _ = root_newton(f, df, 2.9, tol=1e-10, ftol=0.0)
        r_bre, _ = root_brent(f, 0.0, 3.0, tol=1e-10, ftol=0.0)
        self.assertLess(abs(r_bis - 1.25), 1e-9)
        self.assertLess(abs(r_new - 1.25), 1e-8)
        self.assertLess(abs(r_bre - 1.25), 1e-9)

    def test_tiny_scaled_underflow_safe(self) -> None:
        f = lambda x: 1e-200 * (x - 0.3)
        r1, _ = root_bisection(f, 0.0, 1.0, tol=1e-12, ftol=0.0)
        r4, _ = root_brent(f, 0.0, 1.0, tol=1e-12, ftol=0.0)
        self.assertAlmostEqual(r1, 0.3, places=10)
        self.assertAlmostEqual(r4, 0.3, places=10)

    def test_nan_and_zero_slope_errors(self) -> None:
        with self.assertRaises(ValueError):
            root_bisection(lambda x: float("nan"), 0.0, 1.0, 1e-12)
        with self.assertRaises(ValueError):
            root_brent(lambda x: float("nan"), 0.0, 1.0, 1e-12)
        with self.assertRaises(ValueError):
            root_secant(lambda x: x * x - 1.0, -2.0, 2.0, 1e-12)
        with self.assertRaises(ValueError):
            root_newton(lambda x: x * x - 1.0, lambda x: 2.0 * x, 0.0, 1e-12)
        with self.assertRaises(ValueError):
            root_bisection(lambda x: x * x + 1.0, -1.0, 1.0, 1e-12)


if __name__ == "__main__":
    unittest.main()
