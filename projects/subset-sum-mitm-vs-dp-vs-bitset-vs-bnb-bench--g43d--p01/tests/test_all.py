import unittest
import random
from src.algorithms import SOLVERS, subset_sum_mitm


class TestSubsetSum(unittest.TestCase):
    def test_edge_cases_zeros_duplicates(self):
        cases = [
            ([], 0, True),
            ([], 5, False),
            ([0], 0, True),
            ([0], 1, False),
            ([0] * 16 + [5], 5, True),
            ([3, 3, 3], 6, True),
            ([3, 3, 3], 10, False),
            ([100, 2, 3], 5, True),
            ([5], 5, True),
            ([5], 4, False),
            ([3, 34, 4, 12, 5, 2], 9, True),
            ([2, 4, 6, 8], 11, False),
        ]
        for nums, target, expected in cases:
            for name, fn in SOLVERS.items():
                ans, ops = fn(nums, target)
                self.assertEqual(ans, expected, f"{name} failed on {nums}, {target}")
                self.assertGreaterEqual(ops, 0)
        # Verify zero-heavy MITM no longer blows up
        ans, ops = subset_sum_mitm([0] * 24 + [7], 7)
        self.assertTrue(ans)
        self.assertLess(ops, 20)

    def test_random_agreement(self):
        rng = random.Random(2027)
        for _ in range(35):
            n = rng.randint(4, 14)
            nums = [rng.randint(0, 50) for _ in range(n)]
            target = rng.randint(0, sum(nums) + 5)
            results = [fn(nums, target)[0] for fn in SOLVERS.values()]
            self.assertEqual(len(set(results)), 1)

    def test_validation(self):
        for fn in SOLVERS.values():
            with self.assertRaises(TypeError):
                fn([1, 2], True)
            with self.assertRaises(TypeError):
                fn([True, 2], 2)
            with self.assertRaises(TypeError):
                fn([1.5, 2], 2)
            with self.assertRaises(ValueError):
                fn([1, -2], 3)
            with self.assertRaises(ValueError):
                fn([1, 2], -1)


if __name__ == "__main__":
    unittest.main()
