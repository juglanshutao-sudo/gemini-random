import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from schnakenberg import dispersion_max_real, simulate_schnakenberg


class TestSchnakenberg(unittest.TestCase):
    def test_turing_instability_and_pattern_growth(self):
        ksq = np.linspace(0.0, 4.0, 200)
        lam = dispersion_max_real(0.1, 0.9, 0.05, 1.0, ksq)
        self.assertLess(lam[0], 0.0)        # stable at k=0
        self.assertGreater(np.max(lam), 0.0) # unstable Turing band at k>0
        u, v = simulate_schnakenberg(n=24, steps=650, dt=0.01)
        self.assertGreater(float(np.std(u)), 0.05)


if __name__ == "__main__":
    unittest.main()
