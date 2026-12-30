import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from kuromasu_csp import solve_kuromasu, verify_solution


class TestKuromasuCSP(unittest.TestCase):
    def test_solve_5x5_verified_puzzle(self):
        clues = {(0, 0): 2, (0, 3): 3, (1, 1): 6, (2, 2): 6, (3, 4): 5, (4, 1): 7}
        sols = solve_kuromasu(5, 5, clues, max_solutions=2)
        self.assertGreaterEqual(len(sols), 1)
        self.assertTrue(verify_solution(sols[0], clues))

    def test_unsatisfiable_detected(self):
        sols = solve_kuromasu(3, 3, {(0, 0): 7})
        self.assertEqual(sols, [])


    def test_invalid_bounds_raise_value_error(self):
        with self.assertRaises(ValueError):
            solve_kuromasu(3, 3, {(5, 5): 2})


if __name__ == "__main__":
    unittest.main()
