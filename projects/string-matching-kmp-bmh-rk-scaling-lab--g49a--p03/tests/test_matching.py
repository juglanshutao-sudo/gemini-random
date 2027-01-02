import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from matching_algos import naive_search, kmp_search, bmh_search, rabin_karp_search


class TestStringMatching(unittest.TestCase):
    def test_overlapping_and_periodic(self):
        for text, pat, expected in [
            ("ababa", "aba", [0, 2]),
            ("aaaaa", "aa", [0, 1, 2, 3]),
            ("hello world", "xyz", []),
            ("abc", "", [0, 1, 2, 3]),
            ("ab", "abcd", []),
        ]:
            for fn in (naive_search, kmp_search, bmh_search, rabin_karp_search):
                self.assertEqual(fn(text, pat), expected)

    def test_validation(self):
        for fn in (naive_search, kmp_search, bmh_search, rabin_karp_search):
            with self.assertRaises(ValueError):
                fn(123, "a")  # type: ignore


if __name__ == "__main__":
    unittest.main()
