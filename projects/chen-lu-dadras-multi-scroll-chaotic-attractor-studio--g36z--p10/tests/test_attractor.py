import unittest
from src.attractor_engine import VALID_SYSTEMS, estimate_lyapunov, integrate

class TestAttractors(unittest.TestCase):
    def test_all_systems(self):
        for s in VALID_SYSTEMS:
            pts = integrate(s, steps=400, dt=0.003)
            self.assertEqual(len(pts), 401)
            lyap = estimate_lyapunov(s, steps=500, dt=0.003)
            self.assertGreater(lyap, -1.0)

    def test_unknown_system_raises(self):
        with self.assertRaises(ValueError):
            integrate("unknown")

if __name__ == "__main__":
    unittest.main()
