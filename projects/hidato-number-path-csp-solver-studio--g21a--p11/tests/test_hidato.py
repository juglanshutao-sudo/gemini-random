import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hidato_solver import solve_hidato


class TestHidato(unittest.TestCase):
    def test_4x4_hidato_solution(self):
        puzzle = [
            [1, 0, 0, 0],
            [8, 0, 0, 5],
            [0, 0, 0, 12],
            [16, 0, 0, 0],
        ]
        sol = solve_hidato(puzzle, diagonal=True)
        self.assertIsNotNone(sol)
        pos = {sol[r][c]: (r, c) for r in range(4) for c in range(4)}
        self.assertEqual(set(pos.keys()), set(range(1, 17)))
        for k in range(1, 16):
            r1, c1 = pos[k]
            r2, c2 = pos[k + 1]
            self.assertEqual(max(abs(r1 - r2), abs(c1 - c2)), 1)


if __name__ == "__main__":
    unittest.main()
