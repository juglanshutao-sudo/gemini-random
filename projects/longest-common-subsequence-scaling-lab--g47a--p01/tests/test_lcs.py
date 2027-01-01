import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from lcs_algos import (
    is_subsequence,
    lcs_bit_parallel_len,
    lcs_dp_2d,
    lcs_dp_2row_len,
    lcs_hirschberg,
    lcs_hunt_szymanski,
)


class TestLCSAlgorithms(unittest.TestCase):
    def test_empty_and_disjoint(self):
        for a, b, expected in [("", "", 0), ("ABC", "", 0), ("", "XYZ", 0), ("AAA", "BBB", 0)]:
            self.assertEqual(lcs_dp_2d(a, b)[0], expected)
            self.assertEqual(lcs_dp_2row_len(a, b), expected)
            self.assertEqual(lcs_hirschberg(a, b)[0], expected)
            self.assertEqual(lcs_hunt_szymanski(a, b)[0], expected)
            self.assertEqual(lcs_bit_parallel_len(a, b), expected)

    def test_known_classic_cases(self):
        for a, b, expected in [("ABCBDAB", "BDCABA", 4), ("AGGTAB", "GXTXAYB", 4), ("ABCDEF", "ABCDEF", 6)]:
            l1, s1 = lcs_dp_2d(a, b)
            l2, s2 = lcs_hirschberg(a, b)
            l3, s3 = lcs_hunt_szymanski(a, b)
            self.assertEqual((l1, lcs_dp_2row_len(a, b), l2, l3, lcs_bit_parallel_len(a, b)), (expected,) * 5)
            for s in (s1, s2, s3):
                self.assertTrue(is_subsequence(s, a) and is_subsequence(s, b))

    def test_asymmetric_lengths_both_directions(self):
        a = "ACGTTGCATGTCGCATGATGCATGAGAGCT"
        b = "GCTAGCATGC"
        for x, y in ((a, b), (b, a)):
            l1, s1 = lcs_dp_2d(x, y)
            l2, s2 = lcs_hirschberg(x, y)
            l3, s3 = lcs_hunt_szymanski(x, y)
            self.assertEqual(len({l1, lcs_dp_2row_len(x, y), l2, l3, lcs_bit_parallel_len(x, y)}), 1)
            for s in (s1, s2, s3):
                self.assertTrue(is_subsequence(s, x) and is_subsequence(s, y))


if __name__ == "__main__":
    unittest.main()
