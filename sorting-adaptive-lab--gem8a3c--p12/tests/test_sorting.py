import unittest
from sorting_lab import natural_merge_sort, quicksort_2way, quicksort_3way, heapsort, make_workloads

class TestSortingLab(unittest.TestCase):
    def test_all_algorithms_sort_correctly(self):
        ws = make_workloads(200, seed=42)
        for name, arr in ws.items():
            ref = sorted(arr)
            for fn in (natural_merge_sort, quicksort_2way, quicksort_3way, heapsort):
                out, comps = fn(arr)
                self.assertEqual(out, ref)
                self.assertGreater(comps, 0)
