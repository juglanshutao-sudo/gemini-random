import unittest
import numpy as np
from scipy.linalg import logm as scipy_logm
from src.logm_solvers import SOLVERS, make_spd_matrix

class TestMatrixLog(unittest.TestCase):
    def test_spd_accuracy(self):
        rng = np.random.default_rng(42)
        A = make_spd_matrix(12, 100.0, rng)
        ref = np.real(scipy_logm(A))
        for name, fn in SOLVERS.items():
            L = fn(A)
            err = np.linalg.norm(L - ref, "fro") / np.linalg.norm(ref, "fro")
            self.assertLess(err, 1e-2 if "Direct" in name else 1e-10, f"{name} err={err}")

    def test_identity_zero(self):
        I = np.eye(6)
        for name, fn in SOLVERS.items():
            self.assertLess(np.linalg.norm(fn(I), "fro"), 1e-12)

if __name__ == "__main__":
    unittest.main()
