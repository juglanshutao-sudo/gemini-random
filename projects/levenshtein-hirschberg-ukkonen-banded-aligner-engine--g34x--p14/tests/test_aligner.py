import unittest
from src.aligner import damerau_levenshtein_osa, hirschberg_align, levenshtein_dp, ukkonen_banded_distance


class TestAligner(unittest.TestCase):
    def test_hirschberg_matches_dp_including_edge_cases(self):
        pairs = [("kitten", "sitting"), ("AGTACGCA", "TATGC"), ("", ""), ("", "abc"), ("a", "a"), ("a", "aba"), ("aba", "a")]
        for a, b in pairs:
            d = levenshtein_dp(a, b)
            al_a, al_b, d_h = hirschberg_align(a, b)
            self.assertEqual(d_h, d)
            self.assertEqual(len(al_a), len(al_b))
            self.assertEqual(al_a.replace("-", ""), a)
            self.assertEqual(al_b.replace("-", ""), b)
            self.assertEqual(sum(1 for x, y in zip(al_a, al_b) if x != y), d)

    def test_gap_collision_and_ukkonen_validation(self):
        with self.assertRaises(ValueError):
            hirschberg_align("a-b", "ab", gap="-")
        al_a, al_b, d = hirschberg_align("a-b", "ab", gap="_")
        self.assertEqual(d, 1)
        with self.assertRaises(ValueError):
            ukkonen_banded_distance("a", "a", -1)
        self.assertEqual(damerau_levenshtein_osa("ca", "abc"), 3)


if __name__ == "__main__":
    unittest.main()
