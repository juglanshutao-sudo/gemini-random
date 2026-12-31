import unittest
import numpy as np
from src.qr_solvers import SOLVERS, qr_householder, qr_givens


class TestQRSolvers(unittest.TestCase):
    def test_well_conditioned_and_ill_conditioned(self):
        rng = np.random.default_rng(19)
        A = rng.standard_normal((16, 12))
        for name, fn in SOLVERS.items():
            Q, R = fn(A)
            self.assertEqual(Q.shape, (16, 12))
            self.assertEqual(R.shape, (12, 12))
            self.assertLess(float(np.linalg.norm(A - Q @ R)), 1e-11, name)
            self.assertLess(float(np.linalg.norm(Q.T @ Q - np.eye(12))), 1e-11, name)
        # Rank-deficient zero-column matrix: Householder & Givens preserve full Q^T Q = I
        Z = np.zeros((10, 6))
        Z[:, 0] = 1.0
        for fn in (qr_householder, qr_givens):
            Q, R = fn(Z)
            self.assertLess(float(np.linalg.norm(Q.T @ Q - np.eye(6))), 1e-12)

    def test_wide_matrix_rejected(self):
        for fn in SOLVERS.values():
            with self.assertRaises(ValueError):
                fn(np.ones((6, 10)))


if __name__ == "__main__":
    unittest.main()
