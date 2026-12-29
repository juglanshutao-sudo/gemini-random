import unittest
import sys
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from stream_sketches import CountMinSketch, SpaceSaving, HyperLogLog, TDigest, ReservoirSampler


class TestStreamSketches(unittest.TestCase):
    def test_cms_never_underestimates_and_cu_tighter(self):
        cms = CountMinSketch(64, 4, conservative=False)
        cu = CountMinSketch(64, 4, conservative=True)
        counts = {}
        for i in range(500):
            k = i % 120
            counts[k] = counts.get(k, 0) + 1
            cms.update(k)
            cu.update(k)
        for k, true_c in counts.items():
            self.assertGreaterEqual(cms.query(k), true_c)
            self.assertGreaterEqual(cu.query(k), true_c)
            self.assertLessEqual(cu.query(k), cms.query(k))

    def test_space_saving_exact_within_capacity(self):
        ss = SpaceSaving(32)
        for i in range(100):
            ss.update(i % 20)
        for k in range(20):
            self.assertEqual(ss.query(k), 5)

    def test_hll_accuracy(self):
        hll = HyperLogLog(precision=10)
        for i in range(5000):
            hll.add(i)
        est = hll.count()
        self.assertLess(abs(est - 5000) / 5000, 0.12)

    def test_tdigest_quantiles_monotonic(self):
        td = TDigest(compression=100)
        for i in range(1, 2001):
            td.add(float(i))
        q50 = td.quantile(0.5)
        q99 = td.quantile(0.99)
        self.assertLess(abs(q50 - 1000.5), 35.0)
        self.assertLess(abs(q99 - 1980.0), 25.0)
        self.assertLess(q50, q99)

    def test_reservoir_basic(self):
        rs = ReservoirSampler(100, seed=1)
        for i in range(500):
            rs.add(float(i))
        self.assertEqual(len(rs.sample), 100)
        self.assertTrue(0.0 <= rs.quantile(0.5) <= 500.0)


if __name__ == "__main__":
    unittest.main()
