import unittest
import numpy as np
from src.logm_solvers import SOLVERS, make_spd_matrix

class TestMatrixLog(unittest.TestCase):
    def test_spd_accuracy(self):
        rng = np.random.default_rng(42)
        A, L_exact = make_spd_matrix(12, 100.0, rng)
        for name, fn in SOLVERS.items():
            L = fn(A)
            err = np.linalg.norm(L - L_exact, "fro") / np.linalg.norm(L_exact, "fro")
            self.assertLess(err, 1e-2 if "Direct" in name else 1e-11, f"{name} err={err}")

    def test_invalid_inputs_rejected(self):
        for name, fn in SOLVERS.items():
            with self.assertRaises(ValueError):
                fn(np.diag([2.0, -1.0, 3.0]))
            with self.assertRaises(ValueError):
                fn(np.diag([2.0, 0.0, 1.0]))
            with self.assertRaises(ValueError):
                fn(np.ones((2, 3)))
            with self.assertRaises(ValueError):
                fn(np.array([[2.0, 1.0], [0.0, 2.0]]))

if __name__ == "__main__":
    unittest.main()
