import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lp_solvers import generate_feasible_lp, solve_highs, solve_primal_dual_ipm, solve_admm_lp, solve_two_phase_simplex


class TestLPSolvers(unittest.TestCase):
    def test_all_lp_solvers_agree(self):
        c, A, b = generate_feasible_lp(12, 30, seed=17, ill_cond=False)
        ref = solve_highs(c, A, b)
        self.assertTrue(ref["success"])
        s_out = solve_two_phase_simplex(c, A, b)
        ipm_out = solve_primal_dual_ipm(c, A, b)
        admm_out = solve_admm_lp(c, A, b)
        self.assertLess(abs(s_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-8)
        self.assertLess(abs(ipm_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-6)
        self.assertLess(abs(admm_out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0), 1e-2)


if __name__ == "__main__":
    unittest.main()
