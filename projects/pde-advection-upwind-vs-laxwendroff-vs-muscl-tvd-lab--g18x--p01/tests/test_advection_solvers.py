import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from advection_solvers import (
    exact_advection,
    ic_gaussian,
    ic_square_wave,
    solve_lax_wendroff,
    solve_muscl_tvd,
    solve_spectral_fft,
    solve_upwind,
    total_variation,
)


class TestAdvectionSolvers(unittest.TestCase):
    def test_tvd_schemes_non_increasing_tv(self):
        n = 128
        x = np.linspace(0, 1, n, endpoint=False)
        dx = 1.0 / n
        dt = 0.5 * dx
        u0 = ic_square_wave(x)
        tv0 = total_variation(u0)
        for fn in [
            lambda: solve_upwind(u0, 1.0, dx, dt, 40),
            lambda: solve_muscl_tvd(u0, 1.0, dx, dt, 40, "minmod"),
            lambda: solve_muscl_tvd(u0, 1.0, dx, dt, 40, "superbee"),
        ]:
            u = fn()
            self.assertLessEqual(total_variation(u), tv0 + 1e-12)

    def test_spectral_and_lw_smooth_accuracy(self):
        n = 128
        x = np.linspace(0, 1, n, endpoint=False)
        dx = 1.0 / n
        dt = 0.5 * dx
        u0 = ic_gaussian(x)
        u_ex = exact_advection(ic_gaussian, x, 1.0, 1.0, 1.0)
        u_spec = solve_spectral_fft(u0, 1.0, 1.0, 1.0)
        self.assertLess(np.max(np.abs(u_spec - u_ex)), 1e-12)
        u_lw = solve_lax_wendroff(u0, 1.0, dx, dt, int(round(1.0 / dt)))
        self.assertLess(np.sqrt(np.mean((u_lw - u_ex) ** 2)), 0.02)


if __name__ == "__main__":
    unittest.main()
