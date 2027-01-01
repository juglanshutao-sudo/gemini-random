import random
import unittest
from src.algorithms import (
    mcm_bottom_up_diagonal,
    mcm_bottom_up_row_order,
    mcm_greedy_max_dim,
    mcm_top_down_memo,
)


class TestMCM(unittest.TestCase):
    def test_exact_solvers_agree_and_greedy_upper_bound(self):
        # Classic CLRS example: optimal = 15125
        clrs = [30, 35, 15, 5, 10, 20, 25]
        self.assertEqual(mcm_top_down_memo(clrs), 15125)
        self.assertEqual(mcm_bottom_up_diagonal(clrs), 15125)
        self.assertEqual(mcm_bottom_up_row_order(clrs), 15125)
        self.assertGreaterEqual(mcm_greedy_max_dim(clrs), 15125)

        rng = random.Random(4504)
        for n in (1, 2, 5, 15, 25):
            dims = [rng.randint(2, 100) for _ in range(n + 1)]
            a = mcm_top_down_memo(dims)
            b = mcm_bottom_up_diagonal(dims)
            c = mcm_bottom_up_row_order(dims)
            g = mcm_greedy_max_dim(dims)
            self.assertEqual(a, b)
            self.assertEqual(b, c)
            self.assertGreaterEqual(g, a)

    def test_invalid_dims(self):
        with self.assertRaises(ValueError):
            mcm_bottom_up_row_order([10])
        with self.assertRaises(ValueError):
            mcm_bottom_up_row_order([10, 0, 5])


if __name__ == "__main__":
    unittest.main()
