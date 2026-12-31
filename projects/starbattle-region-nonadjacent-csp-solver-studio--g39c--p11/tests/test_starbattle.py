import unittest
from src.starbattle import solve_starbattle, verify_solution


class TestStarBattle(unittest.TestCase):
    def test_5x5_1star_puzzle(self):
        regions = [
            [0, 0, 1, 1, 1],
            [0, 2, 2, 1, 3],
            [0, 2, 3, 3, 3],
            [4, 2, 2, 3, 3],
            [4, 4, 4, 4, 3],
        ]
        sol = solve_starbattle(regions, stars_per_unit=1)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(regions, sol, stars_per_unit=1))

    def test_r5_bool_and_region_count_guards(self):
        self.assertFalse(verify_solution([[0]], [[True]], stars_per_unit=1))
        self.assertFalse(verify_solution([[0, 0], [0, 0]], [[1, 0], [0, 1]], stars_per_unit=1))
        with self.assertRaises(ValueError):
            solve_starbattle([[0]], stars_per_unit=True)


if __name__ == "__main__":
    unittest.main()
