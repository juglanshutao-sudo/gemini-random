import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from star_battle_csp import PUZZLE_5X5_1STAR, StarBattleSolver


class TestStarBattle(unittest.TestCase):
    def test_5x5_puzzle_solvable(self):
        sols = StarBattleSolver(PUZZLE_5X5_1STAR, stars_per_unit=1).solve_all(limit=5)
        self.assertGreaterEqual(len(sols), 1)
        g = sols[0]
        for r in range(5):
            self.assertEqual(sum(g[r]), 1)


if __name__ == "__main__":
    unittest.main()
