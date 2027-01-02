import unittest
from src.core import solve_shikaku, generate_shikaku_puzzle


class TestShikakuCSP(unittest.TestCase):
    def test_solves_classic_4x4_uniquely(self):
        clues = [(0, 1, 4), (2, 0, 3), (1, 2, 4), (2, 3, 3), (3, 1, 2)]
        sols = solve_shikaku(4, 4, clues, max_solutions=2)
        self.assertEqual(len(sols), 1)
        covered = set()
        for r0, c0, r1, c1 in sols[0]:
            for r in range(r0, r1 + 1):
                for c in range(c0, c1 + 1):
                    covered.add((r, c))
        self.assertEqual(len(covered), 16)

    def test_generator_produces_solvable_puzzles(self):
        p = generate_shikaku_puzzle(6, 6, seed=19)
        self.assertTrue(len(p["solution"]) > 0)
        self.assertEqual(sum(a for _, _, a in p["clues"]), 36)


if __name__ == "__main__":
    unittest.main()
