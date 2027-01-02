import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hidato_solver import count_solutions, solve_hidato


class TestHidato(unittest.TestCase):
    def test_4x4_hidato_and_validation(self):
        puzzle = [[1, 0, 0, 0], [8, 0, 0, 5], [0, 0, 0, 12], [16, 0, 0, 0]]
        sol = solve_hidato(puzzle, diagonal=True)
        self.assertIsNotNone(sol)
        pos = {sol[r][c]: (r, c) for r in range(4) for c in range(4)}
        self.assertEqual(set(pos.keys()), set(range(1, 17)))
        for k in range(1, 16):
            self.assertEqual(max(abs(pos[k][0] - pos[k + 1][0]), abs(pos[k][1] - pos[k + 1][1])), 1)
        self.assertGreaterEqual(count_solutions(puzzle, diagonal=True, limit=2), 1)
        with self.assertRaises(ValueError):
            solve_hidato([])
        with self.assertRaises(ValueError):
            solve_hidato([[1, 1], [0, 0]])
        self.assertIsNone(solve_hidato([[1, 0], [0, 2]], diagonal=False))


if __name__ == "__main__":
    unittest.main()
