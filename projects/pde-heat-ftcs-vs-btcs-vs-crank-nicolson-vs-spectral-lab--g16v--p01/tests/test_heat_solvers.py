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
    total_variation,
)


class TestHeatSolvers(unittest.TestCase):
    def test_spectral_matches_analytic_smooth_sine_to_machine_precision(self):
        x = np.linspace(0.0, 1.0, 65)
        u0 = np.sin(np.pi * x) + 0.5 * np.sin(3.0 * np.pi * x)
        u_spec = solve_heat_spectral(u0, alpha=0.01, t_end=0.5)
        u_ref = exact_reference_solution("smooth_sine", x, alpha=0.01, t_end=0.5)
        self.assertLess(float(np.max(np.abs(u_spec - u_ref))), 1e-13)

    def test_spectral_respects_custom_domain_length_L(self):
        L = 2.0
        x = np.linspace(0.0, L, 65)
        u0 = np.sin(np.pi * x / L)
        u_spec = solve_heat_spectral(u0, alpha=0.01, t_end=0.5, L=L)
        u_ref = np.sin(np.pi * x / L) * np.exp(-0.01 * (np.pi / L) ** 2 * 0.5)
        self.assertLess(float(np.max(np.abs(u_spec - u_ref))), 1e-13)

    def test_ftcs_blows_up_above_cfl_while_btcs_and_cn_stay_stable(self):
        x = np.linspace(0.0, 1.0, 65)
        dx = x[1] - x[0]
        u0 = np.sin(55.0 * np.pi * x)
        dt = 0.8 * dx * dx / 0.01
        u_ftcs = solve_heat_ftcs(u0, 0.01, dx, dt, 40)
        u_btcs = solve_heat_btcs(u0, 0.01, dx, dt, 40)
        u_cn = solve_heat_crank_nicolson(u0, 0.01, dx, dt, 40)
        self.assertGreater(float(np.max(np.abs(u_ftcs))), 10.0)
        self.assertLess(float(np.max(np.abs(u_btcs))), 1.0)
        self.assertLess(float(np.max(np.abs(u_cn))), 1.0)

    def test_btcs_is_tvd_while_cn_rings_on_large_r_square_pulse(self):
        x = np.linspace(0.0, 1.0, 65)
        dx = x[1] - x[0]
        u0 = np.where((x >= 0.25) & (x <= 0.75), 1.0, 0.0)
        u0[0] = u0[-1] = 0.0
        tv0 = total_variation(u0)
        dt = 16.0 * dx * dx / 0.01
        u_btcs = solve_heat_btcs(u0, 0.01, dx, dt, 2)
        u_cn = solve_heat_crank_nicolson(u0, 0.01, dx, dt, 2)
        self.assertLessEqual(total_variation(u_btcs), tv0 + 1e-12)
        self.assertGreater(total_variation(u_cn), tv0 + 0.1)

    def test_invalid_inputs_raise_value_error(self):
        with self.assertRaises(ValueError):
            solve_heat_btcs(np.array([0.0, 0.0]), 0.01, 0.1, 0.01, 5)
        with self.assertRaises(ValueError):
            solve_heat_spectral(np.array([1.0, 0.5, 0.0]), 0.01, 0.5)


if __name__ == "__main__":
    unittest.main()
