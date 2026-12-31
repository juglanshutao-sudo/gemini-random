import unittest
import numpy as np
from src.solvers import denman_beavers, newton_schulz_sqrtm, schur_bjorck_sqrtm, make_test_matrix


class TestSqrtmSolvers(unittest.TestCase):
    def test_well_conditioned_all_converge(self):
        A = make_test_matrix("SPD_WellCond", n=16, seed=5)
        for fn in (lambda M: denman_beavers(M, scaled=False), lambda M: denman_beavers(M, scaled=True), newton_schulz_sqrtm, schur_bjorck_sqrtm):
            res = fn(A)
            self.assertTrue(res.converged)
            self.assertLess(res.rel_residual, 1e-8)

    def test_nonnormal_and_illcond(self):
        A = make_test_matrix("NonNormal_PosSpec", n=16, seed=2)
        r_sb = schur_bjorck_sqrtm(A)
        r_sdb = denman_beavers(A, scaled=True)
        self.assertTrue(r_sb.converged)
        self.assertTrue(r_sdb.converged)


if __name__ == "__main__":
    unittest.main()
