"""Unit tests for P02 Integer Factorization algorithms."""
import unittest

from src.algorithms import (
    factor_fermat,
    factor_pollard_brent,
    factor_pollard_floyd,
    factor_trial_6k,
    is_probable_prime,
)


class TestFactorization(unittest.TestCase):
    def test_semiprimes(self):
        cases = [
            (15, (3, 5)),
            (221, (13, 17)),
            (10403, (101, 103)),
            (1000003 * 1000033, (1000003, 1000033)),
            (65537 * 65539, (65537, 65539)),
        ]
        for n, expected in cases:
            for fn in (factor_trial_6k, factor_fermat, factor_pollard_floyd, factor_pollard_brent):
                p, q = fn(n)
                self.assertEqual(p * q, n)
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

    def test_validation(self):
        for fn in (factor_trial_6k, factor_fermat, factor_pollard_floyd, factor_pollard_brent):
            with self.assertRaises(TypeError):
                fn(True)
            with self.assertRaises(ValueError):
                fn(1)


if __name__ == "__main__":
    unittest.main()
