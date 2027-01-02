import unittest, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import integrators as ig

class TestIntegratorsV3(unittest.TestCase):
    def test_fsal_verlet_nfe_is_one_per_step(self):
        s0 = ig.make_hh_ic(1.0 / 12.0)
        res = ig.run_trajectory(ig.step_verlet_hh, ig.hh_energy, ig.hh_rhs, s0, 0.05, 5.0)
        self.assertEqual(res["total_nfe"], res["steps"] + 1)

    def test_yoshida_beats_rk4_on_chaotic_slope(self):
        s0 = ig.make_hh_ic(1.0 / 8.0, y0=0.05)
        r_rk = ig.run_trajectory(ig.step_rk4_hh, ig.hh_energy, ig.hh_rhs, s0, 0.1, 200.0)
        r_yo = ig.run_trajectory(ig.step_yoshida4_hh, ig.hh_energy, ig.hh_rhs, s0, 0.1, 200.0)
        self.assertLess(r_yo["max_rel_energy_err"], r_rk["max_rel_energy_err"])
        self.assertLess(abs(r_yo["drift_slope_per_t"]), abs(r_rk["drift_slope_per_t"]))

    def test_implicit_midpoint_crossover_at_dt04(self):
        dp0 = np.array([1.2, -0.6, 0.0, 0.0])
        r_rk = ig.run_trajectory(ig.step_rk4_dp, ig.dp_energy, ig.dp_rhs, dp0, 0.04, 200.0)
        r_im = ig.run_trajectory(ig.step_implicit_midpoint_dp, ig.dp_energy, ig.dp_rhs, dp0, 0.04, 200.0)
        self.assertLess(r_im["max_rel_energy_err"], r_rk["max_rel_energy_err"])
        self.assertEqual(r_im["non_converged_steps"], 0)

    def test_hermite_poincare_records_crossings(self):
        s0 = ig.make_hh_ic(1.0 / 12.0)
        res = ig.run_trajectory(ig.step_yoshida4_hh, ig.hh_energy, ig.hh_rhs, s0, 0.1, 100.0, record_poincare=True)
        self.assertGreater(len(res["poincare"]), 5)

if __name__ == "__main__":
    unittest.main()
