import unittest
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from lasso_solvers import (
    solve_coordinate_descent,
    solve_ista,
    solve_fista,
    solve_admm,
    make_correlated_lasso,
)


class TestLassoSolvers(unittest.TestCase):
    def test_all_four_solvers_agree_on_optimum(self):
        X, y, _, lam = make_correlated_lasso(100, 40, 8, 0.5, 0.4, seed=1)
        cd = solve_coordinate_descent(X, y, lam, 600, 1e-10)
        ista = solve_ista(X, y, lam, 1200, 1e-10)
        fista = solve_fista(X, y, lam, 600, 1e-10, restart=True)
        admm = solve_admm(X, y, lam, 1.0, 600, 1e-10)
        f_ref = cd["history"][-1]
        for r in (ista, fista, admm):
            self.assertLess(abs(r["history"][-1] - f_ref), 1e-4)

    def test_woodbury_admm_matches_cd_for_p_gt_n(self):
        X, y, _, lam = make_correlated_lasso(50, 120, 6, 0.4, 0.4, seed=2)
        cd = solve_coordinate_descent(X, y, lam, 800, 1e-10)
        admm = solve_admm(X, y, lam, 1.0, 800, 1e-10)
        self.assertLess(abs(admm["history"][-1] - cd["history"][-1]), 1e-4)


if __name__ == "__main__":
    unittest.main()
