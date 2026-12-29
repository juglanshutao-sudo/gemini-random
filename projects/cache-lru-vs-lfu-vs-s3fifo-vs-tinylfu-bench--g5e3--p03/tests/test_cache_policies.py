import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from cache_policies import LRUCache, LFUCache, WTinyLFUCache, S3FIFOCache


class TestCachePolicies(unittest.TestCase):
    def test_capacity_invariant_all_policies(self):
        for cls in (LRUCache, LFUCache, WTinyLFUCache, S3FIFOCache):
            c = cls(20)
            for k in range(200):
                c.access(k % 45)
                self.assertLessEqual(len(c), 20)

    def test_scan_resistance(self):
        # Hot set 0..19 repeated, then 200-key one-hit scan, then hot set again
        trace = [k % 20 for k in range(200)] + list(range(1000, 1200)) + [k % 20 for k in range(200)]
        lru = LRUCache(30)
        s3 = S3FIFOCache(30)
        tiny = WTinyLFUCache(30)
        h_lru = sum(1 for k in trace if lru.access(k))
        h_s3 = sum(1 for k in trace if s3.access(k))
        h_tiny = sum(1 for k in trace if tiny.access(k))
        self.assertGreater(h_s3, h_lru)
        self.assertGreater(h_tiny, h_lru)


if __name__ == "__main__":
    unittest.main()
