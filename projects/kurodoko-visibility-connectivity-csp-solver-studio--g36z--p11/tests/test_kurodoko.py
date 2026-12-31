import unittest
from src.kurodoko import solve_kurodoko, verify_solution

class TestKurodoko(unittest.TestCase):
    def test_solve_4x4(self):
        clues = [[None, 5, None, 4], [4, None, None, None], [None, 5, None, None], [None, None, None, 2]]
        sols = solve_kurodoko(clues, max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        self.assertTrue(verify_solution(clues, sols[0]))

    def test_invalid_grid(self):
        with self.assertRaises(ValueError):
            solve_kurodoko([])
        with self.assertRaises(ValueError):
            solve_kurodoko([[1], [1, 2]])

if __name__ == "__main__":
    unittest.main()
