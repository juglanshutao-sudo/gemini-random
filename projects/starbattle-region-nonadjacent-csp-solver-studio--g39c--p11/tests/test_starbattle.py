import unittest
from src.starbattle import SAMPLE_5X5, solve_starbattle, verify_solution


class TestStarBattle(unittest.TestCase):
    def test_solve_and_verify(self):
        sol = solve_starbattle(SAMPLE_5X5, stars_per_unit=1)
        self.assertIsNotNone(sol)
        self.assertTrue(verify_solution(SAMPLE_5X5, sol, stars_per_unit=1))
        # Touching stars must fail verification
        bad = [row[:] for row in sol]
        bad[0][0] = 1
        bad[0][1] = 1
        self.assertFalse(verify_solution(SAMPLE_5X5, bad, stars_per_unit=1))
