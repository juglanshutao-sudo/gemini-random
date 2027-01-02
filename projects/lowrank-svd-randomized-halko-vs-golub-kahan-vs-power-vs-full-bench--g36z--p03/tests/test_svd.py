import unittest
import numpy as np
from src.svd_engines import ENGINES, make_spectral_matrix, svd_golub_kahan

class TestLowRankSVD(unittest.TestCase):
    def test_exponential_accuracy(self):
        rng = np.random.default_rng(12)
        A = make_spectral_matrix(80, 60, "exponential", rng)
        for name, fn in ENGINES.items():
            U, s, Vt = fn(A, 10, np.random.default_rng(3))
            self.assertEqual(U.shape, (80, 10))
            err = np.linalg.norm(A - (U * s) @ Vt, "fro") / np.linalg.norm(A, "fro")
            self.assertLess(err, 0.06, f"{name} err={err}")

    def test_golub_kahan_breakdown_orthonormality(self):
        rng = np.random.default_rng(5)
        A = rng.standard_normal((20, 3)) @ rng.standard_normal((3, 20))
        U, s, Vt = svd_golub_kahan(A, 6, np.random.default_rng(2))
        self.assertLess(np.linalg.norm(U.T @ U - np.eye(6), "fro"), 1e-10)
        self.assertLess(np.linalg.norm(Vt @ Vt.T - np.eye(6), "fro"), 1e-10)

    def test_invalid_rank_rejected(self):
        A = np.eye(5)
        for fn in ENGINES.values():
            with self.assertRaises(ValueError):
                fn(A, 6)
            with self.assertRaises(ValueError):
                fn(A, 0)

if __name__ == "__main__":
    unittest.main()
