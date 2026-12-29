import unittest
import numpy as np
from ising_lab import lattice_energy, simulate, T_CRIT, integrated_autocorr_time


class TestIsingLab(unittest.TestCase):
    def test_ground_state_energy(self):
        spins = np.ones((8, 8), dtype=np.int8)
        # Each of 64 spins has 2 unique bonds (right, down) -> E = -2 * 64 = -128
        self.assertAlmostEqual(lattice_energy(spins), -128.0)

    def test_low_and_high_temp_limits(self):
        low = simulate(L=10, T=1.2, algo="wolff", n_therm=100, n_meas=300, seed=1)
        high = simulate(L=10, T=4.0, algo="wolff", n_therm=100, n_meas=300, seed=1)
        self.assertGreater(low["abs_m"], 0.90)
        self.assertLess(high["abs_m"], 0.35)

    def test_wolff_faster_decorrelation_at_tc(self):
        m = simulate(L=16, T=T_CRIT, algo="metropolis", n_therm=250, n_meas=1000, seed=5)
        w = simulate(L=16, T=T_CRIT, algo="wolff", n_therm=250, n_meas=1200, seed=5)
        self.assertLess(w["tau_equiv_sweeps"], m["tau_equiv_sweeps"])

    def test_autocorr_white_noise(self):
        rng = np.random.default_rng(0)
        tau = integrated_autocorr_time(rng.normal(size=2000))
        self.assertLess(tau, 1.5)


if __name__ == "__main__":
    unittest.main()
