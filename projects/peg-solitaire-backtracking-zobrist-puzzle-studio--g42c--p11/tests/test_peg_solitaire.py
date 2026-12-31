import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from peg_solitaire import ENGLISH_MASK, parse_board, solve_peg_solitaire, solve_peg_solitaire_detailed


class TestPegSolitaire(unittest.TestCase):
    def test_english_board_counts(self):
        valid, pegs = parse_board(ENGLISH_MASK)
        self.assertEqual(len(valid), 33)
        self.assertEqual(len(pegs), 32)

    def test_mini_cross_solvable_with_zobrist(self):
        valid, _ = parse_board(ENGLISH_MASK)
        cross_pegs = {(1, 3), (2, 3), (3, 2), (3, 3), (3, 4), (4, 3)}
        res = solve_peg_solitaire_detailed(valid, cross_pegs, target_pegs=1, max_nodes=5000)
        self.assertIsNotNone(res.solution)
        self.assertEqual(len(res.solution), 5)
        self.assertFalse(res.truncated)

    def test_unsolvable_and_truncated_distinction(self):
        valid, _ = parse_board(ENGLISH_MASK)
        unsolvable = {(0, 2), (6, 4)}
        res = solve_peg_solitaire_detailed(valid, unsolvable, target_pegs=1, max_nodes=100)
        self.assertIsNone(res.solution)
        self.assertFalse(res.truncated)


if __name__ == "__main__":
    unittest.main()
