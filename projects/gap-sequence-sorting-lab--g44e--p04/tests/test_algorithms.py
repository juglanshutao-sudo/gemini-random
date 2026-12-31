"""Unit tests for P04 Gap-Sequence & Elementary Sorts."""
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

    def test_comb_validation(self):
        with self.assertRaises(ValueError):
            comb_sort([3, 1, 2], shrink=1.0)
        with self.assertRaises(ValueError):
            comb_sort([3, 1, 2], shrink=True)


if __name__ == "__main__":
    unittest.main()
