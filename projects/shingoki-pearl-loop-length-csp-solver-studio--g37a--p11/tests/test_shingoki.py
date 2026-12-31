import unittest
from src.shingoki import solve_shingoki, verify_solution, SAMPLE_PUZZLE


class TestShingoki(unittest.TestCase):
    def test_solve_sample_and_reversed_edges(self):
        rows, cols, clues = SAMPLE_PUZZLE
        sol = solve_shingoki(rows, cols, clues)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(rows, cols, clues, sol))
        self.assertTrue(verify_solution(rows, cols, clues, {(v, u) for u, v in sol}))

    def test_reject_duplicate_reversed_and_invalid(self):
        self.assertFalse(verify_solution(1, 1, {}, {((0, 0), (0, 1)), ((0, 1), (0, 0))}))
        sq = {((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (1, 0)), ((1, 0), (0, 0))}
        self.assertFalse(verify_solution(1, 1, {(0, 0): ("X", 2)}, sq))
        with self.assertRaises(ValueError):
            solve_shingoki(0, 2, {})
