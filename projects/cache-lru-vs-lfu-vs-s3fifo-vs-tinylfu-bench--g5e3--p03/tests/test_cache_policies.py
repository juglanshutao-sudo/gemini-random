import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from cache_policies import LRUCache, LFUDACache, WTinyLFUCache, S3FIFOCache, belady_min_hits


class TestCachePoliciesV2(unittest.TestCase):
    def test_small_capacities_invariant(self):
        for cap in (1, 2, 3, 20):
            for cls in (LRUCache, LFUDACache, WTinyLFUCache, S3FIFOCache):
                c = cls(cap)
                for k in range(150):
                    c.access(k % 25)
                    self.assertLessEqual(len(c), cap)

    def test_scan_resistance_and_belady_upper_bound(self):
        trace = [k % 20 for k in range(200)] + list(range(1000, 1200)) + [k % 20 for k in range(200)]
        lru = LRUCache(30)
        s3 = S3FIFOCache(30)
        tiny = WTinyLFUCache(30)
        h_lru = sum(1 for k in trace if lru.access(k))
        h_s3 = sum(1 for k in trace if s3.access(k))
        h_tiny = sum(1 for k in trace if tiny.access(k))
        h_opt = belady_min_hits(trace, 30)
        self.assertGreater(h_s3, h_lru)
        self.assertGreater(h_tiny, h_lru)
        self.assertGreaterEqual(h_opt, max(h_s3, h_tiny))


if __name__ == "__main__":
    unittest.main()
