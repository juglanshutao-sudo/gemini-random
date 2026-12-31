import unittest
from src.solvers import golden_section, fibonacci_search, brent_minimize, nelder_mead_1d, make_1d_problem


class TestOpt1D(unittest.TestCase):
    def test_all_find_optimum(self):
        for reg in ("Smooth_Quadratic", "Flat_Quartic_x4", "Skewed_Exp", "Narrow_Valley_Cosh"):
            f, a, b, x_star = make_1d_problem(reg, seed=9)
            for fn in (golden_section, fibonacci_search, brent_minimize, nelder_mead_1d):
                res = fn(f, a, b, tol=1e-7)
                self.assertLess(abs(res.x_best - x_star), 1e-4)

    def test_brent_beats_golden_on_quadratic(self):
        f, a, b, _ = make_1d_problem("Smooth_Quadratic", seed=1)
        self.assertLess(brent_minimize(f, a, b, tol=1e-8).fevals, golden_section(f, a, b, tol=1e-8).fevals)


if __name__ == "__main__":
    unittest.main()
