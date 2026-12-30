import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from futoshiki_csp import solve_futoshiki, validate_futoshiki


class TestFutoshikiCSP(unittest.TestCase):
    def test_solve_5x5_puzzle(self):
        givens = {(0, 0): 2, (2, 2): 3, (4, 4): 1}
        ineqs = [((0, 1), (0, 2)), ((1, 0), (2, 0)), ((2, 3), (2, 4)), ((3, 2), (4, 2)), ((4, 0), (4, 1))]
        grid, stats = solve_futoshiki(5, givens, ineqs)
        self.assertIsNotNone(grid)
        ok, msg = validate_futoshiki(5, grid, ineqs)
        self.assertTrue(ok, msg)
        self.assertGreater(stats["ac3_prunes"], 0)

    def test_validate_rejects_malformed_dimensions(self):
        ok1, _ = validate_futoshiki(3, [[1, 2, 3]], [])
        ok2, _ = validate_futoshiki(3, [[1, 2, 3, 1], [2, 3, 1], [3, 1, 2]], [])
        self.assertFalse(ok1)
        self.assertFalse(ok2)

    def test_unsatisfiable_cycle_returns_none(self):
        ineqs = [((0, 0), (0, 1)), ((0, 1), (0, 2)), ((0, 2), (0, 0))]
        grid, _ = solve_futoshiki(3, {}, ineqs)
        self.assertIsNone(grid)


if __name__ == "__main__":
    unittest.main()
