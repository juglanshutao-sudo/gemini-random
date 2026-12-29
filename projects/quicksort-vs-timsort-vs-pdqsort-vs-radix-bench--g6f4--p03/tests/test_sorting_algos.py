import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from sorting_algos import (
    generate_distribution,
    lsd_radix_sort,
    pdqsort,
    quicksort_3way,
    timsort_instrumented,
)


class TestSortingAlgos(unittest.TestCase):
    def test_all_distributions_including_anti_qsort(self):
        for dist in ("uniform", "nearly_sorted", "pipe_organ", "zipf_duplicates", "reversed", "anti_qsort"):
            data = generate_distribution(dist, 500, seed=7)
            expected = sorted(data)
            for fn in (quicksort_3way, pdqsort, timsort_instrumented, lsd_radix_sort):
                out, _ = fn(data)
                self.assertEqual(out, expected)

    def test_pdqsort_linear_fastpath_on_reversed_and_edge_cases(self):
        rev = list(range(1000, 0, -1))
        out, cnt = pdqsort(rev)
        self.assertEqual(out, list(range(1, 1001)))
        self.assertLess(cnt.comps, 1500)
        for fn in (quicksort_3way, pdqsort, timsort_instrumented, lsd_radix_sort):
            self.assertEqual(fn([])[0], [])
            self.assertEqual(fn([42])[0], [42])
            self.assertEqual(fn([0, 0, 0])[0], [0, 0, 0])
        with self.assertRaises(ValueError):
            lsd_radix_sort([-1, 2, 3])


if __name__ == "__main__":
    unittest.main()
