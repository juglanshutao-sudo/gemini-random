"""Unit tests for P11 Wythoff's Game & Sprague-Grundy Studio."""
import unittest

from src.core import beatty_cold_positions, is_cold_position, optimal_move, sprague_grundy_table


class TestWythoff(unittest.TestCase):
    def test_beatty_matches_sprague_grundy_zeros(self):
        limit = 25
        g = sprague_grundy_table(limit)
        cold = beatty_cold_positions(limit)
        for i in range(limit + 1):
            for j in range(limit + 1):
                self.assertEqual(g[i][j] == 0, is_cold_position(i, j))
                if g[i][j] == 0:
                    self.assertIn((i, j), cold)

    def test_optimal_move(self):
        self.assertIsNone(optimal_move(0, 0))
        self.assertIsNone(optimal_move(1, 2))
        self.assertIsNone(optimal_move(3, 5))
        for a, b in [(4, 5), (7, 9), (10, 3), (12, 12)]:
            mv = optimal_move(a, b)
            self.assertIsNotNone(mv)
            na, nb = mv
            self.assertTrue(is_cold_position(na, nb))
            self.assertTrue(
                (na == a and nb < b) or (nb == b and na < a) or (a - na == b - nb and a - na > 0)
            )

    def test_validation(self):
        with self.assertRaises(TypeError):
            is_cold_position(True, 2)
        with self.assertRaises(ValueError):
            is_cold_position(-1, 2)


    def test_large_k_exact_integer_beatty(self):
        k = 10**15
        a_exact = (k + __import__("math").isqrt(5 * k * k)) // 2
        self.assertTrue(is_cold_position(a_exact, a_exact + k))
        self.assertFalse(is_cold_position(a_exact + 1, a_exact + 1 + k))


if __name__ == "__main__":
    unittest.main()
