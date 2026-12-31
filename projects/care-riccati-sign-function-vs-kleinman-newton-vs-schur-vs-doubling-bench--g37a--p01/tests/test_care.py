import unittest
import numpy as np
from src.care_solvers import SOLVERS, make_care_problem, care_residual, solve_care_kleinman, solve_care_sign


class TestCARESolvers(unittest.TestCase):
    def test_all_solvers_agree_across_scales(self):
        for scale in [1.0, 100.0]:
            A, B, Q, R, G = make_care_problem(12, scale=scale, seed=7)
            ref = SOLVERS["Hamiltonian Schur"](A, G, Q)
            for name, fn in SOLVERS.items():
                X = fn(A, G, Q)
                self.assertTrue(np.allclose(X, X.T, atol=1e-10), f"{name} not symmetric")
                self.assertGreater(float(np.min(np.linalg.eigvalsh(X))), 0.0)
                self.assertLess(care_residual(A, G, Q, X), 1e-11)
                self.assertLess(float(np.linalg.norm(X - ref, "fro") / np.linalg.norm(ref, "fro")), 1e-9)

    def test_non_hurwitz_kleinman_rejected(self):
        with self.assertRaises(ValueError):
            solve_care_kleinman(np.array([[1.0, 0.0], [0.0, 2.0]]), np.eye(2), np.eye(2))

    def test_imaginary_hamiltonian_sign_rejected(self):
        with self.assertRaises(ValueError):
            solve_care_sign(np.array([[0.0, -1.0], [1.0, 0.0]]), np.zeros((2, 2)), np.zeros((2, 2)))
