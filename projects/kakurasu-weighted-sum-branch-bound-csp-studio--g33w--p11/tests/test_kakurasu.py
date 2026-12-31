import unittest
from src.kakurasu import solve_kakurasu, verify_kakurasu


class TestKakurasu(unittest.TestCase):
    def test_5x5_solve_and_verify(self):
        row_clues = [9, 6, 12, 7, 10]
        col_clues = [9, 5, 5, 14, 9]
        sol = solve_kakurasu(row_clues, col_clues)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_kakurasu(sol, row_clues, col_clues))

    def test_unsolvable_returns_none(self):
        self.assertIsNone(solve_kakurasu([99, 1], [1, 1]))


if __name__ == "__main__":
    unittest.main()
