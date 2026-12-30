import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from solvers import (
    make_spd_matrix,
    qr_mgs,
    solve_cholesky,
    solve_lu_pp,
    solve_qr_cgs,
    solve_qr_householder,
    solve_qr_mgs,
    solve_scipy,
)


class TestLinearDirectSolversV2(unittest.TestCase):
    def test_exact_recovery_and_implicit_qr(self):
        rng = np.random.default_rng(42)
        A = make_spd_matrix(24, 1e2, rng)
        x_true = rng.standard_normal(24)
        b = A @ x_true
        for fn in [solve_lu_pp, solve_cholesky, solve_qr_householder, solve_qr_mgs, solve_qr_cgs, solve_scipy]:
            x = fn(A, b)
            self.assertLess(float(np.linalg.norm(x - x_true)), 1e-11)

    def test_non_spd_rejection_and_orthogonality_hierarchy(self):
        rng = np.random.default_rng(7)
        A_ind = np.array([[0.0, 2.0], [2.0, 0.0]])
        b = np.array([4.0, 6.0])
        with self.assertRaises(np.linalg.LinAlgError):
            solve_cholesky(A_ind, b)
        np.testing.assert_allclose(solve_lu_pp(A_ind, b), [3.0, 2.0], atol=1e-12)
        A = make_spd_matrix(32, 1e9, rng)
        _, o_hh = solve_qr_householder(A, A @ np.ones(32), compute_orth=True)
        _, o_mgs = solve_qr_mgs(A, A @ np.ones(32), compute_orth=True)
        _, o_cgs = solve_qr_cgs(A, A @ np.ones(32), compute_orth=True)
        self.assertLess(o_hh, 1e-13)
        self.assertLess(o_mgs, o_cgs)
        # Thin rectangular QR orthogonality check
        Q_rect, _ = qr_mgs(rng.standard_normal((20, 8)))
        self.assertEqual(Q_rect.shape, (20, 8))
        self.assertLess(float(np.linalg.norm(Q_rect.T @ Q_rect - np.eye(8), "fro")), 1e-12)


if __name__ == "__main__":
    unittest.main()
