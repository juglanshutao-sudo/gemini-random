import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from oscillators import simulate_duffing, simulate_vanderpol


class TestOscillators(unittest.TestCase):
    def test_duffing_and_exact_poincare_interpolation(self):
        d = simulate_duffing(omega=1.2, dt=0.1, steps=200)
        self.assertGreater(len(d["poincare"]), 2)
        self.assertAlmostEqual(d["period"], 2.0 * math.pi / 1.2, places=6)
        v = simulate_vanderpol(mu=1.5, steps=1500)
        amp = max(abs(pt[1]) for pt in v["trajectory"][500:])
        self.assertGreater(amp, 1.5)
        self.assertLess(amp, 2.5)

    def test_invalid_omega_and_dt_rejected(self):
        with self.assertRaises(ValueError):
            simulate_duffing(omega=0.0)
        with self.assertRaises(ValueError):
            simulate_duffing(omega=-1.0)
        with self.assertRaises(ValueError):
            simulate_vanderpol(dt=0.0)


if __name__ == "__main__":
    unittest.main()
