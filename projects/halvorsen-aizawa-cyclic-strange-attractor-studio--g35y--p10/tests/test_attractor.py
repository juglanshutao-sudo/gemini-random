import unittest
from src.attractor_engine import estimate_lyapunov, integrate, rk4_step


class TestAttractor(unittest.TestCase):
    def test_both_chaotic_and_guards(self):
        for sys in ("halvorsen", "aizawa"):
            pts = integrate(sys, steps=2000, dt=0.005)
            self.assertEqual(len(pts), 2001)
            self.assertGreater(estimate_lyapunov(sys, steps=2000, dt=0.005), 0.0)
        with self.assertRaises(ValueError):
            estimate_lyapunov("bogus", steps=10)
        with self.assertRaises(ValueError):
            rk4_step("bogus", (0.0, 0.0, 0.0), 0.01, 1.0)


if __name__ == "__main__":
    unittest.main()
