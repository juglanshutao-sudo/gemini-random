import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from futoshiki_csp import solve_futoshiki, validate_futoshiki


class TestFutoshikiCSP(unittest.TestCase):
    def test_solve_5x5_puzzle(self):
        givens = {(0, 0): 2, (1, 3): 4, (3, 1): 5, (4, 4): 1}
        ineqs = [((0, 1), (0, 2)), ((0, 3), (0, 4)), ((1, 0), (2, 0)), ((2, 2), (2, 3)), ((3, 3), (4, 3)), ((4, 1), (4, 2))]
        sol = solve_futoshiki(5, givens, ineqs)
        self.assertIsNotNone(sol)
        ok, msg = validate_futoshiki(5, sol, ineqs)
        self.assertTrue(ok, msg)

    def test_unsatisfiable_cycle_returns_none(self):
        ineqs = [((0, 0), (0, 1)), ((0, 1), (0, 2)), ((0, 2), (0, 0))]
        self.assertIsNone(solve_futoshiki(4, {}, ineqs))


if __name__ == "__main__":
    unittest.main()
