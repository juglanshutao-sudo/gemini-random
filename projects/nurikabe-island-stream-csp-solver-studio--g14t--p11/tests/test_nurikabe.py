import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from nurikabe_engine import get_hint, has_2x2_black_pool, is_valid_solution, solve_nurikabe


class TestNurikabe(unittest.TestCase):
    def test_solve_5x5_puzzle(self):
        clues = {(0, 0): 2, (0, 3): 2, (2, 0): 3, (2, 2): 2, (4, 4): 2}
        sols = solve_nurikabe(5, 5, clues, limit=2)
        self.assertGreaterEqual(len(sols), 1)
        ok, msg = is_valid_solution(clues, sols[0])
        self.assertTrue(ok, msg)
        self.assertFalse(has_2x2_black_pool(sols[0]))

    def test_2x2_pool_rejected(self):
        bad = [[2, 2, 1], [2, 2, 1], [1, 1, 1]]
        self.assertTrue(has_2x2_black_pool(bad))

    def test_hint_engine(self):
        clues = {(0, 0): 1, (0, 2): 1, (2, 0): 3}
        empty = [[1 if (r, c) in clues else 0 for c in range(3)] for r in range(3)]
        hint = get_hint(3, 3, clues, empty)
        self.assertIsNotNone(hint)


if __name__ == "__main__":
    unittest.main()
