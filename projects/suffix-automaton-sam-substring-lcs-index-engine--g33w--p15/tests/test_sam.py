import unittest
from src.sam import SuffixAutomaton


class TestSAM(unittest.TestCase):
    def test_distinct_substrings_occurrences_and_lcs(self):
        s = "abracadabra"
        sam = SuffixAutomaton(s)
        brute = {s[i:j] for i in range(len(s)) for j in range(i + 1, len(s) + 1)}
        self.assertEqual(sam.count_distinct_substrings(), len(brute))
        self.assertEqual(sam.count_occurrences("abra"), 2)
        self.assertEqual(sam.count_occurrences("a"), 5)
        self.assertEqual(sam.count_occurrences("xyz"), 0)
        self.assertEqual(sam.longest_common_substring("xxracadabzz"), "racadab")


if __name__ == "__main__":
    unittest.main()
