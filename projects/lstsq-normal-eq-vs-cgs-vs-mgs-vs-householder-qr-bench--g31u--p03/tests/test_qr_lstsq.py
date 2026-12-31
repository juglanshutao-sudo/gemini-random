import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from qr_lstsq import qr_cgs, qr_householder, qr_mgs, solve_mgs_augmented, solve_normal_eq, solve_via_qr


class TestQRLstsq(unittest.TestCase):
    def test_lauchli_and_augmented_mgs_stability(self):
        n = 6
        eps = 1e-7
        A = np.vstack([np.ones((1, n)), eps * np.eye(n)])
        x_true = np.arange(1.0, n + 1.0)
        b = A @ x_true
        xh, oh = solve_via_qr(A, b, qr_householder)
        xm_aug, _ = solve_mgs_augmented(A, b)
        self.assertLess(oh, 1e-13)
        self.assertLess(np.linalg.norm(xh - x_true) / np.linalg.norm(x_true), 1e-6)
        self.assertLess(np.linalg.norm(xm_aug - x_true) / np.linalg.norm(x_true), 1e-6)

    def test_small_scale_matrix_and_cholesky_fail_honesty(self):
        rng = np.random.default_rng(11)
        A = rng.standard_normal((12, 4)) * 1e-16
        x_true = np.array([1.0, -2.0, 3.0, -4.0])
        b = A @ x_true
        xh, oh = solve_via_qr(A, b, qr_householder)
        self.assertLess(oh, 1e-13)
        self.assertLess(np.linalg.norm(xh - x_true) / np.linalg.norm(x_true), 1e-12)

        # Rank-deficient A -> Normal Eq Cholesky must fail honestly with NaN
        A_sing = np.ones((8, 4))
        x_ne, ok = solve_normal_eq(A_sing, np.ones(8))
        self.assertFalse(ok)
        self.assertTrue(np.all(np.isnan(x_ne)))

        with self.assertRaises(ValueError):
            qr_householder(np.ones((3, 5)))


if __name__ == "__main__":
    unittest.main()
