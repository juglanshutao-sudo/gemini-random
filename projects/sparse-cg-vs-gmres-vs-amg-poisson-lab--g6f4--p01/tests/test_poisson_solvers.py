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
            solve_multigrid_vcycle(15, b, eps_x=1.0, tol=1e-8, max_cycles=30),
        ]:
            self.assertLessEqual(res["residuals"][-1], 1e-8)
            err = np.linalg.norm(res["x"] - u_exact) / np.linalg.norm(u_exact)
            self.assertLess(err, 1e-6)

    def test_ic0_beats_cg_on_anisotropy(self):
        A, b, _ = build_anisotropic_poisson_2d(15, eps_x=0.01)
        cg = solve_cg(A, b, tol=1e-8, max_iter=200)
        ic0 = solve_cg(A, b, tol=1e-8, max_iter=200, M_inv=make_ic0_precond(A))
        self.assertLess(ic0["iters"], cg["iters"])


if __name__ == "__main__":
    unittest.main()
