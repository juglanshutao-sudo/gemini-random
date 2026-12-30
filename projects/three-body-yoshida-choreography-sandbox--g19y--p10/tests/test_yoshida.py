import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yoshida import simulate_yoshida


class TestYoshida(unittest.TestCase):
    def test_energy_conservation_figure8(self):
        _, energies = simulate_yoshida(steps=633, dt=0.01)
        drift = float(np.max(np.abs(energies - energies[0])))
        self.assertLess(drift, 1e-6)


if __name__ == "__main__":
    unittest.main()
