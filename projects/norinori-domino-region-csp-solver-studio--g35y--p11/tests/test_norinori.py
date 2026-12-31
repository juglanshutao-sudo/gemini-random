import unittest
from src.norinori import PRESETS, solve_norinori, validate_norinori


class TestNorinori(unittest.TestCase):
    def test_solve_presets(self):
        for name, reg in PRESETS.items():
            sol = solve_norinori(reg)
            self.assertIsNotNone(sol, f"Failed to solve {name}")
            ok, msg = validate_norinori(reg, sol)
            self.assertTrue(ok, f"{name}: {msg}")

    def test_reject_invalid_tromino(self):
        reg = PRESETS["classic_4x4"]
        bad = [[1, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
        ok, _ = validate_norinori(reg, bad)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
