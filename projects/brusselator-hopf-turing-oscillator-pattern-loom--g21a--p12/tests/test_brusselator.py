import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from brusselator import dispersion_growth_rate, hopf_threshold, simulate_brusselator_2d, turing_threshold


class TestBrusselator(unittest.TestCase):
    def test_thresholds_dispersion_and_guards(self):
        self.assertAlmostEqual(hopf_threshold(2.0), 5.0)
        self.assertLess(turing_threshold(2.0, 0.1, 1.0), hopf_threshold(2.0))
        self.assertGreater(dispersion_growth_rate(2.0, 2.0, 4.2, 0.1, 1.0), 0.0)
        with self.assertRaises(ValueError):
            turing_threshold(2.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            simulate_brusselator_2d(dt=0.5)
        u, v = simulate_brusselator_2d(n=20, steps=40, dt=0.02)
        self.assertTrue(np.all(np.isfinite(u)) and np.all(np.isfinite(v)))


if __name__ == "__main__":
    unittest.main()
