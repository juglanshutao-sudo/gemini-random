import unittest
import numpy as np
from src.nnls_solvers import SOLVERS, make_nnls_problem, kkt_violation


class TestNNLS(unittest.TestCase):
    def test_all_solvers_kkt_and_nonneg(self):
        A, b = make_nnls_problem(80, 40, sparsity=0.5, kappa=100.0, seed=13)
        ref = SOLVERS["Lawson-Hanson (SciPy)"](A, b)
        for name, fn in SOLVERS.items():
            x = fn(A, b)
            self.assertGreaterEqual(float(np.min(x)), -1e-12, name)
            self.assertLess(kkt_violation(A, b, x), 1e-4, name)
            self.assertLess(float(np.linalg.norm(x - ref) / max(np.linalg.norm(ref), 1.0)), 1e-3, name)

    def test_validation(self):
        with self.assertRaises(ValueError):
            SOLVERS["FNNLS (Bro-De Jong)"](np.ones((4, 3)), np.ones(5))
