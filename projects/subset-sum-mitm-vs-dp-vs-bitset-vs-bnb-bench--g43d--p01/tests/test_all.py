import unittest
import random
from src.algorithms import SOLVERS


class TestSubsetSum(unittest.TestCase):
    def test_edge_cases(self):
        cases = [
            ([], 0, True),
            ([], 5, False),
            ([3, 34, 4, 12, 5, 2], 9, True),
            ([3, 34, 4, 12, 5, 2], 30, False),
            ([10, 20, 30], 60, True),
            ([2, 4, 6, 8], 11, False),
        ]
        for nums, target, expected in cases:
            for name, fn in SOLVERS.items():
                ans, ops = fn(nums, target)
                self.assertEqual(ans, expected, f"{name} failed on {nums}, {target}")
                self.assertGreaterEqual(ops, 1)

    def test_random_agreement(self):
        rng = random.Random(2027)
        for _ in range(30):
            n = rng.randint(4, 14)
            nums = [rng.randint(1, 50) for _ in range(n)]
            target = rng.randint(0, sum(nums) + 5)
            results = [fn(nums, target)[0] for fn in SOLVERS.values()]
            self.assertEqual(len(set(results)), 1)

    def test_validation(self):
        for fn in SOLVERS.values():
            with self.assertRaises(TypeError):
                fn([1, 2], True)
            with self.assertRaises(ValueError):
                fn([1, -2], 3)
            with self.assertRaises(ValueError):
                fn([1, 2], -1)


if __name__ == "__main__":
    unittest.main()
