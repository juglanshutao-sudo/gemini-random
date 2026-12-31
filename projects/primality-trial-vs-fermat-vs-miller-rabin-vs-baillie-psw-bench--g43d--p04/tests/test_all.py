import unittest
from src.algorithms import (
    is_prime_trial,
    is_prime_fermat,
    is_prime_miller_rabin,
    is_prime_baillie_psw,
)


class TestPrimality(unittest.TestCase):
    def test_exact_agreement_small_range(self):
        for n in range(-2, 1000):
            t = is_prime_trial(n)[0]
            mr = is_prime_miller_rabin(n)[0]
            bpsw = is_prime_baillie_psw(n)[0]
            self.assertEqual(t, mr, f"MR mismatch at {n}")
            self.assertEqual(t, bpsw, f"BPSW mismatch at {n}")

    def test_carmichael_and_strong_pseudoprimes(self):
        # 561, 1729, 2821 are Carmichael; 341550071728321 is strong PRP to bases 2..17
        composites = [561, 1105, 1729, 2821, 6601, 341550071728321]
        for c in composites:
            self.assertFalse(is_prime_miller_rabin(c)[0], f"MR fooled by {c}")
            self.assertFalse(is_prime_baillie_psw(c)[0], f"BPSW fooled by {c}")
        # Fermat with bases (2,3,5) is famously fooled by 1729 (coprime to 2,3,5)
        self.assertTrue(is_prime_fermat(1729)[0])

    def test_large_primes(self):
        for p in (4294967291, 1152921504606846883, (1 << 61) - 1):
            self.assertTrue(is_prime_miller_rabin(p)[0])
            self.assertTrue(is_prime_baillie_psw(p)[0])

    def test_validation(self):
        for fn in (is_prime_trial, is_prime_fermat, is_prime_miller_rabin, is_prime_baillie_psw):
            with self.assertRaises(TypeError):
                fn(True)


if __name__ == "__main__":
    unittest.main()
