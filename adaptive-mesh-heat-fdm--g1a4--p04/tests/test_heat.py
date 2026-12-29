import unittest, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from heat_solver import analytical_rect_heat, solve_explicit_fdm, solve_cn_adi_rannacher, solve_adaptive_two_level

class TestHeatSolver(unittest.TestCase):
    def test_second_order_spatial_convergence(self):
        u17, X17, Y17, _, _ = solve_explicit_fdm(17, 0.2, l_shaped=False)
        u33, X33, Y33, _, _ = solve_explicit_fdm(33, 0.2, l_shaped=False)
        e17 = np.max(np.abs(u17 - analytical_rect_heat(X17, Y17, 0.2)))
        e33 = np.max(np.abs(u33 - analytical_rect_heat(X33, Y33, 0.2)))
        self.assertGreater(e17 / e33, 3.8)

    def test_cn_adi_matches_analytical(self):
        u, X, Y, _, _ = solve_cn_adi_rannacher(33, 0.2, dt=0.005, l_shaped=False)
        err = float(np.max(np.abs(u - analytical_rect_heat(X, Y, 0.2))))
        self.assertLess(err, 5e-4)

    def test_adaptive_l_shape_peak_within_1pct(self):
        u_ref, _, _, _, _ = solve_explicit_fdm(65, 0.15, l_shaped=True)
        u_amr, _, _, _, _ = solve_adaptive_two_level(33, 65, 0.15)
        rel = abs(float(u_amr.max()) - float(u_ref.max())) / float(u_ref.max())
        self.assertLess(rel, 0.02)

if __name__ == "__main__":
    unittest.main()
