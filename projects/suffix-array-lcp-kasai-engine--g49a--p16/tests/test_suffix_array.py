import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from suffix_array import SuffixArrayIndex


class TestSuffixArray(unittest.TestCase):
    def test_banana_properties(self):
        idx = SuffixArrayIndex("banana")
        self.assertEqual(idx.sa, [5, 3, 1, 0, 4, 2])
        self.assertEqual(idx.lcp, [0, 1, 3, 0, 0, 2])
        self.assertEqual(idx.find_all("ana"), [1, 3])
        self.assertEqual(idx.longest_repeated_substring(), "ana")
        self.assertEqual(idx.count_distinct_substrings(), 15)

    def test_empty_and_validation(self):
        idx = SuffixArrayIndex("")
        self.assertEqual(idx.count_distinct_substrings(), 0)
        self.assertEqual(idx.longest_repeated_substring(), "")
        with self.assertRaises(ValueError):
            SuffixArrayIndex(123)  # type: ignore


if __name__ == "__main__":
    unittest.main()
