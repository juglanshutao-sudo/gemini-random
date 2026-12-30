import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from star_battle_csp import PUZZLE_5X5_1STAR, StarBattleSolver


class TestStarBattleV2(unittest.TestCase):
    def test_unique_solution_and_validation(self):
        sols = StarBattleSolver(PUZZLE_5X5_1STAR, stars_per_unit=1).solve_all(limit=10)
        self.assertEqual(len(sols), 1)
        with self.assertRaises(ValueError):
            StarBattleSolver([[-1, 1], [1, 1]], 1)
        with self.assertRaises(ValueError):
            StarBattleSolver([[0, 1], [1, 0]], 0)


if __name__ == "__main__":
    unittest.main()
