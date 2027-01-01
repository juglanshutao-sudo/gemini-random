import random
import unittest
from src.algorithms import (
    modpow_binary,
    modpow_fixed_window,
    modpow_montgomery_ladder,
    modpow_sliding_window,
)


class TestModPow(unittest.TestCase):
    def test_matches_builtin_pow(self):
        rng = random.Random(2027)
        for bits in (16, 64, 256, 512):
            for _ in range(15):
                m = rng.getrandbits(bits) | 1
                a = rng.getrandbits(bits)
                e = rng.getrandbits(bits)
                expected = pow(a, e, m)
                self.assertEqual(modpow_binary(a, e, m), expected)
                self.assertEqual(modpow_fixed_window(a, e, m, 4), expected)
                self.assertEqual(modpow_sliding_window(a, e, m, 4), expected)
                self.assertEqual(modpow_montgomery_ladder(a, e, m), expected)

    def test_edge_cases(self):
        for fn in (modpow_binary, modpow_fixed_window, modpow_sliding_window, modpow_montgomery_ladder):
            self.assertEqual(fn(123, 0, 1), 0)
            self.assertEqual(fn(123, 0, 97), 1)
            self.assertEqual(fn(0, 5, 97), 0)
            with self.assertRaises(ValueError):
                fn(2, -1, 7)
            with self.assertRaises(ValueError):
                fn(2, 3, 0)


if __name__ == "__main__":
    unittest.main()
