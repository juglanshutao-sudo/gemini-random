import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from suffix_array import build_suffix_array, build_lcp_kasai, search_pattern, longest_repeated_substring


class TestSuffixArray(unittest.TestCase):
    def test_banana_sa_lcp_and_lrs(self):
        s = "banana"
        sa = build_suffix_array(s)
        self.assertEqual(sa, [5, 3, 1, 0, 4, 2])
        self.assertEqual(build_lcp_kasai(s, sa), [1, 3, 0, 0, 2])
        self.assertEqual(search_pattern(s, sa, "ana"), [1, 3])
        self.assertEqual(longest_repeated_substring(s), ("ana", 3))

    def test_distinct_substrings_count_matches_bruteforce(self):
        s = "abracadabra"
        sa = build_suffix_array(s)
        lcp = build_lcp_kasai(s, sa)
        n = len(s)
        distinct_via_lcp = n * (n + 1) // 2 - sum(lcp)
        bf = len({s[i:j] for i in range(n) for j in range(i + 1, n + 1)})
        self.assertEqual(distinct_via_lcp, bf)


if __name__ == "__main__":
    unittest.main()
