import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from qp_solvers import (
    box_kkt_residual, generate_box_qp, solve_qp_admm, solve_qp_fista, solve_qp_ipm, solve_scipy_lbfgsb
)


class TestBoxQP(unittest.TestCase):
    def test_solvers_satisfy_kkt_and_bounds(self):
        for kappa in (50.0, 1000.0):
            Q, c, lb, ub = generate_box_qp(25, kappa=kappa, seed=5)
            ref = solve_scipy_lbfgsb(Q, c, lb, ub)
            for fn in (solve_qp_ipm, solve_qp_admm, solve_qp_fista):
                out = fn(Q, c, lb, ub)
                self.assertTrue(np.all(out["x"] >= lb - 1e-8))
                self.assertTrue(np.all(out["x"] <= ub + 1e-8))
                self.assertLess(box_kkt_residual(Q, c, lb, ub, out["x"]), 1e-5)
                self.assertLess(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-5)


if __name__ == "__main__":
    unittest.main()
