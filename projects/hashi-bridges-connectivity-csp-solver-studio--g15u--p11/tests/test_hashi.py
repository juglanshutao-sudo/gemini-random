import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hashi_engine import Island, edges_cross, solve_hashi, validate_hashi


class TestHashiEngine(unittest.TestCase):
    def test_solve_valid_puzzle_and_non_contiguous_ids(self):
        islands = [
            Island(10, 0, 0, 3), Island(20, 0, 2, 4), Island(30, 0, 4, 2),
            Island(40, 2, 0, 2), Island(50, 2, 2, 4), Island(60, 2, 4, 3),
            Island(70, 4, 0, 1), Island(80, 4, 2, 3), Island(90, 4, 4, 2),
        ]
        sol = solve_hashi(islands)
        self.assertIsNotNone(sol)
        ok, msg = validate_hashi(islands, sol)
        self.assertTrue(ok, msg)

    def test_rejects_actual_crossing_bridges(self):
        # 4 islands forming a plus: (1,0)-(1,2) horizontal crosses (0,1)-(2,1) vertical
        islands = [Island(0, 1, 0, 1), Island(1, 1, 2, 1), Island(2, 0, 1, 1), Island(3, 2, 1, 1)]
        self.assertTrue(edges_cross(islands, (0, 1), (2, 3)))
        ok, msg = validate_hashi(islands, {(0, 1): 1, (2, 3): 1})
        self.assertFalse(ok)
        self.assertIn("cross", msg.lower())


if __name__ == "__main__":
    unittest.main()
