import unittest
from src.hr_engine import HRParams, integrate_hr, extract_spike_metrics


class TestHRV2(unittest.TestCase):
    def test_bursting_and_divergence_guards(self):
        traj = integrate_hr(HRParams(I_ext=3.25), dt=0.02, steps=5000)
        m = extract_spike_metrics(traj, dt=0.02)
        self.assertGreaterEqual(m["spike_count"], 5)
        with self.assertRaises(ValueError):
            integrate_hr(HRParams(I_ext=100.0), dt=0.5, steps=50)
        with self.assertRaises(ValueError):
            extract_spike_metrics(traj, dt=0.02, thresh_hi=-0.5, thresh_lo=0.5)


if __name__ == "__main__":
    unittest.main()
