import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kenken_csp import BUILTIN_PUZZLES, Cage, KenKenSolver, cage_satisfied


class TestKenKenCSP(unittest.TestCase):
    def test_unique_4x4_puzzle(self):
        p = BUILTIN_PUZZLES["4x4-unique"]
        solver = KenKenSolver(p["size"], p["cages"])
        sols = solver.solve_all(limit=2)
        self.assertEqual(len(sols), 1)
        grid = sols[0]
        for r in range(4):
            self.assertEqual(set(grid[r]), {1, 2, 3, 4})
        for c in range(4):
            self.assertEqual({grid[r][c] for r in range(4)}, {1, 2, 3, 4})
        for cage in p["cages"]:
            vals = [grid[r][c] for r, c in cage.cells]
            self.assertTrue(cage_satisfied(vals, cage.op, cage.target))

    def test_unsatisfiable_puzzle_returns_none(self):
        cages = [
            Cage(((0, 0),), "=", 1),
            Cage(((0, 1),), "=", 1),
            Cage(((1, 0), (1, 1)), "+", 3),
        ]
        solver = KenKenSolver(2, cages)
        self.assertIsNone(solver.solve())


if __name__ == "__main__":
    unittest.main()
