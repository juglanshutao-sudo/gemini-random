import sys, os, unittest
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sketches import CountMinSketch, CountSketch, MisraGries, SpaceSaving

class TestSketches(unittest.TestCase):
    def test_heavy_hitter_recovery_and_bounds(self):
        stream = [0] * 500 + [1] * 300 + [2] * 200 + list(range(3, 400))
        exact = Counter(stream)
        cms = CountMinSketch(width=128, depth=4)
        cs = CountSketch(width=128, depth=4)
        mg = MisraGries(capacity=64)
        ss = SpaceSaving(capacity=64)
        for x in stream:
            cms.update(x); cs.update(x); mg.update(x); ss.update(x)
        # Count-Min never underestimates
        for k in (0, 1, 2):
            self.assertGreaterEqual(cms.query(k), exact[k])
        # Misra-Gries never overestimates
        for k in (0, 1, 2):
            self.assertLessEqual(mg.query(k), exact[k])
        # Space-Saving & CountSketch accurately recover top-3
        self.assertEqual({k for k, _ in ss.top_k(3)}, {0, 1, 2})
        self.assertLess(abs(cs.query(0) - 500) / 500.0, 0.15)

if __name__ == "__main__":
    unittest.main()
