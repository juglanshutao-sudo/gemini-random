import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lfu_cache import LFUCache


class TestLFUCache(unittest.TestCase):
    def test_lfu_eviction_and_lru_tiebreak(self):
        c = LFUCache(2)
        c.put(1, 10)
        c.put(2, 20)
        self.assertEqual(c.get(1), 10)  # freq(1)=2, freq(2)=1
        c.put(3, 30)  # evicts 2
        self.assertIsNone(c.get(2))
        self.assertEqual(c.get(3), 30)  # freq(3)=2, more recent than 1
        c.put(4, 40)  # tie freq=2 -> evicts LRU key 1
        self.assertIsNone(c.get(1))
        self.assertEqual(c.get(3), 30)
        self.assertEqual(c.get(4), 40)


if __name__ == "__main__":
    unittest.main()
