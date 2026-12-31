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

    def test_rejects_oob_shaded_and_empty_loop(self):
        p2 = YajilinPuzzle(2, 2, {})
        self.assertFalse(validate_solution(p2, {(99, 99)}, [(0, 0), (0, 1), (1, 1), (1, 0)]))
        self.assertFalse(validate_solution(p2, set(), []))
        with self.assertRaises(ValueError):
            YajilinPuzzle(3, 3, {(5, 5): (1, "R")})


if __name__ == "__main__":
    unittest.main()
