import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from advection_solvers import (
    exact_advection, ic_gaussian, ic_square_wave,
    solve_lax_wendroff, solve_muscl_tvd, solve_spectral_fft, solve_upwind, total_variation,
)


class TestAdvectionSolversV2(unittest.TestCase):
    def test_cfl_guard_and_negative_velocity(self):
        u0 = np.sin(2 * np.pi * np.linspace(0, 1, 64, endpoint=False))
        with self.assertRaises(ValueError):
            solve_upwind(u0, 1.0, 1 / 64, 2 / 64, 10)
        with self.assertRaises(ValueError):
            solve_muscl_tvd(u0, 1.0, 1 / 64, 2 / 64, 10)
        u_neg = solve_muscl_tvd(u0, -1.0, 1 / 64, 0.5 / 64, 20, limiter="vanleer")
        self.assertTrue(np.all(np.isfinite(u_neg)))

    def test_tvd_and_spectral_noninteger_gibbs(self):
        n = 128
        x = np.linspace(0, 1, n, endpoint=False)
        dx = 1.0 / n
        u0 = ic_square_wave(x)
        tv0 = total_variation(u0)
        for lim in ("minmod", "vanleer", "superbee"):
            u = solve_muscl_tvd(u0, 1.0, dx, 0.5 * dx, 30, lim)
            self.assertLessEqual(total_variation(u), tv0 + 1e-12)
        u_spec_frac = solve_spectral_fft(u0, 1.0, 1.0, 0.37)
        self.assertGreater(total_variation(u_spec_frac) - tv0, 0.5)


if __name__ == "__main__":
    unittest.main()
