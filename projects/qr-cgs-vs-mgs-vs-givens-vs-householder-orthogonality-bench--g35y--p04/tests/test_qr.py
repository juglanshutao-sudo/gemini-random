import unittest
import numpy as np
from src.qr_solvers import SOLVERS


class TestQRSolvers(unittest.TestCase):
    def test_well_conditioned_qr(self):
        rng = np.random.default_rng(19)
        A = rng.standard_normal((16, 12))
        for name, fn in SOLVERS.items():
            Q, R = fn(A)
            self.assertEqual(Q.shape, (16, 12))
            self.assertEqual(R.shape, (12, 12))
            self.assertLess(float(np.linalg.norm(A - Q @ R)), 1e-11, name)
            self.assertLess(float(np.linalg.norm(Q.T @ Q - np.eye(12))), 1e-11, name)


if __name__ == "__main__":
    unittest.main()
