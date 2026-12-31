import unittest
from src.sorting import make_array, mergesort, heapsort, introsort, lsd_radix_sort


class TestSorting(unittest.TestCase):
    def test_all_distributions_match_builtin(self):
        for dist in ("random", "nearly_sorted", "few_unique"):
            arr = make_array(200, dist=dist, seed=7)
            exp = sorted(arr)
            for fn in (mergesort, heapsort, introsort, lsd_radix_sort):
                self.assertEqual(fn(arr), exp)

    def test_negative_and_empty(self):
        for arr in ([], [5], [-10, 3, -10, 0, 7, -1]):
            exp = sorted(arr)
            for fn in (mergesort, heapsort, introsort, lsd_radix_sort):
                self.assertEqual(fn(arr), exp)


if __name__ == "__main__":
    unittest.main()
