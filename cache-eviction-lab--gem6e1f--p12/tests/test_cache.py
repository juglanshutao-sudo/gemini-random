import unittest
from cache_lab import FIFOCache, LFUCache, LRUCache, TwoQCache


class TestCacheLab(unittest.TestCase):
    def test_basic_eviction_semantics(self):
        lru = LRUCache(2)
        self.assertFalse(lru.access(1))
        self.assertFalse(lru.access(2))
        self.assertTrue(lru.access(1))
        self.assertFalse(lru.access(3))  # evicts 2
        self.assertTrue(lru.access(1))
        self.assertFalse(lru.access(2))

        q = TwoQCache(4)
        for k in [1, 2, 1, 2, 10, 11, 12, 13]:
            q.access(k)
        self.assertTrue(q.access(1) or q.access(2))

        for cls in (FIFOCache, LFUCache):
            c = cls(2)
            self.assertFalse(c.access(1))
            self.assertTrue(c.access(1))


if __name__ == "__main__":
    unittest.main()
