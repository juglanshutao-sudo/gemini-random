import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qp_solvers import generate_box_qp, solve_scipy_slsqp, solve_qp_fista, solve_qp_admm, solve_qp_ipm


class TestQPSolvers(unittest.TestCase):
    def test_all_qp_solvers_agree(self):
        Q, c, lb, ub = generate_box_qp(25, seed=9, kappa=50.0)
        ref = solve_scipy_slsqp(Q, c, lb, ub)
        ipm = solve_qp_ipm(Q, c, lb, ub)
        admm = solve_qp_admm(Q, c, lb, ub)
        fista = solve_qp_fista(Q, c, lb, ub)
        self.assertTrue(ipm["success"] and admm["success"] and fista["success"])
        for out in (ipm, admm, fista):
            self.assertLess(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-5)


if __name__ == "__main__":
    unittest.main()
