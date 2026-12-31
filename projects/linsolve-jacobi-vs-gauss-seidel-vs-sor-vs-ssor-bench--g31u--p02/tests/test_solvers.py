import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from solvers import gauss_seidel_solve, jacobi_solve, optimal_sor_omega, sor_solve, ssor_solve


class TestLinearSolvers(unittest.TestCase):
    def test_spd_convergence_and_sweep_accounting(self):
        A = np.array([[4.0, -1.0, 0.0], [-1.0, 4.0, -1.0], [0.0, -1.0, 4.0]])
        b = np.array([15.0, 10.0, 10.0])
        x_true = np.linalg.solve(A, b)
        w = optimal_sor_omega(A)
        for fn in [jacobi_solve, gauss_seidel_solve, lambda a, bb: sor_solve(a, bb, w), lambda a, bb: ssor_solve(a, bb, w)]:
            x, it, sw, _, ok = fn(A, b)
            self.assertTrue(ok)
            self.assertLess(np.linalg.norm(x - x_true), 1e-6)
            self.assertGreaterEqual(sw, it)

    def test_zero_diagonal_and_invalid_omega_rejected(self):
        A_bad = np.array([[0.0, 1.0], [1.0, 2.0]])
        b_bad = np.array([1.0, 2.0])
        with self.assertRaises(ValueError):
            jacobi_solve(A_bad, b_bad)
        with self.assertRaises(ValueError):
            optimal_sor_omega(A_bad)

        A_ok = np.array([[4.0, 1.0], [1.0, 4.0]])
        with self.assertRaises(ValueError):
            sor_solve(A_ok, b_bad, omega=2.1)

        A_div = np.array([[1.0, 2.0], [2.0, 1.0]])
        with self.assertRaises(ValueError):
            optimal_sor_omega(A_div)


if __name__ == "__main__":
    unittest.main()
