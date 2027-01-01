import random
import unittest

from src.algorithms import (
    mcm_bottom_up_diagonal,
    mcm_bottom_up_row_order,
    mcm_greedy_max_dim,
    mcm_top_down_memo,
)


class TestMatrixChainDP(unittest.TestCase):
    def test_clrs_textbook_example(self) -> None:
        dims = [30, 35, 15, 5, 10, 20, 25]
        for fn in (mcm_top_down_memo, mcm_bottom_up_diagonal, mcm_bottom_up_row_order):
            self.assertEqual(fn(dims), 15125)
        self.assertGreaterEqual(mcm_greedy_max_dim(dims), 15125)

    def test_exact_solvers_agree_random(self) -> None:
        rng = random.Random(4504)
        for n in (2, 5, 12, 25):
            dims = [rng.randint(2, 100) for _ in range(n + 1)]
            a = mcm_top_down_memo(dims)
            b = mcm_bottom_up_diagonal(dims)
            c = mcm_bottom_up_row_order(dims)
            g = mcm_greedy_max_dim(dims)
            self.assertEqual(a, b)
            self.assertEqual(b, c)
            self.assertGreaterEqual(g, a)

    def test_huge_dimensions_no_sentinel_overflow(self) -> None:
        dims = [10**11, 10**11, 10**11]
        expected = 10**33
        for fn in (mcm_top_down_memo, mcm_bottom_up_diagonal, mcm_bottom_up_row_order, mcm_greedy_max_dim):
            self.assertEqual(fn(dims), expected)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            mcm_bottom_up_row_order([10])
        with self.assertRaises(ValueError):
            mcm_bottom_up_row_order([10, 0, 5])


if __name__ == "__main__":
    unittest.main()
