import unittest
import numpy as np
from src.sylvester_solvers import SOLVERS, generate_stable_sylvester, relative_residual


class TestSylvesterSolvers(unittest.TestCase):
    def test_all_solvers_accurate_across_scales(self):
        for cond in (1.0, 50.0):
            A, B, C, X_true = generate_stable_sylvester(16, cond_scale=cond, seed=7)
            for name, fn in SOLVERS:
                X = fn(A, B, C)
                res = relative_residual(A, B, C, X)
                err = np.linalg.norm(X - X_true, "fro") / np.linalg.norm(X_true, "fro")
                self.assertLess(res, 1e-9, f"{name} (cond={cond}) residual={res}")
                self.assertLess(err, 1e-8, f"{name} (cond={cond}) error={err}")

    def test_oscillatory_complex_spectrum(self):
        A = np.array([[-0.5, 20.0], [-20.0, -0.5]])
        B = np.array([[-0.5, 20.0], [-20.0, -0.5]])
        X_true = np.array([[1.0, -2.0], [3.0, 0.5]])
        C = A @ X_true + X_true @ B
        for name, fn in SOLVERS:
            X = fn(A, B, C)
            err = np.linalg.norm(X - X_true, "fro") / np.linalg.norm(X_true, "fro")
            self.assertLess(err, 1e-8, f"{name} failed oscillatory spectrum: err={err}")


if __name__ == "__main__":
    unittest.main()
