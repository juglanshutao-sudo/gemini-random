import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lp_solvers import (
    generate_feasible_lp,
    solve_highs,
    solve_primal_dual_ipm,
    solve_admm_lp,
    solve_two_phase_simplex,
)


class TestLPSolvers(unittest.TestCase):
    def test_all_lp_solvers_agree(self):
        c, A, b = generate_feasible_lp(12, 30, seed=17, ill_cond=False)
        ref = solve_highs(c, A, b)
        self.assertTrue(ref["success"])
        s_out = solve_two_phase_simplex(c, A, b)
        ipm_out = solve_primal_dual_ipm(c, A, b)
        admm_out = solve_admm_lp(c, A, b)
        self.assertTrue(s_out["success"] and ipm_out["success"])
        self.assertLess(abs(s_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-8)
        self.assertLess(abs(ipm_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-6)
        self.assertLess(abs(admm_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-2)

    def test_infeasible_and_max_iter_flags(self):
        # Infeasible: x1 + x2 = -1 with x >= 0
        c = np.array([1.0, 1.0])
        A = np.array([[1.0, 1.0]])
        b = np.array([-1.0])
        s_infeas = solve_two_phase_simplex(c, A, b)
        self.assertFalse(s_infeas["success"])
        # Force non-convergence via max_iter=1
        c2, A2, b2 = generate_feasible_lp(10, 25, seed=99)
        self.assertFalse(solve_primal_dual_ipm(c2, A2, b2, max_iter=1)["success"])
        self.assertFalse(solve_admm_lp(c2, A2, b2, max_iter=1)["success"])


if __name__ == "__main__":
    unittest.main()
