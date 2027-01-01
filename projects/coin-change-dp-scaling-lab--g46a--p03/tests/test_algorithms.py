import unittest

from src.algorithms import (
    coin_change_bfs,
    coin_change_bottom_up,
    coin_change_branch_and_bound,
    coin_change_top_down_memo,
)


class TestCoinChange(unittest.TestCase):
    def test_agreement_canonical_noncanonical_unsolvable(self) -> None:
        cases = [
            ([1, 3, 4], 6, 2),
            ([1, 5, 10, 25], 63, 6),
            ([7, 11, 19], 100, 8),
            ([4, 6], 7, -1),
            ([1, 5], 0, 0),
            ([1, 1, 5, 5], 6, 2),
            ([3], 9, 3),
            ([3], 10, -1),
        ]
        for coins, amt, exp in cases:
            for fn in (coin_change_bottom_up, coin_change_top_down_memo, coin_change_bfs, coin_change_branch_and_bound):
                self.assertEqual(fn(coins, amt), exp)

    def test_gcd_unsolvable_fast_exit_and_large_memo(self) -> None:
        self.assertEqual(coin_change_branch_and_bound([6, 10, 14, 18], 101), -1)
        self.assertEqual(coin_change_top_down_memo([1, 3, 4], 5000), 1250)

    def test_validation_rejects_bad_inputs(self) -> None:
        for bad_coins, bad_amt in [([], 5), ([-1, 2], 3), ([0, 5], 5), ([1, 2], -1), ([True, 2], 3), ([1, 2], True)]:
            with self.assertRaises(ValueError):
                coin_change_bottom_up(bad_coins, bad_amt)


if __name__ == "__main__":
    unittest.main()
