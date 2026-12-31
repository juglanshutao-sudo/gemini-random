import unittest
from src.attractor_engine import VALID_SYSTEMS, estimate_lyapunov, integrate

class TestAttractors(unittest.TestCase):
    def test_all_systems(self):
        for s in VALID_SYSTEMS:
            pts = integrate(s, steps=400, dt=0.003)
            self.assertEqual(len(pts), 401)
            lyap = estimate_lyapunov(s, steps=500, dt=0.003)
            self.assertGreater(lyap, -1.0)

    def test_validations(self):
        with self.assertRaises(ValueError):
            integrate("unknown")
        with self.assertRaises(ValueError):
            estimate_lyapunov("chen", steps=0)
        with self.assertRaises(ValueError):
            estimate_lyapunov("chen", dt=-0.01)
        with self.assertRaises(OverflowError):
            estimate_lyapunov("chen", steps=200, dt=1.0)

if __name__ == "__main__":
    unittest.main()
