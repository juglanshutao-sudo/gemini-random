import unittest
import numpy as np
from src.wavelets import FILTERS, wavedec, waverec, make_signal, topk_compress, bayesshrink_denoise


class TestWavelets(unittest.TestCase):
    def test_perfect_reconstruction_all_filters(self):
        x = make_signal(512, "mixed", seed=7)
        for name in FILTERS:
            coeffs = wavedec(x, name, levels=4)
            rec = waverec(coeffs, name)
            err = float(np.linalg.norm(x - rec) / np.linalg.norm(x))
            self.assertLess(err, 1e-10, f"{name} PR error {err}")

    def test_compression_and_denoise(self):
        rng = np.random.default_rng(7)
        x = make_signal(512, "smooth", seed=7)
        noisy = x + 0.15 * rng.standard_normal(512)
        for name in FILTERS:
            _, psnr = topk_compress(x, name, keep_ratio=0.10)
            self.assertGreater(psnr, 15.0)
            den = bayesshrink_denoise(noisy, name)
            self.assertLess(float(np.linalg.norm(den - x)), float(np.linalg.norm(noisy - x)))

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            wavedec(np.zeros(12), "Haar (db1)", levels=4)
        with self.assertRaises(ValueError):
            wavedec(np.zeros(16), "Haar (db1)", levels=0)
        with self.assertRaises(ValueError):
            topk_compress(np.ones(32), "Haar (db1)", keep_ratio=1.5)
        _, psnr0 = topk_compress(np.zeros(32), "Haar (db1)", keep_ratio=0.1)
        self.assertEqual(psnr0, 0.0)
