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
            if n < 341:
                self.assertEqual(t, is_prime_fermat(n)[0], f"Fermat mismatch at {n}")

    def test_carmichael_strong_prp_lucas_prp_and_squares(self):
        composites = [
            561, 1105, 1729, 2821, 6601,
            2047, 3277, 4033, 3215031751, 341550071728321,
            323, 377, 1159, 5777, 10877,
            53 * 53, 97 * 97, 1000003 * 1000003, (1 << 64) - 1,
        ]
        for c in composites:
            self.assertFalse(is_prime_miller_rabin(c)[0], f"MR fooled by {c}")
            self.assertFalse(is_prime_baillie_psw(c)[0], f"BPSW fooled by {c}")
        self.assertTrue(is_prime_fermat(1729)[0])

    def test_large_primes_including_max_64bit(self):
        for p in (4294967291, 1152921504606846883, (1 << 61) - 1, (1 << 64) - 59):
            self.assertTrue(is_prime_miller_rabin(p)[0])
            self.assertTrue(is_prime_baillie_psw(p)[0])

    def test_validation(self):
        for fn in (is_prime_trial, is_prime_fermat, is_prime_miller_rabin, is_prime_baillie_psw):
            with self.assertRaises(TypeError):
                fn(True)
        with self.assertRaises(ValueError):
            is_prime_fermat(17, bases=())
        with self.assertRaises(ValueError):
            is_prime_fermat(17, bases=(1,))


if __name__ == "__main__":
    unittest.main()
