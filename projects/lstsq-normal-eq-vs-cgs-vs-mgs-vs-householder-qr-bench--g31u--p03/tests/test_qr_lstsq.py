import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from qr_lstsq import solve_normal_eq, solve_via_qr, qr_cgs, qr_mgs, qr_householder


class TestQRLstsq(unittest.TestCase):
    def test_well_conditioned(self):
        rng = np.random.default_rng(7)
        A = rng.normal(size=(30, 6))
        x_true = rng.normal(size=6)
        b = A @ x_true
        for fn in [
            lambda: solve_normal_eq(A, b),
            lambda: solve_via_qr(qr_cgs, A, b),
            lambda: solve_via_qr(qr_mgs, A, b),
            lambda: solve_via_qr(qr_householder, A, b),
        ]:
            x, _, _ = fn()
            self.assertLess(np.linalg.norm(x - x_true), 1e-12)

    def test_householder_orthogonality_on_lauchli(self):
        n = 8
        A = np.vstack([np.ones((1, n)), 1e-7 * np.eye(n)])
        Q_hh, _ = qr_householder(A)
        Q_cgs, _ = qr_cgs(A)
        err_hh = np.linalg.norm(Q_hh.T @ Q_hh - np.eye(n), ord=2)
        err_cgs = np.linalg.norm(Q_cgs.T @ Q_cgs - np.eye(n), ord=2)
        self.assertLess(err_hh, 1e-14)
        self.assertGreater(err_cgs, 1e-3)


if __name__ == "__main__":
    unittest.main()
