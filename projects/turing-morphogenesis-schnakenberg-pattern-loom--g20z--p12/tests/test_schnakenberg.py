import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from schnakenberg import dispersion_max_real, simulate_schnakenberg


class TestSchnakenberg(unittest.TestCase):
    def test_turing_instability_and_decay_when_dv_le_du(self):
        ksq = np.linspace(0.0, 4.0, 200)
        lam = dispersion_max_real(0.1, 0.9, 0.05, 1.0, ksq)
        self.assertLess(lam[0], 0.0)
        self.assertGreater(np.max(lam), 0.0)
        u, _ = simulate_schnakenberg(n=24, steps=650, dt=0.01)
        self.assertGreater(float(np.std(u)), 0.05)

        # When dv == du, no Turing instability: perturbations decay toward homogeneous state
        lam_stable = dispersion_max_real(0.1, 0.9, 0.2, 0.2, ksq)
        self.assertLess(float(np.max(lam_stable)), 0.0)
        u_dec, _ = simulate_schnakenberg(n=16, steps=200, dt=0.01, du=0.2, dv=0.2)
        self.assertLess(float(np.std(u_dec)), 0.01)

        # CFL guard
        with self.assertRaises(ValueError):
            simulate_schnakenberg(n=16, steps=10, dt=0.5, dx=1.0, dv=1.0)


if __name__ == "__main__":
    unittest.main()
