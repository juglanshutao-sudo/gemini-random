import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from sketch_engine import HyperLogLog, CountMinSketch


class TestSketches(unittest.TestCase):
    def test_hll_accuracy_and_merge(self):
        h1, h2 = HyperLogLog(p=10), HyperLogLog(p=10)
        for i in range(1500):
            h1.add(f"user_{i}")
        for i in range(1000, 2500):
            h2.add(f"user_{i}")
        merged = h1.merge(h2)
        est = merged.estimate()
        self.assertLess(abs(est - 2500) / 2500, 0.12)

    def test_cms_never_underestimates(self):
        cms = CountMinSketch(width=128, depth=4, conservative=True)
        for _ in range(50):
            cms.add("hot_key")
        for i in range(200):
            cms.add(f"noise_{i}")
        self.assertGreaterEqual(cms.query("hot_key"), 50)
        self.assertLessEqual(cms.query("hot_key"), 55)


if __name__ == "__main__":
    unittest.main()
