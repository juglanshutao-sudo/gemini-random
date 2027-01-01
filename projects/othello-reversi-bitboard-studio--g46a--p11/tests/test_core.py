import unittest

from src.core import INITIAL_BLACK, INITIAL_WHITE, apply_move, best_move, legal_moves_mask


class TestOthelloBitboard(unittest.TestCase):
    def test_initial_moves_and_ai(self) -> None:
        m = legal_moves_mask(INITIAL_BLACK, INITIAL_WHITE)
        self.assertEqual(m.bit_count(), 4)
        sq = best_move(INITIAL_BLACK, INITIAL_WHITE, depth=3)
        self.assertIsNotNone(sq)
        self.assertTrue((m >> sq) & 1)
        nb, nw = apply_move(INITIAL_BLACK, INITIAL_WHITE, sq)
        self.assertEqual(nb.bit_count(), 4)
        self.assertEqual(nw.bit_count(), 1)

    def test_illegal_move_rejected(self) -> None:
        with self.assertRaises(ValueError):
            apply_move(INITIAL_BLACK, INITIAL_WHITE, 0)


if __name__ == "__main__":
    unittest.main()
