import unittest
import sys
import pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from time_freq import compute_windowed_fft, compute_stft, compute_morlet_cwt, track_ridge_freq


class TestTimeFreq(unittest.TestCase):
    def test_pure_sine_peak(self):
        fs = 1024.0
        t = np.arange(1024) / fs
        x = np.cos(2 * np.pi * 120.0 * t)
        f, mag = compute_windowed_fft(x, fs)
        self.assertAlmostEqual(float(f[np.argmax(mag)]), 120.0, delta=1.5)

    def test_stft_and_cwt_track_sine(self):
        fs = 1024.0
        t = np.arange(1024) / fs
        x = np.cos(2 * np.pi * 150.0 * t)
        _, f_s, m_s = compute_stft(x, fs, nperseg=128, hop=32)
        self.assertAlmostEqual(float(np.median(track_ridge_freq(m_s, f_s))), 150.0, delta=8.0)
        freqs = np.linspace(50.0, 250.0, 50)
        _, f_c, m_c = compute_morlet_cwt(x, fs, freqs)
        self.assertAlmostEqual(float(np.median(track_ridge_freq(m_c, f_c))), 150.0, delta=5.0)


if __name__ == "__main__":
    unittest.main()
