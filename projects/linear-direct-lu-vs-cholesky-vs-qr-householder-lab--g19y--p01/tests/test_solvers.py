import sys, unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from solvers import (
    make_spd_matrix,
    solve_cholesky,
    solve_lu_pp,
    solve_qr_cgs,
    solve_qr_householder,
    solve_qr_mgs,
    solve_scipy,
)


class TestLinearDirectSolvers(unittest.TestCase):
    def test_exact_recovery_well_conditioned(self):
        rng = np.random.default_rng(42)
        A = make_spd_matrix(24, 1e2, rng)
        x_true = rng.standard_normal(24)
        b = A @ x_true
        for fn in [solve_lu_pp, solve_cholesky, solve_scipy]:
            x = fn(A, b)
            self.assertLess(float(np.linalg.norm(x - x_true)), 1e-11)
        x_hh, o_hh = solve_qr_householder(A, b)
        x_mgs, o_mgs = solve_qr_mgs(A, b)
        x_cgs, o_cgs = solve_qr_cgs(A, b)
        self.assertLess(float(np.linalg.norm(x_hh - x_true)), 1e-11)
        self.assertLess(float(np.linalg.norm(x_mgs - x_true)), 1e-11)
        self.assertLess(float(np.linalg.norm(x_cgs - x_true)), 1e-11)
        self.assertLess(o_hh, 1e-13)
        self.assertLess(o_mgs, 1e-12)

    def test_orthogonality_hierarchy_ill_conditioned(self):
        rng = np.random.default_rng(7)
        A = make_spd_matrix(32, 1e9, rng)
        b = A @ np.ones(32)
        _, o_hh = solve_qr_householder(A, b)
        _, o_mgs = solve_qr_mgs(A, b)
        _, o_cgs = solve_qr_cgs(A, b)
        self.assertLess(o_hh, 1e-13)
        self.assertLess(o_mgs, o_cgs)


if __name__ == "__main__":
    unittest.main()
