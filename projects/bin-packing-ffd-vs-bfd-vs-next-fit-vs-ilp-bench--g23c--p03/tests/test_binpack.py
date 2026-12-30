import unittest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from binpack_algos import (
    generate_items, lower_bound_l1, lower_bound_l2,
    pack_next_fit, pack_harmonic_k, pack_first_fit, pack_ffd, pack_bfd, pack_ilp_exact,
)

class TestBinPackV2(unittest.TestCase):
    def test_exact_ilp_beats_or_matches_heuristics(self):
        it = generate_items("hard_triplets", 24, seed=7)
        opt = pack_ilp_exact(it, time_limit=1.5)["bins"]
        self.assertLessEqual(lower_bound_l2(it), opt)
        self.assertLessEqual(opt, pack_ffd(it))
        self.assertLessEqual(pack_ffd(it), pack_next_fit(it))

    def test_l2_tighter_than_l1_on_bimodal(self):
        it = generate_items("bimodal", 40, seed=3)
        self.assertGreaterEqual(lower_bound_l2(it), lower_bound_l1(it))

    def test_oversized_item_raises(self):
        with self.assertRaises(ValueError):
            pack_ffd([0.5, 1.2], cap=1.0)

    def test_harmonic_exact_boundary(self):
        self.assertEqual(pack_harmonic_k([0.5, 0.5, 0.5, 0.5], k=10), 2)

if __name__ == "__main__":
    unittest.main()
