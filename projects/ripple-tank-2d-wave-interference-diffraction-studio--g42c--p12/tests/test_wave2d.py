import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wave2d import RippleTank2D


class TestWave2D(unittest.TestCase):
    def test_wave_propagation_and_damping(self):
        tank = RippleTank2D(32, 32, c=0.4, damping=0.99)
        tank.add_impulse(16, 16, 2.0)
        e0 = tank.energy()
        for _ in range(15):
            u = tank.step()
        self.assertTrue(np.all(np.isfinite(u)))
        self.assertLess(tank.energy(), e0)


if __name__ == "__main__":
    unittest.main()
