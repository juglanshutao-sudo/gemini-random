import unittest
from src.solvers import golden_section, fibonacci_search, brent_minimize, nelder_mead_1d, make_objective


class TestOpt1DV2(unittest.TestCase):
    def test_all_regimes_accuracy(self):
        for reg in ("Smooth_Quadratic", "Kinked_Abs", "Boundary_Near", "Skewed_Exp"):
            f, a, b, true_x = make_objective(reg, 0.42)
            for fn in (golden_section, fibonacci_search, brent_minimize, nelder_mead_1d):
                r = fn(f, a, b, tol=1e-8)
                self.assertLess(abs(r.x_best - true_x), 1e-5, f"{r.method} on {reg}")

    def test_r2_regression_boundary_and_validation(self):
        # Regression test from R2: (x - 0.02)^2 on [0, 1] previously collapsed Nelder-Mead to 0.0
        f = lambda x: (x - 0.02) ** 2
        r_nm = nelder_mead_1d(f, 0.0, 1.0, tol=1e-8)
        self.assertLess(abs(r_nm.x_best - 0.02), 1e-6)

        for fn in (golden_section, fibonacci_search, brent_minimize, nelder_mead_1d):
            with self.assertRaises(ValueError):
                fn(f, 1.0, 1.0, tol=1e-6)
            with self.assertRaises(ValueError):
                fn(f, 0.0, 1.0, tol=0.0)
            # Narrow interval b - a <= tol must return cleanly without negative indexing
            r_narrow = fn(f, 0.02, 0.02 + 1e-9, tol=1e-6)
            self.assertAlmostEqual(r_narrow.x_best, 0.02, places=6)


if __name__ == "__main__":
    unittest.main()
