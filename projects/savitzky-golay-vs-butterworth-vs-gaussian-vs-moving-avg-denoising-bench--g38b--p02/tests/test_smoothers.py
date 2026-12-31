import unittest
import numpy as np
from src.smoothers import SOLVERS, make_spectroscopy_signal, snr_gain_db, peak_height_rel_err


class TestSmoothers(unittest.TestCase):
    def test_denoising_and_peak_preservation(self):
        clean, noisy, pidx = make_spectroscopy_signal(1024, 0.20, seed=42)
        gains = {}
        perrs = {}
        for name, fn in SOLVERS.items():
            est = fn(noisy)
            self.assertEqual(est.shape, clean.shape)
            gains[name] = snr_gain_db(clean, noisy, est)
            perrs[name] = peak_height_rel_err(clean, est, pidx)
            self.assertGreater(gains[name], 3.0)
        # Savitzky-Golay should preserve sharp peaks better than Moving Average
        self.assertLess(perrs["Savitzky-Golay (p=3)"], perrs["Moving Average"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            SOLVERS["Savitzky-Golay (p=3)"](np.ones(10))
