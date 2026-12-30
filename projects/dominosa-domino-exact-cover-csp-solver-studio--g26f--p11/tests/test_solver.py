import unittest
from src.solver import generate_unique_dominosa, solve_dominosa, verify_solution


class TestDominosaSolverV2(unittest.TestCase):
    def test_generate_and_solve_unique_order_3_and_4(self):
        for order in (3, 4):
            grid, sol = generate_unique_dominosa(order=order, seed=2611 + order)
            self.assertTrue(verify_solution(grid, sol))
            self.assertEqual(len(solve_dominosa(grid, max_solutions=2)), 1)

    def test_input_validation_guards(self):
        with self.assertRaises(ValueError):
            solve_dominosa([])
        with self.assertRaises(ValueError):
            solve_dominosa([[0, 1, 2], [0, 1]])
        with self.assertRaises(ValueError):
            solve_dominosa([[0, 0, 9], [1, 1, 0]])
        grid, sol = generate_unique_dominosa(order=3, seed=2614)
        self.assertFalse(verify_solution(grid, [((-1, 0), (0, 0))]))


if __name__ == "__main__":
    unittest.main()
