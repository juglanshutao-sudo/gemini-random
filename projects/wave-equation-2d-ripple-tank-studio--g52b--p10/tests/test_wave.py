import unittest
from src.wave_engine import RippleTank


class TestRippleTank(unittest.TestCase):
    def test_wave_propagation_and_damping(self):
        tank = RippleTank(32, 32, c=0.45, damping=0.98)
        tank.pulse(16, 16, 2.0)
        e0 = tank.energy()
        for _ in range(15):
            tank.step()
        self.assertGreater(abs(tank.curr[16][20]), 1e-4)
        self.assertLess(tank.energy(), e0)

    def test_v2_cfl_nan_bool_guards(self):
        with self.assertRaises(ValueError):
            RippleTank(16, 16, c=0.9)
        with self.assertRaises(ValueError):
            RippleTank(16, 16, damping=True)
        tank = RippleTank(16, 16)
        with self.assertRaises(ValueError):
            tank.pulse(8, 8, float("nan"))
        with self.assertRaises(IndexError):
            tank.pulse(0, 0, 1.0)


if __name__ == "__main__":
    unittest.main()
