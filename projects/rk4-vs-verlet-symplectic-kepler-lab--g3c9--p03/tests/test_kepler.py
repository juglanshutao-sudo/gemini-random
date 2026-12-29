import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from kepler import integrate_orbit


class TestKeplerIntegrators(unittest.TestCase):
    def test_yoshida4_beats_rk4_long_horizon_energy(self):
        rk4 = integrate_orbit("RK4", ecc=0.6, orbits=50, evals_per_orbit=360)
        y4 = integrate_orbit("Yoshida4", ecc=0.6, orbits=50, evals_per_orbit=360)
        self.assertLess(y4["final_rel_energy_err"], rk4["final_rel_energy_err"] * 0.25)

    def test_symplectic_conserves_angular_momentum(self):
        vv = integrate_orbit("VelocityVerlet", ecc=0.6, orbits=30, evals_per_orbit=360)
        y4 = integrate_orbit("Yoshida4", ecc=0.6, orbits=30, evals_per_orbit=360)
        self.assertLess(vv["max_rel_angmom_err"], 1e-11)
        self.assertLess(y4["max_rel_angmom_err"], 1e-11)

    def test_yoshida4_fourth_order_scaling(self):
        coarse = integrate_orbit("Yoshida4", ecc=0.4, orbits=5, evals_per_orbit=180)
        fine = integrate_orbit("Yoshida4", ecc=0.4, orbits=5, evals_per_orbit=360)
        ratio = coarse["max_rel_energy_err"] / max(fine["max_rel_energy_err"], 1e-16)
        self.assertGreater(ratio, 10.0)  # theoretical 2^4 = 16

    def test_results_artifacts(self):
        res = Path(__file__).resolve().parent.parent / "results"
        self.assertTrue((res / "kepler_symplectic.png").exists())
        data = json.loads((res / "metrics.json").read_text())
        self.assertEqual(len(data["results"]), 12)


if __name__ == "__main__":
    unittest.main()
