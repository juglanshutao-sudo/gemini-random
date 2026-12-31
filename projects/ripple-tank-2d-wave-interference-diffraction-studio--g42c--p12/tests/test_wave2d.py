import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wave2d import RippleTank2D


class TestRippleTank(unittest.TestCase):
    def test_wave_propagation_and_damping(self):
        tank = RippleTank2D(32, 32, c=0.4, damping=0.99)
        tank.add_impulse(16, 16, 1.0)
        e0 = tank.energy()
        for _ in range(15):
            tank.step()
        e1 = tank.energy()
        self.assertGreater(e1, 0.0)
        self.assertLess(e1, e0)

    def test_invalid_cfl_and_damping_rejected(self):
        with self.assertRaises(ValueError):
            RippleTank2D(32, 32, c=0.9)
        with self.assertRaises(ValueError):
            RippleTank2D(32, 32, c=0.4, damping=1.2)
        with self.assertRaises(ValueError):
            RippleTank2D(32, 32, c=0.4, damping=0.0)

    def test_wall_boundary_stays_zero(self):
        tank = RippleTank2D(20, 20, c=0.4, damping=1.0)
        tank.wall[10, :] = True
        tank.add_impulse(10, 5, 1.0)
        for _ in range(10):
            u = tank.step()
            self.assertTrue((u[tank.wall] == 0.0).all())


if __name__ == "__main__":
    unittest.main()
