import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tents_csp import solve_tents, validate_solution, has_perfect_tree_matching, PRESETS

class TestTentsV2(unittest.TestCase):
    def test_all_shipped_presets_are_solvable(self):
        for name, cfg in PRESETS.items():
            sols, _ = solve_tents(cfg["n"], cfg["trees"], cfg["row_clues"], cfg["col_clues"], max_solutions=2)
            self.assertGreaterEqual(len(sols), 1, f"Preset {name} is unsolvable!")
            for s in sols:
                ok, msg = validate_solution(cfg["n"], cfg["trees"], cfg["row_clues"], cfg["col_clues"], s)
                self.assertTrue(ok, f"Preset {name} invalid: {msg}")

    def test_reject_diagonal_touching_and_matching(self):
        ok, _ = validate_solution(4, [(0, 1), (2, 1)], [1, 1, 0, 0], [1, 1, 0, 0], {(0, 0), (1, 1)})
        self.assertFalse(ok)
        self.assertFalse(has_perfect_tree_matching([(0, 0), (0, 2)], {(0, 1), (3, 3)}, 4))

if __name__ == "__main__":
    unittest.main()
