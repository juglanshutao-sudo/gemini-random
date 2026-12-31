import unittest
import numpy as np
from src.sylvester_solvers import SOLVERS, generate_stable_sylvester, relative_residual


class TestSylvesterSolvers(unittest.TestCase):
    def test_all_solvers_accurate(self):
        A, B, C, X_true = generate_stable_sylvester(16, cond_scale=5.0, seed=7)
        for name, fn in SOLVERS:
            X = fn(A, B, C)
            res = relative_residual(A, B, C, X)
            err = np.linalg.norm(X - X_true, "fro") / np.linalg.norm(X_true, "fro")
            self.assertLess(res, 1e-9, f"{name} residual too large: {res}")
            self.assertLess(err, 1e-8, f"{name} error too large: {err}")


if __name__ == "__main__":
    unittest.main()
