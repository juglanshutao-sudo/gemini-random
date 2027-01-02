import random
import unittest
from src.methods import search_bmh, search_kmp, search_naive, search_rabin_karp


class TestStringMatching(unittest.TestCase):
    def test_all_algorithms_agree_on_overlapping_and_edge_cases(self):
        cases = [
            ("ababaababa", "aba", [0, 2, 5, 7]),
            ("aaaaaaaaaa", "aaa", [0, 1, 2, 3, 4, 5, 6, 7]),
            ("abcdefg", "xyz", []),
            ("hello", "hello", [0]),
        ]
        for text, pat, expected in cases:
            for fn in (search_naive, search_kmp, search_bmh, search_rabin_karp):
                matches, cmps = fn(text, pat)
                self.assertEqual(matches, expected)
                self.assertGreaterEqual(cmps, 0)

    def test_bmh_sublinear_on_large_alphabet_and_kmp_linear_on_periodic(self):
        rng = random.Random(2604)
        alpha = "abcdefghijklmnopqrstuvwxyz"
        text = "".join(rng.choice(alpha) for _ in range(6000))
        pat = text[3000:3016]
        _, cmps_bmh = search_bmh(text, pat)
        self.assertLess(cmps_bmh, len(text) * 0.2)

        adv_text = "a" * 2000
        adv_pat = "a" * 29 + "b"
        _, cmps_kmp = search_kmp(adv_text, adv_pat)
        _, cmps_naive = search_naive(adv_text, adv_pat)
        self.assertLess(cmps_kmp, cmps_naive * 0.2)


if __name__ == "__main__":
    unittest.main()
