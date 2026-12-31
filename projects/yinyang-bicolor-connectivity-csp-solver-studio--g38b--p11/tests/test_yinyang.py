import unittest
from src.yinyang import SAMPLE_PUZZLE, solve_yinyang, verify_solution


class TestYinYang(unittest.TestCase):
    def test_solve_and_verify(self):
        sol = solve_yinyang(SAMPLE_PUZZLE)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(SAMPLE_PUZZLE, sol))
        # Reject single-color, empty, and invalid clues
        self.assertFalse(verify_solution([[0, 0]], [[0, 0]]))
        self.assertFalse(verify_solution([[]], [[]]))
        self.assertFalse(verify_solution([[2, 1]], [[0, 1]]))
