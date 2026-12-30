import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from denoisers import denoise_savgol, denoise_butterworth, denoise_median, denoise_tv1d_condat


class TestDenoisers(unittest.TestCase):
    def test_constant_signal_preserved(self):
        c = np.full(128, 3.5)
        for fn in [denoise_savgol, denoise_butterworth, denoise_median, denoise_tv1d_condat]:
            self.assertTrue(np.allclose(fn(c), c, atol=1e-6))

    def test_short_empty_and_nan_guards(self):
        for arr in [np.array([]), np.array([1.0, 2.0, 3.0])]:
            for fn in [denoise_savgol, denoise_butterworth, denoise_median, denoise_tv1d_condat]:
                out = fn(arr)
                self.assertEqual(len(out), len(arr))
        bad = np.array([1.0, np.nan, 2.0])
        for fn in [denoise_savgol, denoise_butterworth, denoise_median, denoise_tv1d_condat]:
            with self.assertRaises(ValueError):
                fn(bad)

    def test_tv1d_beats_butterworth_on_step_edges(self):
        rng = np.random.default_rng(7)
        step = np.concatenate([np.zeros(128), np.full(128, 2.0), np.zeros(128)])
        noisy = step + rng.normal(0.0, 0.3, size=len(step))
        err_tv = np.sqrt(np.mean((denoise_tv1d_condat(noisy, lam=1.0) - step) ** 2))
        err_bw = np.sqrt(np.mean((denoise_butterworth(noisy, cutoff=0.06) - step) ** 2))
        self.assertLess(err_tv, err_bw)

    def test_median_removes_impulsive_spikes(self):
        t = np.linspace(0, 1, 256)
        clean = np.sin(2 * np.pi * 2 * t)
        noisy = clean.copy()
        noisy[[30, 90, 150, 210]] += 10.0
        err_med = np.sqrt(np.mean((denoise_median(noisy, 7) - clean) ** 2))
        err_sg = np.sqrt(np.mean((denoise_savgol(noisy, 15, 3) - clean) ** 2))
        self.assertLess(err_med, err_sg * 0.25)


if __name__ == "__main__":
    unittest.main()
