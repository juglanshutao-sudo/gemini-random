import unittest
from src.core import BUILTIN_PUZZLES, GalaxyPuzzle, solve_galaxies, validate_solution


class TestGalaxiesCSP(unittest.TestCase):
    def test_4x4_quartet_unique_solution(self):
        sols = solve_galaxies(BUILTIN_PUZZLES[0], max_solutions=2)
        self.assertEqual(len(sols), 1)
        ok, msg = validate_solution(BUILTIN_PUZZLES[0], sols[0])
        self.assertTrue(ok, msg)

    def test_5x5_spiral_cross_solvable(self):
        sols = solve_galaxies(BUILTIN_PUZZLES[1], max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        ok, msg = validate_solution(BUILTIN_PUZZLES[1], sols[0])
        self.assertTrue(ok, msg)

    def test_reject_asymmetric_grid(self):
        p = BUILTIN_PUZZLES[0]
        bad = [
            [0, 0, 1, 1],
            [0, 1, 1, 1],
            [2, 2, 3, 3],
            [2, 2, 3, 3],
        ]
        ok, _ = validate_solution(p, bad)
        self.assertFalse(ok)

    def test_unsolvable_overlapping_centers(self):
        p = GalaxyPuzzle("Bad", 2, 2, centers=((1, 1), (1, 1)))
        self.assertEqual(solve_galaxies(p), [])


if __name__ == "__main__":
    unittest.main()
