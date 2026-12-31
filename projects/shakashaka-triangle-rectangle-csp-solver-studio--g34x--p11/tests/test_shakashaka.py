import unittest
from src.shakashaka import EMPTY, NE, NW, PRESETS, SE, SW, solve_shakashaka, validate_solution


class TestShakashaka(unittest.TestCase):
    def test_solve_presets_exact_rectangles(self):
        for name, puzzle in PRESETS.items():
            sol = solve_shakashaka(puzzle)
            self.assertIsNotNone(sol, f"Failed to solve {name}")
            ok, msg = validate_solution(puzzle, sol)
            self.assertTrue(ok, f"{name} invalid: {msg}")

    def test_reject_invalid_non_rectangular_regions(self):
        # R5 P0 regressions: concave/broken triangle shapes MUST be rejected
        p2 = [[0, 0], [0, 0]]
        ok1, _ = validate_solution(p2, [[NW, NE], [EMPTY, EMPTY]])
        self.assertFalse(ok1)
        ok2, _ = validate_solution(p2, [[NW, SE], [SE, NW]])
        self.assertFalse(ok2)
        # Valid 2x2 diamond (NW, NE / SW, SE) MUST be accepted
        ok3, msg3 = validate_solution(p2, [[NW, NE], [SW, SE]])
        self.assertTrue(ok3, msg3)


if __name__ == "__main__":
    unittest.main()
