import os, sys, unittest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from cardinality import HyperLogLog, LogLog, LinearCounting, KMV

class TestCardinality(unittest.TestCase):
    def test_hll_and_kmv_accuracy_and_idempotence(self):
        hll = HyperLogLog(p=10, seed=42)
        kmv = KMV(k=128, seed=42)
        for x in range(10000):
            hll.add(x)
            hll.add(x)  # duplicate must not inflate
            kmv.add(x)
            kmv.add(x)
        self.assertLess(abs(hll.estimate() - 10000) / 10000, 0.08)
        self.assertLess(abs(kmv.estimate() - 10000) / 10000, 0.15)

if __name__ == "__main__":
    unittest.main()
