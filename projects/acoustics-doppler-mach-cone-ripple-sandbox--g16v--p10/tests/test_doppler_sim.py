import math
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from doppler_sim import mach_cone_half_angle_deg, doppler_observed_frequency, simulate_wavefronts


class TestDopplerSim(unittest.TestCase):
    def test_mach_cone_angle_exact(self):
        self.assertIsNone(mach_cone_half_angle_deg(200.0, 343.0))
        self.assertIsNone(mach_cone_half_angle_deg(343.0, 343.0))
        self.assertAlmostEqual(mach_cone_half_angle_deg(686.0, 343.0), 30.0, places=6)

    def test_approaching_receding_and_moving_observer_doppler(self):
        f_app = doppler_observed_frequency(100.0, (0, 0), (100, 0), (500, 0), (0, 0), 343.0)
        f_rec = doppler_observed_frequency(100.0, (0, 0), (100, 0), (-500, 0), (0, 0), 343.0)
        f_mov = doppler_observed_frequency(100.0, (0, 0), (0, 0), (500, 0), (-50, 0), 343.0)
        self.assertGreater(f_app, 100.0)
        self.assertLess(f_rec, 100.0)
        self.assertGreater(f_mov, 100.0)

    def test_wavefront_envelope_and_validation(self):
        waves = simulate_wavefronts(v_source=686.0, c_sound=343.0, emit_rate=5.0, t_total=2.0)
        self.assertEqual(len(waves), 11)
        self.assertAlmostEqual(waves[0]["radius"] / (686.0 * 2.0), math.sin(math.radians(30.0)), places=6)
        with self.assertRaises(ValueError):
            simulate_wavefronts(343.0, 343.0, emit_rate=0.0)
        with self.assertRaises(ValueError):
            doppler_observed_frequency(100.0, (0, 0), (0, 0), (10, 0), c_sound=-1.0)


if __name__ == "__main__":
    unittest.main()
