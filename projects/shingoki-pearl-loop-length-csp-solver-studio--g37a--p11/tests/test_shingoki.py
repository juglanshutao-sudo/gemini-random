import unittest
from src.shingoki import solve_shingoki, verify_solution, SAMPLE_PUZZLE


class TestShingoki(unittest.TestCase):
    def test_solve_sample(self):
        rows, cols, clues = SAMPLE_PUZZLE
        sol = solve_shingoki(rows, cols, clues)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(rows, cols, clues, sol))

    def test_reject_invalid_clue(self):
        with self.assertRaises(ValueError):
            solve_shingoki(2, 2, {(0, 0): ("W", 1)})
