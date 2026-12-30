import unittest
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from lasso_solvers import (
    solve_coordinate_descent,
    solve_ista,
    solve_fista,
    solve_admm,
    make_lasso_problem,
    lasso_objective,
    kkt_residual,
)


class TestLassoSolvers(unittest.TestCase):
    def test_four_solvers_agree_and_satisfy_kkt(self):
        X, y, lam, _ = make_lasso_problem(n=100, p=40, k_sparse=6, corr=0.5, seed=3)
        cd = solve_coordinate_descent(X, y, lam, max_iter=800, tol=1e-11)
        ista = solve_ista(X, y, lam, max_iter=1500, tol=1e-11)
        fista_r = solve_fista(X, y, lam, max_iter=800, tol=1e-11, restart=True)
        admm = solve_admm(X, y, lam, rho=1.0, max_iter=800, tol=1e-11)

        f_cd = lasso_objective(X, y, cd["beta"], lam)
        for name, res in [("ISTA", ista), ("FISTA-R", fista_r), ("ADMM", admm)]:
            f_m = lasso_objective(X, y, res["beta"], lam)
            self.assertAlmostEqual(f_m, f_cd, places=4, msg=f"{name} diverged from CD")
            self.assertLess(np.linalg.norm(res["beta"] - cd["beta"], ord=np.inf), 1e-2)
        self.assertLess(kkt_residual(X, y, cd["beta"], lam), 1e-5)

    def test_high_dim_woodbury_and_square_boundary(self):
        for n, p in [(50, 120), (60, 60)]:
            X, y, lam, _ = make_lasso_problem(n=n, p=p, k_sparse=5, corr=0.3, seed=5)
            f_cd = lasso_objective(X, y, solve_coordinate_descent(X, y, lam, max_iter=600, tol=1e-10)["beta"], lam)
            f_admm = lasso_objective(X, y, solve_admm(X, y, lam, rho=1.0, max_iter=600, tol=1e-10)["beta"], lam)
            self.assertAlmostEqual(f_admm, f_cd, places=4)

    def test_lambda_max_zero_solution_and_ols_limit(self):
        X, y, _, _ = make_lasso_problem(n=80, p=20, k_sparse=4, corr=0.2, seed=11)
        lam_max = float(np.max(np.abs(X.T @ y)) / len(y))
        for fn in (solve_coordinate_descent, solve_ista, solve_fista, solve_admm):
            r = fn(X, y, lam_max * 1.05, max_iter=100)
            self.assertTrue(np.allclose(r["beta"], 0.0, atol=1e-10))
        # OLS limit (lam=0)
        beta_ols, *_ = np.linalg.lstsq(X, y, rcond=None)
        r_cd = solve_coordinate_descent(X, y, 0.0, max_iter=800, tol=1e-11)
        self.assertLess(np.linalg.norm(r_cd["beta"] - beta_ols), 1e-4)

    def test_invalid_inputs_and_zero_column(self):
        X, y, lam, _ = make_lasso_problem(n=40, p=10, seed=1)
        X[:, 0] = 0.0
        r = solve_coordinate_descent(X, y, lam, max_iter=100)
        self.assertEqual(r["beta"][0], 0.0)
        with self.assertRaises(ValueError):
            solve_coordinate_descent(X, y, -0.1)
        with self.assertRaises(ValueError):
            solve_admm(X, y, lam, rho=0.0)
        X_nan = X.copy()
        X_nan[0, 0] = np.nan
        with self.assertRaises(ValueError):
            solve_fista(X_nan, y, lam)


if __name__ == "__main__":
    unittest.main()
