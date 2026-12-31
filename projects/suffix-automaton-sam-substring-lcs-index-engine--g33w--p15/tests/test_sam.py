import unittest
from src.sam import SuffixAutomaton


class TestSAMV2(unittest.TestCase):
    def test_substring_distinct_lcs_and_interleaved_extend(self):
        sam = SuffixAutomaton("ababa")
        self.assertTrue(sam.contains("aba"))
        self.assertEqual(sam.count_occurrences("aba"), 2)
        self.assertEqual(sam.distinct_substrings(), 9)
        self.assertEqual(sam.longest_common_substring("zzababxx"), "abab")

        # R5 critical regression: count -> extend -> count must not double-accumulate
        sam2 = SuffixAutomaton("aba")
        self.assertEqual(sam2.count_occurrences("a"), 2)
        sam2.extend("a")
        self.assertEqual(sam2.count_occurrences("a"), 3)
        self.assertEqual(sam2.count_occurrences(""), 5)

        with self.assertRaises(ValueError):
            sam2.extend("ab")


if __name__ == "__main__":
    unittest.main()
