import unittest, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from binpack_algos import generate_items, lower_bound_l1, pack_next_fit, pack_first_fit, pack_ffd, pack_bfd, pack_harmonic_k

class TestBinPack(unittest.TestCase):
    def test_bounds_and_offline_dominates_next_fit(self):
        items = generate_items(120, "uniform", seed=7)
        lb = lower_bound_l1(items)
        nf = pack_next_fit(items)
        ffd = pack_ffd(items)
        bfd = pack_bfd(items)
        self.assertGreaterEqual(ffd, lb)
        self.assertGreaterEqual(bfd, lb)
        self.assertLessEqual(ffd, nf)
        self.assertGreaterEqual(pack_harmonic_k(items), lb)

if __name__ == "__main__":
    unittest.main()
