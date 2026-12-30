import unittest
from src.hitori_engine import solve_hitori, validate_solution


class TestHitoriEngine(unittest.TestCase):
    def test_solve_5x5(self):
        grid = [
            [4, 8, 1, 6, 3],
            [3, 6, 7, 2, 1],
            [2, 3, 4, 8, 2],
            [1, 4, 2, 5, 3],
            [3, 5, 3, 1, 4],
        ]
        sol = solve_hitori(grid)
        self.assertIsNotNone(sol)
        ok, errs = validate_solution(grid, sol)
        self.assertTrue(ok, errs)

    def test_solve_6x6(self):
        grid = [
            [2, 2, 1, 5, 3, 4],
            [4, 3, 2, 4, 1, 6],
            [5, 1, 3, 2, 6, 2],
            [1, 4, 6, 3, 5, 3],
            [3, 5, 4, 1, 2, 5],
            [6, 2, 5, 6, 4, 1],
        ]
        sol = solve_hitori(grid)
        self.assertIsNotNone(sol)
        ok, errs = validate_solution(grid, sol)
        self.assertTrue(ok, errs)


if __name__ == "__main__":
    unittest.main()
