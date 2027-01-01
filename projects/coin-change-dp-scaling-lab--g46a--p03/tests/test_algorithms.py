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
            ([7, 11, 19], 100, 8),  # 19*2 + 11*5 + 7*1 = 100 (8 coins)
            ([4, 6], 7, -1),
            ([1, 5], 0, 0),
        ]
        for coins, amt, exp in cases:
            for fn in (coin_change_bottom_up, coin_change_top_down_memo, coin_change_bfs, coin_change_branch_and_bound):
                self.assertEqual(fn(coins, amt), exp)


if __name__ == "__main__":
    unittest.main()
