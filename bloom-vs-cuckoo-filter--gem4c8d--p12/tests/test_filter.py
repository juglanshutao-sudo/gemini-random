import unittest
from filter_lab import BloomFilter, CountingBloomFilter, CuckooFilter


class TestFilterLab(unittest.TestCase):
    def test_zero_false_negatives_and_deletion(self):
        keys = [f"k-{i}" for i in range(400)]
        for cls in (BloomFilter, CountingBloomFilter, CuckooFilter):
            f = cls(400, 0.01)
            for k in keys:
                self.assertTrue(f.add(k))
            for k in keys:
                self.assertTrue(f.contains(k))
        cf = CuckooFilter(400, 0.01)
        for k in keys:
            cf.add(k)
        for k in keys[:100]:
            self.assertTrue(cf.delete(k))
        for k in keys[100:]:
            self.assertTrue(cf.contains(k))


if __name__ == "__main__":
    unittest.main()
