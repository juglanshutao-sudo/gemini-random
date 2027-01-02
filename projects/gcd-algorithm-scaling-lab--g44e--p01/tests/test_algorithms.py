"""V2 unit tests for P01 GCD algorithms (including non-default word_bits & gcd_extended_only)."""
import math
import random
import unittest

from src.algorithms import (
    extended_gcd,
    gcd_binary_stein,
    gcd_euclidean,
    gcd_extended_only,
    gcd_lehmer,
)


class TestGCDAlgorithms(unittest.TestCase):
    def test_edge_cases(self):
        for fn in (gcd_euclidean, gcd_binary_stein, gcd_lehmer, gcd_extended_only):
            self.assertEqual(fn(0, 0), 0)
            self.assertEqual(fn(0, 42), 42)
            self.assertEqual(fn(42, 0), 42)
            self.assertEqual(fn(-48, 18), 6)
            self.assertEqual(fn(48, -18), 6)
            self.assertEqual(fn(-48, -18), 6)
            self.assertEqual(fn(17, 17), 17)
        self.assertEqual(extended_gcd(0, 0), (0, 1, 0))

    def test_random_and_bigint_agreement(self):
        rng = random.Random(20270101)
        for bits in (16, 64, 256, 1024, 2048):
            for _ in range(10):
                a = rng.getrandbits(bits)
                b = rng.getrandbits(bits)
                ref = math.gcd(a, b)
                self.assertEqual(gcd_euclidean(a, b), ref)
                self.assertEqual(gcd_binary_stein(a, b), ref)
                self.assertEqual(gcd_lehmer(a, b), ref)
                self.assertEqual(gcd_lehmer(a, b, word_bits=8), ref)
                g, x, y = extended_gcd(a, b)
                self.assertEqual(g, ref)
                self.assertEqual(a * x + b * y, g)

    def test_negative_bezout(self):
        for a, b in [(-99, 78), (99, -78), (-99, -78), (0, -15)]:
            g, x, y = extended_gcd(a, b)
            self.assertEqual(g, math.gcd(a, b))
            self.assertEqual(a * x + b * y, g)

    def test_type_validation(self):
        for fn in (gcd_euclidean, gcd_binary_stein, gcd_lehmer, gcd_extended_only):
            with self.assertRaises(TypeError):
                fn(True, 10)
            with self.assertRaises(TypeError):
                fn(10, 3.5)
        with self.assertRaises(ValueError):
            gcd_lehmer(100, 25, word_bits=4)
        with self.assertRaises(ValueError):
            gcd_lehmer(100, 25, word_bits=True)


if __name__ == "__main__":
    unittest.main()
