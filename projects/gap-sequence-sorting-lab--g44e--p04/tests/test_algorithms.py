"""V2 unit tests for P04 Gap-Sequence & Elementary Sorts (including Ciura extension n>1750 & NaN/Inf)."""
import random
import unittest

from src.algorithms import (
    cocktail_shaker_sort,
    comb_sort,
    shell_sort_ciura,
    shell_sort_knuth,
)


class TestGapSorts(unittest.TestCase):
    def test_sorting_correctness(self):
        rng = random.Random(4404)
        cases = [
            [],
            [42],
            [2, 1],
            [5, 5, 5, 5],
            list(range(50, 0, -1)),
            [rng.randint(-100, 100) for _ in range(150)],
        ]
        for arr in cases:
            expected = sorted(arr)
            for fn in (shell_sort_ciura, shell_sort_knuth, comb_sort, cocktail_shaker_sort):
                out = fn(arr)
                self.assertEqual(out, expected)
                self.assertIsNot(out, arr)

    def test_ciura_extension_large_n(self):
        rng = random.Random(44040)
        arr = [rng.randint(-5000, 5000) for _ in range(2200)]
        expected = sorted(arr)
        self.assertEqual(shell_sort_ciura(arr), expected)
        self.assertEqual(shell_sort_knuth(arr), expected)
        self.assertEqual(comb_sort(arr), expected)

    def test_comb_validation(self):
        for bad in (1.0, 0.5, True, float("nan"), float("inf"), "1.3"):
            with self.assertRaises(ValueError):
                comb_sort([3, 1, 2], shrink=bad)


if __name__ == "__main__":
    unittest.main()
