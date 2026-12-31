import unittest
import numpy as np
from src.nmf_solvers import SOLVERS, make_nmf_problem, rel_err

class TestNMF(unittest.TestCase):
    def test_nonnegativity_and_decrease(self):
        rng = np.random.default_rng(5)
        X, W0, H0 = make_nmf_problem(40, 30, 5, 0.02, rng)
        for name, fn in SOLVERS.items():
            W, H, hist = fn(X, W0, H0, 30, track_history=True)
            self.assertGreaterEqual(float(W.min()), 0.0)
            self.assertGreaterEqual(float(H.min()), 0.0)
            self.assertLess(hist[-1], hist[0], f"{name} did not decrease error")

    def test_zero_and_negative_inputs(self):
        X0 = np.zeros((8, 6)); W0 = np.ones((8, 2)); H0 = np.ones((2, 6))
        for name, fn in SOLVERS.items():
            W, H, _ = fn(X0, W0, H0, 10)
            self.assertEqual(rel_err(X0, W, H), 0.0)
            with self.assertRaises(ValueError):
                fn(-np.ones((4, 4)), np.ones((4, 2)), np.ones((2, 4)), 5)

if __name__ == "__main__":
    unittest.main()
