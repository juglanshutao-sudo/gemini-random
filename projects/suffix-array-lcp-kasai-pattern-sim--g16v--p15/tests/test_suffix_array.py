import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from suffix_array import build_suffix_array, build_lcp_kasai, pattern_search, longest_repeated_substring, count_distinct_substrings


class TestSuffixArray(unittest.TestCase):
    def test_banana_sa_lcp_and_lrs(self):
        s = "banana"
        sa = build_suffix_array(s)
        self.assertEqual(sa, [5, 3, 1, 0, 4, 2])
        self.assertEqual(build_lcp_kasai(s, sa), [0, 1, 3, 0, 0, 2])
        self.assertEqual(longest_repeated_substring(s), ("ana", 3))
        self.assertEqual(pattern_search(s, sa, "ana"), [1, 3])
        self.assertEqual(pattern_search(s, sa, "xyz"), [])

    def test_edge_cases_unicode_empty_and_repeated(self):
        self.assertEqual(build_suffix_array(""), [])
        self.assertEqual(count_distinct_substrings(""), 0)
        self.assertEqual(build_suffix_array("aaaa"), [3, 2, 1, 0])
        self.assertEqual(count_distinct_substrings("aaaa"), 4)
        u = "你好世界你好"
        sa_u = build_suffix_array(u)
        self.assertEqual(pattern_search(u, sa_u, "你好"), [0, 4])
        with self.assertRaises(ValueError):
            build_lcp_kasai("abc", [0, 1])


if __name__ == "__main__":
    unittest.main()
