import os, sys, unittest, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rlc_engine import rlc_metrics, transfer_function, bode_nyquist_sweep, step_response_lowpass


class TestRLCEngine(unittest.TestCase):
    def test_resonance_bandpass_unity_gain(self):
        R, L, C = 100.0, 10e-3, 100e-9
        m = rlc_metrics(R, L, C, "series_bandpass")
        H0 = transfer_function(R, L, C, m["f0_hz"], "series_bandpass")
        self.assertAlmostEqual(abs(H0), 1.0, places=6)
        self.assertAlmostEqual(H0.imag, 0.0, places=6)

    def test_step_response_settles_to_one(self):
        pts = step_response_lowpass(100.0, 10e-3, 100e-9)
        self.assertAlmostEqual(pts[0][1], 0.0, places=5)
        self.assertAlmostEqual(pts[-1][1], 1.0, delta=0.05)

    def test_bode_sweep_length(self):
        sw = bode_nyquist_sweep(100.0, 10e-3, 100e-9, "parallel_bandpass", n_pts=50)
        self.assertEqual(len(sw), 50)


if __name__ == "__main__":
    unittest.main()
