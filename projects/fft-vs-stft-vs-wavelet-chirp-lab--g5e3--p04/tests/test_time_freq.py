import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from time_freq import compute_windowed_fft, compute_stft, compute_morlet_cwt, track_ridge_freq


class TestTimeFreqV2(unittest.TestCase):
    def test_dc_nyquist_and_sine_amplitude(self):
        fs = 1024.0
        n = 1024
        t = np.arange(n) / fs
        _, m_dc = compute_windowed_fft(np.ones(n), fs)
        self.assertAlmostEqual(float(m_dc[0]), 1.0, delta=0.02)
        _, m_nyq = compute_windowed_fft((-1.0) ** np.arange(n), fs)
        self.assertAlmostEqual(float(m_nyq[-1]), 1.0, delta=0.02)
        f, mag = compute_windowed_fft(np.cos(2 * np.pi * 120.0 * t), fs)
        self.assertAlmostEqual(float(f[np.argmax(mag)]), 120.0, delta=1.5)

    def test_cwt_nyquist_validation_and_tracking(self):
        fs = 1024.0
        t = np.arange(1024) / fs
        x = np.cos(2 * np.pi * 150.0 * t)
        with self.assertRaises(ValueError):
            compute_morlet_cwt(x, fs, np.array([600.0]))
        _, f_c, m_c = compute_morlet_cwt(x, fs, np.linspace(50.0, 250.0, 50))
        self.assertAlmostEqual(float(np.median(track_ridge_freq(m_c, f_c))), 150.0, delta=5.0)


if __name__ == "__main__":
    unittest.main()
