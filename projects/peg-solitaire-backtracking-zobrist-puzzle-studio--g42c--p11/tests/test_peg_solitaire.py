import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from peg_solitaire import ENGLISH_MASK, parse_board, solve_peg_solitaire


class TestPegSolitaire(unittest.TestCase):
    def test_english_board_counts(self):
        valid, pegs = parse_board(ENGLISH_MASK)
        self.assertEqual(len(valid), 33)
        self.assertEqual(len(pegs), 32)

    def test_mini_cross_solvable(self):
        # Classic 6-peg cross endgame on the 33-hole English board (solvable to 1 peg in 5 moves)
        valid, _ = parse_board(ENGLISH_MASK)
        cross_pegs = {(1, 3), (2, 3), (3, 2), (3, 3), (3, 4), (4, 3)}
        sol = solve_peg_solitaire(valid, cross_pegs, target_pegs=1, max_nodes=5000)
        self.assertIsNotNone(sol)
        self.assertEqual(len(sol), 5)


if __name__ == "__main__":
    unittest.main()
