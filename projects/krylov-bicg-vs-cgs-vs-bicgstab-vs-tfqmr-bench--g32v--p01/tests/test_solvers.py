import unittest
import numpy as np
from src.solvers import (
    solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr,
    build_convection_diffusion_2d, build_nonnormal_perturbed, build_indefinite_nonsymmetric,
)


class TestKrylovSolvers(unittest.TestCase):
    def test_all_converge_on_mild_convdiff(self):
        A, b = build_convection_diffusion_2d(8, 5.0, 42)
        for fn in (solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr):
            res = fn(A, b, tol=1e-8, max_iter=300)
            self.assertTrue(res.converged, f"{res.method} failed to converge")
            self.assertLess(res.true_rel_residual, 1e-7)
            self.assertGreater(res.matvecs, 0)

    def test_zero_rhs(self):
        A = np.eye(5) * 2.0
        b = np.zeros(5)
        for fn in (solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr):
            res = fn(A, b)
            self.assertTrue(res.converged)
            self.assertEqual(res.matvecs, 0)

    def test_nonnormal_and_indefinite_builders(self):
        A1, b1 = build_nonnormal_perturbed(40, 1.2, 7)
        self.assertEqual(A1.shape, (40, 40))
        res1 = solve_bicgstab(A1, b1, tol=1e-8, max_iter=300)
        self.assertTrue(res1.converged)
        A2, b2 = build_indefinite_nonsymmetric(40, 7)
        res2 = solve_tfqmr(A2, b2, tol=1e-8, max_iter=300)
        self.assertTrue(res2.converged)


if __name__ == "__main__":
    unittest.main()
