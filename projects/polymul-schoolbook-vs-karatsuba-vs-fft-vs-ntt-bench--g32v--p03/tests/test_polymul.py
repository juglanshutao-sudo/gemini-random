import unittest
import numpy as np
from src.polymul import mul_schoolbook, mul_karatsuba, mul_fft, mul_ntt, NTT_MOD


class TestPolyMul(unittest.TestCase):
    def test_exact_agreement_small_coeffs_and_edges(self):
        self.assertEqual(mul_schoolbook([], [1, 2]), [])
        self.assertEqual(mul_karatsuba([7], [9]), [63])
        self.assertEqual(mul_fft([-2, 3], [4, -5]), [-8, 22, -15])
        rng = np.random.default_rng(123)
        a = rng.integers(0, 200, size=75).tolist()
        b = rng.integers(0, 200, size=61).tolist()
        ref = mul_schoolbook(a, b)
        self.assertEqual(mul_karatsuba(a, b), ref)
        self.assertEqual(mul_fft(a, b), ref)
        self.assertEqual(mul_ntt(a, b), ref)

    def test_ntt_validation_and_fft_drift_regime(self):
        with self.assertRaises(ValueError):
            mul_ntt([1, 2, 3], [4, 5, 6], mod=1000000007)
        rng = np.random.default_rng(456)
        a = rng.integers(0, 10**8, size=256).tolist()
        b = rng.integers(0, 10**8, size=256).tolist()
        ref = mul_karatsuba(a, b)
        ntt = mul_ntt(a, b)
        fft_out = mul_fft(a, b)
        self.assertEqual(ntt, [v % NTT_MOD for v in ref])
        self.assertGreater(max(abs(x - y) for x, y in zip(fft_out, ref)), 0)


if __name__ == "__main__":
    unittest.main()
