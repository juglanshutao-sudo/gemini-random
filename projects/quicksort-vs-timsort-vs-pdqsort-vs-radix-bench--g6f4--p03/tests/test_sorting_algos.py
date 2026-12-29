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
    def test_all_distributions_sorted_correctly(self):
        for dist in ("uniform", "nearly_sorted", "pipe_organ", "zipf_duplicates", "reversed"):
            data = generate_distribution(dist, 500, seed=7)
            expected = sorted(data)
            for fn in (quicksort_3way, pdqsort, timsort_instrumented, lsd_radix_sort):
                out, _ = fn(data)
                self.assertEqual(out, expected)

    def test_timsort_exploits_reversed_runs(self):
        data = generate_distribution("reversed", 1000, seed=0)
        _, cnt_tim = timsort_instrumented(data)
        _, cnt_qs = quicksort_3way(data)
        self.assertLess(cnt_tim.comps, cnt_qs.comps)


if __name__ == "__main__":
    unittest.main()
