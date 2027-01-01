import os, random, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from modsqrt_algos import (
    legendre_symbol,
    modsqrt_cantor_zassenhaus,
    modsqrt_cipolla,
    modsqrt_fast_3mod4,
    modsqrt_tonelli_shanks,
)


class TestModSqrt(unittest.TestCase):
    def test_non_residue_and_zero(self):
        p = 1000000007
        self.assertEqual(modsqrt_tonelli_shanks(0, p), 0)
        self.assertEqual(modsqrt_cipolla(0, p), 0)
        self.assertIsNone(modsqrt_tonelli_shanks(5, 13))
        self.assertIsNone(modsqrt_cipolla(5, 13))
        self.assertIsNone(modsqrt_cantor_zassenhaus(5, 13))

    def test_primes_3mod4_and_1mod4(self):
        primes = [17, 97, 257, 65537, 1000000007, (1 << 61) - 1]
        for p in primes:
            for x in (2, 7, 12345 % p):
                if x == 0:
                    continue
                a = (x * x) % p
                exp = min(x, p - x)
                self.assertEqual(modsqrt_tonelli_shanks(a, p), exp)
                self.assertEqual(modsqrt_cipolla(a, p), exp)
                self.assertEqual(modsqrt_cantor_zassenhaus(a, p, rng=random.Random(11)), exp)
                if p % 4 == 3:
                    self.assertEqual(modsqrt_fast_3mod4(a, p), exp)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            modsqrt_tonelli_shanks(4, 15)
        with self.assertRaises(ValueError):
            modsqrt_fast_3mod4(4, 17)
        with self.assertRaises(ValueError):
            legendre_symbol(1, 2)


if __name__ == "__main__":
    unittest.main()
