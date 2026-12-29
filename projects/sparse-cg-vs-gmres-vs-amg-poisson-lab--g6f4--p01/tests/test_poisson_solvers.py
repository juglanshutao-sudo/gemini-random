import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from poisson_solvers import (
    build_anisotropic_poisson_2d,
    make_ic0_precond,
    make_jacobi_precond,
    solve_cg,
    solve_gmres,
    solve_multigrid_vcycle,
)


class TestPoissonSolvers(unittest.TestCase):
    def test_isotropic_convergence_all_solvers(self):
        A, b, u_exact = build_anisotropic_poisson_2d(15, eps_x=1.0)
        for res in [
            solve_cg(A, b, tol=1e-8, max_iter=200),
            solve_cg(A, b, tol=1e-8, max_iter=200, M_inv=make_jacobi_precond(A)),
            solve_cg(A, b, tol=1e-8, max_iter=200, M_inv=make_ic0_precond(A)),
            solve_gmres(A, b, restart=20, tol=1e-8, max_matvecs=250),
            solve_multigrid_vcycle(15, b, eps_x=1.0, tol=1e-8, max_cycles=30, smoother="point"),
            solve_multigrid_vcycle(15, b, eps_x=1.0, tol=1e-8, max_cycles=30, smoother="line"),
        ]:
            self.assertTrue(res["converged"])
            err = np.linalg.norm(res["x"] - u_exact) / np.linalg.norm(u_exact)
            self.assertLess(err, 1e-6)

    def test_line_mg_converges_under_strong_anisotropy(self):
        A, b, _ = build_anisotropic_poisson_2d(15, eps_x=0.005)
        res_ln = solve_multigrid_vcycle(15, b, eps_x=0.005, tol=1e-8, max_cycles=20, smoother="line")
        self.assertTrue(res_ln["converged"])
        self.assertLess(res_ln["iters"], 12)

    def test_gmres_budget_and_validation(self):
        A, b, _ = build_anisotropic_poisson_2d(15, eps_x=0.1)
        res = solve_gmres(A, b, restart=5, tol=1e-12, max_matvecs=10)
        self.assertLessEqual(res["matvecs"], 10)
        with self.assertRaises(ValueError):
            solve_multigrid_vcycle(0, np.zeros(0))
        with self.assertRaises(ValueError):
            build_anisotropic_poisson_2d(15, eps_x=-1.0)


if __name__ == "__main__":
    unittest.main()
