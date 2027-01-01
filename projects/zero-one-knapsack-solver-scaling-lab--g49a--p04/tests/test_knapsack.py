import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from knapsack_algos import dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack


class TestKnapsack(unittest.TestCase):
    def test_known_and_zero_weight(self):
        items = [(0, 15), (10, 60), (20, 100), (30, 120)]
        for fn in (dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            self.assertEqual(fn(items, 50), 235)
            self.assertEqual(fn(items, 0), 15)

    def test_r1_large_int_bnb_precision_and_iter_memo(self):
        # > 2^53 precision test
        base = 1 << 53
        items = [(1, base + 4), (1, base), (2, 2 * base + 5)]
        for fn in (dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            self.assertEqual(fn(items, 2), 2 * base + 5)
            self.assertEqual(fn((x for x in items), 2), 2 * base + 5)
        # Huge int 10**400 sorting in B&B
        self.assertEqual(branch_and_bound_knapsack([(1, 10**400), (2, 10**400 + 5)], 2), 10**400 + 5)
        # Deep n=1200 in iterative memo_dp_knapsack (no RecursionError)
        self.assertEqual(memo_dp_knapsack([(1, 1)] * 1200, 10), 10)

    def test_validation(self):
        for fn in (dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            with self.assertRaises(ValueError):
                fn([(5, 10)], -1)
            with self.assertRaises(ValueError):
                fn([(-1, 10)], 10)


if __name__ == "__main__":
    unittest.main()
