import unittest

from src.core import euler_quadratic_prime_ratio, sacks_coord, sieve_primes, ulam_coord


class TestUlamSacks(unittest.TestCase):
    def test_ulam_coords_and_euler_polynomial(self) -> None:
        self.assertEqual(ulam_coord(1), (0, 0))
        self.assertEqual(ulam_coord(2), (1, 0))
        self.assertEqual(ulam_coord(3), (1, 1))
        self.assertEqual(ulam_coord(9), (1, -1))
        self.assertEqual(euler_quadratic_prime_ratio(39), 1.0)
        self.assertEqual(sum(sieve_primes(100)), 25)
        x, y = sacks_coord(4)
        self.assertAlmostEqual(x, 2.0, places=9)
        self.assertAlmostEqual(y, 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
