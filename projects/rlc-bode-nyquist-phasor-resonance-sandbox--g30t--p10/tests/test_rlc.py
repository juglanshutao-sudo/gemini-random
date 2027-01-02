import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rlc_engine import rlc_metrics, transfer_function, bode_nyquist_sweep, step_response_lowpass


class TestRLCEngine(unittest.TestCase):
    def test_resonance_bandpass_unity_gain(self):
        R, L, C = 100.0, 10e-3, 100e-9
        m = rlc_metrics(R, L, C, "series_bandpass")
        H0 = transfer_function(R, L, C, m["f0_hz"], "series_bandpass")
        self.assertAlmostEqual(abs(H0), 1.0, places=6)

    def test_near_critical_and_heavy_overdamped_settling(self):
        pts_crit = step_response_lowpass(2.0 * 0.999999, 1.0, 1.0, n_pts=20)
        self.assertAlmostEqual(pts_crit[-1][1], 1.0, delta=0.05)
        pts_over = step_response_lowpass(200.0, 1.0, 1.0, n_pts=40)
        self.assertGreater(pts_over[-1][1], 0.99)

    def test_bode_sweep_and_input_validation(self):
        self.assertEqual(len(bode_nyquist_sweep(100.0, 10e-3, 100e-9, "parallel_bandpass", n_pts=50)), 50)
        with self.assertRaises(ValueError):
            transfer_function(-1.0, 1.0, 1.0, 10.0)


if __name__ == "__main__":
    unittest.main()
