import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from solvers import newton_raphson, broyden_good, levenberg_marquardt, anderson_acceleration

class TestNonlinearSolvers(unittest.TestCase):
    def test_coupled_quadratic(self):
        F = lambda x: np.array([x[0] ** 2 + x[1] ** 2 - 5.0, x[0] - x[1] - 1.0])
        J = lambda x: np.array([[2.0 * x[0], 2.0 * x[1]], [1.0, -1.0]])
        x0 = np.array([1.5, 0.5])
        valid_roots = [np.array([2.0, 1.0]), np.array([-1.0, -2.0])]
        for fn in (
            lambda: newton_raphson(F, x0, J),
            lambda: broyden_good(F, x0, J),
            lambda: levenberg_marquardt(F, x0, J),
            lambda: anderson_acceleration(F, x0, beta=-0.1),
        ):
            x, hist, _ = fn()
            self.assertLess(hist[-1], 1e-8)
            self.assertLess(float(np.linalg.norm(F(x))), 1e-8)
            self.assertTrue(any(np.allclose(x, r, atol=1e-5) for r in valid_roots), f"Unexpected root: {x}")

if __name__ == "__main__":
    unittest.main()
