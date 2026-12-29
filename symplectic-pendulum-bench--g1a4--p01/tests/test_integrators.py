import unittest, math
import numpy as np
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from integrators import (
    hh_energy, step_rk4_hh, step_yoshida4_hh, step_euler_hh,
    dp_energy, step_naive_split_dp, step_implicit_midpoint_dp, run_trajectory
)

class TestIntegrators(unittest.TestCase):
    def test_yoshida4_beats_rk4_energy_conservation_hh(self):
        y0 = 0.1
        px0 = math.sqrt(2.0 * (1.0/12.0 - 0.5*y0*y0 + y0**3/3.0))
        s0 = np.array([0.0, y0, px0, 0.0])
        r_y = run_trajectory(step_yoshida4_hh, hh_energy, s0, 0.1, 200.0)
        r_r = run_trajectory(step_rk4_hh, hh_energy, s0, 0.1, 200.0)
        self.assertFalse(r_y["diverged"])
        self.assertLess(r_y["max_rel_energy_err"], r_r["max_rel_energy_err"])

    def test_non_separable_naive_split_fails_vs_implicit_midpoint(self):
        s0 = np.array([1.2, -0.6, 0.0, 0.0])
        r_naive = run_trajectory(step_naive_split_dp, dp_energy, s0, 0.01, 40.0)
        r_imp = run_trajectory(step_implicit_midpoint_dp, dp_energy, s0, 0.01, 40.0)
        self.assertGreater(r_naive["max_rel_energy_err"], 0.1)
        self.assertLess(r_imp["max_rel_energy_err"], 0.01)

if __name__ == "__main__":
    unittest.main()
