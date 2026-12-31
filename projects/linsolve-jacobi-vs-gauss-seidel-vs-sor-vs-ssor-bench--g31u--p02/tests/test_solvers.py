import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from solvers import jacobi_solve, gauss_seidel_solve, sor_solve, ssor_solve, optimal_sor_omega


class TestSolvers(unittest.TestCase):
    def test_spd_accuracy(self):
        n = 16
        A = np.diag(np.full(n, 4.0)) + np.diag(np.full(n - 1, -1.0), 1) + np.diag(np.full(n - 1, -1.0), -1)
        x_true = np.linspace(1.0, 2.0, n)
        b = A @ x_true
        w = optimal_sor_omega(A)
        for fn in [
            lambda: jacobi_solve(A, b, 1e-10, 500),
            lambda: gauss_seidel_solve(A, b, 1e-10, 500),
            lambda: sor_solve(A, b, w, 1e-10, 500),
            lambda: ssor_solve(A, b, w, 1e-10, 500),
        ]:
            x, it, hist, ok = fn()
            self.assertTrue(ok)
            self.assertLess(np.linalg.norm(x - x_true), 1e-8)

    def test_sor_faster_than_jacobi(self):
        n = 20
        A = np.diag(np.full(n, 2.1)) + np.diag(np.full(n - 1, -1.0), 1) + np.diag(np.full(n - 1, -1.0), -1)
        b = np.ones(n)
        _, it_j, _, _ = jacobi_solve(A, b, 1e-8, 2000)
        _, it_s, _, _ = sor_solve(A, b, optimal_sor_omega(A), 1e-8, 2000)
        self.assertLess(it_s, it_j)


if __name__ == "__main__":
    unittest.main()
