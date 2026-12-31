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
            self.assertTrue(res.converged, f"{res.method} failed")
            self.assertLess(res.true_rel_residual, 1e-7)
            self.assertEqual(len(res.residual_history), res.iterations + 1)

    def test_scale_invariant_tiny_rhs(self):
        A, b = build_convection_diffusion_2d(8, 5.0, 42)
        b_tiny = b * 1e-16
        for fn in (solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr):
            res = fn(A, b_tiny, tol=1e-8, max_iter=300)
            self.assertTrue(res.converged, f"{res.method} broke down on tiny RHS")
            self.assertFalse(res.breakdown)

    def test_zero_rhs_and_skew_breakdown(self):
        A = np.eye(5) * 2.0
        for fn in (solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr):
            res = fn(A, np.zeros(5))
            self.assertTrue(res.converged)
            self.assertEqual(res.matvecs, 0)
        A_skew = np.array([[0.0, -1.0], [1.0, 0.0]])
        res_b = solve_bicg(A_skew, np.array([1.0, 0.0]))
        self.assertTrue(res_b.breakdown)
        self.assertFalse(res_b.converged)

    def test_nonnormal_and_indefinite(self):
        A1, b1 = build_nonnormal_perturbed(40, 1.2, 7)
        self.assertTrue(solve_bicgstab(A1, b1, tol=1e-8, max_iter=300).converged)
        A2, b2 = build_indefinite_nonsymmetric(40, 7)
        self.assertTrue(solve_tfqmr(A2, b2, tol=1e-8, max_iter=300).converged)


if __name__ == "__main__":
    unittest.main()
