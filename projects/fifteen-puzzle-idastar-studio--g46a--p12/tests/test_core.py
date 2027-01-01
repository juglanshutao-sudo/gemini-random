import unittest

from src.core import GOAL, heuristic_mlc, is_solvable, solve_idastar, validate_board


class TestFifteenPuzzle(unittest.TestCase):
    def test_solvability_and_idastar_optimal(self) -> None:
        unsolvable = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 14, 0]
        self.assertFalse(is_solvable(unsolvable))
        self.assertIsNone(solve_idastar(unsolvable))

        # 6 moves away from goal
        board = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0, 12, 13, 14, 11, 15]
        self.assertTrue(is_solvable(board))
        sol = solve_idastar(board)
        self.assertEqual(sol, ["D", "R"])

    def test_admissible_linear_conflict_and_validation(self) -> None:
        # Row 0 reversed [4, 3, 2, 1]: Manhattan=8, admissible linear conflict adds at most 6 -> 14 (not 20)
        b = [4, 3, 2, 1, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0]
        self.assertEqual(heuristic_mlc(b), 14)
        self.assertEqual(heuristic_mlc(GOAL), 0)
        with self.assertRaises(ValueError):
            validate_board([True, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, False])


if __name__ == "__main__":
    unittest.main()
