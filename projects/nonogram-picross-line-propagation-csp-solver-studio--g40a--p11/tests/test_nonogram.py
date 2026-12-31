import unittest
from src.nonogram import solve_nonogram, verify_nonogram, line_possibilities


class TestNonogram(unittest.TestCase):
    def test_heart_puzzle(self):
        row_clues = [[1, 1], [5], [5], [3], [1]]
        col_clues = [[2], [4], [4], [4], [2]]
        sol = solve_nonogram(row_clues, col_clues)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_nonogram(sol, row_clues, col_clues))

    def test_validation_regressions(self):
        self.assertFalse(verify_nonogram([[-1, 1]], [[1]], [[0], [1]]))
        self.assertFalse(verify_nonogram([[2, 1]], [[1]], [[0], [1]]))
        with self.assertRaises(ValueError):
            line_possibilities(3, [-1], [-1, -1, -1])
        with self.assertRaises(ValueError):
            line_possibilities(2, [1, 0], [-1, -1])
        with self.assertRaises(ValueError):
            line_possibilities(-1, [], [])


if __name__ == "__main__":
    unittest.main()
