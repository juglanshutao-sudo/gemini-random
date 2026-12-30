import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from heat_solvers import (
    solve_heat_ftcs,
    solve_heat_btcs,
    solve_heat_crank_nicolson,
    solve_heat_spectral,
    exact_reference_solution,
)


class TestHeatSolvers(unittest.TestCase):
    def test_spectral_matches_analytic_smooth_sine_to_machine_precision(self):
        x = np.linspace(0.0, 1.0, 65)
        u0 = np.sin(np.pi * x) + 0.5 * np.sin(3.0 * np.pi * x)
        u_spec = solve_heat_spectral(u0, alpha=0.01, t_end=0.5)
        u_ref = exact_reference_solution("smooth_sine", x, alpha=0.01, t_end=0.5)
        self.assertLess(float(np.max(np.abs(u_spec - u_ref))), 1e-13)

    def test_ftcs_blows_up_above_cfl_while_btcs_and_cn_stay_stable(self):
        x = np.linspace(0.0, 1.0, 65)
        dx = x[1] - x[0]
        u0 = np.sin(55.0 * np.pi * x)
        dt = 0.8 * dx * dx / 0.01  # r = 0.8 > 0.5
        u_ftcs = solve_heat_ftcs(u0, 0.01, dx, dt, 40)
        u_btcs = solve_heat_btcs(u0, 0.01, dx, dt, 40)
        u_cn = solve_heat_crank_nicolson(u0, 0.01, dx, dt, 40)
        self.assertGreater(float(np.max(np.abs(u_ftcs))), 10.0)
        self.assertLess(float(np.max(np.abs(u_btcs))), 1.0)
        self.assertLess(float(np.max(np.abs(u_cn))), 1.0)

    def test_crank_nicolson_more_accurate_than_btcs_on_smooth(self):
        x = np.linspace(0.0, 1.0, 65)
        dx = x[1] - x[0]
        u0 = np.sin(np.pi * x) + 0.5 * np.sin(3.0 * np.pi * x)
        u_ref = exact_reference_solution("smooth_sine", x, 0.01, 0.5)
        dt = 0.5 / 40
        err_btcs = float(np.sqrt(np.mean((solve_heat_btcs(u0, 0.01, dx, dt, 40) - u_ref) ** 2)))
        err_cn = float(np.sqrt(np.mean((solve_heat_crank_nicolson(u0, 0.01, dx, dt, 40) - u_ref) ** 2)))
        self.assertLess(err_cn, err_btcs)


if __name__ == "__main__":
    unittest.main()
