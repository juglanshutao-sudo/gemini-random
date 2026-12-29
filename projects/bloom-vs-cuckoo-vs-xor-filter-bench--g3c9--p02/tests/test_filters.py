import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from filters import StandardBloomFilter, CountingBloomFilter, CuckooFilter, Xor8Filter


class TestProbabilisticFiltersV2(unittest.TestCase):
    def test_zero_false_negatives_all_filters(self):
        keys = [f"k-{i}".encode() for i in range(600)]
        bf = StandardBloomFilter(600, 0.005)
        cbf = CountingBloomFilter(600, 0.005)
        cf = CuckooFilter(600, fp_bits=11)
        for k in keys:
            bf.add(k); cbf.add(k); self.assertTrue(cf.add(k))
        xf = Xor8Filter(keys + keys[:20])
        for k in keys:
            self.assertTrue(bf.contains(k) and cbf.contains(k) and cf.contains(k) and xf.contains(k))

    def test_counting_bloom_sticky_saturation_guard(self):
        cbf = CountingBloomFilter(200, 0.01)
        k = b"hot-key"
        for _ in range(20):
            cbf.add(k)
        for _ in range(15):
            cbf.delete(k)
        self.assertTrue(cbf.contains(k), "Sticky 4-bit counter saturation must prevent silent FN")

    def test_cuckoo_failed_insert_rolls_back_no_fn(self):
        cf = CuckooFilter(16, fp_bits=8, bucket_size=2, max_kicks=20, target_load=0.95)
        inserted = []
        for i in range(120):
            k = f"item-{i}".encode()
            if cf.add(k):
                inserted.append(k)
        # Every key whose add() returned True must still be present even after later failures
        for k in inserted:
            self.assertTrue(cf.contains(k), "Failed kick rollback must preserve all previously inserted keys")

    def test_cuckoo_theoretical_fpr_matches_occupancy(self):
        cf = CuckooFilter(500, fp_bits=8, bucket_size=4, target_load=0.85)
        for i in range(500):
            cf.add(f"k-{i}".encode())
        # Load factor ~0.488 => theoretical FPR ~0.0152, NOT 0.03095
        self.assertLess(cf.theoretical_fpr(), 0.020)
        self.assertGreater(cf.theoretical_fpr(), 0.010)


if __name__ == "__main__":
    unittest.main()
