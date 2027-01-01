import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from knapsack_algos import dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack


class TestKnapsack(unittest.TestCase):
    def test_known_and_zero_weight(self):
        items = [(0, 15), (10, 60), (20, 100), (30, 120)]
        for fn in (dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            self.assertEqual(fn(items, 50), 235)
            self.assertEqual(fn(items, 0), 15)

    def test_random_agreement(self):
        rng = random.Random(49)
        items = [(rng.randint(1, 30), rng.randint(5, 80)) for _ in range(14)]
        ref = dp_1d_knapsack(items, 120)
        for fn in (memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            self.assertEqual(fn(items, 120), ref)

    def test_validation(self):
        for fn in (dp_1d_knapsack, memo_dp_knapsack, branch_and_bound_knapsack, meet_in_middle_knapsack):
            with self.assertRaises(ValueError):
                fn([(5, 10)], -1)
            with self.assertRaises(ValueError):
                fn([(-1, 10)], 10)


if __name__ == "__main__":
    unittest.main()
