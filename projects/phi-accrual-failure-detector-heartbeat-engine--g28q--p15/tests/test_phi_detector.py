import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from phi_detector import PhiAccrualFailureDetector

class TestPhiDetector(unittest.TestCase):
    def test_healthy_vs_stalled_node(self):
        det = PhiAccrualFailureDetector(threshold=8.0, min_std_ms=20.0)
        for i in range(20):
            det.heartbeat(i * 1000.0 + (i % 3) * 10.0)
        self.assertTrue(det.is_available(19500.0))
        self.assertFalse(det.is_available(23000.0))
        self.assertGreater(det.phi(23000.0), 8.0)

if __name__ == "__main__":
    unittest.main()
