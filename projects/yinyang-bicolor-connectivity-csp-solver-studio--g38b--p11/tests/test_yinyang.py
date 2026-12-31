import unittest
from src.yinyang import SAMPLE_PUZZLE, solve_yinyang, verify_solution


class TestYinYang(unittest.TestCase):
    def test_solve_and_verify(self):
        sol = solve_yinyang(SAMPLE_PUZZLE)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(SAMPLE_PUZZLE, sol))
        bad = [[0, 0, 0, 0], [0, 0, 0, 0], [1, 1, 1, 1], [1, 1, 1, 1]]
        self.assertFalse(verify_solution(SAMPLE_PUZZLE, bad))

    def test_invalid_clue_rejected(self):
        with self.assertRaises(ValueError):
            solve_yinyang([[2, 0], [0, 1]])
