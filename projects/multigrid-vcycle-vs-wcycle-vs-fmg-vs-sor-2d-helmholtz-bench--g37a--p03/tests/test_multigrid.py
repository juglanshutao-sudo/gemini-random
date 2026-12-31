import unittest
import numpy as np
from src.multigrid import SOLVERS, make_helmholtz_2d


class TestMultigrid(unittest.TestCase):
    def test_all_solvers_converge_to_exact(self):
        f, u_ex, h, sigma = make_helmholtz_2d(33, sigma=4.0, seed=11)
        for name, fn in SOLVERS.items():
            u, iters, rel = fn(f, h, sigma, tol=1e-8)
            self.assertLessEqual(rel, 1e-8, f"{name} did not converge: {rel}")
            l2_err = float(np.linalg.norm(u - u_ex) / np.linalg.norm(u_ex))
            self.assertLess(l2_err, 5e-3, f"{name} discretization error too high: {l2_err}")

    def test_invalid_grid_raises(self):
        with self.assertRaises(ValueError):
            make_helmholtz_2d(30)


if __name__ == "__main__":
    unittest.main()
