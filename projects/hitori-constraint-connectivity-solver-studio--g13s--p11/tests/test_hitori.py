import unittest
from src.hitori_engine import solve_hitori, validate_solution, generate_hitori, get_hint


class TestHitoriEngineV2(unittest.TestCase):
    def test_solve_5x5_6x6_and_8x8_generated(self):
        for n in (5, 6, 8):
            grid, _ = generate_hitori(n=n, seed=10 + n)
            sol = solve_hitori(grid)
            self.assertIsNotNone(sol)
            ok, errs = validate_solution(grid, sol)
            self.assertTrue(ok, errs)

    def test_unsolvable_and_rule_violations_and_hint(self):
        # 3x3 all-1s is unsolvable (cannot shade without adjacency or disconnecting)
        self.assertIsNone(solve_hitori([[1, 1, 1], [1, 1, 1], [1, 1, 1]]))
        # Individual rule violation checks
        g = [[1, 1], [2, 3]]
        ok1, e1 = validate_solution(g, [[False, False], [False, False]])
        self.assertFalse(ok1); self.assertTrue(any("duplicate" in e for e in e1))
        ok2, e2 = validate_solution(g, [[True, True], [False, False]])
        self.assertFalse(ok2); self.assertTrue(any("Adjacent" in e for e in e2))
        ok3, e3 = validate_solution([[1, 2, 3], [2, 3, 1], [3, 1, 2]], [[False, True, False], [True, False, False], [False, False, False]])
        self.assertFalse(ok3); self.assertTrue(any("disconnected" in e for e in e3))
        # Hint returns a valid correction
        hint = get_hint(g, [[False, False], [False, False]])
        self.assertIsNotNone(hint)
        with self.assertRaises(ValueError):
            solve_hitori([])


if __name__ == "__main__":
    unittest.main()
