import unittest

from src.core import GOAL, heuristic_mlc, is_solvable, solve_idastar


class TestFifteenPuzzle(unittest.TestCase):
    def test_parity_and_optimal_idastar(self) -> None:
        self.assertTrue(is_solvable(GOAL))
        # Classic Sam Loyd unsolvable swap of 14 and 15
        unsolvable = list(GOAL)
        unsolvable[13], unsolvable[14] = unsolvable[14], unsolvable[13]
        self.assertFalse(is_solvable(unsolvable))
        self.assertIsNone(solve_idastar(unsolvable))

        # 12-move solvable scrambled board
        b = [1, 2, 3, 4, 5, 6, 0, 8, 9, 10, 7, 11, 13, 14, 15, 12]
        self.assertTrue(is_solvable(b))
        self.assertGreaterEqual(heuristic_mlc(b), 3)
        sol = solve_idastar(b)
        self.assertIsNotNone(sol)
        self.assertEqual(len(sol), 3)


if __name__ == "__main__":
    unittest.main()
