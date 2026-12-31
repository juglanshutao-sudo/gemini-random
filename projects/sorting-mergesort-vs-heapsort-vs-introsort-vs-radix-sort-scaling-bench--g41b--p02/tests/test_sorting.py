import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sorting import generate_array, heapsort, introsort, lsd_radix_sort, mergesort


class TestSorting(unittest.TestCase):
    def test_all_distributions(self):
        for dist in ("random", "nearly_sorted", "few_unique", "reverse"):
            arr = generate_array(250, dist, seed=11)
            expected = sorted(arr)
            for fn in (mergesort, heapsort, introsort, lsd_radix_sort):
                self.assertEqual(fn(arr), expected)

    def test_edge_cases_and_wide_int64(self):
        for arr in ([], [42], [7] * 50, [-5] * 30, [-100, 0, -5, 5, 100, -100]):
            expected = sorted(arr)
            for fn in (mergesort, heapsort, introsort, lsd_radix_sort):
                self.assertEqual(fn(arr), expected)
        # Wide np.int64 span that previously overflowed scalar subtract
        wide = [np.int64(2**62), np.int64(-(2**62)), np.int64(0)]
        self.assertEqual(lsd_radix_sort(wide), [-(2**62), 0, 2**62])
        with self.assertRaises(ValueError):
            lsd_radix_sort([3, 1, 2], base_bits=0)

    def test_introsort_killer_and_large_nearly_sorted(self):
        # Organ-pipe / killer sequence
        n = 512
        organ = list(range(0, n // 2)) + list(range(n // 2, 0, -1))
        self.assertEqual(introsort(organ), sorted(organ))
        ns = generate_array(1000, "nearly_sorted", seed=5)
        self.assertEqual(introsort(ns), sorted(ns))


if __name__ == "__main__":
    unittest.main()
