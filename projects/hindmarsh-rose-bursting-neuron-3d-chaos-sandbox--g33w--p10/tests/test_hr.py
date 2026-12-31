import unittest
from src.hr_engine import HRParams, integrate_hr, detect_spikes_and_isi


class TestHindmarshRose(unittest.TestCase):
    def test_bursting_regime_produces_bimodal_isis(self):
        ts, traj = integrate_hr(HRParams(I_ext=3.0, r=0.006), steps=15000, dt=0.02)
        spikes, isis = detect_spikes_and_isi(ts, traj)
        self.assertGreater(len(spikes), 8)
        self.assertGreater(max(isis), 2.5 * min(isis))

    def test_quiescent_regime_no_sustained_spikes(self):
        ts, traj = integrate_hr(HRParams(I_ext=0.5), steps=4000, dt=0.02)
        spikes, _ = detect_spikes_and_isi(ts[1000:], traj[1000:])
        self.assertEqual(len(spikes), 0)


if __name__ == "__main__":
    unittest.main()
