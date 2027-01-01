import unittest
from src.core import apply_bite, best_move, is_winning, make_board


class TestChomp(unittest.TestCase):
    def test_square_symmetry_winning_move(self):
        # On an n x n square (n >= 2), biting (1, 1) leaves an L-shape which is a P-position
        for n in (2, 3, 4, 5):
            b = make_board(n, n)
            self.assertTrue(is_winning(b))
            self.assertFalse(is_winning(apply_bite(b, 1, 1)))

    def test_gale_strategy_stealing_rectangular(self):
        for r in range(2, 5):
            for c in range(2, 6):
                b = make_board(r, c)
                self.assertTrue(is_winning(b))
                mv = best_move(b)
                self.assertIsNotNone(mv)
                self.assertFalse(is_winning(apply_bite(b, mv[0], mv[1])))

    def test_poison_only_loses(self):
        self.assertFalse(is_winning((1,)))
        self.assertIsNone(best_move((1,)))


if __name__ == "__main__":
    unittest.main()


class TestChompV2Regressions(unittest.TestCase):
    def test_bounds_and_bool_rejected(self) -> None:
        with self.assertRaises(TypeError):
            make_board(True, 2)
        with self.assertRaises(ValueError):
            make_board(0, 3)
        with self.assertRaises(ValueError):
            apply_bite((3, 3), 2, 0)
