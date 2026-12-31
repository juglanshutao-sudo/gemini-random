import unittest
import numpy as np
from src.solvers import (
    denman_beavers_sqrtm,
    newton_schulz_sqrtm,
    schur_bjorck_sqrtm,
    eig_sqrtm,
    generate_test_matrix,
)


class TestSqrtmV2(unittest.TestCase):
    def test_all_five_methods_on_regimes(self):
        for reg in ("SPD_WellCond", "SPD_IllCond_1e4", "NonNormal_JordanPert"):
            A = generate_test_matrix(reg, n=12, seed=7)
            for fn in (
                lambda M: denman_beavers_sqrtm(M, False),
                lambda M: denman_beavers_sqrtm(M, True),
                newton_schulz_sqrtm,
                schur_bjorck_sqrtm,
                eig_sqrtm,
            ):
                r = fn(A)
                self.assertTrue(r.converged, f"{r.method} failed on {reg}: rr={r.rel_residual}")
                self.assertLess(r.rel_residual, 1e-6)

    def test_edge_cases_and_stability(self):
        with self.assertRaises(ValueError):
            schur_bjorck_sqrtm(np.zeros((0, 0)))
        with self.assertRaises(ValueError):
            eig_sqrtm(np.ones((2, 3)))

        # Small-norm negative real -> complex root must not be stripped to 0
        r_small = schur_bjorck_sqrtm(np.array([[-1e-16]]))
        self.assertTrue(np.iscomplexobj(r_small.X))
        self.assertTrue(r_small.converged)

        # Extreme large norm -> Newton-Schulz must not overflow Frobenius norm
        r_big = newton_schulz_sqrtm(1e200 * np.eye(2))
        self.assertTrue(r_big.converged)
        self.assertLess(r_big.rel_residual, 1e-10)

        # Nilpotent Jordan block has no square root -> SchurBjorck must report converged=False
        J = np.array([[0.0, 1.0], [0.0, 0.0]])
        r_nilp = schur_bjorck_sqrtm(J)
        self.assertFalse(r_nilp.converged)


if __name__ == "__main__":
    unittest.main()
