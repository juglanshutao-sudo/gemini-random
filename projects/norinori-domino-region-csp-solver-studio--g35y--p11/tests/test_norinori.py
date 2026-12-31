import unittest
from src.norinori import PRESETS, solve_norinori, validate_norinori


class TestNorinori(unittest.TestCase):
    def test_solve_presets_and_validation_guards(self):
        for name, reg in PRESETS.items():
            sol = solve_norinori(reg)
            self.assertIsNotNone(sol, name)
            self.assertTrue(validate_norinori(reg, sol)[0], name)
        self.assertFalse(validate_norinori([], [])[0])
        self.assertFalse(validate_norinori([[0, 0], [1]], [[1, 1], [1]])[0])
        with self.assertRaises(ValueError):
            solve_norinori([])


if __name__ == "__main__":
    unittest.main()
