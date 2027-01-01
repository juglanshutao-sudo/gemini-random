import unittest
from src.gray_scott_engine import GrayScottGrid, PRESETS


class TestGrayScott(unittest.TestCase):
    def test_bounded_evolution(self):
        gs = GrayScottGrid(24, 24, **PRESETS["coral"])
        gs.seed_square(12, 12, radius=2)
        for _ in range(15):
            gs.step(1.0)
        t = gs.telemetry()
        self.assertGreater(t["v_max"], 0.01)
        self.assertLessEqual(t["v_max"], 1.0)
        self.assertGreaterEqual(t["u_mean"], 0.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            GrayScottGrid(True, 24)
        with self.assertRaises(ValueError):
            GrayScottGrid(24, 24, f=float("nan"))


if __name__ == "__main__":
    unittest.main()
