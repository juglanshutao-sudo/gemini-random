"""V2 unit tests for P03 Sorted-Array Search algorithms (including float arrays & targets)."""
import unittest

from src.algorithms import (
    binary_search,
    exponential_search,
    interpolation_search,
    jump_search,
)


class TestSortedSearch(unittest.TestCase):
    def test_found_and_missing(self):
        arr = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91]
        for fn in (binary_search, interpolation_search, exponential_search, jump_search):
            for idx, val in enumerate(arr):
                self.assertEqual(fn(arr, val), idx)
            for missing in (-5, 0, 3, 24, 90, 100):
                self.assertEqual(fn(arr, missing), -1)

    def test_float_targets_and_arrays(self):
        f_arr = [1.0, 2.5, 5.0, 7.5, 10.0]
        for fn in (binary_search, interpolation_search, exponential_search, jump_search):
            self.assertEqual(fn([1, 5, 9], 5.0), 1)
            self.assertEqual(fn([1, 5, 9], 5.5), -1)
            self.assertEqual(fn(f_arr, 7.5), 3)
            self.assertEqual(fn(f_arr, 6.0), -1)

    def test_edge_arrays(self):
        for fn in (binary_search, interpolation_search, exponential_search, jump_search):
            self.assertEqual(fn([], 10), -1)
            self.assertEqual(fn([7], 7), 0)
            self.assertEqual(fn([7], 8), -1)
            idx = fn([5, 5, 5, 5], 5)
            self.assertIn(idx, (0, 1, 2, 3))
            self.assertEqual(fn([5, 5, 5, 5], 6), -1)

    def test_validation(self):
        for fn in (binary_search, interpolation_search, exponential_search, jump_search):
            with self.assertRaises(TypeError):
                fn([1, 2, 3], True)
            with self.assertRaises(ValueError):
                fn([1, 2, 3], float("nan"))


if __name__ == "__main__":
    unittest.main()
