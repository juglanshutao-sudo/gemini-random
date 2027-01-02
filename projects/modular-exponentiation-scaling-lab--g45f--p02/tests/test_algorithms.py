import random
import unittest

from src.algorithms import (
    modpow_binary,
    modpow_fixed_window,
    modpow_montgomery_ladder,
    modpow_sliding_window,
)


class TestModularExponentiation(unittest.TestCase):
    def test_matches_builtin_pow(self) -> None:
        rng = random.Random(2026)
        for bits in (16, 64, 256):
            for _ in range(15):
                m = rng.getrandbits(bits) | 1
                a = rng.randrange(0, m * 2)
                e = rng.getrandbits(bits)
                expected = pow(a, e, m)
                self.assertEqual(modpow_binary(a, e, m), expected)
                self.assertEqual(modpow_fixed_window(a, e, m, 4), expected)
                self.assertEqual(modpow_sliding_window(a, e, m, 4), expected)
                self.assertEqual(modpow_montgomery_ladder(a, e, m), expected)

    def test_edge_cases_and_k_bounds(self) -> None:
        for fn in (modpow_binary, modpow_fixed_window, modpow_sliding_window, modpow_montgomery_ladder):
            self.assertEqual(fn(7, 0, 13), 1)
            self.assertEqual(fn(7, 5, 1), 0)
            self.assertEqual(fn(0, 5, 13), 0)
            with self.assertRaises(ValueError):
                fn(2, -1, 5)
            with self.assertRaises(ValueError):
                fn(2, 3, 0)
        for fn in (modpow_fixed_window, modpow_sliding_window):
            self.assertEqual(fn(3, 5, 97, k=16), pow(3, 5, 97))
            with self.assertRaises(ValueError):
                fn(3, 5, 97, k=21)
            with self.assertRaises(ValueError):
                fn(3, 5, 97, k=0)


if __name__ == "__main__":
    unittest.main()
