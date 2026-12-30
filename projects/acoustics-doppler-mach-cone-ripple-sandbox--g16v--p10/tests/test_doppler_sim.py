import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from doppler_sim import mach_cone_half_angle_deg, doppler_observed_frequency, simulate_wavefronts


class TestDopplerSim(unittest.TestCase):
    def test_mach_cone_angle_exact(self):
        self.assertIsNone(mach_cone_half_angle_deg(200.0, 343.0))
        self.assertAlmostEqual(mach_cone_half_angle_deg(686.0, 343.0), 30.0, places=6)

    def test_approaching_and_receding_doppler(self):
        f_app = doppler_observed_frequency(1000.0, 343.0, (0.0, 0.0), (34.3, 0.0), (100.0, 0.0))
        f_rec = doppler_observed_frequency(1000.0, 343.0, (0.0, 0.0), (34.3, 0.0), (-100.0, 0.0))
        self.assertAlmostEqual(f_app, 1000.0 / 0.9, places=5)
        self.assertAlmostEqual(f_rec, 1000.0 / 1.1, places=5)
        self.assertIsNone(doppler_observed_frequency(1000.0, 343.0, (0.0, 0.0), (400.0, 0.0), (100.0, 0.0)))

    def test_wavefront_envelope_tangency(self):
        waves = simulate_wavefronts(686.0, 343.0, 10.0, 1.0)
        self.assertEqual(len(waves), 11)
        self.assertAlmostEqual(waves[0][2], 343.0, places=6)


if __name__ == "__main__":
    unittest.main()
