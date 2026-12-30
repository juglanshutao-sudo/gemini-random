import os, sys, unittest
import numpy as np
from scipy.signal import lfilter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from psd_estimators import psd_periodogram, psd_bartlett, psd_welch, psd_multitaper_sine
from benchmark import ar_true_psd, log_spectral_distance_db


class TestPSDEstimators(unittest.TestCase):
    def test_parseval_white_noise_scale(self):
        rng = np.random.default_rng(11)
        x = rng.normal(0.0, 2.0, size=2048)
        fs = 1024.0
        for fn in [psd_periodogram, psd_bartlett, psd_welch, psd_multitaper_sine]:
            f, p = fn(x, fs=fs)
            power = float(np.trapezoid(p, f))
            self.assertAlmostEqual(power, 4.0, delta=0.8)

    def test_odd_nfft_nyquist_and_short_welch_guard(self):
        f_odd = np.fft.rfftfreq(1025, d=1.0 / 1024.0)
        psd_odd = ar_true_psd(f_odd, np.array([1.0]), 1.0, 1024.0, nfft=1025)
        self.assertAlmostEqual(psd_odd[-1], 2.0 / 1024.0, places=9)
        f_s, p_s = psd_welch(np.random.default_rng(1).normal(size=32), fs=1024.0, seg_len=256)
        self.assertGreater(float(np.max(p_s)), 0.0)

    def test_multitaper_lower_lsd_than_periodogram(self):
        rng = np.random.default_rng(42)
        ar2 = np.array([1.0, -1.35, 0.72])
        x = lfilter([1.0], ar2, rng.normal(0.0, 1.0, size=1524))[500:]
        f1, p1 = psd_periodogram(x, fs=1024.0)
        f2, p2 = psd_multitaper_sine(x, fs=1024.0, k_tapers=7)
        lsd1 = log_spectral_distance_db(f1, p1, lambda f: ar_true_psd(f, ar2, 1.0, 1024.0))
        lsd2 = log_spectral_distance_db(f2, p2, lambda f: ar_true_psd(f, ar2, 1.0, 1024.0))
        self.assertLess(lsd2, lsd1 * 0.65)


if __name__ == "__main__":
    unittest.main()
