import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from edit_algos import make_pair, wagner_fischer_full, myers_bit_parallel, hirschberg_align, ukkonen_banded

class TestEditV2(unittest.TestCase):
    def test_exact_agreement_and_alignment_length(self):
        for rate in (0.01, 0.08, 0.30):
            a, b = make_pair(60, rate, seed=int(rate * 1000))
            d_wf = wagner_fischer_full(a, b)
            self.assertEqual(myers_bit_parallel(a, b), d_wf)
            self.assertEqual(ukkonen_banded(a, b), d_wf)
            d_h, aa, bb = hirschberg_align(a, b)
            self.assertEqual(d_h, d_wf)
            self.assertEqual(len(aa), len(bb))

    def test_edge_cases_and_triangle_inequality(self):
        for a, b in [("", ""), ("abc", ""), ("", "xyz"), ("A" * 20, "T" * 20)]:
            d = wagner_fischer_full(a, b)
            self.assertEqual(myers_bit_parallel(a, b), d)
            self.assertEqual(ukkonen_banded(a, b), d)
        a, b = make_pair(30, 0.15, seed=1)
        _, c = make_pair(30, 0.15, seed=2)
        self.assertLessEqual(myers_bit_parallel(a, c), myers_bit_parallel(a, b) + myers_bit_parallel(b, c))

if __name__ == "__main__":
    unittest.main()
