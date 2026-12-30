import unittest
from src.solver import generate_unique_dominosa, solve_dominosa, verify_solution


class TestDominosaSolver(unittest.TestCase):
    def test_generate_and_solve_unique_order_3_and_4(self):
        for order in (3, 4):
            grid, sol = generate_unique_dominosa(order=order, seed=2611 + order)
            self.assertTrue(verify_solution(grid, sol))
            sols = solve_dominosa(grid, max_solutions=2)
            self.assertEqual(len(sols), 1)
            self.assertTrue(verify_solution(grid, sols[0]))


if __name__ == "__main__":
    unittest.main()
