import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yoshida import figure8_initial_state, rk4_step, simulate_yoshida, total_energy


class TestYoshidaV2(unittest.TestCase):
    def test_energy_and_angular_momentum_conservation_and_guards(self):
        _, energies, ang = simulate_yoshida(steps=633, dt=0.01)
        self.assertLess(float(np.max(np.abs(energies - energies[0]))), 1e-6)
        self.assertLess(float(np.max(np.abs(ang - ang[0]))), 1e-12)
        q, v, m = figure8_initial_state()
        e0 = total_energy(q, v, m)
        for _ in range(100):
            q, v = rk4_step(q, v, m, 0.01)
        self.assertLess(abs(total_energy(q, v, m) - e0), 1e-6)
        with self.assertRaises(ValueError):
            simulate_yoshida(steps=-1, dt=0.01)


if __name__ == "__main__":
    unittest.main()
