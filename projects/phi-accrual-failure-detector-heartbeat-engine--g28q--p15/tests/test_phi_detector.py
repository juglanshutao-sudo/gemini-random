import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from phi_detector import PhiAccrualFailureDetector

class TestPhiDetector(unittest.TestCase):
    def test_phi_monotonic_and_availability(self):
        d = PhiAccrualFailureDetector(threshold=6.0, min_std_ms=20.0, initial_interval_ms=100.0)
        for i in range(1, 20):
            d.heartbeat(i * 100.0)
        self.assertTrue(d.is_available(1950.0))
        self.assertFalse(d.is_available(2300.0))
        self.assertGreater(d.phi(2200.0), d.phi(2050.0))

    def test_strict_validation_and_duplicate_ts(self):
        with self.assertRaises(ValueError):
            PhiAccrualFailureDetector(threshold=float("nan"))
        with self.assertRaises(ValueError):
            PhiAccrualFailureDetector(max_sample_size=True)
        d = PhiAccrualFailureDetector()
        d.heartbeat(1000.0)
        with self.assertRaises(ValueError):
            d.heartbeat(1000.0)
        with self.assertRaises(ValueError):
            d.phi(float("inf"))

if __name__ == "__main__":
    unittest.main()
