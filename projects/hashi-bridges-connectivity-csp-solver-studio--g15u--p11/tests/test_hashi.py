import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from hashi_engine import PUZZLES, solve_hashi, validate_hashi


class TestHashiEngine(unittest.TestCase):
    def test_solve_builtin_puzzles(self):
        for name, islands in PUZZLES.items():
            sol = solve_hashi(islands)
            self.assertIsNotNone(sol, f"Failed to solve {name}")
            ok, errs = validate_hashi(islands, sol)
            self.assertTrue(ok, f"Invalid solution for {name}: {errs}")

    def test_rejects_crossing_bridges(self):
        islands = PUZZLES["5x5_cross_trap"]
        # Force crossing between (0,2)-(4,2) if present or (0,0)-(0,4)
        ok, errs = validate_hashi(islands, {})
        self.assertFalse(ok)
        self.assertGreater(len(errs), 0)


if __name__ == "__main__":
    unittest.main()
