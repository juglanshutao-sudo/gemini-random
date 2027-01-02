import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from sketch_engine import HyperLogLog, CountMinSketch


class TestSketches(unittest.TestCase):
    def test_hll_accuracy_and_merge(self):
        h1, h2 = HyperLogLog(p=10), HyperLogLog(p=10)
        for i in range(1500): h1.add(f"user_{i}")
        for i in range(1000, 2500): h2.add(f"user_{i}")
        est = h1.merge(h2).estimate()
        self.assertLess(abs(est - 2500) / 2500, 0.12)

    def test_r5_cms_validation_and_type_separation(self):
        cms = CountMinSketch(width=128, depth=4, conservative=True)
        cms.add(1, 5)
        cms.add("1", 10)
        self.assertGreaterEqual(cms.query("1"), 10)
        for bad in (float("nan"), float("inf"), 1.5, True, -1):
            with self.assertRaises(ValueError):
                cms.add("x", bad)  # type: ignore
        with self.assertRaises(ValueError):
            CountMinSketch(width=10, depth=True)  # type: ignore
        with self.assertRaises(ValueError):
            cms.merge(CountMinSketch(width=128, depth=4, conservative=False))


if __name__ == "__main__":
    unittest.main()
