import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from kenken_csp import BUILTIN_PUZZLES, Cage, KenKenSolver, cage_satisfied


class TestKenKenCSPV2(unittest.TestCase):
    def test_all_builtin_puzzles_are_uniquely_solvable(self):
        for name, p in BUILTIN_PUZZLES.items():
            solver = KenKenSolver(p["size"], p["cages"])
            sols = solver.solve_all(limit=2)
            self.assertEqual(len(sols), 1, f"{name} must have a unique solution")
            grid = sols[0]
            n = p["size"]
            for r in range(n):
                self.assertEqual(set(grid[r]), set(range(1, n + 1)))
            for c in range(n):
                self.assertEqual({grid[r][c] for r in range(n)}, set(range(1, n + 1)))
            for cage in p["cages"]:
                self.assertTrue(cage_satisfied([grid[r][c] for r, c in cage.cells], cage.op, cage.target))

    def test_unsatisfiable_and_invalid_inputs(self):
        cages = [Cage(((0, 0),), "=", 1), Cage(((0, 1),), "=", 1), Cage(((1, 0), (1, 1)), "+", 3)]
        self.assertIsNone(KenKenSolver(2, cages).solve())
        with self.assertRaises(ValueError):
            KenKenSolver(2, [Cage(((0, 5),), "=", 1)])


if __name__ == "__main__":
    unittest.main()
