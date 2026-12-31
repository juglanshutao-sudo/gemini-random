import unittest
import numpy as np
from src.smoothers import SOLVERS, smooth_savgol, smooth_gaussian, smooth_moving_avg, smooth_butterworth, make_spectroscopy_signal, snr_gain_db


class TestSmoothers(unittest.TestCase):
    def test_denoising_all_filters(self):
        clean, noisy, _ = make_spectroscopy_signal(1024, 0.20, seed=42)
        for name, fn in SOLVERS.items():
            est = fn(noisy)
            self.assertEqual(est.shape, clean.shape)
            self.assertGreater(snr_gain_db(clean, noisy, est), 3.0, name)

    def test_strict_validation(self):
        x = np.ones(40)
        with self.assertRaises(ValueError):
            smooth_savgol(x, window=41)
        with self.assertRaises(ValueError):
            smooth_gaussian(x, sigma=float("nan"))
        with self.assertRaises(ValueError):
            smooth_moving_avg(x, window=45)
        with self.assertRaises(ValueError):
            smooth_butterworth(x, order=0)
