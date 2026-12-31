import unittest
from src.chua_engine import chua_diode, estimate_largest_lyapunov, simulate_chua


class TestChuaEngine(unittest.TestCase):
    def test_diode_odd_symmetry(self):
        for x in (0.2, 1.0, 2.5):
            self.assertAlmostEqual(chua_diode(x), -chua_diode(-x), places=12)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            estimate_largest_lyapunov(steps=0)
        with self.assertRaises(ValueError):
            estimate_largest_lyapunov(dt=0.0)

    def test_double_scroll_bounded_and_chaotic(self):
        sim = simulate_chua(steps=2500, dt=0.01)
        xs = [p[0] for p in sim["points"]]
        self.assertTrue(min(xs) < -1.0 and max(xs) > 1.0)
        self.assertGreater(len(sim["poincare"]), 10)
        self.assertGreater(estimate_largest_lyapunov(steps=2000, dt=0.01), 0.1)


if __name__ == "__main__":
    unittest.main()
