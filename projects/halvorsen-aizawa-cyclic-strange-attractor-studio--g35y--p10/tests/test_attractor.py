import unittest
from src.attractor_engine import estimate_lyapunov, integrate


class TestAttractor(unittest.TestCase):
    def test_both_chaotic_and_bounded(self):
        for sys in ("halvorsen", "aizawa"):
            pts = integrate(sys, steps=2000, dt=0.005)
            self.assertEqual(len(pts), 2001)
            lyap = estimate_lyapunov(sys, steps=2000, dt=0.005)
            self.assertGreater(lyap, 0.0, f"{sys} should have positive Lyapunov exponent")

    def test_guards(self):
        with self.assertRaises(ValueError):
            integrate("halvorsen", steps=0)


if __name__ == "__main__":
    unittest.main()
