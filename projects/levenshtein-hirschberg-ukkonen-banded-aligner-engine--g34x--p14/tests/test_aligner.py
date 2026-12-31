import unittest
from src.aligner import damerau_levenshtein_osa, hirschberg_align, levenshtein_dp, ukkonen_banded_distance


class TestAligner(unittest.TestCase):
    def test_hirschberg_matches_dp(self):
        pairs = [("kitten", "sitting"), ("AGTACGCA", "TATGC"), ("", "abc"), ("algorithm", "altruistic")]
        for a, b in pairs:
            d = levenshtein_dp(a, b)
            al_a, al_b, d_h = hirschberg_align(a, b)
            self.assertEqual(d_h, d)
            self.assertEqual(len(al_a), len(al_b))
            self.assertEqual(al_a.replace("-", ""), a)
            self.assertEqual(al_b.replace("-", ""), b)
            mismatches = sum(1 for x, y in zip(al_a, al_b) if x != y)
            self.assertEqual(mismatches, d)

    def test_ukkonen_and_osa(self):
        self.assertEqual(ukkonen_banded_distance("kitten", "sitting", 3), 3)
        self.assertIsNone(ukkonen_banded_distance("kitten", "sitting", 2))
        self.assertEqual(damerau_levenshtein_osa("ca", "ac"), 1)
        self.assertEqual(damerau_levenshtein_osa("abcd", "abdc"), 1)


if __name__ == "__main__":
    unittest.main()
