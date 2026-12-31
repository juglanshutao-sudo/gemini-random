import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from selection import bfprt_select, heapselect, introselect, make_selection_array, quickselect


class TestSelection(unittest.TestCase):
    def test_all_four_match_sorted(self):
        for dist in ("random", "few_unique", "organ_pipe"):
            arr = make_selection_array(201, dist, seed=13)
            ref = sorted(arr)
            for k in (0, 1, 50, 100, 199, 200):
                self.assertEqual(quickselect(arr, k), ref[k])
                self.assertEqual(bfprt_select(arr, k), ref[k])
                self.assertEqual(introselect(arr, k), ref[k])
                self.assertEqual(heapselect(arr, k), ref[k])

    def test_edge_cases_and_bool_rejection(self):
        for arr in ([42], [2, 1], [-5, -1, -10, 0, 3], [7, 7, 7, 7, 7]):
            ref = sorted(arr)
            for k in range(len(arr)):
                for fn in (quickselect, bfprt_select, introselect, heapselect):
                    self.assertEqual(fn(arr, k), ref[k])
        for fn in (quickselect, bfprt_select, introselect, heapselect):
            with self.assertRaises(ValueError):
                fn([1, 2, 3], True)
            with self.assertRaises(ValueError):
                fn([1, 2, 3], -1)
            with self.assertRaises(ValueError):
                fn([1, 2, 3], 3)


if __name__ == "__main__":
    unittest.main()
