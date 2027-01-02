import unittest

from src.core import euler_quadratic_prime_ratio, sacks_coord, sieve_primes, ulam_coord


class TestPrimeSpirals(unittest.TestCase):
    def test_ulam_coords_and_euler_polynomial(self) -> None:
        self.assertEqual(ulam_coord(1), (0, 0))
        self.assertEqual(ulam_coord(2), (1, 0))
        self.assertEqual(ulam_coord(9), (1, -1))
        self.assertEqual(euler_quadratic_prime_ratio(40), 1.0)
        s = sieve_primes(100)
        self.assertEqual(sum(s), 25)

    def test_large_integer_ulam_precision_and_sacks(self) -> None:
        # Beyond 2^53 where float64 sqrt loses precision on odd squares
        k_true = 47453134
        n = (2 * (k_true - 1) + 1) ** 2 + 1
        x, y = ulam_coord(n)
        self.assertEqual(x, k_true)
        sx, sy = sacks_coord(4)
        self.assertAlmostEqual(sx, 2.0, places=9)
        self.assertAlmostEqual(sy, 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
