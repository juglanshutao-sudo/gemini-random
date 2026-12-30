import sys, os, unittest
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sketches import CountMinSketch, CountSketch, MisraGries, SpaceSaving

class TestSketches(unittest.TestCase):
    def test_heavy_hitter_recovery_and_bounds(self):
        stream = [0] * 500 + [1] * 300 + [2] * 200 + list(range(3, 400))
        exact = Counter(stream)
        cms = CountMinSketch(width=102, depth=5)
        cs = CountSketch(width=102, depth=5)
        mg = MisraGries(capacity=64)
        ss = SpaceSaving(capacity=64)
        for x in stream:
            cms.update(x); cs.update(x); mg.update(x); ss.update(x)
        for k in (0, 1, 2):
            self.assertGreaterEqual(cms.query(k), exact[k])
            self.assertLessEqual(mg.query(k), exact[k])
            est = ss.query(k); err = ss.query_error_bound(k)
            self.assertLessEqual(est - err, exact[k])
            self.assertGreaterEqual(est, exact[k])
        self.assertEqual({k for k, _ in ss.top_k(3)}, {0, 1, 2})

    def test_misra_gries_weighted_update_invariant(self):
        mg = MisraGries(capacity=2)
        mg.update("a", 1); mg.update("b", 1); mg.update("c", 10)
        # N=12, k=2 => f_c - N/(k+1) = 10 - 4 = 6 <= query("c") <= 10
        self.assertGreaterEqual(mg.query("c"), 6)
        self.assertLessEqual(mg.query("c"), 10)

if __name__ == "__main__":
    unittest.main()
