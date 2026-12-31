import unittest
import numpy as np
from src.polymul import mul_schoolbook, mul_karatsuba, mul_fft, mul_ntt, NTT_MOD


class TestPolyMul(unittest.TestCase):
    def test_exact_agreement_small_coeffs(self):
        rng = np.random.default_rng(123)
        a = rng.integers(0, 200, size=75).tolist()
        b = rng.integers(0, 200, size=61).tolist()
        ref = mul_schoolbook(a, b)
        self.assertEqual(mul_karatsuba(a, b), ref)
        self.assertEqual(mul_fft(a, b), ref)
        self.assertEqual(mul_ntt(a, b), ref)

    def test_ntt_mod_exact_large_coeffs(self):
        rng = np.random.default_rng(456)
        a = rng.integers(0, 10**7, size=128).tolist()
        b = rng.integers(0, 10**7, size=128).tolist()
        ref = mul_karatsuba(a, b)
        ntt = mul_ntt(a, b)
        self.assertEqual(ntt, [v % NTT_MOD for v in ref])


if __name__ == "__main__":
    unittest.main()
