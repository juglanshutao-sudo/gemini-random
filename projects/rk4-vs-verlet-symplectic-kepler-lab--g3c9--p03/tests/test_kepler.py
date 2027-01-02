import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from kepler import integrate_orbit


class TestKeplerIntegratorsV2(unittest.TestCase):
    def test_secular_energy_growth_vs_bounded_symplectic(self):
        rk10 = integrate_orbit("RK4", ecc=0.6, orbits=10, evals_per_orbit=360)
        rk100 = integrate_orbit("RK4", ecc=0.6, orbits=100, evals_per_orbit=360)
        y10 = integrate_orbit("Yoshida4", ecc=0.6, orbits=10, evals_per_orbit=360)
        y100 = integrate_orbit("Yoshida4", ecc=0.6, orbits=100, evals_per_orbit=360)
        self.assertGreater(rk100["max_rel_energy_err"] / rk10["max_rel_energy_err"], 8.0)
        self.assertLess(y100["max_rel_energy_err"] / y10["max_rel_energy_err"], 1.1)

    def test_unbound_escape_flagged_on_high_ecc(self):
        rk_bad = integrate_orbit("RK4", ecc=0.92, orbits=10, evals_per_orbit=960)
        self.assertTrue(rk_bad["escaped"], "Unbound orbit (E>=0) must be explicitly flagged")

    def test_mu_scales_period_properly(self):
        r = integrate_orbit("Yoshida4", ecc=0.2, orbits=5, evals_per_orbit=240, mu=4.0)
        self.assertFalse(r["escaped"])
        self.assertLess(r["max_rel_energy_err"], 5e-5)


if __name__ == "__main__":
    unittest.main()
