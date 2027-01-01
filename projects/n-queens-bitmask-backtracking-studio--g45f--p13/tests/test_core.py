import unittest
from src.core import count_n_queens, solve_first_n_queens, solve_min_conflicts, verify_n_queens


class TestNQueens(unittest.TestCase):
    def test_oeis_a000170_counts(self):
        expected = {1: 1, 2: 0, 3: 0, 4: 2, 5: 10, 6: 4, 7: 40, 8: 92, 9: 352, 10: 724}
        for n, cnt in expected.items():
            self.assertEqual(count_n_queens(n), cnt)

    def test_first_and_min_conflicts(self):
        for n in (4, 8, 12):
            sol = solve_first_n_queens(n)
            self.assertIsNotNone(sol)
            self.assertTrue(verify_n_queens(sol))
        mc = solve_min_conflicts(16, seed=7)
        self.assertIsNotNone(mc)
        self.assertTrue(verify_n_queens(mc))
        self.assertIsNone(solve_first_n_queens(3))


if __name__ == "__main__":
    unittest.main()


class TestNQueensV2Regressions(unittest.TestCase):
    def test_min_conflicts_rejects_non_positive(self) -> None:
        with self.assertRaises(ValueError):
            solve_min_conflicts(0)
        with self.assertRaises(ValueError):
            solve_min_conflicts(-3)
