import unittest
from src.cg_algos import solve_steepest_descent, solve_cg, solve_pcg_jacobi, solve_pcg_ssor, rel_residual, _apply_ssor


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

    def test_v2_ssor_exact_symmetry_and_guards(self):
        A = [[4.0, -1.0, 0.0], [-1.0, 4.0, -1.0], [0.0, -1.0, 4.0]]
        M_inv = [[_apply_ssor(A, [1.0 if k == j else 0.0 for k in range(3)], omega=1.5)[i] for j in range(3)] for i in range(3)]
        asym = max(abs(M_inv[i][j] - M_inv[j][i]) for i in range(3) for j in range(3))
        self.assertLess(asym, 1e-14)
        with self.assertRaises(ValueError):
            solve_pcg_ssor(A, [1.0, 1.0, 1.0], omega=2.0)
        with self.assertRaises(ValueError):
            solve_pcg_ssor([[0.0, 1.0], [1.0, 2.0]], [1.0, 1.0])
        with self.assertRaises(ValueError):
            solve_cg([[True, False], [False, True]], [1.0, 0.0])
        with self.assertRaises(ValueError):
            solve_cg([[float("nan"), 0.0], [0.0, 1.0]], [1.0, 1.0])


if __name__ == "__main__":
    unittest.main()
