import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from nurikabe_engine import get_hint, has_2x2_black_pool, is_valid_solution, solve_nurikabe


class TestNurikabe(unittest.TestCase):
    def test_solve_5x5_puzzle_multiple_solutions(self):
        clues = {(0, 0): 2, (0, 3): 2, (2, 0): 3, (2, 2): 2, (4, 4): 2}
        sols = solve_nurikabe(5, 5, clues, limit=5)
        self.assertGreaterEqual(len(sols), 2)
        for s in sols:
            ok, msg = is_valid_solution(clues, s)
            self.assertTrue(ok, msg)

    def test_invalid_boards_and_empty_guard(self):
        self.assertFalse(is_valid_solution({}, [])[0])
        bad_pool = [[2, 2, 1], [2, 2, 1], [1, 1, 1]]
        self.assertTrue(has_2x2_black_pool(bad_pool))
        self.assertFalse(is_valid_solution({(0, 2): 5}, bad_pool)[0])
        # Unsolvable puzzle (adjacent clues)
        self.assertEqual(solve_nurikabe(3, 3, {(0, 0): 1, (0, 1): 1}), [])

    def test_state_aware_hint_and_contradiction(self):
        clues = {(0, 0): 1, (0, 2): 1, (2, 0): 3}
        empty = [[1 if (r, c) in clues else 0 for c in range(3)] for r in range(3)]
        hint = get_hint(3, 3, clues, empty)
        self.assertIsNotNone(hint)
        # Contradiction case: set (0,1) to white
        bad = [row[:] for row in empty]
        bad[0][1] = 1
        chint = get_hint(3, 3, clues, bad)
        self.assertIsNotNone(chint)
        self.assertIn("Contradiction", chint[3])


if __name__ == "__main__":
    unittest.main()
