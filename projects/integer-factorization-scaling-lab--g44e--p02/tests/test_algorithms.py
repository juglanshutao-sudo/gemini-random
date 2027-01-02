"""V2 unit tests for P02 Integer Factorization algorithms."""
import unittest

from src.algorithms import (
    factor_fermat,
    factor_pollard_brent,
    factor_pollard_floyd,
    factor_trial_6k,
    is_probable_prime,
)


class TestFactorization(unittest.TestCase):
    def test_semiprimes_and_prime_powers(self):
        cases = [
            (9, (3, 3)),
            (15, (3, 5)),
            (25, (5, 5)),
            (221, (13, 17)),
            (561, None),   # Carmichael number
            (1729, None),  # Carmichael number
            (10403, (101, 103)),
            (1000003 * 1000033, (1000003, 1000033)),
            (65537 * 65539, (65537, 65539)),
        ]
        for n, expected in cases:
            for fn in (factor_trial_6k, factor_fermat, factor_pollard_floyd, factor_pollard_brent):
                p, q = fn(n)
                self.assertEqual(p * q, n)
                self.assertGreater(min(p, q), 1)
                if expected is not None:
                    self.assertEqual(tuple(sorted((p, q))), expected)

    def test_primes_and_even(self):
        self.assertTrue(is_probable_prime(1000000007))
        self.assertFalse(is_probable_prime(1000000007 * 3))
        for fn in (factor_trial_6k, factor_fermat, factor_pollard_floyd, factor_pollard_brent):
            self.assertEqual(fn(97), (97, 1))
            self.assertEqual(fn(2), (2, 1))
            p, q = fn(100)
            self.assertEqual(p * q, 100)
            self.assertGreater(min(p, q), 1)

    def test_validation_and_exhaustion(self):
        for fn in (factor_trial_6k, factor_fermat, factor_pollard_floyd, factor_pollard_brent):
            with self.assertRaises(TypeError):
                fn(True)
            with self.assertRaises(ValueError):
                fn(1)
        with self.assertRaises(ValueError):
            factor_pollard_brent(221, batch_size=0)
        with self.assertRaises(ValueError):
            factor_pollard_brent(221, batch_size=-5)
        with self.assertRaises(ValueError):
            factor_fermat(221, max_steps=0)
        with self.assertRaises(RuntimeError):
            factor_fermat(3 * 1000000007, max_steps=10)


if __name__ == "__main__":
    unittest.main()
