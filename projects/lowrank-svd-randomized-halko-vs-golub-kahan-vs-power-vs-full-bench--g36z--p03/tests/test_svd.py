import unittest
import numpy as np
from src.svd_engines import ENGINES, make_spectral_matrix

class TestLowRankSVD(unittest.TestCase):
    def test_exponential_accuracy(self):
        rng = np.random.default_rng(12)
        A = make_spectral_matrix(80, 80, "exponential", rng)
        for name, fn in ENGINES.items():
            U, s, Vt = fn(A, 10, np.random.default_rng(3))
            self.assertEqual(U.shape, (80, 10))
            err = np.linalg.norm(A - (U * s) @ Vt, "fro") / np.linalg.norm(A, "fro")
            self.assertLess(err, 0.06, f"{name} err={err}")

if __name__ == "__main__":
    unittest.main()
