import unittest, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from heat_solver import analytical_rect_heat, solve_explicit_fdm, solve_cn_adi_rannacher, solve_adaptive_two_level

class TestHeatSolverV3(unittest.TestCase):
    def test_second_order_spatial_convergence(self):
        u17, X17, Y17, _, _, _ = solve_explicit_fdm(17, 0.2, l_shaped=False)
        u33, X33, Y33, _, _, _ = solve_explicit_fdm(33, 0.2, l_shaped=False)
        e17 = np.max(np.abs(u17 - analytical_rect_heat(X17, Y17, 0.2)))
        e33 = np.max(np.abs(u33 - analytical_rect_heat(X33, Y33, 0.2)))
        self.assertGreater(e17 / e33, 3.5)

    def test_cn_adi_matches_analytical(self):
        u, X, Y, _, _, _ = solve_cn_adi_rannacher(33, 0.2, dt=0.005, l_shaped=False)
        err = np.max(np.abs(u - analytical_rect_heat(X, Y, 0.2)))
        self.assertLess(err, 5e-4)

    def test_causal_amr_dominates_uniform_on_sharp_hotspot(self):
        u_ref, _, _, _, _, m_ref = solve_explicit_fdm(97, 0.2, l_shaped=True, sigma=0.02)
        u_u49, _, _, _, _, _ = solve_cn_adi_rannacher(49, 0.2, dt=0.01, l_shaped=True, sigma=0.02)
        u_amr, _, _, _, _, m_amr = solve_adaptive_two_level(33, 97, 0.2, grad_thresh=0.35, sigma=0.02)
        err_u49 = abs(u_u49.max() - u_ref.max()) / u_ref.max()
        err_amr = abs(u_amr.max() - u_ref.max()) / u_ref.max()
        self.assertLess(err_amr, 0.01)
        self.assertLess(err_amr, err_u49)
        self.assertLess(m_amr["dofs"] / m_ref["dofs"], 0.35)

if __name__ == "__main__":
    unittest.main()
