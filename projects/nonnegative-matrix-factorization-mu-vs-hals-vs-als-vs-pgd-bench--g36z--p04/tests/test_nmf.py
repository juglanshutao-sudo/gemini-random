import unittest
import numpy as np
from src.nmf_solvers import SOLVERS, make_nmf_problem

class TestNMF(unittest.TestCase):
    def test_nonnegativity_and_decrease(self):
        rng = np.random.default_rng(5)
        X, W0, H0 = make_nmf_problem(40, 30, 5, 0.02, rng)
        for name, fn in SOLVERS.items():
            W, H, hist = fn(X, W0, H0, 30)
            self.assertGreaterEqual(float(W.min()), 0.0)
            self.assertGreaterEqual(float(H.min()), 0.0)
            self.assertLess(hist[-1], hist[0], f"{name} did not decrease error")

if __name__ == "__main__":
    unittest.main()
