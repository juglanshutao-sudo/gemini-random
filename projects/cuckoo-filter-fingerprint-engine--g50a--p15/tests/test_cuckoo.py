import unittest
from src.cuckoo_filter import CuckooFilter


class TestCuckooFilter(unittest.TestCase):
    def test_insert_lookup_delete_no_false_negatives(self):
        cf = CuckooFilter(capacity=1024, fp_bits=16, seed=42)
        items = [f"item-{i}" for i in range(600)]
        for it in items:
            self.assertTrue(cf.insert(it))
        for it in items:
            self.assertTrue(cf.lookup(it))
        for it in items[:200]:
            self.assertTrue(cf.delete(it))
        self.assertEqual(cf.count, 400)
        for it in items[200:]:
            self.assertTrue(cf.lookup(it))
        # Empirical FPR on 500 unseen items should be very low with 16-bit fingerprints
        fps = sum(1 for i in range(500) if cf.lookup(f"unseen-{i}"))
        self.assertLess(fps, 5)


if __name__ == "__main__":
    unittest.main()
