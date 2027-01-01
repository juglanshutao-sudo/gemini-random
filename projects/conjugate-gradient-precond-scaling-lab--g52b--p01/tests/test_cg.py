import unittest
from src.cg_algos import solve_steepest_descent, solve_cg, solve_pcg_jacobi, solve_pcg_ssor, rel_residual


class TestCGAlgos(unittest.TestCase):
    def test_spd_convergence_all_solvers(self):
        A = [
            [4.0, -1.0, 0.0, 0.0],
            [-1.0, 4.0, -1.0, 0.0],
            [0.0, -1.0, 4.0, -1.0],
            [0.0, 0.0, -1.0, 4.0],
        ]
        b = [1.0, 2.0, 3.0, 4.0]
        for fn in (solve_steepest_descent, solve_cg, solve_pcg_jacobi, solve_pcg_ssor):
            x, iters = fn(A, b, tol=1e-9, max_iter=300)
            self.assertLess(rel_residual(A, x, b), 1e-8)
            self.assertGreater(iters, 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            solve_cg([], [])
        with self.assertRaises(ValueError):
            solve_cg([[2.0, 0.0]], [1.0])


if __name__ == "__main__":
    unittest.main()
