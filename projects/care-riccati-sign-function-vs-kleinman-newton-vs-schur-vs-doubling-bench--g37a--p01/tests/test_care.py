import unittest
import numpy as np
from src.care_solvers import SOLVERS, make_care_problem, care_residual


class TestCARESolvers(unittest.TestCase):
    def test_all_solvers_agree_and_satisfy_care(self):
        A, B, Q, R, G = make_care_problem(8, scale=10.0, seed=7)
        ref = SOLVERS["Hamiltonian Schur"](A, G, Q)
        for name, fn in SOLVERS.items():
            X = fn(A, G, Q)
            self.assertTrue(np.allclose(X, X.T, atol=1e-10), f"{name} not symmetric")
            eigvals = np.linalg.eigvalsh(X)
            self.assertGreater(float(np.min(eigvals)), 0.0, f"{name} not SPD")
            res = care_residual(A, G, Q, X)
            self.assertLess(res, 1e-10, f"{name} residual too high: {res}")
            self.assertLess(float(np.linalg.norm(X - ref, "fro") / np.linalg.norm(ref, "fro")), 1e-9, f"{name} differs from Schur")


if __name__ == "__main__":
    unittest.main()
