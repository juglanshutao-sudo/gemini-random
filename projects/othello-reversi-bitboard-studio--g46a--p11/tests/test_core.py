import unittest

from src.core import alphabeta, apply_move, best_move, initial_boards, legal_moves_mask, mask_to_coords


class TestOthelloBitboard(unittest.TestCase):
    def test_opening_moves_and_apply(self) -> None:
        b, w = initial_boards()
        m = legal_moves_mask(b, w)
        self.assertEqual(m.bit_count(), 4)
        coords = mask_to_coords(m)
        self.assertEqual(len(coords), 4)
        sq = (m & -m).bit_length() - 1
        nb, nw = apply_move(b, w, sq)
        self.assertEqual(nb.bit_count(), 4)
        self.assertEqual(nw.bit_count(), 1)

    def test_ai_terminal_scoring_and_validation(self) -> None:
        b, w = initial_boards()
        sq = best_move(b, w, depth=3)
        self.assertIsNotNone(sq)
        self.assertTrue((1 << sq) & legal_moves_mask(b, w))
        # Terminal win by 1 disc exceeds max non-terminal heuristic
        full_b = (1 << 33) - 1
        full_w = ((1 << 64) - 1) ^ full_b
        self.assertGreater(alphabeta(full_b, full_w, 2, -10**9, 10**9), 10000)
        with self.assertRaises(ValueError):
            legal_moves_mask(1, 1)  # overlap


if __name__ == "__main__":
    unittest.main()
