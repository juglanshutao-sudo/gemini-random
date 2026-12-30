import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fft_algos import naive_dft, cooley_tukey_radix2, cooley_tukey_iradix2, bluestein_fft, bluestein_ifft, scipy_pocketfft, parseval_rel_error


class TestFFTAlgos(unittest.TestCase):
    def test_pow2_and_prime_accuracy(self):
        rng = np.random.default_rng(42)
        x64 = rng.standard_normal(64) + 1j * rng.standard_normal(64)
        ref64 = scipy_pocketfft(x64)
        for fn in (naive_dft, cooley_tukey_radix2, bluestein_fft):
            out = fn(x64)
            self.assertLess(np.linalg.norm(out - ref64) / np.linalg.norm(ref64), 1e-12)
            self.assertLess(parseval_rel_error(x64, out), 1e-12)
        self.assertLess(np.linalg.norm(cooley_tukey_iradix2(cooley_tukey_radix2(x64)) - x64), 1e-12)

        x97 = rng.standard_normal(97) + 1j * rng.standard_normal(97)
        ref97 = scipy_pocketfft(x97)
        out97 = bluestein_fft(x97)
        self.assertLess(np.linalg.norm(out97 - ref97) / np.linalg.norm(ref97), 1e-12)
        self.assertLess(np.linalg.norm(bluestein_ifft(out97) - x97), 1e-12)
        with self.assertRaises(ValueError):
            cooley_tukey_radix2(x97)


if __name__ == "__main__":
    unittest.main()
