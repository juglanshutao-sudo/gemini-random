import unittest
from src.nonogram import solve_nonogram, verify_nonogram


class TestNonogram(unittest.TestCase):
    def test_5x5_heart_puzzle(self):
        rows = [[1, 1], [5], [5], [3], [1]]
        cols = [[2], [4], [4], [4], [2]]
        sol = solve_nonogram(rows, cols)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_nonogram(sol, rows, cols))


if __name__ == "__main__":
    unittest.main()
