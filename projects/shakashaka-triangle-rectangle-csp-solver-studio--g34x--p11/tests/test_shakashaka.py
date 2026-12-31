import unittest
from src.shakashaka import PRESETS, solve_shakashaka, validate_solution


class TestShakashaka(unittest.TestCase):
    def test_solve_presets(self):
        for name, puzzle in PRESETS.items():
            sol = solve_shakashaka(puzzle)
            self.assertIsNotNone(sol, f"Failed to solve {name}")
            ok, msg = validate_solution(puzzle, sol)
            self.assertTrue(ok, f"{name} invalid: {msg}")


if __name__ == "__main__":
    unittest.main()
