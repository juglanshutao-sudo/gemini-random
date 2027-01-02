import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fft_algos import (
    naive_dft,
    cooley_tukey_radix2,
    cooley_tukey_iradix2,
    bluestein_fft,
    bluestein_ifft,
    scipy_pocketfft,
    parseval_rel_error,
)


class TestFFTAlgos(unittest.TestCase):
    def test_pow2_and_prime_accuracy(self):
        rng = np.random.default_rng(42)
        x64 = rng.standard_normal(64) + 1j * rng.standard_normal(64)
        ref64 = scipy_pocketfft(x64)
        for fn in (naive_dft, cooley_tukey_radix2, bluestein_fft):
            out = fn(x64)
            self.assertLess(np.linalg.norm(out - ref64) / np.linalg.norm(ref64), 1e-13)
            self.assertLess(parseval_rel_error(x64, out), 1e-13)
        self.assertLess(np.linalg.norm(cooley_tukey_iradix2(cooley_tukey_radix2(x64)) - x64), 1e-13)

        # Large prime N=4099 tests modular chirp reduction precision
        x_prime = rng.standard_normal(4099) + 1j * rng.standard_normal(4099)
        ref_p = scipy_pocketfft(x_prime)
        out_p = bluestein_fft(x_prime)
        self.assertLess(np.linalg.norm(out_p - ref_p) / np.linalg.norm(ref_p), 1e-13)
        self.assertLess(parseval_rel_error(x_prime, out_p), 1e-13)
        self.assertLess(np.linalg.norm(bluestein_ifft(out_p) - x_prime) / np.linalg.norm(x_prime), 1e-13)

    def test_validation_and_edge_cases(self):
        # Zero signal Parseval error
        z = np.zeros(8, dtype=np.complex128)
        self.assertEqual(parseval_rel_error(z, cooley_tukey_radix2(z)), 0.0)
        # Reject 2D, empty, non-pow2, and shape mismatch
        with self.assertRaises(ValueError):
            cooley_tukey_radix2(np.zeros((4, 4)))
        with self.assertRaises(ValueError):
            bluestein_fft(np.array([]))
        with self.assertRaises(ValueError):
            cooley_tukey_radix2(np.ones(7))
        with self.assertRaises(ValueError):
            parseval_rel_error(np.ones(4), np.ones(8))


if __name__ == "__main__":
    unittest.main()
