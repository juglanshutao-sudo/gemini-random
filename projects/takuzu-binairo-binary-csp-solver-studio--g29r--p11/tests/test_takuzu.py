import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from takuzu import solve_takuzu, count_solutions, validate_takuzu


class TestTakuzu(unittest.TestCase):
    def test_unique_6x6_and_validation(self):
        puzzle = [
            [0, 0, None, None, None, None],
            [0, 0, None, None, None, None],
            [None, None, None, 0, None, None],
            [None, None, None, 0, None, 1],
            [None, None, None, None, None, None],
            [None, None, None, None, None, None],
        ]
        cnt, sol = count_solutions(puzzle, limit=2)
        self.assertEqual(cnt, 1)
        self.assertTrue(validate_takuzu(sol))
        for r in range(6):
            for c in range(6):
                if puzzle[r][c] is not None:
                    self.assertEqual(sol[r][c], puzzle[r][c])
        bad = [[0, 0, 0, None], [None] * 4, [None] * 4, [None] * 4]
        self.assertIsNone(solve_takuzu(bad))
        self.assertFalse(validate_takuzu(None))


if __name__ == "__main__":
    unittest.main()
