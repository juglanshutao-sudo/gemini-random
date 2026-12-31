import unittest
from src.yajilin_solver import YajilinPuzzle, solve_yajilin, validate_solution


class TestYajilin(unittest.TestCase):
    def test_solve_and_validate_5x5_and_6x6(self):
        p5 = YajilinPuzzle(5, 5, {(2, 2): (1, "L"), (0, 4): (1, "L")})
        a5 = solve_yajilin(p5)
        self.assertIsNotNone(a5)
        self.assertTrue(validate_solution(p5, *a5))

        p6 = YajilinPuzzle(6, 6, {(0, 0): (1, "R"), (2, 2): (1, "D"), (5, 5): (1, "L")})
        a6 = solve_yajilin(p6)
        self.assertIsNotNone(a6)
        self.assertTrue(validate_solution(p6, *a6))


if __name__ == "__main__":
    unittest.main()
