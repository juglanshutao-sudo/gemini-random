import math, sys, os, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from solvers import (
    dahlquist_rhs, dahlquist_jac, dahlquist_exact,
    robertson_rhs, robertson_jac,
    solve_rk4, solve_implicit_euler, solve_trbdf2, solve_rosenbrock2
)

class TestStiffSolvers(unittest.TestCase):
    def test_rk4_diverges_above_stability_limit(self):
        y, st = solve_rk4(lambda t, y: dahlquist_rhs(t, y, -50.0), [1.0], (0.0, 2.0), 0.1)
        self.assertTrue(st["diverged"] or abs(y[0]) > 1.0)

    def test_l_stable_solvers_damp_stiff_dahlquist(self):
        for fn in (solve_implicit_euler, solve_trbdf2, solve_rosenbrock2):
            y, st = fn(lambda t, y: dahlquist_rhs(t, y, -50.0), lambda t, y: dahlquist_jac(t, y, -50.0), [1.0], (0.0, 1.0), 0.1)
            self.assertFalse(st["diverged"])
            self.assertLess(abs(y[0] - dahlquist_exact(1.0, 1.0, -50.0)[0]), 0.05)

    def test_robertson_mass_conservation(self):
        for fn in (solve_implicit_euler, solve_trbdf2, solve_rosenbrock2):
            y, st = fn(robertson_rhs, robertson_jac, [1.0, 0.0, 0.0], (0.0, 1.0), 0.001)
            self.assertFalse(st["diverged"])
            self.assertAlmostEqual(float(sum(y)), 1.0, places=9)

if __name__ == "__main__":
    unittest.main()
