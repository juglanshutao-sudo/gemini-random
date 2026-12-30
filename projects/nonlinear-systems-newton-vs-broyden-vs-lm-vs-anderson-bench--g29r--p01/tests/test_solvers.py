import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from solvers import newton_raphson, broyden_good, levenberg_marquardt, anderson_acceleration


class TestNonlinearSolvers(unittest.TestCase):
    def test_coupled_quadratic_exact_and_fd(self):
        F = lambda x: np.array([x[0] ** 2 + x[1] ** 2 - 5.0, x[0] - x[1] - 1.0])
        J = lambda x: np.array([[2.0 * x[0], 2.0 * x[1]], [1.0, -1.0]])
        x0 = np.array([1.5, 0.5])
        valid_roots = [np.array([2.0, 1.0]), np.array([-1.0, -2.0])]
        for fn in (
            lambda: newton_raphson(F, x0, J),
            lambda: newton_raphson(F, x0, None),
            lambda: broyden_good(F, x0, J),
            lambda: broyden_good(F, x0, None),
            lambda: levenberg_marquardt(F, x0, J),
            lambda: anderson_acceleration(F, x0, beta=-0.1),
        ):
            x, hist, meta = fn()
            self.assertTrue(meta["converged"])
            self.assertLess(hist[-1], 1e-8)
            self.assertGreater(meta["fevs"], 0)
            self.assertTrue(any(np.allclose(x, r, atol=1e-5) for r in valid_roots))

    def test_invalid_x0_rejected(self):
        F = lambda x: x
        with self.assertRaises(ValueError):
            newton_raphson(F, [np.nan, 1.0])
        with self.assertRaises(ValueError):
            levenberg_marquardt(F, [])


if __name__ == "__main__":
    unittest.main()
