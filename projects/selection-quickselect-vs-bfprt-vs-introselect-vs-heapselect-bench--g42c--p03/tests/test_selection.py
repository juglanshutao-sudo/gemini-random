import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from selection import bfprt_select, heapselect, introselect, make_selection_array, quickselect


class TestSelection(unittest.TestCase):
    def test_all_four_match_sorted(self):
        for dist in ("random", "few_unique", "organ_pipe"):
            arr = make_selection_array(201, dist, seed=9)
            s = sorted(arr)
            for k in (0, 5, 100, 195, 200):
                for fn in (quickselect, bfprt_select, introselect, heapselect):
                    self.assertEqual(fn(arr, k), s[k])


if __name__ == "__main__":
    unittest.main()
